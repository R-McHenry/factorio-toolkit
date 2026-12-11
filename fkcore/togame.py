"""fkcore.togame: a written layout against a real game (SPEC B2, B3).

A build reads source files and writes layouts. Comparing a layout with what stands in a game,
and pasting it there, are commands of their own, outside the build:

- ``fk diff LAYOUT`` (``diff``): what stands against the layout, what a paste would do, the
  hand edits it would replace; with ``--stock`` also what is still to build against the
  network's stock and the force's research (a ``.fkb`` line ``report_bom --stock live``). It
  saves what the next build reads of the game: the force's hands (``out/force.json``) and,
  with ``--stock``, what robots can build (``out/avail.json``);
- ``fk apply LAYOUT`` (``apply``): the paste.

``LAYOUT`` is what a build wrote: the game folder, or any file in it (``nauvis.fkp``); or a
step's checkpoint folder in it (``out/floorplan``: the layout as that step left it, before
``write_layout``). The design the commands judge is composed from the written files alone
(``look.composed``: the surface's ``.fkp`` and each placed module's), with each net's items
from the modules' source, and ``out/layout.json`` (written with the layout) says which terrain
file the build read. A stage's folder (``<run>/stages/N``, ``fkcore.stage``) is refused: the
record of what the toolkit pasted is game\\'s, and a stage is pasted by taking it into game\\
first. Nothing of a build's memory is needed: the commands run on another machine than the
build did, on a copy of the folder.

**A script's game lines.** ``fk apply LAYOUT --script NAME.build.fkb`` runs the game lines a
script lists (``diff``, ``report_bom --stock live``, ``apply``) in the script's order, with
its options for each and its ``stop_on`` codes (a hand edit the diff finds holds the paste
when the script names ``by-hand``). A ``.py`` build script names them as ``GAME``.

**The game steps.** ``diff_step``, ``bom_live`` and ``apply_step`` run on a ``Game``: the
written design and the link (``fkcore.link``). Each returns (report lines, findings), and
``lines`` runs them in order, writes each one's report (``out/<step>.txt``) and says its
summary line.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field

from . import arms as armsmod
from . import avail as availmod
from . import cells, fkb, fkp, look
from . import own as ownmod
from . import pack as packmod
from . import placements as placementsmod
from . import steps as stepsmod
from . import surface as surfacemod
from .catalog import Catalog
from .elaborate import Check
from .steps import StepError, _invariant_checks, landfill_tiles

__all__ = ["GameError", "Game", "read", "where", "folder", "run", "lines", "script_lines",
           "diff", "apply", "diff_step", "apply_step", "bom_live", "save_hands", "FORCE_FILE",
           "LAYOUT_FILE", "DEFAULT_GAME"]

#: in out/: the force's hands, saved by the diff for the next build
FORCE_FILE = "force.json"
#: in out/: the build that wrote the layout (``Build.write_layout``)
LAYOUT_FILE = "layout.json"


class GameError(Exception):
    """The layout cannot be read as one a build wrote."""


@dataclass
class Game:
    """A written design and the game it is held against: what the game steps read and leave.

    ``root``, ``out``: the game folder and its ``out``. ``script``: what the reports call the
    run. ``surface``: the surface file. ``surface_lay``, ``composed``: the surface's layout
    and the composed design. ``ground``, ``terrain``, ``terrain_name``: the terrain the build
    read. ``net_items``: {<factory>/<net>: items}, or None to read them from ``flats``.
    ``stops``: the finding codes that end a run. ``found``: [(step, Check)] of every step
    run. ``log``: the summary lines. ``link``, ``link_error``, ``link_lent``: the game link
    (opened on first use; a lent one is not closed here). ``last_diff``, ``last_plan``: the
    last diff's report and what a paste would do. ``roboports``: the roboports the last diff
    read standing with power."""
    root: str
    script: str
    cat: object
    out: str
    surface: object = None
    surface_lay: object = None
    composed: object = None
    ground: object = None
    terrain: set = field(default_factory=set)
    terrain_name: str | None = None
    flats: dict = field(default_factory=dict)
    net_items: dict | None = None
    stops: set = field(default_factory=lambda: {"malformed"})
    found: list = field(default_factory=list)
    log: list = field(default_factory=list)
    link: object = None
    link_error: str | None = None
    link_lent: bool = False
    last_diff: object = None
    last_plan: object = None
    roboports: list | None = None
    echo: object = print


def where(layout):
    """(the game folder, the folder its ``.fkp`` files are read from) of ``LAYOUT``: the game
    folder itself or a file in it, or a checkpoint folder ``<game>/out/<step>``."""
    path = os.path.abspath(layout)
    if not os.path.exists(path):
        raise GameError(f"no layout {layout}: a game folder, a file a build wrote in it, or a "
                        "checkpoint folder (out/floorplan)")
    if not os.path.isdir(path):
        path = os.path.dirname(path)
    up = os.path.dirname(path)
    if os.path.basename(up) == "out" and not _has_surface(path) and _has_surface(
            os.path.dirname(up)):
        return os.path.dirname(up), path
    return path, path


def _has_surface(path):
    return any(f.endswith(".surface") for f in os.listdir(path))


def folder(layout):
    """The game folder of ``LAYOUT``."""
    return where(layout)[0]


def _composed(root, lays, cat):
    """``look.composed`` with the ``.fkp`` files read from ``lays``."""
    if lays == root:
        return look.composed(root, cat)
    from . import compose
    sf = surfacemod.load_game(root)
    lay_path = os.path.join(lays, f"{sf.name}.fkp")
    surface_lay = fkp.load(lay_path) if os.path.exists(lay_path) else surfacemod.floorplan(sf)
    factories = {}
    for p in sf.places.values():
        path = os.path.join(lays, f"{p.factory}.fkp")
        if os.path.exists(path):
            lay = fkp.load(path)
            lay.name = p.factory
            factories[p.factory] = lay
    return sf, surface_lay, lay_path, compose.compose(surface_lay, factories, cat)


def read(layout, cat=None, echo=print, link=None, label=None) -> Game:
    """The written design of ``LAYOUT`` as the ``Game`` the game steps run on: the surface
    file, the composed surface, the nets' items, the ground the build read. ``link``: an open
    game link the caller lends (it is not closed here)."""
    root, lays = where(layout)
    run_ = os.path.dirname(os.path.dirname(root))
    if os.path.basename(os.path.dirname(root)) == "stages" and os.path.isdir(
            os.path.join(run_, "game")):
        # a stage's folder (fkcore.stage): what the toolkit pasted is recorded in game\out (the
        # own-record, the placements, the held carriers), and a paste from here would keep
        # records of its own and read everything standing as nobody's
        raise GameError(f"{root} is a stage's folder: its layout is for reading. fk stage next "
                        "--apply puts the stage's source into game\\, and fk build there "
                        "builds it against game\\'s own record")
    cat = cat or Catalog.load()
    try:
        with open(os.path.join(root, "out", LAYOUT_FILE), encoding="utf-8") as fh:
            wrote = json.load(fh)
    except (OSError, ValueError):
        wrote = {}
    sf, surface_lay, lay_path, composed = _composed(root, lays, cat)
    if not os.path.exists(lay_path):
        raise GameError(f"no written layout {lay_path}: a build's write_layout step writes it "
                        "(its floorplan step, in out/floorplan)")
    g = Game(root, os.path.join(root, label or os.path.basename(lay_path)), cat,
             os.path.join(root, "out"))
    g.surface, g.surface_lay, g.composed = sf, surface_lay, composed
    g.net_items, notes = look.net_items(root, sf, cat)
    g.echo = echo
    g.log += [f"note: {n}" for n in notes]
    if wrote.get("terrain"):
        got = stepsmod.read_terrain(root, wrote["terrain"], cat)
        if got.terrain is not None:
            g.ground, g.terrain, g.terrain_name = got.terrain, set(got.blocked), wrote["terrain"]
    if link is not None:
        g.link, g.link_lent = link, True
    return g


#: the game lines a ``.py`` build script may name as its own (``GAME = togame.DEFAULT_GAME``);
#: a script without ``GAME`` has none
DEFAULT_GAME = ("diff --scope stale", "report_bom --stock live", "apply --scope stale")


def load_py(path):
    """A ``.py`` build script's module (its top level run, not its ``build``)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "fk_game_" + os.path.splitext(os.path.basename(path))[0].replace(".", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def script_text(script):
    """A build script's lines as ``.fkb`` text: a ``.fkb`` as it is; a ``.py`` as its game lines
    (``GAME``, each a ``.fkb`` line such as ``"apply --scope stale"``) and its ``STOP_ON`` as
    ``stop_on`` lines."""
    if script.endswith(".py"):
        mod = load_py(script)
        game = getattr(mod, "GAME", ())
        if isinstance(game, str):
            game = (game,)
        return "\n".join(list(game) + [f"stop_on {c}" for c in getattr(mod, "STOP_ON", ())]) + "\n"
    with open(script, encoding="utf-8") as fh:
        return fh.read()


