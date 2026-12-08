"""fkcore.togame: a written layout against a real game (SPEC B3).

A build reads source files and writes layouts (B2). Comparing a layout with what stands in a
game, and pasting it there, are commands of their own, outside the build:

- ``fk diff LAYOUT``: what stands against the layout, what a paste would do, the hand edits it
  would replace; with ``--stock`` also what is still to build against the network's stock and
  the force's research (what a ``.fkb`` writes as ``report_bom --stock live``);
- ``fk apply LAYOUT``: the paste.

``LAYOUT`` is what a build wrote: the game folder, or any file in it (``nauvis.fkp``); or a
step's checkpoint folder in it (``out/floorplan``: the layout as that step left it, before
``write_layout``: what a dry run, ``fk build --to diff``, compares). The
design the commands judge is composed from the written files alone (``look.composed``: the
surface's ``.fkp`` and each placed module's), with each net's items from the modules' source,
and ``out/layout.json`` (written with the layout) says which terrain file the build read.
A stage's folder (``<run>/stages/N``, ``fkcore.stage``) is refused: the record of what the
toolkit pasted is game\\'s, and a stage is pasted by taking it into game\\ first.
Nothing of a build's memory is needed: the commands run on another machine than the build did,
on a copy of the folder.

**A script's game lines.** A ``.fkb`` that lists ``diff``, ``report_bom --stock live`` and
``apply`` keeps working: ``fk build`` runs its other lines as the build, then ``lines`` here
runs these in the script's order, with the script's options for each and its ``stop_on`` codes
(a hand edit the diff finds still holds the paste). ``fk apply LAYOUT --script NAME.build.fkb``
is that second half alone, which is what a run with its game on another host calls there.

The steps themselves are ``fkcore.flow``'s ``s_diff``, ``_bom_live`` and ``s_apply``, run on a
``flow.Ctx`` that holds the written design; the link is ``fkcore.link``'s.
"""
from __future__ import annotations

import json
import os

from . import flow, look
from . import steps as stepsmod
from .catalog import Catalog

__all__ = ["GameError", "read", "where", "folder", "after_build", "run", "lines", "script_lines", "diff", "apply"]


class GameError(Exception):
    """The layout cannot be read as one a build wrote."""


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
    from . import compose, fkp, surface as surfacemod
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


def read(layout, cat=None, echo=print, link=None, label=None) -> flow.Ctx:
    """The written design of ``LAYOUT`` as the ``flow.Ctx`` the game steps run on: the surface
    file, the composed surface, the nets' items, the ground the build read. ``link``: an open
    game link the caller lends (it is not closed here)."""
    root, lays = where(layout)
    run = os.path.dirname(os.path.dirname(root))
    if os.path.basename(os.path.dirname(root)) == "stages" and os.path.isdir(
            os.path.join(run, "game")):
        # a stage's folder (fkcore.stage): what the toolkit pasted is recorded in game\out (the
        # own-record, the placements, the held carriers), and a paste from here would keep
        # records of its own and read everything standing as nobody's
        raise GameError(f"{root} is a stage's folder: its layout is for reading. fk stage next "
                        "--apply puts the stage's source into game\\, and fk build there "
                        "builds and pastes it against game\\'s own record")
    cat = cat or Catalog.load()
    try:
        with open(os.path.join(root, "out", flow.LAYOUT_FILE), encoding="utf-8") as fh:
            wrote = json.load(fh)
    except (OSError, ValueError):
        wrote = {}
    sf, surface_lay, lay_path, composed = _composed(root, lays, cat)
    if not os.path.exists(lay_path):
        raise GameError(f"no written layout {lay_path}: a build's write_layout step writes it "
                        "(its floorplan step, in out/floorplan)")
    if lays != root:
        pass        # the terrain is the last written layout's: the same script's, read again
    ctx = flow.Ctx(root, os.path.join(root, label or os.path.basename(lay_path)), cat,
                   os.path.join(root, "out"))
    ctx.surface, ctx.surface_lay, ctx.composed = sf, surface_lay, composed
    ctx.net_items, notes = look.net_items(root, sf, cat)
    ctx.echo = echo
    ctx.log += [f"note: {n}" for n in notes]
    if wrote.get("terrain"):
        got = stepsmod.read_terrain(root, wrote["terrain"], cat)
        if got.terrain is not None:
            ctx.ground, ctx.terrain, ctx.terrain_name = got.terrain, set(got.blocked), wrote["terrain"]
    if link is not None:
        ctx.link, ctx.link_lent = link, True
    return ctx


#: 5.0.1: the game lines of the default build, for a ``.py`` build script to name as its own
#: (``GAME = togame.DEFAULT_GAME``); a script without ``GAME`` has none, as before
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
    ``stop_on`` lines (5.0.1: a Python build pastes as a ``.fkb`` does)."""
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
    diff``). ``frm``, ``to``: steps of the script as ``fk build --from/--to`` names them; only
    the game lines between them. -> ([flow.Line], {codes}, whether a write_layout line stands in
    that range; a ``.py`` writes its layout in ``build``, so True)"""
    every = flow.with_options(flow.parse(script_text(script), script), extra)
    for ln in every:
        if script.endswith(".py") and ln.cmd != "stop_on" and not flow.game_line(ln):
            raise flow.FlowError(f"{script}: GAME names game lines only (diff, report_bom, "
                                 f"apply), not {ln.cmd!r}: the design steps go in build(b)")
    names = [ln.cmd for ln in every]
    first = flow._at(names, frm) if frm else 0
    last = flow._at(names, to) if to else len(every) - 1
    stops = {"malformed"} | {flow._stop_code(a) for ln in every if ln.cmd == "stop_on"
                             for a in ln.args}
    todo = [ln for ln in every[first:last + 1]
            if flow.game_line(ln) and (only is None or ln.cmd in only)]
    wrote = script.endswith(".py") or any(ln.cmd == "write_layout" for ln in every[first:last + 1])
    return todo, stops, wrote


def line(cmd, *args):
    """A game line made here: ``line("diff", "--yes")``."""
    return flow.Line(0, cmd, list(args), " ".join([cmd] + list(args)), False)


def lines(layout, todo, *, stop_on=(), cat=None, echo=print, link=None, label=None, ctx=None):
    """Run the game lines ``todo`` ([flow.Line]) on the written layout, in order, on one
    ``Ctx`` (the live stock reads the diff before it). Each writes ``out/<step>.txt`` and says
    its summary line; a finding of a ``stop_on`` code ends them there.
    -> (exit code: 0 all ran, 1 stopped by a finding, 2 no layout; the Ctx or None)."""
    try:
        ctx = ctx or read(layout, cat, echo, link, label)
    except (GameError, OSError, flow.surfacemod.SurfaceError, flow.fkp.FkpError) as exc:
        echo(f"error: {exc}")
        return 2, None
    ctx.stop_on |= {flow._stop_code(c) for c in stop_on}
    os.makedirs(ctx.out, exist_ok=True)
    written, code = set(), 0
    began = flow.time.monotonic()
    with open(os.path.join(ctx.out, "timings-game.txt"), "w", encoding="utf-8",
              newline="\n") as timings:
        for k, ln in enumerate(todo):
            where = f"fk {ln.cmd} {os.path.basename(ctx.script)}"
            _checks, stops = flow._one(ctx, ctx.script, ln, todo[:k + 1], "game", written,
                                       timings, began, where=where)
            if stops:
                flow._stopped(ctx, ctx.script, ln, stops, todo[k + 1:], written)
                code = 1
                break
    flow._close(ctx)
    return code, ctx