def script_lines(script, extra=None, only=None, frm=None, to=None):
    """The game lines of a build script (``.fkb``, or a ``.py``'s ``GAME``), in its order, and
    its ``stop_on`` codes. ``only``: the steps wanted (``("diff", "report_bom")`` for ``fk
    diff``). ``frm``, ``to``: steps of the script (NAME, or NAME:K for its K-th time); only
    the game lines between them. -> ([fkb.Line], {codes}, whether a write_layout line stands
    in that range; a ``.py`` writes its layout in ``build``, so True)"""
    every = fkb.with_options(fkb.parse(script_text(script), script), extra)
    for ln in every:
        if script.endswith(".py") and ln.cmd != "stop_on" and not fkb.game_line(ln):
            raise StepError(f"{script}: GAME names game lines only (diff, report_bom, "
                            f"apply), not {ln.cmd!r}: the design steps go in build(b)")
    names = [ln.cmd for ln in every]
    first = fkb.at(names, frm) if frm else 0
    last = fkb.at(names, to) if to else len(every) - 1
    stops = {"malformed"} | {fkb.stop_code(a) for ln in every if ln.cmd == "stop_on"
                             for a in ln.args}
    todo = [ln for ln in every[first:last + 1]
            if fkb.game_line(ln) and (only is None or ln.cmd in only)]
    wrote = script.endswith(".py") or any(ln.cmd == "write_layout" for ln in every[first:last + 1])
    return todo, stops, wrote


def line(cmd, *args):
    """A game line made here: ``line("diff", "--yes")``."""
    return fkb.Line(0, cmd, list(args), " ".join([cmd] + list(args)), False)