def diff(layout, *, stock=False, confirm=False, yes=False, over_foreign=False, area=None,
         plot=None, **how):
    """``fk diff LAYOUT``. -> (exit code, Ctx): ``ctx.last_diff`` is the report,
    ``ctx.last_plan`` what a paste would do, ``ctx.checks`` the findings. ``how``: ``lines``'s."""
    args = _words(confirm=confirm, yes=yes, over_foreign=over_foreign, area=area, plot=plot)
    todo = [line("diff", *args)] + ([line("report_bom", "--stock", "live")] if stock else [])
    return lines(layout, todo, **how)


def apply(layout, *, confirm=False, over_foreign=False, hold=False, area=None, plot=None, **how):
    """``fk apply LAYOUT``: the paste. -> (exit code, Ctx). ``how``: ``lines``'s."""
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


def run(what, layout, *, script=None, extra=None, frm=None, to=None, **how):
    """The command ``fk diff`` (``what`` = "diff") or ``fk apply`` on ``LAYOUT``. With
    ``script`` (a ``.fkb``, by path or by name in the game folder) the script's own game lines
    run, with their options and its ``stop_on``: for ``diff`` its diff and live stock lines, for
    ``apply`` all of them, the diff first when the script has it there. ``extra``: ``--with``
    specs for this run. ``frm``, ``to``: only the game lines between those steps of the script.
    Without ``script``, ``how`` is ``diff``'s or ``apply``'s. -> (exit code, Ctx)."""
    if script is None:
        return (diff if what == "diff" else apply)(layout, **how)
    echo = how.get("echo", print)
    try:
        root = folder(layout)
        path = script if os.path.isabs(script) else os.path.join(root, script)
        todo, stops, _wrote = script_lines(
            path, extra, ("diff", "report_bom") if what == "diff" else None, frm, to)
    except (GameError, OSError, flow.FlowError) as exc:
        echo(f"error: {exc}")
        return 2, None
    if not todo and path.endswith(".py"):
        echo(f"error: {os.path.basename(path)} names no game lines: give it GAME (GAME = "
             f"togame.DEFAULT_GAME is the default build's diff, live stock and apply), or run "
             f"fk {what} without --script")
        return 2, None
    how = {k: v for k, v in how.items() if k in ("cat", "echo", "link", "ctx")}
    return lines(layout, todo, stop_on=stops, label=os.path.basename(path), **how)


def after_build(script, cat=None, extra=None, frm=None, to=None, echo=print, link=None):
    """What ``fk build`` does after a ``.fkb`` build that lists game lines: runs them on the
    layout the build wrote, when a game link is to be had (``FK_LINK``); with none, one line
    says what was left. ``frm``, ``to``: the build's ``--from`` and ``--to``; only the game
    lines between them run. A build that reached neither ``write_layout`` nor ``apply`` (``--to
    diff``, a dry run) is compared as its floorplan step left it. -> exit code."""
    from . import link as linkmod
    todo, stops, wrote = script_lines(script, extra, None, frm, to)
    root = os.path.dirname(os.path.abspath(script))
    plan = os.path.join(root, "out", "floorplan")
    layout = root
    if not wrote and os.path.isdir(plan) and not any(ln.cmd == "apply" for ln in todo):
        layout = plan
    if not todo:
        return 0
    said = ", ".join(dict.fromkeys(ln.cmd for ln in todo))
    if link is None and not linkmod.enabled():
        echo(f"game: {said} left for a game (no game link: FK_LINK is not on). The layout is "
             + ("written" if layout == root else "in out/floorplan, not written")
             + f"; where the game is, fk {'apply' if 'apply' in said else 'diff'} "
             f"{os.path.relpath(layout, os.path.dirname(root))} --script "
             f"{os.path.basename(script)} runs them")
        return 0
    if layout != root:
        echo("game: the layout is not written (no write_layout in this build): compared as the "
             "floorplan step left it (out/floorplan)")
    code, _ctx = lines(layout, todo, stop_on=stops, cat=cat, echo=echo, link=link,
                       label=os.path.basename(script))
    return code