def game_step(g, ln):
    """One game line run on ``g``. -> (report lines, findings)."""
    if ln.cmd == "diff":
        return diff_step(g, ln.args)
    if ln.cmd == "apply":
        return apply_step(g, ln.args)
    if ln.cmd == "report_bom":
        return bom_live(g)
    raise StepError(f"{ln.cmd} is no game line (diff, report_bom --stock live, apply)")


def _stopping(stops, checks):
    """The findings a stop code names (a dash and an underscore are one)."""
    want = {s.replace("_", "-") for s in stops}
    return [c for c in checks if c.code.lower().replace("_", "-") in want]


def lines(layout, todo, *, stop_on=(), cat=None, echo=print, link=None, label=None, game=None):
    """Run the game lines ``todo`` ([fkb.Line]) on the written layout, in order, on one
    ``Game`` (the live stock reads the diff before it). Each writes ``out/<step>.txt`` and
    says its summary line; a finding of a ``stop_on`` code ends them there.
    -> (exit code: 0 all ran, 1 stopped by a finding, 2 no layout; the Game or None)."""
    try:
        g = game or read(layout, cat, echo, link, label)
    except (GameError, OSError, surfacemod.SurfaceError, fkp.FkpError) as exc:
        echo(f"error: {exc}")
        return 2, None
    g.stops |= {fkb.stop_code(c) for c in stop_on}
    os.makedirs(g.out, exist_ok=True)
    written, code = set(), 0
    began = time.monotonic()
    name = os.path.basename(g.script)
    with open(os.path.join(g.out, "timings-game.txt"), "w", encoding="utf-8",
              newline="\n") as timings:
        for k, ln in enumerate(todo):
            t0 = time.monotonic()
            report, checks = game_step(g, ln)
            took = time.monotonic() - t0
            timings.write(f"{ln.cmd:<14} line {ln.n:>3}  {took:8.1f} s  (at {t0 - began:7.1f} s)\n")
            report = report + availmod.drain()
            g.found += [(ln.cmd, c) for c in checks]
            text = [f"# {ln.text}   (fk {ln.cmd} {name})"] + report
            if checks:
                text += ["", "checks:"] + [f"  {c}" for c in checks]
            with open(os.path.join(g.out, f"{ln.cmd}.txt"), "a" if ln.cmd in written else "w",
                      encoding="utf-8", newline="\n") as fh:
                fh.write(("\n" if ln.cmd in written else "") + "\n".join(text) + "\n")
            written.add(ln.cmd)
            summary = (f"[game] {ln.text:<44} {(report[0] if report else '')[:70]}"
                       + (f"  ({len(checks)} check lines)" if checks else ""))
            g.log.append(summary)
            g.echo(summary)
            stops = _stopping(g.stops, checks)
            if stops:
                said_stop(g, ln, stops, todo[k + 1:], written)
                code = 1
                break
    _close(g)
    return code, g


def said_stop(g, ln, stops, rest, written):
    """The run stops at ``ln``: said, with every hand edit a held paste names; the lines of
    ``rest`` say they did not run."""
    why = (f"stopped at line {ln.n} ({ln.cmd}): {len(stops)} {stops[0].code} "
           f"line(s), first: {stops[0]}")
    g.echo(why)
    hand = [c for c in stops if c.code == "by-hand"]
    for c in hand[:30]:
        g.echo(f"  by-hand: {c.msg}")
    if hand:
        g.echo(("  ... and more in out/diff.txt; " if len(hand) > 30 else "  ")
               + "keep one: put it in the design; paste over them: fk apply --yes")
    for later in rest:
        if later.cmd in written:
            continue
        with open(os.path.join(g.out, f"{later.cmd}.txt"), "w", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(f"# {later.text}   (line {later.n} of {os.path.basename(g.script)})\n"
                     f"not run: {why}\n")
        written.add(later.cmd)


def diff(layout, *, stock=False, confirm=False, yes=False, over_foreign=False, area=None,
         plot=None, **how):
    """``fk diff LAYOUT``. -> (exit code, Game): ``game.last_diff`` is the report,
    ``game.last_plan`` what a paste would do, ``game.found`` the findings. ``how``:
    ``lines``'s."""
    args = _words(confirm=confirm, yes=yes, over_foreign=over_foreign, area=area, plot=plot)
    todo = [line("diff", *args)] + ([line("report_bom", "--stock", "live")] if stock else [])
    return lines(layout, todo, **how)


def apply(layout, *, confirm=False, over_foreign=False, hold=False, area=None, plot=None, **how):
    """``fk apply LAYOUT``: the paste. -> (exit code, Game). ``how``: ``lines``'s."""
    args = _words(confirm=confirm, over_foreign=over_foreign, hold=hold, area=area, plot=plot)
    return lines(layout, [line("apply", *args)], **how)


def _words(**options):
    out = []
    for k, v in options.items():
        if v is True:
            out.append(f"--{k.replace('_', '-')}")
        elif v not in (None, False):
            out += [f"--{k.replace('_', '-')}", str(v)]
    return out


def checked(layout, *, confirm=False, over_foreign=False, hold=False, yes=False, area=None,
            plot=None, **how):
    """``fk apply LAYOUT --diff-first``: the diff, the live stock and the paste of what is stale
    (``DEFAULT_GAME``), on one read of the game. A hand edit the diff lists holds the paste
    (``by-hand``) unless ``yes``. -> (exit code, Game). ``how``: ``lines``'s."""
    both = _words(confirm=confirm, over_foreign=over_foreign, area=area, plot=plot)
    extra = ["diff " + " ".join(both + (["--yes"] if yes else [])),
             "apply " + " ".join(both + (["--hold"] if hold else []))]
    todo = fkb.with_options(fkb.parse("\n".join(DEFAULT_GAME) + "\n", "apply"), extra)
    return lines(layout, todo, stop_on=("by-hand",), **how)


def run(what, layout, *, script=None, extra=None, frm=None, to=None, diff_first=False, **how):
    """The command ``fk diff`` (``what`` = "diff") or ``fk apply`` on ``LAYOUT``. With
    ``script`` (a ``.fkb``, by path or by name in the game folder) the script's own game lines
    run, with their options and its ``stop_on``: for ``diff`` its diff and live stock lines, for
    ``apply`` all of them, the diff first when the script has it there. ``extra``: ``--with``
    specs for this run; ``confirm``, ``over_foreign``, ``yes`` and ``hold`` are added to the
    script's diff and apply lines. ``frm``, ``to``: only the game lines between those steps of
    the script. Without ``script``, ``how`` is ``diff``'s or ``apply``'s.
    -> (exit code, Game): the Game's ``found``, ``last_diff`` and ``last_plan`` are the
    result; ``link_error`` says why no game was read. ``diff_first`` (apply, no ``script``):
    ``checked``."""
    if script is None:
        if what == "apply" and diff_first:
            how.pop("stock", None)
            return checked(layout, **how)
        if what == "diff":
            how.pop("hold", None)
        else:
            how.pop("stock", None)
            how.pop("yes", None)
        return (diff if what == "diff" else apply)(layout, **how)
    echo = how.get("echo", print)
    try:
        root = folder(layout)
        path = script if os.path.isabs(script) else os.path.join(root, script)
        have = {ln.cmd for ln in fkb.parse(script_text(path), script)}
        extra = list(extra or ())
        for s in ("diff", "apply"):
            if s in have:
                extra += [f"{s} --confirm"] if how.get("confirm") else []
                extra += [f"{s} --over-foreign"] if how.get("over_foreign") else []
        if how.get("yes") and "diff" in have:
            extra.append("diff --yes")
        if what == "apply" and how.get("hold") and "apply" in have:
            extra.append("apply --hold")
        todo, stops, _wrote = script_lines(
            path, extra, ("diff", "report_bom") if what == "diff" else None, frm, to)
    except (GameError, OSError, StepError) as exc:
        echo(f"error: {exc}")
        return 2, None
    if not todo and path.endswith(".py"):
        echo(f"error: {os.path.basename(path)} names no game lines: give it GAME (GAME = "
             f"togame.DEFAULT_GAME is a diff, the live stock and the paste), or run "
             f"fk {what} without --script")
        return 2, None
    how = {k: v for k, v in how.items() if k in ("cat", "echo", "link", "game")}
    return lines(layout, todo, stop_on=stops, label=os.path.basename(path), **how)


def _area(spec):
    try:
        return cells.area(spec)
    except ValueError as exc:
        raise StepError(f"--area: {exc}") from None


# -- the game steps --------------------------------------------------------------------------------
def save_hands(g, r):
    """Read the force's inserter capacity bonuses over the link and save the hands in
    ``out/force.json``. -> (hand, bulk hand)."""
    force = _force(g)
    reply = r.lua(f"local f = game.forces['{force}'] rcon.print(f.inserter_stack_size_bonus "
                  ".. ' ' .. f.bulk_inserter_capacity_bonus .. ' ' .. game.tick)")
    got = reply.split()
    a, b = (int(float(x)) for x in got[:2])
    row = {"force": force, "hand": 1 + a, "bulk_hand": 1 + b}
    if len(got) > 2:
        # the tick it was read at, which the hand step's research line says
        row["tick"] = int(float(got[2]))
    os.makedirs(g.out, exist_ok=True)
    with open(os.path.join(g.out, FORCE_FILE), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(row, fh)
        fh.write("\n")
    return 1 + a, 1 + b


def _read_roboports(g, r):
    """The diff's live read of the roboports that stand with power, for ``REACH`` and
    ``UNREACHED`` (the diff's and report_bom's business, this build only; no cover step reads
    it, see ``fk robots``): [(x, y, logistic radius, construction radius)], or None when the
    read fails."""
    from . import link, robots
    tag = f"roboports-{os.getpid()}"
    try:
        got = link.read_output(r, robots.lua_roboports(g.surface.name, _force(g), tag), tag,
                               "roboports", keep=False)
    except (link.LinkError, OSError, ValueError):
        return None
    rows = got if isinstance(got, list) else list(got.values()) if isinstance(got, dict) else []
    return [tuple(float(v) for v in p[:4]) for p in rows if len(p) >= 4]


def _to_build(g):
    """{entity: count} still to build: after a diff its not-placed, ghost and other-entity entities, else
    the whole composed design."""
    need = {}
    if g.last_diff is not None:
        for v in g.last_diff.verdicts:
            if v.verdict.split()[0] in ("not-placed", "ghost", "other-entity"):
                need[v.name] = need.get(v.name, 0) + 1
        return need, "what the last diff found missing, ghosted or wrong"
    for e in (g.composed.entities.values() if g.composed is not None else ()):
        if not e.attrs.get("dnp"):                   # dnp: never built
            need[e.name] = need.get(e.name, 0) + 1
    return need, "the whole design (no diff before this step)"


def _to_build_entities(g):
    """The composed entities :func:`_to_build` counts: after a diff those it found missing,
    ghosted or wrong (by name and position), else every one the design builds."""
    es = [e for e in g.composed.entities.values() if not e.attrs.get("dnp")]
    if g.last_diff is None:
        return es
    todo = {(v.name, v.x, v.y) for v in g.last_diff.verdicts
            if v.verdict.split()[0] in ("not-placed", "ghost", "other-entity")}
    return [e for e in es if (e.name, e.x, e.y) in todo]  # scan: a composed entity's origin cell


def bom_live(g):
    """report_bom --stock live: what still has to be built against the network's stock, and every
    item and machine recipe against what is researched (short-stock, needs-research), so a paste
    does not wait on ghosts the network holds nothing for."""
    from . import supply
    r = _link(g)
    if r is None:
        return [f"report_bom --stock live: skipped, no game link ({g.link_error})"], []
    need, what = _to_build(g)
    # a pack with landfill: one landfill under each entity tile on water (the paste lays it)
    if packmod.landfill() and g.ground is not None and g.composed is not None:
        todo = _to_build_entities(g)
        n = len(landfill_tiles(todo, g.ground, g.cat))
        if n:
            need[packmod.landfill_item()] = need.get(packmod.landfill_item(), 0) + n
    used = sorted({e.attrs["recipe"] for e in (g.composed.entities.values() if g.composed
                                                else ()) if e.attrs.get("recipe")
                   and g.cat.kind(e.name) == "assembling-machine"})
    # the availability families too: this is the read the next (linkless) build's inserter=any,
    # --hand any and --pole any choose from (out/avail.json, beside out/force.json)
    # and every entity laid, and every one read before (it stays read): a compiled inside is
    # only reused when none of its entities needs research (compiled.reuse, avail.locked)
    laid = sorted({e.name for e in g.composed.entities.values()}) if g.composed else []
    before = list(availmod.snapshot().sup.entities) if availmod.snapshot().sup else []
    sup = supply.read(r, _force(g), g.surface.name,
                      list(dict.fromkeys(list(need) + list(availmod.CANDIDATES) + laid + before)),
                      used)
    availmod.save(g.root, sup, "report_bom --stock live")
    lines, checks = supply.bom(need, sup, used)
    # an inserter set to vectors the force has not researched (Bob's adjustable
    # inserters: the GUI's own limits) waits on that research like an unresearched entity
    for tech, keys in sorted(armsmod.locked(g.composed.entities.values() if g.composed
                                            else (), armsmod.of(sup)).items()):
        checks.append(Check("needs-research", f"inserter vectors ({tech})",
                            f"{len(keys)} inserter{'s' if len(keys) != 1 else ''} "
                            f"({', '.join(keys[:4])}{' ...' if len(keys) > 4 else ''}) reach "
                            f"further or wider than the force may set: research {tech}"))
    lines = ([lines[0], f"  to build: {what}; {sum(need.values())} entities",
              f"  {supply.research_line(sup.research)}"] + lines[1:])
    # a paste that takes up machines that run now while what replaces them is short stops what
    # they make until the short items are made
    short = [c.where for c in checks if c.code == "short-stock"]
    running = _machines_taken_up(g) if short else []
    if running:
        warn = (f"the paste takes up {len(running)} machine{'s' if len(running) != 1 else ''} "
                f"that stand now while {len(short)} kind{'s' if len(short) != 1 else ''} it lays "
                f"are SHORT ({', '.join(short[:6])}): what they make stops until those are made; "
                "`stop_on short-stock` in the build script holds the paste until the network has them")
        lines.append(f"  {warn}")
        checks.append(Check("taken-up", g.surface.name, warn))
    # a net laid again with its belts short: the robots take the old route up before the new
    # one can be built, and the net stops
    carrying = _carriers_taken_up(g) if short else 0
    if carrying and any(s in _CARRIER_KINDS_SHORT for s in short):
        kinds = [s for s in short if s in _CARRIER_KINDS_SHORT]
        warn = (f"the paste takes up {carrying} belts and pipes that carry now while "
                f"{', '.join(kinds)} for their new route are SHORT: those nets stop until the "
                "new route is built; `stop_on short-stock` in the build script holds the paste, "
                "and out/fkp-history/ keeps the layout before this one")
        lines.append(f"  {warn}")
        checks.append(Check("taken-up", g.surface.name, warn))
    far = _reach(g)
    if far is not None:
        lines += far[0]
        checks.append(far[1])
    return lines, checks


#: how many ghosts out of reach report_bom names one by one
_REACH_SHOWN = 40


def _reach(g):
    """``REACH``: the ghosts the paste lays outside every construction area that stands with
    power, or that its own roboports give it (``robots.paste_reach``): robots never build them,
    so they wait until the player finds them. -> (report lines, Check), or None when every
    ghost is in reach or the diff read nothing."""
    from . import robots
    if g.last_diff is None or g.roboports is None or g.surface.free:
        return None
    rows = [(v.key, v.name, v.x, v.y) for v in g.last_diff.verdicts
            if v.verdict.split()[0] in _TO_LAY]
    far = robots.paste_reach(rows, g.roboports, g.cat)
    if not far:
        return None

    def name(row):
        return f"{(row[0] or row[1]).split(':', 1)[-1]} ({row[1]} {fkp.fmt(row[2])},{fkp.fmt(row[3])})"
    ports = [row for row in far if g.cat.kind(row[1]) == "roboport"]
    msg = (f"{len(far)} of the {len(rows)} ghosts the paste lays are outside every construction "
           f"area that stands with power, or that the paste's own roboports give it: robots never "
           f"build them ({', '.join(name(row) for row in far[:4])}{' ...' if len(far) > 4 else ''})")
    if ports:
        msg += (f"; {len(ports)} of them are roboports, which bring no robots where none reach "
                "them: lay one inside a standing network's area first")
    msg += "; `stop_on reach` holds such a paste"
    lines = [f"  REACH: {len(far)} ghosts out of every construction area:"]
    lines += [f"    {name(row)}" for row in far[:_REACH_SHOWN]]
    if len(far) > _REACH_SHOWN:
        lines.append(f"    ... {len(far) - _REACH_SHOWN} more")
    return lines, Check("REACH", g.surface.name, msg)


#: the carriers whose shortage leaves a re-laid net cut (inserters stay with their machine)
_CARRIER_KINDS_SHORT = ("transport-belt", "fast-transport-belt", "express-transport-belt",
                        "underground-belt", "fast-underground-belt", "express-underground-belt",
                        "splitter", "fast-splitter", "express-splitter", "pipe",
                        "pipe-to-ground")


def _carriers_taken_up(g):
    """How many built belts and pipes the last diff says the paste takes up (the toolkit's own
    dropped from the design, or under a other-entity verdict)."""
    if g.last_diff is None:
        return 0
    n = 0
    for v in g.last_diff.verdicts:
        head = v.verdict.split()[0]
        if head == "unowned" and not v.ghost and v.name in _CARRIER_KINDS_SHORT:
            n += 1
        elif head == "other-entity":
            n += sum(1 for u in v.under if len(u) > 4 and not u[4]
                     and u[0] in _CARRIER_KINDS_SHORT)
    return n


#: what a paste that takes it up stops (report_bom's warning)
_MACHINE_KINDS = ("assembling-machine", "furnace", "mining-drill", "lab", "boiler", "generator",
                  "rocket-silo")


def _machines_taken_up(g):
    """The built machines the last diff says the paste takes up: a unowned one that is no ghost,
    and what stands built under a other-entity verdict. [name]."""
    if g.last_diff is None:
        return []

    def machine(name):
        try:
            return g.cat.kind(name) in _MACHINE_KINDS
        except (KeyError, ValueError):
            return False
    out = []
    for v in g.last_diff.verdicts:
        head = v.verdict.split()[0]
        if head == "unowned" and not v.ghost and machine(v.name):
            out.append(v.name)
        elif head == "other-entity":
            out += [u[0] for u in v.under if len(u) > 4 and not u[4] and machine(u[0])]
    return out


def _link(g):
    """The game link, opened on first use; None (``g.link_error`` says why) without one."""
    if g.link is None and g.link_error is None:
        from . import link
        g.link, g.link_error = link.open_from_env()
    return g.link


def _scope(g, o):
    """(area, key prefixes) from --area X0,Y0,X1,Y1 and --plot NAME[,NAME]; None, None = all."""
    area = _area(o["area"]) if isinstance(o.get("area"), str) else None
    keys = None
    if isinstance(o.get("plot"), str):
        keys = [f"{g.surface.name}:{p}/" for p in o["plot"].split(",")]
        if area is None:
            boxes = [g.composed.plots[p].box() for p in o["plot"].split(",")
                     if p in g.composed.plots]
            if boxes:
                area = (min(b[0] for b in boxes) - 2, min(b[1] for b in boxes) - 2,
                        max(b[2] for b in boxes) + 2, max(b[3] for b in boxes) + 2)
    return area, keys


def _net_items(g):
    if g.net_items is not None:
        return g.net_items
    return {f"{factory}/{n}": list(net.items) for factory, flat in g.flats.items()
            for n, net in flat.nets.items()}


def diff_step(g, args):
    o = fkb.opts(args, scope="all", confirm=False, yes=False, over_foreign=False)
    if g.composed is None:
        return ["diff: no composed surface yet (floorplan first)"], []
    r = _link(g)
    if r is None:
        return [f"diff: skipped, no game link ({g.link_error})"], []
    from . import apply as applymod
    area, keys = _scope(g, o)
    own = ownmod.load(g.root, g.surface.name)
    if area is None:
        area = applymod.default_area(g.composed, g.cat, keys, own)
    if area is None:
        return ["diff: nothing is designed on this surface"], []
    rep = applymod.diff(r, g.composed, g.cat, area, g.surface, _net_items(g), own=own,
                        force=_force(g), confirm=bool(o["confirm"]),
                        placements=_placements(g))
    try:
        save_hands(g, r)            # for the next build's rates and tiers, on the laptop
    except Exception:                  # noqa: BLE001 - they fall back to hand 1, and say so
        pass
    if not g.surface.free:
        g.roboports = _read_roboports(g, r)      # REACH and UNREACHED, this build only
    ghosts = sorted({v.name for v in rep.verdicts if v.verdict == "ghost"})
    if ghosts:
        from . import supply
        supply.mark_ghosts(rep.verdicts, supply.read(r, _force(g), g.surface.name, ghosts))
    g.last_diff = rep
    checks = [Check("diff", g.surface.name, f"{k} {n}") for k, n in sorted(rep.counts().items())
              if k != "ok"]
    lines = rep.lines()
    from . import paste as pastemod, sense
    # what the paste will do, a verdict a row (fkcore.paste); a design row something foreign
    # stands on is held, a `foreign` check, and `stop_on foreign` holds the whole run on it
    plan = pastemod.classify(rep, g.composed, g.cat, own=own, free=g.surface.free,
                             over_foreign=bool(o["over_foreign"]))
    g.last_plan = plan
    lines.append(plan.line())
    bad = plan.of("refuse")
    if bad:
        lines.append(pastemod.foreign_summary(bad))
        lines += [f"  {pastemod.foreign_line(m)}" for m in bad]
        checks += [Check("foreign", g.surface.name, pastemod.foreign_line(m)) for m in bad]
    elif o["over_foreign"]:
        took = pastemod.classify(rep, g.composed, g.cat, own=own,
                                 free=g.surface.free).of("refuse")
        if took:
            lines.append(f"over-foreign: {len(took)} design rows paste over foreign things "
                         "(taken as the toolkit's for this build)")
    # a hand change the apply would replace is said before the paste
    hand = sense.hand_edits(rep)
    if hand:
        lines.append(f"hand: {len(hand)} hand edits that the apply would replace, remove or set "
                     "back:")
        lines += [f"  {line}" for line in hand]
        # pumps, hand upgrades and filters set in the game: with `stop_on by-hand` the paste
        # waits; `fk apply --yes` (diff --yes) is the player's OK for this one apply, and
        # adopting the change into the design keeps it
        code = "by-hand-ok" if o["yes"] is True else "by-hand"
        if code == "by-hand":
            lines.append("  keep one: put it in the design (fk adopt, a Literal, a set line); "
                         "paste over them: fk apply --yes")
        checks += [Check(code, g.surface.name, line) for line in hand]
    turned = _turned(g, rep)
    if turned:
        lines.append(f"  {turned.msg}")
        checks.append(turned)
    if not g.surface.free:
        far = _unreached(g, r, rep)
        if far:
            lines.append(f"  {far.msg}")
            checks.append(far)
    pts = applymod.rip_points(rep)
    if pts and not g.surface.free:
        # what the apply will take up, and how long the robots need for it (before it starts)
        from . import link
        try:
            load = applymod.rip_load(r, g.surface.name, _force(g), pts)
        except (ValueError, OSError, link.LinkError) as exc:
            lines.append(f"rip: not estimated ({type(exc).__name__}: {exc})")
        else:
            line, warn = applymod.rip_report(load, applymod.moved(rep))
            lines.append(line)
            if warn:
                checks.append(Check("taken-up", g.surface.name, warn))
    return lines, checks


#: the diff's verdicts the paste lays an entity for
_TO_LAY = ("not-placed", "ghost", "other-entity")


def _turned(g, rep):
    """A ``re-laid`` check for the belts, undergrounds, splitters, inserters (and pipes-to-ground,
    pumps, drills) that stand, or wait as ghosts, on their design entity's position under its name
    but facing another way or as the other underground end, or None. Their lines stop there. A
    factory built over another keeps the old one's belts wherever the names match, facing the
    old ways, and a paste on uncharted ground turns nothing: the apply orders them out and lays
    them fresh as designed."""
    bad = [v for v in rep.verdicts if v.turned]
    if not bad:
        return None
    shown = ", ".join(f"{(v.key or v.name).split(':', 1)[-1]} "
                      f"({'a ghost' if v.verdict.startswith('ghost') else v.detail})"
                      for v in bad[:4])
    names = sorted({v.name for v in bad})
    msg = (f"{len(bad)} {', '.join(names)} stand on their design tiles facing another way or as "
           f"the other underground end, so their lines stop there ({shown}"
           f"{' ...' if len(bad) > 4 else ''}): the apply lays them fresh as designed (ordered "
           "out, robots take each up and build it again). A factory built over another keeps the "
           "old one's belts where the names match, facing the old ways")
    return Check("re-laid", g.surface.name, msg)


def _unreached(g, r, rep, batch=80):
    """An ``UNREACHED`` check for what the paste would lay where no powered roboport's
    construction area reaches, or None: robots never build it (a power bridge through ground no
    powered roboport reaches, with the relay roboport powered only through that bridge, stands
    as ghosts for ever). The world line says the same after the paste; this says it before."""
    from . import link
    lay = [v for v in rep.verdicts if v.verdict.split()[0] in _TO_LAY]
    if not lay:
        return None
    far = []

    def mid2(v):
        return cells.centre2((v.x, v.y), g.cat.size(v.name), v.d)
    try:
        for i in range(0, len(lay), batch):
            part = lay[i:i + batch]
            # the game boundary: the Lua read takes each entity's game position
            at = [g.cat.centre_of(v.name, (v.x, v.y), v.d) for v in part]
            got = json.loads(r.lua(link.lua_unreached(g.surface.name, _force(g),
                                                      at)).strip() or "[]")
            far += [part[int(k) - 1] for k in (got if isinstance(got, list) else [])]
    except (ValueError, OSError, link.LinkError):
        return None
    # a roboport the paste lays where robots reach covers its own area once built (its poles
    # come with it), and so on outward; one that stands without power covers nothing (the
    # deadlock), and the read above already left it out
    reach = []                  # (a roboport's middle, its radius), in doubled whole numbers
    grew = True
    while grew and far:
        grew = False
        for v in [v for v in lay if v not in far and g.cat.kind(v.name) == "roboport"
                  and mid2(v) not in {(x, y) for x, y, _r in reach}]:
            row = g.cat.entity(v.name) if g.cat.has_entity(v.name) else {}
            reach.append((*mid2(v), 2 * float(row.get("construction_radius") or 0)))
            grew = True
        far = [v for v in far if not any(abs(mid2(v)[0] - x) <= d and abs(mid2(v)[1] - y) <= d
                                         for x, y, d in reach)]
    if not far:
        return None
    bridge = [v for v in far if (v.key or "").split(":", 1)[-1].startswith("bridge/")]
    shown = ", ".join(f"{v.name} {v.x},{v.y}" for v in far[:4])
    msg = (f"{len(far)} of the {len(lay)} entities the paste lays stand where no powered "
           f"roboport's construction area reaches ({shown}{' ...' if len(far) > 4 else ''}): "
           "robots never build them until a powered roboport reaches them")
    if bridge:
        msg += (f"; {len(bridge)} of them are power-bridge poles, and a roboport powered only "
                "through such a bridge never gets its power")
    return Check("UNREACHED", g.surface.name, msg)


def _force(g):
    return g.surface.force_name


def _placements(g):
    """The registry's records that explain what stands and is not this design's own."""
    return placementsmod.explaining(placementsmod.load(g.root, g.surface.name), g.composed)


def apply_step(g, args):
    o = fkb.opts(args, scope="all", confirm=False, over_foreign=False, hold=False,
              relay_hands=False)
    if g.composed is None:
        return ["apply: no composed surface yet (floorplan first)"], []
    if g.composed.problems:
        return [f"apply: refused, the composed surface has {len(g.composed.problems)} invariant "
                "problems"], _invariant_checks(g.surface.name, g.composed.problems, "malformed")
    r = _link(g)
    if r is None:
        return [f"apply: skipped, no game link ({g.link_error})"], []
    from . import apply as applymod
    area, keys = _scope(g, o)
    rep = applymod.apply(r, g.composed, g.cat, area, free=g.surface.free,
                         force=g.surface.force_name, policy=g.surface,
                         keys=keys, net_items=_net_items(g),
                         label=f"fk apply {os.path.basename(g.script)}",
                         seed=g.ground is None, own=ownmod.load(g.root, g.surface.name),
                         confirm=bool(o["confirm"]), placements=_placements(g),
                         over_foreign=bool(o["over_foreign"]), hold=bool(o["hold"]),
                         relay_hands=bool(o["relay_hands"]))
    if rep.own is not None:
        ownmod.save(g.root, g.surface.name, rep.own)
    _save_held(g, rep.held_carriers)
    # the paste says its stock where the run is watched, not only in out/apply.txt
    if rep.stock is not None:
        from . import material
        material.save_stock(g.root, rep.stock, "apply")
    for line in rep.stock_lines:
        if g.echo is not None:
            g.echo(f"apply: {line.strip()}")
    if rep.rows:
        # one placement per factory in the paste (fkcore.placements), replaced on a rebuild
        modules = {p.factory: p.module for p in g.surface.places.values()}
        placementsmod.put_all(g.root, g.surface.name, placementsmod.from_apply(
            g.composed, rep.rows, g.cat, modules, g.out, rep.tick,
            f"fk apply {os.path.basename(g.script)}"))
    from . import paste as pastemod
    checks = [Check("foreign", g.surface.name, pastemod.foreign_line(m)) for m in rep.refused]
    checks += [Check("stuck", g.surface.name, f"{m.name} at {fkp.fmt(m.x)},{fkp.fmt(m.y)}: "
                                                f"{m.why}") for m in rep.stuck]
    if rep.hand:
        # what this apply replaced or removed that was placed by hand, for the player
        # (out/hand.txt)
        checks += [Check("by-hand", g.surface.name, line) for line in rep.hand]
        _hand_file(g, rep.hand)
    if rep.misplaced:
        checks.append(Check("not-where-designed", g.surface.name, f"{rep.misplaced} ghosts are not where "
                                                           "the design says"))
    if rep.present < rep.design:
        checks.append(Check("no-position", g.surface.name, f"{rep.design - rep.present} of "
                                                          f"{rep.design} designed entities are not "
                                                          "there as ghost or entity"))
    return rep.lines(), checks


def _save_held(g, held):
    """``apply --hold``: the old carriers left up until the new rows stand, in
    ``out/held/<surface>.json``, for ``fk wait built`` to take up; none: the file goes."""
    path = os.path.join(g.root, "out", "held", f"{g.surface.name}.json")
    if not held:
        if os.path.exists(path):
            os.remove(path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"surface": g.surface.name, "force": g.surface.force_name, "free": False,
                   "held": [[n, float(x), float(y)] for n, x, y in held]}, fh)


def _hand_file(g, lines):
    """Append a build's hand edits to ``out/hand.txt`` (never rewritten: the loop reads what is
    new since its last look)."""
    import time
    with open(os.path.join(g.out, "hand.txt"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# {time.strftime('%Y-%m-%d %H:%M')} fk apply ({os.path.basename(g.script)}): "
                 f"{len(lines)} hand edits this build replaced, removed or set back\n")
        fh.writelines(f"  {line}\n" for line in lines)


def _close(g):
    if g.link is not None and not g.link_lent:
        g.link.close()
        g.link = None
