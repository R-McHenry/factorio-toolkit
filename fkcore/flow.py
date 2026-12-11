"""fkcore.flow: the build script (``<surface>.build.fkb``), run as a Vivado-style flow (CORE-V1 §7).

One contained tool per line, straight-line, no control flow. Every step reads the state the steps
before it left and writes a report, ``out/<step>.txt``. A step that changes a layout also writes a
checkpoint, ``out/<step>/<factory>.fkp`` (and ``<surface>.fkp`` once there is a floorplan).
``stop_on <check ...>`` lines (anywhere in the script) name the check codes that stop the run;
``invariant`` is always among them, because malformed data can't be written. Everything else is a
report line, never a gate.

``run(script, frm=None, to=None)`` runs the whole script or the lines from ``frm`` to ``to``.
Steps before ``frm`` that only read source (``read_surface``, ``read_terrain``, ``run_models``,
``elaborate``, ``size``) are re-run quietly: source is cheap and pure. Layouts come from the
checkpoint of the last layout step before ``frm``, and a ``floorplan`` before ``frm`` is replayed
on them (it is pure too), so ``--from diff`` on the game host applies what a laptop build laid out.
A checkpoint says what source it was laid from (``out/<step>/source.json``: the source files and
the script's lines up to its step). When that is not the source as it is now (2.0.4: a recipe
changed, and the paste laid the old one), the layout steps before ``frm`` run again instead.

Steps: read_surface, read_terrain, run_models, elaborate, size, report_rates, place, route, tier,
cover power, cover robots, floorplan, report_checks, report_bom, write_layout, diff, apply,
stop_on.

``route --only stale`` hands the router the committed routes of the nets none of whose ends moved;
``route --module X`` (PLAN-MODULES phase 4, 2.0.39) re-routes a sealed module's own nets and the
parent nets ending at its ports, and keeps every other committed route as it stands -- a rib change
never moves the rest of the base.

``size`` (1.6, ``fkcore.size``) gives every ``n=auto`` row its count: the fewest machines that
meet the surface's targets, the factories' asserts and what each row's consumers ask, all the
factories together, before anything is placed. Its report says what each count serves; ``does-not-fit``
says when a row grown that way runs past its plot or into another instance (rows grow, the
player arranges them), and report_rates after route says (``size``) when a net of a sized row
asks more of its belts than they carry.

The terrain (``read_terrain <name>``: ``<name>.terrain.json``, ``fkcore.terrain``) is the bare
world every layout step designs against: ``place`` puts each ``@patch`` MinerRow on its ore inside
its plot, ``route`` and ``cover power`` keep their carriers and poles off its blocked tiles
(water, cliffs), each factory's in its own frame, and ``floorplan`` reports ``on-water-or-cliff`` for a
composed entity on blocked ground and ``no-ore`` for a drill with no ore of its resource in
reach. They are checks, never gates. With a terrain, a lab ``apply`` seeds no ore: the ore is
the terrain's.

``diff`` and ``apply`` use the game link (``fkcore.link``: RCON, 5 s per call; the
surface file's name is the game surface, its ``force`` and ``free`` properties pick whose the
paste is and whether Lua revives it, see ``fkcore.apply``). The link is used only when ``FK_LINK=on`` is set (so a paper game run on the
game host never pastes by accident); without it, or with no RCON password file or nothing
listening, they report that they were skipped. Apart from those two steps it is pure: it reads
the game codebase and writes ``out/`` and, in write_layout, the ``.fkp`` files.
"""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
import math                              # noqa: F401 - the route step's region may
import os
import re
import shlex
import time
from dataclasses import dataclass, field

from . import arms as armsmod
from . import avail as availmod
from . import cells
from . import compiled as compiledmod
from . import compose, connect, design, expand, fkp, placer, rates, rekey, route, snapshot
from . import settingwords as wordsmod
from . import own as ownmod
from . import placements as placementsmod
from . import steps as stepsmod
from . import pack as packmod
from . import surface as surfacemod
from . import terrain as terrainmod
from .catalog import Catalog
from .elaborate import LEVEL_NETS, Check
from .steps import (_bridge_in_plots, _clashes, _classify, _invariant_checks,  # noqa: F401
                    _dnp_lines, _plot_ground, _reach_mask,
                    _on_terrain, _overlap_checks, _overlap_report, _own, _pinned_covers,
                    _shared_text, landfill_tiles)

__all__ = ["FlowError", "Ctx", "Line", "parse", "run", "STEPS", "layout_source_changes"]


#: a step called wrongly, or a malformed script: ``steps.StepError`` under the name the build
#: has always raised it by
FlowError = stepsmod.StepError


@dataclass
class Line:
    n: int
    cmd: str                 # the step name: "route", "cover_power", ...
    args: list
    text: str
    later: bool = False      # 3.0: after `later:`, off the critical path (never stops a paste)


@dataclass
class Ctx:
    root: str
    script: str
    cat: Catalog
    out: str
    surface: surfacemod.SurfaceFile | None = None
    flats: dict = field(default_factory=dict)        # factory -> Flat
    layouts: dict = field(default_factory=dict)      # factory -> factory Layout (current)
    previous: dict = field(default_factory=dict)     # factory -> the committed .fkp, if any
    surface_lay: fkp.Layout | None = None
    composed: compose.Surface | None = None
    terrain: set = field(default_factory=set)        # blocked ground tiles (none on paper)
    ground: object = None                            # the terrain.Terrain, when one is read
    stop_on: set = field(default_factory=lambda: {"malformed"})
    log: list = field(default_factory=list)          # one summary line per step run
    checks: list = field(default_factory=list)       # [(step, Check)] of every step run so far
    link: object = None                              # the game link (fkcore.link.Rcon), on use
    link_error: str | None = None
    link_lent: bool = False                          # the caller's link: not closed here
    last_diff: object = None                         # the last diff's SenseReport this run
    last_plan: object = None                         # 68-paste: the last diff's paste plan
    roboports: list | None = None                    # what the last diff read stands (REACH)
    hands: tuple | None = None                       # the force's (hand, bulk hand, note), read once
    last: object = None                              # the last step's result (fkcore.steps), where it has one
    check_extra: tuple = ()                          # a script's own findings for the next report_checks
    hand_requested: str | None = None                # route's --hand, as written (2.0.15)
    #: 5.0.26: {"tier" | "hands": "tier --allow yellow"} the --allow lists of the tier and hands
    #: steps that leave a rung out, as the judge's capped words (``steps.ALLOW_CAPS``)
    allow_caps: dict = field(default_factory=dict)
    #: 12-08: {factory: {scope: NetSettings}} the route step routed under (the judge's limits)
    net_settings: dict = field(default_factory=dict)
    rates_runs: int = 0                              # report_rates steps run so far
    asks: dict = field(default_factory=dict)         # factory -> steps.AskTable (the asks step)
    judged: dict = field(default_factory=dict)       # factory -> steps.Judged (the judge step)
    verdict: object = None                           # steps.Verdict over every factory
    ends: dict = field(default_factory=dict)         # factory -> steps.Ends (the ends step)
    sized: object = None                             # the size step's fkcore.size.Sizing
    steps: list = field(default_factory=list)        # the script's step names, in order
    source: dict = field(default_factory=dict)       # {source file: sha1} as the run began
    echo: object = None                              # the run's echo, for a long step's progress
    models: dict = field(default_factory=dict)       # factory -> (flat, its rates.solve), reused
    compiled: str | None = None                      # the compiled-module store (PLAN-3.0 §4)
    fresh: bool = False                              # fk build --fresh: nothing read of before
    renames: dict = field(default_factory=dict)      # factory -> {old path: new path} (R1)
    watch: object = None                             # the build's watch (fkcore.background), or None
    game_off: bool = False                           # the game steps are left to fk diff / fk apply
    net_items: dict | None = None                    # {<factory>/<net>: items} given (fkcore.togame)
    terrain_name: str | None = None                  # the terrain file read_terrain read, by name

    def model(self, factory):
        """The nominal rate model of ``flats[factory]``, solved once per flat (2.1.27: hands, tier
        and both report_rates each solved it again, ~3 s apiece on the live world)."""
        flat = self.flats[factory]
        got = self.models.get(factory)
        if got is None or got[0] is not flat:
            got = self.models[factory] = (flat, rates.solve(flat))
        return got[1]


def parse(text, path="<fkb>") -> list:
    """The script's lines. 3.0 (Rory, 2026-11-01: "a section for non critical path stuff that
    wont block a paste, like the more expensive rate report"): the steps after a `later:` line run
    once the rest has run, the paste too; what they find is reported and never stops the build,
    and one that fails says so in its report. They only read the layout, so a layout step there
    is a script error."""
    out, later = [], False
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line == "later:":
            later = True
            continue
        t = shlex.split(line)
        cmd, args = t[0], t[1:]
        if cmd == "cover":
            if not args or args[0] not in ("power", "robots"):
                raise FlowError(f"{path}:{n}: cover power|robots")
            cmd, args = f"cover_{args[0]}", args[1:]
        if cmd not in STEPS:
            raise FlowError(f"{path}:{n}: unknown step {t[0]!r} (steps: "
                            + ", ".join(sorted(s.replace('_power', ' power')
                                               .replace('_robots', ' robots') for s in STEPS)) + ")")
        if later and cmd in _NOT_LATER:
            raise FlowError(f"{path}:{n}: {t[0]} changes the layout or the game; it goes before "
                            "`later:`, whose steps only report")
        out.append(Line(n, cmd, args, line, later))
    return out


def _opts(args, **defaults):
    """--key value / --flag options -> dict (values stay strings)."""
    out, i = dict(defaults), 0
    while i < len(args):
        a = args[i]
        if a.startswith("--"):
            key = a[2:].replace("-", "_")
            if i + 1 < len(args) and not args[i + 1].startswith("--"):
                out[key] = args[i + 1]
                i += 2
            else:
                out[key] = True
                i += 1
        else:
            out.setdefault("_", []).append(a)
            i += 1
    return out


def _count(o, key, lo=0):
    """An option that must be a whole number (``--red 20``) -> int, None when not given."""
    v = o.get(key)
    if v is None:
        return None
    flag = "--" + key.replace("_", "-")
    if v is True:
        raise FlowError(f"{flag} needs a number")
    try:
        n = int(v)
    except ValueError:
        raise FlowError(f"{flag} needs a whole number, got {v!r}") from None
    if n < lo:
        raise FlowError(f"{flag} is at least {lo}, got {n}")
    return n


def _hands(ctx, o):
    """(hand, bulk hand, note) for ``--hand N|auto`` and ``--bulk-hand N|auto``: a number as given;
    ``auto`` (the default) the force's, 1 + its inserter capacity bonuses: read over the game link
    once a build, else as the last ``diff`` saved them (``out/force.json``: the agent kit designs
    on the laptop, where there is no link, and diffs on the game host), else 1 (the note says
    which)."""
    want = {}
    for key in ("hand", "bulk_hand"):
        if o.get(key, "auto") != "auto":
            want[key] = _count(o, key, lo=1)
    if len(want) < 2 and ctx.hands is None:
        ctx.hands = _force_hands(ctx)
    hand, bulk, note = ctx.hands if len(want) < 2 else (1, 1, "")
    if want:
        note = "inserter hands as given" if len(want) == 2 else note
    return want.get("hand", hand), want.get("bulk_hand", bulk), note


_FORCE_FILE = "force.json"                           # in out/: the force's hands, by diff
_STAMP_FILE = "source.json"             # in out/<step>/: the source its checkpoint was laid from
LAYOUT_FILE = "layout.json"             # in out/: the build that wrote the layout (fkcore.togame)
_LAID_FILE = "layout-source.json"       # in out/: the source write_layout's .fkp files came from
#: the source files of a game codebase (beside the build script): what a layout is laid from.
#: The build script itself counts by its lines up to each step; the .fkp files are its output.
_SOURCE_EXT = (".fk", ".surface", ".json", ".model.py")


def _source_files(root):
    """{file: sha1} of the game codebase's source files in ``root``."""
    out = {}
    for name in sorted(os.listdir(root)):
        full = os.path.join(root, name)
        if name.endswith(_SOURCE_EXT) and os.path.isfile(full):
            # inside a build, the bytes it holds (fkcore.snapshot): what it is laid from
            out[name] = hashlib.sha1(snapshot.read_bytes(full)).hexdigest()
    return out


def _changed(was, now):
    """The source files that differ between two ``_source_files`` reads, sorted, each with how."""
    out = []
    for name in sorted(set(was) | set(now)):
        if was.get(name) != now.get(name):
            how = "changed" if name in was and name in now else "added" if name in now \
                else "removed"
            out.append(f"{name} {how}")
    return out


def _script_sha(lines):
    return hashlib.sha1("\n".join(ln.text for ln in lines).encode()).hexdigest()


def layout_source_changes(game):
    """What changed in the source of the placed factories (their modules' ``.fk``, the surface
    file) since write_layout last wrote the ``.fkp`` files, one line each; [] when nothing did or
    no build has said what it wrote from. 2.0.4: ``fk look`` judges against the ``.fkp`` files,
    and after a paste from stale checkpoints it said ok while the machine ran the old recipe (the
    second lead run, 2026-10-22); a look now says when the .fkp is not the source's."""
    try:
        with open(os.path.join(game, "out", _LAID_FILE), encoding="utf-8") as fh:
            was = json.load(fh)["files"]
        sf = surfacemod.load_game(game)
    except (OSError, ValueError, KeyError, TypeError, surfacemod.SurfaceError):
        return []
    now = _source_files(game)
    lines = []
    for name in _changed(was, now):
        file, how = name.rsplit(" ", 1)
        mods = sorted({p.module for p in sf.places.values()
                       if p.lifecycle != "retired" and f"{p.module}.fk" == file})
        if mods:
            lines.append(f"{file} {how} since {mods[0]}.fkp was written: this look judges the "
                         f"design as last written, and the next fk build lays out the change")
        elif file.endswith(".surface"):
            lines.append(f"{file} {how} since the .fkp files were written: this look judges the "
                         f"design as last written, and the next fk build lays out the change")
    return lines


def _force_hands(ctx):
    ctx.hands_from = None
    r = _link(ctx) if ctx.surface is not None else None
    if r is not None:
        try:
            hand, bulk = _save_hands(ctx, r)
            ctx.hands_from = "link"
            return hand, bulk, f"inserter hands {hand}, bulk {bulk} (force {_force(ctx)}'s research)"
        except Exception as exc:                    # noqa: BLE001 - a report line, not a stop
            return 1, 1, f"inserter hands 1 (could not read the force's bonuses: {exc})"
    try:
        with open(os.path.join(ctx.out, _FORCE_FILE), encoding="utf-8") as fh:
            saved = json.load(fh)
        hand, bulk = int(saved["hand"]), int(saved["bulk_hand"])
        ctx.hands_from, ctx.hands_file = "file", saved
    except (OSError, ValueError, KeyError, TypeError):
        why = ctx.link_error or "no surface read"
        return 1, 1, (f"inserter hands 1 (no game link: {why}; no diff has saved the force's "
                      f"yet; --hand N sets them)")
    # 4.0.8: `fk sim play` writes it too, where the plan pastes this build's layout
    when = (f"in the plan's sim at tick {saved['tick']}" if saved.get("from") == "fk sim play"
            and "tick" in saved else "at the last diff")
    return hand, bulk, (f"inserter hands {hand}, bulk {bulk} (force {saved.get('force', '?')}'s "
                        f"research {when}, out/{_FORCE_FILE})")


def _save_hands(ctx, r):
    """Read the force's inserter capacity bonuses over the link and save the hands in
    ``out/force.json``. -> (hand, bulk hand)."""
    force = _force(ctx)
    reply = r.lua(f"local f = game.forces['{force}'] rcon.print(f.inserter_stack_size_bonus "
                  ".. ' ' .. f.bulk_inserter_capacity_bonus .. ' ' .. game.tick)")
    got = reply.split()
    a, b = (int(float(x)) for x in got[:2])
    row = {"force": force, "hand": 1 + a, "bulk_hand": 1 + b}
    if len(got) > 2:
        # 5.0.23: the tick it was read at, which the hand step's research line says
        row["tick"] = int(float(got[2]))
    os.makedirs(ctx.out, exist_ok=True)
    with open(os.path.join(ctx.out, _FORCE_FILE), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(row, fh)
        fh.write("\n")
    return 1 + a, 1 + b


def _read_roboports(ctx, r):
    """The diff's live read of the roboports that stand with power, for ``REACH`` and
    ``UNREACHED`` (the diff's and report_bom's business, this build only; 3.1: no cover step
    reads it, see ``fk robots``): [(x, y, logistic radius, construction radius)], or None when the
    read fails."""
    from . import link, robots
    tag = f"roboports-{os.getpid()}"
    try:
        got = link.read_output(r, robots.lua_roboports(ctx.surface.name, _force(ctx), tag), tag,
                               "roboports", keep=False)
    except (link.LinkError, OSError, ValueError):
        return None
    rows = got if isinstance(got, list) else list(got.values()) if isinstance(got, dict) else []
    return [tuple(float(v) for v in p[:4]) for p in rows if len(p) >= 4]


def _factories(ctx):
    if ctx.surface is None:
        raise FlowError("no surface read yet: the script needs read_surface first")
    return [p for p in ctx.surface.places.values() if p.lifecycle != "retired"]


def _modules(ctx):
    """The build's factories as the steps take them (``steps.Module``)."""
    _factories(ctx)
    return stepsmod.modules_of(ctx.surface, ctx.root)


def _models(ctx):
    """factory -> its nominal rate model (``Ctx.model``: solved once per flat), solved as a
    step asks for it."""
    return _Lazy(lambda factory: ctx.model(factory) if factory in ctx.flats else None)


class _Lazy(dict):
    """A mapping whose values are made on first read: a step is handed every factory's figure
    and the build computes only the ones it reads."""

    def __init__(self, make):
        super().__init__()
        self._make = make

    def get(self, key, default=None):
        if key not in self:
            self[key] = self._make(key)
        got = self[key]
        return default if got is None else got


def _Blocked(ctx):
    """factory -> the tiles nothing may be laid on in its frame (``_frame_blocked`` at its
    layout's size), read as a step asks for it."""
    def make(factory):
        lay = ctx.layouts.get(factory)
        return _frame_blocked(ctx, factory, lay.size) if lay is not None else frozenset()
    return _Lazy(make)


# -- the helpers that moved to fkcore.steps, under the names and arguments they had here --------
def _need(ctx, kind):
    return stepsmod._need(ctx.layouts, ctx.previous, ctx.cat, kind)


def _power_units(ctx, factory, lay):
    return stepsmod._power_units(ctx.flats.get(factory), lay, ctx.cat)


def _empty_slots(ctx, factory, lay):
    return stepsmod._empty_slots(ctx.flats.get(factory), lay, ctx.cat)


def _fixed_hands(ctx):
    return stepsmod._fixed_hands(ctx.flats, ctx.layouts, ctx.hand_requested)


def _bootstrap_checks(ctx, factory, flat, lay):
    return stepsmod._bootstrap_checks(ctx.cat, factory, flat, lay)


def _sinks(ctx, factory, flat, rep):
    return stepsmod._sinks(ctx.cat, factory, flat, rep)


# -- steps: each returns (report lines, checks) ---------------------------------------------------
def s_read_surface(ctx, args):
    name = args[0] if args else None
    if not name:
        raise FlowError("read_surface <name>")
    got = ctx.last = stepsmod.read_surface(ctx.root, name, fresh=ctx.fresh)
    ctx.surface = got.surface
    ctx.previous.update(got.previous)
    return got.lines, got.checks


def s_read_terrain(ctx, args):
    o = _opts(args)
    got = ctx.last = stepsmod.read_terrain(ctx.root, (o.get("_") or ["none"])[0], ctx.cat,
                                           reach=bool(o.get("reach")), surface=ctx.surface)
    if got.terrain is not None:
        ctx.ground = got.terrain
        ctx.terrain = set(got.blocked)
        ctx.terrain_name = (o.get("_") or ["none"])[0]
    return got.lines, got.checks


def s_run_models(ctx, args):
    found = [p.module for p in _factories(ctx)
             if os.path.exists(os.path.join(ctx.root, f"{p.module}.model.py"))]
    if not found:
        return ["no model scripts (<module>.model.py); parameters are as written in the .fk"], []
    return [f"model scripts found and not run (the toolkit runs none): {', '.join(found)}"], [
        Check("model", ", ".join(found), "model scripts are not run yet")]


def s_elaborate(ctx, args):
    got = ctx.last = stepsmod.elaborate(_modules(ctx), ctx.cat, ctx.previous, sized="size" in ctx.steps)
    ctx.flats.update(got.flats)
    return got.lines, got.checks


def s_size(ctx, args):
    """The counts of the ``n=auto`` rows (``fkcore.size``): the fewest machines that meet the
    surface's targets, the factories' asserts and what each row's consumers ask, every factory
    together. The report says what each count serves; a constraint no count can meet is a
    ``size`` line, a sized row that runs past its plot or into another instance a ``does-not-fit`` line.
    Rows grow; where they stand is the player's (and ``place`` stops on two entities on a
    tile)."""
    _factories(ctx)
    o = _opts(args)
    payback = 0.0
    if o.get("payback") not in (None, True):
        from .wait import parse_duration
        try:
            payback = parse_duration(o["payback"])
        except ValueError as exc:
            raise FlowError(f"size --payback {o['payback']}: {exc}") from None
    got = ctx.last = stepsmod.size(ctx.flats, _modules(ctx), ctx.cat, ctx.previous, surface=ctx.surface,
                        ground=ctx.ground, payback=payback)
    if got.sizing is not None:
        ctx.flats.update(got.flats)
        ctx.sized = got.sizing
    return got.lines, got.checks


def s_report_rates(ctx, args):
    """The nominal rate model per factory (V1); once a factory is laid out (after ``place`` and
    ``route``), also its routed rates (``steps.report_rates``). ``--hand N`` / ``--bulk-hand N``:
    the inserter hand sizes (1 + the research bonus); ``auto`` (the default) the force's
    (``_hands``). Run again later in the script, it adds as checks only what is new."""
    o = _opts(args, hand="auto", bulk_hand="auto")
    for key in ("hand", "bulk_hand"):
        if o[key] != "auto":
            _count(o, key, lo=1)
    ctx.rates_runs += 1
    force = None
    if any(ctx.layouts.get(factory) is not None for factory in ctx.flats):
        hand, bulk, note = _hands(ctx, o)
        force = stepsmod.Force(hand, bulk, note=note)
    got = ctx.last = stepsmod.report_rates(
        ctx.flats, ctx.cat, models=_models(ctx), layouts=ctx.layouts, surface=ctx.surface,
        sizing=ctx.sized, force=force, again=ctx.rates_runs > 1, tables=ctx.asks)
    return got.lines, got.checks


def s_asks(ctx, args):
    """The ask table of each factory (SPEC part 5, ``steps.asks``): a figure for each end of
    each net and a total for each net, worked from the netlist alone, so before any route. Kept
    as ``ctx.asks`` {factory: AskTable}; the report is the table."""
    _opts(args)
    lines, checks = [], []
    ctx.asks = {}
    for factory, flat in ctx.flats.items():
        t = ctx.asks[factory] = stepsmod.asks(flat, ctx.cat)
        lines.append(f"{factory}: {t.lines[0]}")
        lines += t.lines[1:]
        checks += [Check(c.code, f"{factory}: {c.where}", c.msg, c.line) for c in t.checks]
    ctx.last = ctx.asks
    return lines, checks


def s_judge(ctx, args):
    """Every laid-out factory's routes graded against its ask table (SPEC part 6,
    ``steps.judge``), and the build's verdict line. The table is the ``asks`` step's, worked
    here where the script has no such step. ``--hand N`` / ``--bulk-hand N``: the hand sizes
    (``auto``: the force's). ``--capped "A,B"``: settings that cap the toolkit's effort in this
    build, beside the one read from the script (``route --hand X`` naming one hand; ``any`` is
    where the route starts and the ``hands`` step raises it, so no cap): with any, a shortfall no
    stated bound proves reads limited by setting. Kept as ``ctx.judged`` and ``ctx.verdict``.
    What it finds is findings: it stops nothing unless the script's ``stop_on`` names a code."""
    o = _opts(args, hand="auto", bulk_hand="auto", capped="")
    for key in ("hand", "bulk_hand"):
        if o[key] != "auto":
            _count(o, key, lo=1)
    hand, bulk, note = _hands(ctx, o)
    capped = [w.strip() for w in str(o["capped"]).split(",") if w.strip()]
    # a named hand is never raised; `any` starts low and the hands step raises it: no cap
    if ctx.hand_requested and not availmod.is_any(ctx.hand_requested):
        capped.insert(0, f"route --hand {ctx.hand_requested}")
    # the tier and hands steps' --allow lists: each counts where a lane (a hand) of the net binds
    capped += [w for w in ctx.allow_caps.values() if w not in capped]
    lines, checks, nets = [], [], []
    ctx.judged = {}
    for factory, flat in ctx.flats.items():
        lay = ctx.layouts.get(factory)
        if lay is None:
            continue
        table = ctx.asks.get(factory) or stepsmod.asks(flat, ctx.cat)
        lead = f"{factory} net "
        failed = {c.where[len(lead):]: c.msg for step, c in ctx.checks
                  if step == "route" and c.code == "no-route" and c.where.startswith(lead)}
        lads = ctx.net_settings.get(factory) or wordsmod.resolve(flat)
        sctx = route.RouteCtx(net_settings=dict(lads))
        limits = {n: lim for n in flat.nets
                  for lim in [wordsmod.limits(sctx.settings_of(n))] if lim}
        j = ctx.judged[factory] = stepsmod.judge(
            flat, lay, ctx.cat, table, force=stepsmod.Force(hand, bulk, note=note),
            failed=failed, capped=capped, settings=limits)
        nets += j.nets.values()
        lines.append(f"{factory}: {j.lines[0]}")
        lines += j.lines[1:]
        checks += [Check(c.code, f"{factory} {c.where}", c.msg, c.line) for c in j.checks]
    ctx.verdict = stepsmod.Verdict.of(nets)
    ctx.last = ctx.judged
    lines.append(ctx.verdict.line)
    return lines, checks


def s_ends(ctx, args):
    """Every end of each laid-out factory (SPEC E1, ``steps.ends``): the cells an inserter
    takes from into a machine that nothing else leaves, and the ones something else leaves
    too, marked not ends. Kept as ``ctx.ends`` {factory: Ends}; the report lists them."""
    _opts(args)
    lines, checks = [], []
    ctx.ends = {}
    for factory, flat in ctx.flats.items():
        lay = ctx.layouts.get(factory)
        if lay is None:
            continue
        got = ctx.ends[factory] = stepsmod.ends(flat, lay, ctx.cat)
        lines.append(f"{factory}: {got.lines[0]}")
        lines += got.lines[1:]
        checks += [Check(c.code, f"{factory} {c.where}", c.msg, c.line) for c in got.checks]
    ctx.last = ctx.ends
    return lines, checks


def _net_factories(ctx, net, factory=None):
    """The factories whose netlist has ``net``, a net or a lane pair ``A|B`` (all of them, or
    ``factory``)."""
    return [f for f, flat in ctx.flats.items()
            if _known(flat, net) and factory in (None, "", f)]


def _known(flat, net):
    """Whether ``net`` names a net of ``flat`` or one of its lane pairs (``A|B``)."""
    return net in flat.nets or net in (getattr(flat, "pairs", None) or {})


def route_name(flat, net):
    """The name the route step lays ``net`` under: a net of a lane pair is laid with the pair as
    one job (``pairs.merge``), its carriers keyed and filed under ``A|B``; any other net is its
    own. exp10 (P5-NOTES item 14): a seed, unroute or hold on ``fe_o2`` of ``lanes fe_o2 |
    fe_c2`` was written to ``fe_o2``'s file, which the pair's job never reads."""
    for key, members in (getattr(flat, "pairs", None) or {}).items():
        if net in members:
            return key
    return net


def _seed(ctx, factory, net, texts, said, flat=None):
    """The designer's ``seed`` (SPEC S4): these pieces stand and the toolkit completes the route
    around them. The net's file becomes a seed of them (``design.seed``) unless it has exactly
    that seed already, so the same word on every build routes the net once. A net of a lane
    pair seeds the pair's file, its pieces written as that net's own belt (``net=A``); pieces
    of the pair (``seed "A|B"``) are the trunk both ride. -> report line."""
    key = route_name(flat, net) if flat is not None else net
    try:
        ents = design.pieces(texts, key)
    except ValueError as exc:
        raise FlowError(f"{said} {net}: a piece is 'NAME X,Y DIR [ug=in|out]', as a net file "
                        f"writes its carriers: {exc}") from None
    rec = design.read_net(design.net_path(ctx.out, factory, key))
    pair = f" (laid with its lane pair {key})" if key != net else ""
    # a fresh build routes only the seeds written as ``seeded`` this build (``route``): one
    # already in the file from the build before is written again, or the fresh build dropped
    # it when the last build had laid it and kept it when not (exp10 finding 20: two fresh
    # builds alternated between dh_cd through its seed and dh_cd routed past it)
    if design.seeded_with(rec, ents, label=net) and not getattr(ctx, "fresh", False):
        if rec.get("status") == "unrouted":
            # exp10, 12-09: "its seed stands" read as laid while the net stood on its old route
            return (f"{factory} net {net}: its seed ({len(ents)} pieces){pair} did not route on "
                    "the last build, and the route step tries it again: "
                    f"{rec.get('why') or 'no reason recorded'}")
        return f"{factory} net {net}: its seed stands ({len(ents)} pieces){pair}"
    design.seed(ctx.out, factory, key, ents, label=net)
    return (f"{factory} net {net}: seeded with {len(ents)} pieces{pair}; the route step lays "
            "the rest of it through them")


def _unroute(ctx, factory, net, said):
    """The designer's ``unroute`` (SPEC S4): discard the route. The route step lays the net
    again. -> report line."""
    path = design.net_path(ctx.out, factory, net)
    why = f"{design.UNROUTED_BY_YOU} ({said})"
    if design.set_status(ctx.out, factory, net, "unrouted", why) is None:
        design.write_net(ctx.out, factory, net, "unrouted", [], why)
        assert os.path.exists(path)
    return f"{factory} net {net}: unrouted; the route step lays it again"


def _hold(ctx, factory, net):
    """``hold``: the net's whole current route is the designer's and stands (``status: held``,
    as ``fk hold`` writes it). SPEC S5 wants this to be a seed of every piece; a net file seeded
    with its whole route does not route on this router (``no way out of the seed``), so the
    hold stays its own status and ``design.owners`` reads every piece of it as the designer's.
    -> (report line, a finding or None)."""
    rec = design.read_net(design.net_path(ctx.out, factory, net))
    if rec is None or not rec["ents"]:
        return (f"{factory} net {net}: no route to hold yet",
                Check("hold", f"{factory} net {net}",
                      "hold: the net has no route yet, so there is nothing to keep; it is "
                      "routed as any other and held from the next build"))
    if rec["status"] not in design.YOURS:
        design.set_status(ctx.out, factory, net, "held")
    return f"{factory} net {net}: held: its {len(rec['ents'])} pieces stand as they are", None


def _designer_step(ctx, args, word):
    o = _opts(args, factory="")
    words = o.get("_", [])
    if not words:
        raise FlowError(f"{word}: name the net" + (" and its pieces" if word == "seed" else ""))
    net, rest = words[0], words[1:]
    if word == "seed" and not rest:
        raise FlowError(f"seed {net}: name its pieces, like seed {net} 'splitter 11,30 S' "
                        "(hold seeds the whole route)")
    if word != "seed" and rest:
        raise FlowError(f"{word} {net}: takes one net")
    where = _net_factories(ctx, net, o["factory"])
    if not where:
        return [], [Check(word, f"net {net}", f"{word}: no factory's netlist has a net {net}")]
    lines, checks = [], []
    for f in where:
        flat = ctx.flats[f]
        if word == "seed":
            lines.append(_seed(ctx, f, net, rest, "seed, the build script", flat=flat))
        elif word == "unroute":
            lines.append(_unroute(ctx, f, route_name(flat, net), "unroute, the build script"))
        else:
            line, c = _hold(ctx, f, route_name(flat, net))
            lines.append(line)
            checks += [c] if c else []
    return lines, checks


def s_seed(ctx, args):
    """``seed NET 'PIECE' ['PIECE' ...]`` (SPEC S4): these pieces stand, and the route step
    completes the net's route around them. Before ``route``. ``--factory F`` where two have the
    net."""
    return _designer_step(ctx, args, "seed")


def s_unroute(ctx, args):
    """``unroute NET`` (SPEC S4): discard the net's route; the route step lays it again."""
    return _designer_step(ctx, args, "unroute")


def s_hold(ctx, args):
    """``hold NET`` (SPEC S5): seed the net's whole current route."""
    return _designer_step(ctx, args, "hold")


def source_words(ctx):
    """The designer's ``seed`` and ``unroute`` lines of the ``.fk`` sources (SPEC S4), written
    to the net files as the script calls of the same names write them. Run before each route
    step. -> (report lines, findings)."""
    lines, checks = [], []
    for factory, flat in ctx.flats.items():
        for net, line in getattr(flat, "unroutes", ()):
            if not _known(flat, net):
                checks.append(Check("unroute", f"{factory} net {net}",
                                    f"unroute {net}: the design has no net {net}", line))
            else:
                lines.append("  source    " + _unroute(ctx, factory, route_name(flat, net),
                                                       "unroute, the source"))
        for net, texts, line in getattr(flat, "seeds", ()):
            if not _known(flat, net):
                checks.append(Check("seed", f"{factory} net {net}",
                                    f"seed {net}: the design has no net {net}", line))
                continue
            try:
                lines.append("  source    " + _seed(ctx, factory, net, texts, "seed",
                                                    flat=flat))
            except FlowError as exc:
                checks.append(Check("seed", f"{factory} net {net}", str(exc), line))
    return lines, checks


def _overlap_pairs(o):
    """``place --overlap a+b,c+d``: the pairs of sealed modules the build script lets overlap
    -> {frozenset({a, b})}."""
    v = o.get("overlap")
    if not v:
        return set()
    if v is True:
        raise FlowError("place --overlap names pairs of sealed instances: --overlap a+b[,c+d]")
    out = set()
    for part in str(v).split(","):
        two = [x.strip() for x in part.split("+") if x.strip()]
        if len(two) != 2:
            raise FlowError(f"place --overlap {part!r}: a pair is two instance paths, a+b")
        out.add(frozenset(two))
    return out


def s_place(ctx, args):
    allowed = _overlap_pairs(_opts(args))
    got = ctx.last = stepsmod.place(ctx.flats, _modules(ctx), ctx.cat, ctx.previous, ground=ctx.ground,
                         allowed=allowed)
    for factory, flat in got.flats.items():
        # the netlist under its placed port tables (a copy): the model solved for the one given
        # stands for it, the rates reading none of them
        was = ctx.models.get(factory)
        if was is not None and was[0] is ctx.flats.get(factory):
            ctx.models[factory] = (flat, was[1])
    ctx.flats.update(got.flats)
    ctx.previous.update(got.previous)
    ctx.renames.update(got.renames)
    ctx.layouts.update(got.layouts)
    return got.lines, got.checks


def _moved_ports(prev, new):
    """67-router-keep R2: {port key (``inst/name``): "x,y -> x,y"} of the sealed modules' ports
    whose recorded tile or direction (their module's own frame) differs between the committed
    layout ``prev`` and ``new``; a port only one of them records is not counted (added, dropped,
    or its module renamed)."""
    out = {}
    for rk, rec in getattr(new, "ports", {}).items():
        was = getattr(prev, "ports", {}).get(rk)
        if was is not None and (was.x, was.y, was.dir % 16) != (rec.x, rec.y, rec.dir % 16):
            out[fkp.port_key(rk)] = f"{was.x},{was.y} -> {rec.x},{rec.y}"
    return out


def _same_ports(prev, new, path):
    """67-router-keep R1: sealed instance ``path`` stands where it stood and records the same
    ports on the same tiles (its own frame) in ``prev`` and ``new``."""
    a, b = prev.insts.get(path), new.insts.get(path)
    if a is None or b is None or (a.x, a.y, a.rot % 4) != (b.x, b.y, b.rot % 4):
        return False

    def recs(lay):
        return {rk: (r.x, r.y, r.dir % 16, r.lane, r.items) for rk, r in lay.ports.items()
                if rk.rpartition(".")[0] == path}
    mine = recs(prev)
    return bool(mine) and mine == recs(new)


def _net_ends(flat, net):
    """The netlist keys of every end of ``net`` (a lane pair: of both its nets)."""
    out = []
    for m in fkp.net_names(net) or [net]:
        fn = flat.nets.get(m)
        if fn is not None:
            out += [k for k, _i in list(fn.drivers) + list(fn.consumers)]
    return out


def _resealed(flat, new, prev):
    """The module instances whose sealing changed between the committed layout ``prev`` and
    ``new``: {path: (what it was, what it is)}. A sealed module has an instance record of its
    own (its frame and ports); an unsized one has none, only its children's."""
    out = {}
    for path, inst in flat.insts.items():
        if getattr(inst, "module", None) is None:
            continue
        if path in prev.insts and inst.size is None:
            out[path] = ("sealed", "unsized")
        elif path in new.insts and path not in prev.insts \
                and any(q.startswith(path + "/") for q in prev.insts):
            out[path] = ("unsized", "sealed")
    return out


def _pinned_routes(flat, new, prev, cat):
    """The committed routes the router may keep (route --only stale): -> ({net: its committed
    carriers}, {net: why it is routed again}). A fluid net is routed again when the new layout
    takes one of its tiles, an end moved or its ends changed at all. Every other committed route
    goes to the router, less its carriers on tiles the new layout takes, and the router keeps it
    as it stands, patches it for the ends added, dropped and moved and the gaps, or routes the net
    again (``route._standing``).

    2.0 (Rory, 2026-10-21): "Pin what stands and make patch changes rather than regenerating
    the base": a consumer added to a net no longer re-lays the whole net. 2.0.74: nor does an
    end moved (``route.NetJob.moved_ends``, a chest moved a tile): the patch takes up its old
    branch and lays a new one to where it stands now; nor a machine set on its belt (the 10-31
    replay: a chest moved a tile onto fe_pl4's trunk re-laid its 137 belts)."""
    if prev is None:
        return {}, {}
    # FRICTION 11-11 (the bootstrap stages): an instance whose kind changed (Seed -> Literal, a
    # Stack's LabCell -> LabCell3) has new attach points, and its old routes lead to the old ones.
    # The old layout's jobs are read without it (the new kind's geometry on the old layout crashed:
    # "Literal has no fragment geometry yet"), and every net with an end on it or inside it is
    # routed again (pinned, a cell's feeds came back partly-connected even with --reroute)
    rekind = {p: (prev.insts[p].kind, r.kind) for p, r in new.insts.items()
              if p in prev.insts and prev.insts[p].kind != r.kind}
    # 5.0.24 (exp10, 12-09: CoalField given a size and a port, built, then both taken off again):
    # a module whose sealing changed is swapped as well. The old layout's record of it as sealed
    # read on the unsized module (no frame, no ports) crashed route.jobs, and the fallback read
    # the same record and crashed again. Unsealed or sealed anew, its old routes lead to ends it
    # no longer has: they are read without it and its nets are laid again
    resealed = _resealed(flat, new, prev)
    rekind.update(resealed)

    def under(path):
        return next((q for q in rekind if path == q or path.startswith(q + "/")), None)

    # 67-router-keep R1 (S8 Test 6, MOil -> MOil2: one more maker inside, the same frame and
    # ports, and w_cu went stale and found no way): a sealed module swapped for one whose ports
    # are recorded on the same tiles, at the same spot, keeps its outside nets; only the nets
    # inside it are laid again. Its ports' attach points are read on the old layout too
    same = {p for p in rekind if _same_ports(prev, new, p)}

    def outside_hit(owner):
        q = under(owner)
        return None if q is None or (q == owner and q in same) else q

    def view_of(keep):
        v = copy.copy(prev)
        v.insts = {p: r for p, r in prev.insts.items() if under(p) is None or p in keep}
        return v
    view = prev
    if rekind:
        view = view_of(same)
    try:
        old = stepsmod.route_jobs(flat, view, cat) if view.insts else {}
    except Exception:                    # noqa: BLE001 - a swapped module's ports, unreadable
        same = set()
        view = view_of(same)
        try:
            old = stepsmod.route_jobs(flat, view, cat) if view.insts else {}
        except Exception:                # noqa: BLE001 - the old layout unreadable: laid again
            old = {}
    now = stepsmod.route_jobs(flat, new, cat)
    # 67-router-keep R2 (fk-s3 seed v2, 11-12): both job sets read a sealed module's port tiles
    # from the new source, so a port that moved (ann.crude @w8 -> @w13) looked where it was, and
    # crude_d stood "kept: its carriers are already laid" while it ended at the old tile. The
    # .fkp's port records (the module's own frame) say where each port stood
    moved_ports = _moved_ports(prev, new)
    taken = set()
    for e in new.entities.values():
        taken |= new.cells(cat, e)
    # 5.0.24 (exp10, 12-09): a module sealed now claims its frame, and the routes laid across it
    # while it was unsized (c2c|c2o through CoalField) left its own belt no way inside: "cannot
    # reach", unrouted or not. Their carriers inside the frame go, and the router mends the hole
    for path, (_was, now_is) in resealed.items():
        if now_is == "sealed" and path in new.insts:
            try:
                taken |= set(expand.claim_shape_of(flat, new, path, cat).tiles())  # scan: a Frame's cells
            except Exception:            # noqa: BLE001 - no frame to read: nothing is cleared
                pass
    pinned, again = {}, {}
    by_net = {}
    for e in prev.entities.values():
        if e.owner.startswith("~"):
            by_net.setdefault(e.owner[1:], []).append(e)
    for net, ents in sorted(by_net.items()):
        if net not in now:
            continue
        hit = under(net) or next((outside_hit(o.rsplit(".", 1)[0]) for o in now[net].owners
                                  if outside_hit(o.rsplit(".", 1)[0])), None)
        if hit is not None:
            was, kind = rekind[hit]
            again[net] = (f"{hit} is {kind} now, {was} in the committed .fkp" if hit in resealed
                          else f"{hit} changed kind since the committed .fkp ({was} -> {kind})")
            continue
        ports = [k for k in _net_ends(flat, net) if k in moved_ports]
        if ports and now[net].fluid:
            k = ports[0]
            again[net] = (f"its end {k} moved since the committed .fkp (port {moved_ports[k]})"
                          + (f" and {len(ports) - 1} more" if len(ports) > 1 else ""))
            continue
        moved = now[net].moved_ends(old[net]) if net in old and now[net].fluid else []
        if moved:
            again[net] = f"its ends moved since the committed .fkp ({', '.join(moved)})"
            continue
        if net not in old or (now[net].fluid and old[net].signature() != now[net].signature()):
            again[net] = "its ends changed since the committed .fkp"
            continue
        tiles = set()
        for e in ents:
            tiles |= prev.cells(cat, e)
        if tiles & taken and now[net].fluid:
            again[net] = "the new layout takes some of its tiles"
            continue
        ents = [e for e in ents if not prev.cells(cat, e) & taken]
        if not ents:
            again[net] = "the new layout takes all of its tiles"
            continue
        for e in ents:
            taken |= prev.cells(cat, e)
        pinned[net] = [_own_copy(e) for e in ents]
    return pinned, again


def _own_copy(e):
    """An entity with settings of its own (a copy the route step may change), where it stands."""
    return dataclasses.replace(e, attrs=dict(e.attrs))


def _cells(cat, e):
    """The cells of an entity of another record of the factory's frame (a net file's, the
    committed layout's), read in its own node."""
    return fkp.cells_of(cat, e, e.node)


def _as_own(lay, e):
    """An entity of another record of the factory's frame, as ``lay``'s own: the same cell and
    direction, in ``lay``'s node."""
    return e if e.node is lay.node else lay.entity(*e.row(e.node))


def _with_last_routes(ctx, factory, flat, lay, pinned, again, used=None):
    """3.0 (the 20261030-2352 run, 11-01: eight hours of builds that stopped before the paste, each
    laying every new net again): the routes the last route step laid (its net files,
    ``fkcore.design``, written as each net landed, so a build that stopped mid-route counts too),
    when it ran after the committed ``.fkp`` was written, are kept in place of the committed ones: that step
    laid on what stood of them, so its routes are the newer design (the 11-01 bench: c4_suo's
    committed route was broken, its last route stood, and it was laid again in every build). A
    committed route of a net the last step has none for keeps its carriers on tiles no last route
    holds. ``used`` (a set) gets the nets whose route comes from the last route step (R5).
    -> (pinned, again), in net order."""
    last = os.path.join(design.folder(ctx.out, factory), "base.fkp")
    committed = os.path.join(ctx.root, f"{factory}.fkp")
    if not os.path.exists(last):
        return pinned, again
    if os.path.exists(committed) and os.path.getmtime(last) <= os.path.getmtime(committed):
        # 5.0 step 6 (tests/test_net_contract.py): the committed .fkp has what the last route
        # step laid, unless a net file was edited by hand since: its carriers are not the ones
        # the route step wrote (``design.read_net``'s ``edited``, by their hash). A hand edit is
        # always read; a file only touched is not one (the file times decided this until 5.0)
        if not any(r["edited"] for r in design.read_all(ctx.out, factory).values()
                   if r["status"] in ("routed", "kept", "patched")):
            return pinned, again
    prev = rekey.layout(design.layout(ctx.out, factory), ctx.renames.get(factory))
    if prev is None:
        return pinned, again
    more, why = _pinned_routes(flat, lay, prev, ctx.cat)
    if not more:
        return pinned, again
    taken = set()
    for ents in more.values():
        for e in ents:
            taken |= _cells(ctx.cat, e)
    out = dict(more)
    if used is not None:
        used.update(more)
    for net, ents in pinned.items():
        if net in out:
            continue
        ents = [e for e in ents if not _cells(ctx.cat, e) & taken]
        if ents:
            out[net] = ents
    again = {n: w for n, w in {**again, **why}.items() if n not in out}
    return dict(sorted(out.items())), again


def _source_holds(flat, recs):
    """5.0 step 6 (D3), the ``hold`` word on a net line: ``recs`` with the word applied. A net
    the source holds whose file has a route (routed, kept, patched) is held, ``pin: source``; a
    net held that way whose word is gone from the source is a kept route again. -> (records, the
    nets the source holds)."""
    said = {n for n in flat.nets if getattr(flat.nets[n], "hold", False)}
    if not said and not any(r.get("pin") == design.PIN_SOURCE for r in recs.values()):
        return recs, said
    out = {}
    for net, rec in recs.items():
        word = any(m in said for m in fkp.net_names(net) or [net])
        if word and rec["ents"] and rec["status"] in ("routed", "kept", "patched", "held"):
            rec = dict(rec, status="held", pin=rec.get("pin") or (
                design.PIN_SOURCE if rec["status"] != "held" else None))
        elif not word and rec["status"] == "held" and rec.get("pin") == design.PIN_SOURCE:
            rec = dict(rec, status="kept", pin=None)
        out[net] = rec
    return out, said


def _held_nets(ctx, flat, lay, recs):
    """3.0: the nets the player holds (``fk hold NET``, ``status: held`` in a net file, or the
    ``hold`` word on the net's line) stand as they are: their carriers go on the layout before
    the router, which judges them and lays nothing of its own for them. 5.0 step 6: so do the
    carriers of a ``manual`` net's file (a net left to the player, ``route --skip``). A carrier
    on a tile something else now holds is left out, and said. -> (layout, {net: carriers},
    lines)."""
    held = {n: r["ents"] for n, r in recs.items()
            if (r["status"] == "held" or r["status"] == "manual" and r["ents"])
            and all(m in flat.nets for m in fkp.net_names(n) or [n])}
    if not held:
        return lay, {}, []
    lay = lay.copy()
    taken = {t for e in lay.entities.values() for t in lay.cells(ctx.cat, e)}
    out, lines = {}, []
    for net, ents in sorted(held.items()):
        mine = [_as_own(lay, e) for e in ents if e.key not in lay.entities
                and not _cells(ctx.cat, e) & taken]
        for e in mine:
            lay.entities[e.key] = e
            taken |= lay.cells(ctx.cat, e)
        out[net] = mine
        if recs[net]["status"] == "manual":
            lines.append(f"manual {net}: {len(mine)} carriers of its net file stand as you "
                         "laid them"
                         + (f" ({len(ents) - len(mine)} left out: their tiles are taken now)"
                            if len(mine) < len(ents) else ""))
            continue
        lines.append(f"held {net}: {len(mine)} carriers stand as you hold them"
                     + (f" ({len(ents) - len(mine)} left out: their tiles are taken now)"
                        if len(mine) < len(ents) else ""))
    return lay, out, lines


def net_ask(need, net):
    """What the design asks of ``net`` (a pair ``a|b``: of both), items/s into its consumers:
    the sum of the route's sizing ``need`` {(net, machine, "in" | "out"): items/s} on its "in"
    ends (finite ones). None where the sizing asks nothing of it."""
    names = set(fkp.net_names(net) or [net])
    got = [v for (n, _m, side), v in (need or {}).items()
           if n in names and side == "in" and v == v and v < float("inf")]
    return round(sum(got), 4) if got else None  # scan: a rate


def ask_rose(r, recs):
    """-> {net: (the ask its route was laid for, the ask now)} of the kept nets whose ask rose
    since (``asked`` of the net file against ``net_ask`` of this build's sizing, by more than
    0.1%: float noise in the table is no rise); their ``kept`` line in ``r.lines`` reads "kept
    as laid; its ask rose from X to Y" until the route step judges them (SPEC S2)."""
    need = (getattr(r, "sizing", None) or {}).get("need") or {}
    out = {}
    for net in r.kept:
        was, now = (recs.get(net) or {}).get("asked"), net_ask(need, net)
        if was is not None and now is not None and now > was + 1e-3 * max(1.0, was):
            out[net] = (was, now)
    head = {f"kept      {n}:": n for n in out}
    for k, line in enumerate(r.lines):
        n = head.get(line.split(":", 1)[0] + ":")
        if n is not None:
            was, now = out[n]
            r.lines[k] = (f"kept      {n}: kept as laid; its ask rose from {was:.2f} to "
                          f"{now:.2f}/s (fk build --reroute {n} lays it again)")
    return out


def _write_nets(ctx, factory, r, held, seeds=None, stood=(), said=(), used=None):
    """Every net's file (``fkcore.design``) as the route step left it; a net held while it ran
    stays held, a seed stays (``fk seed``), and the file of a net the design no longer has goes.

    5.0 step 6: a held or manual net's file keeps its status and its carriers exactly as the
    file has them (they are the player's: one the build left out for its tile is not dropped
    from the file), with the judge's reason as ``why`` when its route is at fault, and is never
    deleted. ``said``: the nets the source holds (``hold`` on the net line): one of them routed
    this build is held from now on, ``pin: source``. Every file gets the hash of its carriers
    (``stamp``).

    W15: ``used(net)`` -> text, the settings each net was routed under where they are not the
    defaults (``settingwords.used``), written as the file's ``used`` line; a held or manual file
    keeps the one it has (its route is the one laid then). The designer's own ``ladder`` line stays
    through every write (``design.write_net``). ``asked``: what the design asks of the net
    (``net_ask``) where its route was laid this build; a kept net keeps the ask its file
    records (its route was laid for that one: ``ask_rose``), a file with none gets today's."""
    seeds = seeds or {}
    need = (getattr(r, "sizing", None) or {}).get("need") or {}
    used = used or (lambda _net: "")
    accepted = getattr(r, "accepted", None) or {}
    said = {n for n in said}
    by_owner = {}
    for e in r.layout.entities.values():
        if e.owner.startswith("~"):
            by_owner.setdefault(e.owner[1:], []).append(e)
    kept, routed = set(r.kept) | set(stood), set(r.routed)
    now = design.read_all(ctx.out, factory)
    # a manual file with no carriers yet is the player's too: the net is left to them, not routed
    manual = {n for n, rec in now.items() if rec["status"] == "manual"
              and (rec["ents"] or n not in by_owner)}

    def word_of(net):
        return any(m in said for m in fkp.net_names(net) or [net])
    # held in the file, but for one the source held and holds no longer (`hold` taken off its line)
    held = (set(held) | {n for n, rec in now.items() if rec["status"] == "held"
                         and (rec.get("pin") != design.PIN_SOURCE or word_of(n))}) - manual
    nets = set(by_owner) | set(r.failed) | held | manual
    for net in set(now) - nets:
        try:
            os.remove(design.net_path(ctx.out, factory, net))
        except OSError:
            pass
    for net in sorted(nets):
        ents = by_owner.get(net, [])
        word = word_of(net)
        if net in held or net in manual:
            rec = now.get(net)
            mine = rec is not None and rec["status"] in design.YOURS
            pin = (rec.get("pin") if mine else None) or (
                design.PIN_SOURCE if word and not mine else None)
            design.write_net(ctx.out, factory, net, "manual" if net in manual else "held",
                             rec["ents"] if mine else ents, r.failed.get(net, ""),
                             seed=rec["seed"] if mine else (), stamp=True, pin=pin,
                             used=rec["used"] if mine else used(net),
                             accepted=accepted.get(net),
                             asked=rec.get("asked") if mine else net_ask(need, net))
            continue
        if word and ents and net not in r.failed:
            # the source holds it (`net NAME hold:`): routed this build, held from now on
            design.write_net(ctx.out, factory, net, "held", ents, stamp=True,
                             pin=design.PIN_SOURCE, used=used(net),
                             accepted=accepted.get(net), asked=net_ask(need, net))
            continue
        if net in r.failed:
            status, why = "unrouted", r.failed[net]
        elif net in r.patched:
            status, why = "patched", r.patched[net]
        elif net in kept:
            status, why = "kept", ""
        else:
            status, why = ("routed" if ents or net in routed else "skipped"), ""
        sd = seeds.get(net) or ()
        if sd and status == "unrouted":
            ents = sd
        # the finish, W11: what its route rides (a kept net's rides are its file's)
        rides = r.rides.get(net) or (
            (now.get(net) or {}).get("rides") if status == "kept" else None) or ()
        # review (store and keys): a kept net's route is the one its file's shortfall was
        # accepted of, so the line stays and the step says it again (while the ladder that
        # accepted it is the one the file records)
        took = accepted.get(net)
        if not took and status == "kept" and (now.get(net) or {}).get("used", "") == used(net):
            took = (now.get(net) or {}).get("accepted") or None
            if took:
                r.lines.append(f"short     {net}: kept as laid, short as it was then: {took}")
        design.write_net(ctx.out, factory, net, status, ents, why,
                         key=(r.memo.get(net) or {}).get("key") if status == "unrouted" else None,
                         seed=[e.key for e in sd], stamp=True,
                         rides=rides if status != "unrouted" else (), used=used(net),
                         accepted=took,
                         asked=None if status in ("unrouted", "skipped") else (
                             (now.get(net) or {}).get("asked") if status == "kept" else None)
                         or net_ask(need, net))


def _module_pinned(flat, prev, cat, path):
    """A sealed module's patch scope (``route --module X``, PLAN-MODULES phase 4): X's own nets and
    the parent nets ending at X's ports are routed again; every other committed route is kept as it
    stands, so changing a rib re-lays its frame and its port segments and touches nothing else.
    -> ({net: its committed carriers}, {net: why it is routed again})."""
    if prev is None:
        return {}, {}
    scope = {name for name in flat.nets if name == path or name.startswith(path + "/")}
    for key, port in flat.ports.items():
        if not key.startswith(path + "/"):
            continue
        item = port.items[0] if port.items else None
        for hold in (flat._in_hold, flat._out_hold):
            for net in hold.get((key, item), []):
                scope.add(net)
    pinned, again = {}, {}
    by_net = {}
    for e in prev.entities.values():
        if e.owner.startswith("~"):
            by_net.setdefault(e.owner[1:], []).append(e)
    for net, ents in sorted(by_net.items()):
        if net in scope:
            continue
        pinned[net] = [_own_copy(e) for e in ents]
    for net in sorted(scope):
        again[net] = f"in {path}'s scope (route --module)"
    return pinned, again


def _one_inserter(ctx, factory, flat, lay):
    """2.0 (Rory, 2026-10-21): a sushi net laid as one inserter from its source straight into
    each sink can't clog (the inserter takes only what the sink accepts), so its ``CLOG`` line
    from elaborate goes; on any other route it stays. -> the report lines that say so."""
    sushi = {n: e for n, e in connect.endpoints(flat).items()
             if flat.nets[n].sushi and not flat.nets[n].limited}
    if not sushi:
        return []
    clear = stepsmod.one_inserter(lay, ctx.cat, sushi)
    where = {f"{factory} net {n}" for n in clear}
    ctx.checks = [(s, c) for s, c in ctx.checks if not (c.code == "CLOG" and c.where in where)]
    return [f"  one hand  {n}: one inserter from its source straight into each sink, which takes "
            "only what the sink accepts: no CLOG" for n in sorted(clear)]


def _frame_blocked(ctx, factory, size):
    """The terrain's blocked tiles in ``factory``'s frame (empty on a paper surface), and
    (PLAN-FOOTPRINT wave 2) the source's keep-outs there: the surface file's ``keep-out`` lines,
    its ``claim`` boxes, and the factory file's top-level ``keep-out "EXPR"`` lines. Every step
    that lays something reads this one set: route, cover power, cover robots, circuits."""
    out = _terrain_blocked(ctx, factory, size)
    kept = _source_keep_out(ctx, factory, size)
    return out | kept if kept else out


def _terrain_blocked(ctx, factory, size):
    """The terrain's blocked tiles alone in ``factory``'s frame (empty on a paper surface)."""
    if ctx.ground is None or ctx.surface is None or factory not in ctx.surface.places:
        return frozenset()
    p = ctx.surface.places[factory]
    return terrainmod.frame_blocked(ctx.ground, p, terrainmod.frame_size(p))      # 5.1: the plot's


def _frame_standing(ctx, factory, size):
    """4.0.33: the standing fluid carriers' join tiles and pipe-to-ground ends in ``factory``'s
    frame (``terrain.frame_fluid``; None on a paper surface or a terrain that recorded none)."""
    if ctx.ground is None or ctx.surface is None or factory not in ctx.surface.places:
        return None
    p = ctx.surface.places[factory]
    return terrainmod.frame_fluid(ctx.ground, p, terrainmod.frame_size(p))


def _to_factory(ctx, factory, size, tiles):
    """Surface tiles in ``factory``'s frame (its plot's ``to_frame``; a paper design with no plot
    reads them as its own)."""
    place = ctx.surface.places.get(factory) if ctx.surface is not None else None
    if place is None:
        return frozenset(tiles)
    if place.rot % 4 == 0:
        return frozenset((x - place.x, y - place.y) for x, y in tiles)
    fs = terrainmod.frame_size(place)
    return frozenset(terrainmod.to_frame(t, place, fs) for t in tiles)


def _source_keep_out(ctx, factory, size):
    """PLAN-FOOTPRINT wave 2: the keep-outs the source writes, in ``factory``'s frame, evaluated
    once a build (``ctx.keep_out_lines`` says what each was). A keep-out never reads ``live``
    (the build reads no world): save one with ``fk fp ... --save NAME`` and name it."""
    cache = ctx.__dict__.setdefault("_keep_out", {})
    key = (factory, tuple(size) if size else None)
    if key in cache:
        return cache[key]
    from . import footprint as fpmod
    sf, flat = ctx.surface, ctx.flats.get(factory)
    wants = [("surface file", e, n) for e, n in (getattr(sf, "keep_outs", ()) or ())]
    wants += [(f"{factory}.fk", e, n) for e, n in (getattr(flat, "keep_outs", ()) or ())]
    claims = list((getattr(sf, "claims", {}) or {}).values())
    lines = ctx.__dict__.setdefault("keep_out_lines", {}).setdefault(factory, [])
    got = set()
    src = None
    for where, expr, n in wants:
        if fpmod.has_live(expr):
            raise FlowError(f"{where}:{n}: keep-out {expr}: a keep-out reads no live atom (the "
                            "build reads no world); fk fp ... --save NAME, then keep-out NAME")
        src = src or fpmod.Sources(ctx.root, ctx.cat)
        try:
            f = fpmod.evaluate(expr, src)
        except fpmod.FootprintError as exc:
            raise FlowError(f"{where}:{n}: keep-out {expr}: {exc}") from None
        mine = _to_factory(ctx, factory, size, f)
        lines.append(f"keep-out {expr} ({where}:{n}): {f.area} tiles, {len(mine)} in "
                     f"{factory}'s frame")
        got |= mine
    for c in claims:
        mine = _to_factory(ctx, factory, size, cells.box_cells((c.x0, c.y0, c.x1, c.y1)))
        got |= mine
        lines.append(f"claim {c.name} ({c.x0},{c.y0} {c.x1},{c.y1}): kept clear"
                     + (f" ({c.reason})" if c.reason else ""))
    cache[key] = frozenset(got)
    return cache[key]


_RIBBON_UG_NEED = 16      # a ribbon of eight belts under one crossing: sixteen underground ends


def _ribbon_ug(word):
    """``route --ug``: the fastest tier a ribbon's tunnels may have (2.1 ribbon tunnels). A tier
    (yellow, red, blue, turbo) as given; ``any``: the fastest whose underground robots can build
    now, sixteen of them (out/avail.json), else yellow. -> (tier, a report line or None)."""
    from . import tiers as tiersmod
    word = word.strip().lower()
    if not availmod.is_any(word):
        if word not in tiersmod.TIERS:
            raise FlowError(f"route --ug is yellow, red, blue, turbo or any, got {word!r}")
        return word, None
    for tier in reversed(tiersmod.TIERS[1:]):
        if availmod.buildable(tiersmod.FAMILY["underground-belt"][tiersmod.TIERS.index(tier)],
                              _RIBBON_UG_NEED):
            return tier, (f"ribbon tunnels: up to {tier} (--ug any: the network can build "
                          f"{_RIBBON_UG_NEED} of its undergrounds); a tunnel gets the slowest tier "
                          "that reaches it")
    return "yellow", None


def _pipe(ctx, word, lines):
    """(pipe, pipe-to-ground) for ``route --pipe`` (a material or a pipe entity; empty: the
    pack's default, else iron); an unresearched one falls back to iron, with a line."""
    from . import fluid_route as fluidmod
    try:
        pipe = fluidmod.material(word, ctx.cat)
    except ValueError as exc:
        raise FlowError(str(exc)) from None
    if pipe[0] != fluidmod.PIPE and (availmod.locked(pipe[0]) or availmod.locked(pipe[1])):
        lines.append(f"pipe: {pipe[0]} is not researched here: iron pipes instead")
        return fluidmod.PIPE, fluidmod.PTG
    if pipe[0] != fluidmod.PIPE:
        lines.append(f"pipe: {pipe[0]} and {pipe[1]}")
    return pipe


def _route_footprints(ctx, o, lines):
    """PLAN-FOOTPRINT: ``route --avoid EXPR``, ``--within EXPR`` and ``--for NET,...`` ->
    [(mode, Frame in surface tiles, expression, patterns)] (``fkcore.footprint``), with a line
    each."""
    from . import footprint as fpmod
    out = []
    pats = tuple(p for p in str(o.get("for") or "").split(",") if p)
    if pats and not (o["avoid"] or o["within"]):
        raise FlowError("route --for names the nets an --avoid or --within footprint is for")
    for mode in ("avoid", "within"):
        expr = o[mode]
        if not expr:
            continue
        if expr is True:
            raise FlowError(f"route --{mode} needs a footprint: a saved name or an expression "
                            "(fk fp)")
        src = fpmod.Sources(ctx.root, ctx.cat)
        try:
            f = fpmod.evaluate(str(expr), src)
        except fpmod.FootprintError as exc:
            raise FlowError(f"route --{mode} {expr}: {exc}") from None
        if not f and mode == "within":
            raise FlowError(f"route --within {expr}: the footprint is empty")
        out.append((mode, f, str(expr), pats))
        lines += [f"route --{mode}: note: {n}" for n in dict.fromkeys(src.notes)]
        lines.append(f"route --{mode} {expr}: {f.area} tiles"
                     + (f" for {', '.join(pats)}" if pats else " for every net laid")
                     + "")
    return out


def _off_footprint(ctx, factory, flat, lay, pinned, regions):
    """PLAN-FOOTPRINT wave 2: the committed routes (``pinned``) that stand on a tile a footprint
    keeps their net off (a source keep-out, a claim, a route region): {net: why}, routed again.
    A footprint added to the design changes no end, so the route would otherwise stay pinned
    across it."""
    kept = _source_keep_out(ctx, factory, lay.size)
    if not pinned or not (kept or regions):
        return {}
    js = stepsmod.route_jobs(flat, lay, ctx.cat)
    region_of = stepsmod.region_ground(flat, js, regions) if regions else (
        lambda net: frozenset())
    out = {}
    for net, ents in pinned.items():
        tiles = set()
        for e in ents:
            if ctx.cat.has_entity(e.name):
                tiles |= _cells(ctx.cat, e)
        if net in js:
            tiles -= {tuple(t) for t in js[net].ends()}     # its own ends are never kept off
        if tiles & kept:
            out[net] = f"its route stands on {len(tiles & kept)} kept-out tiles (keep-out, claim)"
        elif tiles & region_of(net):
            out[net] = (f"its route stands on {len(tiles & region_of(net))} tiles its footprint "
                        "keeps it off (--avoid / --within / the net's own)")
    return out


def _net_footprints(ctx, factory, flat, lines):
    """PLAN-FOOTPRINT wave 2: the design's own ``net NAME: ... within "EXPR"`` / ``avoid
    "EXPR"`` -> route footprints (``_route_footprints``' form) for the nets that net became (its
    split nets, a net each's cells, a chain's segments), a line each."""
    from . import footprint as fpmod
    regs = getattr(flat, "regions", {}) or {}
    if not regs:
        return []
    out, src = [], fpmod.Sources(ctx.root, ctx.cat)
    for full, modes in sorted(regs.items()):
        names = [full] + list(flat.split.get(full, ())) + list(flat.each.get(full, ()))
        names += [n for n, fn in flat.nets.items() if getattr(fn, "chain", None) == full]
        names = tuple(dict.fromkeys(n for n in names if n in flat.nets))
        for mode, expr in modes:
            if fpmod.has_live(expr):
                raise FlowError(f"net {full} {mode} {expr}: the design reads no live atom; "
                                "fk fp ... --save NAME, then name it")
            try:
                f = fpmod.evaluate(expr, src)
            except fpmod.FootprintError as exc:
                raise FlowError(f"net {full} {mode} {expr}: {exc}") from None
            if not f and mode == "within":
                raise FlowError(f"net {full} within {expr}: the footprint is empty")
            out.append((mode, f, expr, names))
            lines.append(f"{factory}: net {full} {mode} {expr}: {f.area} tiles (the design's)")
    return out


def _factory_regions(ctx, factory, lay, flat, fps, lines):
    """The route footprints in ``factory``'s frame (``terrain.to_frame`` by its plot), for
    ``route.route_layout(regions=...)``; a line when ``--for`` names no net here."""
    if not fps:
        return ()
    import fnmatch
    from .frame import Frame
    place = ctx.surface.places.get(factory) if ctx.surface is not None else None
    out = []
    for mode, f, expr, pats in fps:
        if place is None:
            g = f
        elif place.rot % 4 == 0:
            g = f.moved(-place.x, -place.y)
        else:
            size = terrainmod.frame_size(place)
            g = Frame.from_tiles(terrainmod.to_frame(t, place, size) for t in f)
        if pats and not any(fnmatch.fnmatchcase(n, p) for n in flat.nets for p in pats):
            lines.append(f"{factory}: route --for {','.join(pats)} names no net here")
        out.append((mode, g, expr, pats))
    return tuple(out)


def _net_settings(flat, recs, build, factory, lines):
    """W15, the settings one factory is routed under (``settingwords.resolve``): the build
    script's (``route --settings``, ``build``), the source's (``flat``: the `settings` lines and
    a net's accept words) and each net file's ``# ladder:`` line (``recs``; the words the climb
    read, written before 12-08, are passed over), the later laid over the earlier. -> {scope:
    NetSettings} for ``route.route_layout``; ``lines`` gets what was read from where, and a net
    file's line that does not read (it is left out, and said)."""
    files = {}
    for net, rec in sorted(recs.items()):
        if not rec.get("ladder"):
            continue
        if not all(m in flat.nets for m in fkp.net_names(net) or [net]):
            continue
        try:
            files[net] = wordsmod.parse(rec["ladder"], lenient=True)
        except ValueError as e:
            lines.append(f"{factory}: settings {net}: its net file's ladder line is not read: {e}")
    lads = wordsmod.resolve(flat, build, files)
    modules, nets = wordsmod.of_flat(flat)
    if build:
        lines.append(f"{factory}: settings: {wordsmod.text(build)} (route --settings)")
    for scope in sorted(modules):
        lines.append(f"{factory}: settings{' ' + scope if scope else ''}: "
                     f"{wordsmod.text(modules[scope])} (the source"
                     + ("" if scope else ", the file's own body") + ")")
    said = getattr(flat, "net_ladders", None) or {}
    for net in sorted(set(said) | set(files)):
        parts = [f"{wordsmod.text(v)} ({where})" for v, where in
                 ((said.get(net), "the source"), (files.get(net), "its net file")) if v]
        lines.append(f"{factory}: settings {net}: {'; '.join(parts)}")
    return lads


def s_route(ctx, args):
    # 3.0: the routing policy is the build script's: --group-budget S (router 5.0: what a
    # failed fluid net's other orders get; the belt nets of a unit negotiate, with no group try),
    # --group-max N (read and not used since router 5.0), --first NET,... (patterns too: mall/*), and
    # --skip NET,... (left to the player, reported manual); --retry-failed changed|always|never (a
    # net that failed last build), --failed keep|drop (a net that fails now keeps the route that
    # stands, or loses it), --area X0,Y0,X1,Y1 (only the nets there are routed; the rest stand)
    o = _opts(args, only="all", effort="normal", hand="any", module="", again="", ug="any",
              group_budget=route.FLUID_BUDGET, group_max=8, first="",
              skip="", retry_failed="changed", failed="keep", area="", compiled="yes",
              reuse_lab=False, compile="", pipe="", store="", keep="", avoid="", within="",
              cost="", ladder="", settings="", hands="", **{"try": "", "for": ""})
    # 5.2.1: --hands inserter,fast-inserter: the kinds a carry hand may be (the build's allowed
    # hands); with none given, the build's own ``hands --allow`` line where it has one
    hands_allow = _route_hands(ctx, o)
    # 4.0.17: --cost belt=2,ug=8,split=5 (route.PRICE_KEYS): the prices the search weighs by
    if o["cost"] is True:
        raise FlowError("route --cost KEY=PRICE,... (belt, turn, ug, split, tap, long_tap, carry, "
                        "chest, belts, or an item's name)")
    try:
        costs = route.parse_costs(str(o["cost"] or ""))
    except ValueError as e:
        raise FlowError(str(e)) from None
    # W15: --settings "far off, ground weight 2, share off" (fkcore.settingwords; without
    # spaces far=off,ground=*2,share=off): the build's settings, under the source's.
    # --ladder is the older name of the same option
    words = o["settings"] or o["ladder"]
    if words is True:
        raise FlowError("route --settings SETTING,... (fkcore.settingwords: far off, count 2, "
                        "ground weight 2, share off, accept far)")
    try:
        build_rungs = wordsmod.parse(str(words or ""))
    except ValueError as e:
        raise FlowError(f"route --settings: {e}") from None
    if o["try"]:
        return _route_try(ctx, str(o["try"]))
    if o["compile"]:
        return _route_compile(ctx, str(o["compile"]), str(o["hand"]), costs, build_rungs)
    if o["retry_failed"] not in ("changed", "always", "never"):
        raise FlowError(f"route --retry-failed changed|always|never, got {o['retry_failed']!r}")
    if o["failed"] not in ("keep", "drop"):
        raise FlowError(f"route --failed keep|drop, got {o['failed']!r}")
    # 67-router-keep R4 (PLAN-PASTE B8, the S8 reroute that moved seven running lines): every net
    # with carriers standing is held, unless --again (fk build --reroute) names it
    keep = str(o["keep"] or "")
    if keep not in ("", "standing"):
        raise FlowError(f"route --keep standing, got {keep!r}")
    area = _area(o["area"]) if o["area"] else None
    # 3.1, the one compile store (fkcore.compiled): the game folder's out/compiled (fk lab shares
    # its game's); --store DIR elsewhere, --store none (or --compiled no) to lay every module
    # afresh; --reuse-lab reads the lab builds' own stores too
    store = str(o["store"]) or ctx.compiled or os.path.join(ctx.out, "compiled")
    if store.lower() in ("none", "no", "off") or str(o["compiled"]) == "no" or ctx.fresh:
        store = None
    else:
        if not os.path.isabs(store):
            store = os.path.join(ctx.root, store)
        store = compiledmod.Store(store, more=_compiled_dirs(ctx, o["reuse_lab"]),
                                  locked=availmod.locked)
    ctx.hand_requested = str(o["hand"])
    hand, _note = availmod.choose("hand", o["hand"], need=_need(ctx, "inserter"))
    limit, retries = (400000, None) if o["effort"] == "high" else (60000, None)
    lines, checks = route.price_lines(costs), []
    ug, ug_note = _ribbon_ug(str(o["ug"]))
    pipe = _pipe(ctx, o["pipe"], lines)
    fps = _route_footprints(ctx, o, lines)
    for factory, lay in list(ctx.layouts.items()):
        flat = ctx.flats[factory]
        net_fps = _net_footprints(ctx, factory, flat, lines)
        pinned, again, comp = {}, {}, {}
        from_last = set()                # R5: the nets whose route the last route step laid
        if o["module"]:
            if o["module"] not in flat.insts or o["module"] not in flat.sealed:
                lines.append(f"{factory}: --module {o['module']} is not a sealed instance here")
            else:
                pinned, again = _module_pinned(flat, ctx.previous.get(factory), ctx.cat,
                                               o["module"])
        elif o["only"] == "stale":
            pinned, again = _pinned_routes(flat, lay, ctx.previous.get(factory), ctx.cat)
            if not ctx.fresh:
                pinned, again = _with_last_routes(ctx, factory, flat, lay, pinned, again,
                                                  from_last)
        # 3.0, the design database: the net files the last route step left (fkcore.design);
        # none for fk build --fresh (Rory 11-11: a module's test from a clean slate, one flag)
        recs = {} if ctx.fresh else rekey.records(design.read_all(ctx.out, factory),
                                                  ctx.renames.get(factory))
        if ctx.fresh:
            lines.append(f"{factory}: fresh (fk build --fresh): no committed .fkp, last route, "
                         "failure memo or compiled module read; every net laid anew")
        for net, rec in sorted(recs.items()):
            if rec["status"] == "unrouted" and rec["why"].startswith(design.UNROUTED_BY_YOU):
                pinned.pop(net, None)
                again[net] = "unrouted by you (fk unroute)"
        recs, said = _source_holds(flat, recs)
        # W15: the settings of this factory, and the nets whose route was laid under others
        # (a fresh build reads no earlier route, and still the designer's own lines)
        lads = _net_settings(flat, recs if not ctx.fresh else rekey.records(
            design.read_all(ctx.out, factory), ctx.renames.get(factory)), build_rungs, factory,
            lines)
        ctx.net_settings[factory] = lads
        ladctx = route.RouteCtx(net_settings=dict(lads))
        def used(net, flat=flat, ladctx=ladctx):
            return wordsmod.used(flat, net, ladctx.settings_of(net))
        for net in sorted(pinned):
            rec = recs.get(net)
            if wordsmod.relaid(flat, net, ladctx.settings_of(net), rec["used"] if rec else ""):
                pinned.pop(net)
                again[net] = ("its settings changed (laid under: "
                              f"{(rec['used'] if rec else '') or 'the default'}; now: "
                              f"{used(net) or 'the default'})")
        lay, held, held_lines = _held_nets(ctx, flat, lay, recs)
        # a manual file with no carriers leaves its net to the player as well: nothing of it is
        # laid, searched or kept from the committed .fkp
        yours = sorted(n for n, rec in recs.items() if rec["status"] == "manual"
                       and all(m in flat.nets for m in fkp.net_names(n) or [n]))
        for net in [*held, *yours]:
            pinned.pop(net, None)
            again.pop(net, None)
        lines += [f"{factory}: {line}" for line in held_lines]
        old = _old_routes(ctx, factory, recs)
        changed = {q for q, c in _classify(lay, ctx.previous.get(factory)).items()
                   if c in ("stale", "new")}
        stale_kept = {}
        if keep:
            lines += _keep_standing(ctx, factory, lay, old, pinned, again, held, changed,
                                    stale_kept)
        stood, inside = {}, set()
        if area is not None:
            # route --area: every net with a carrier or an end there is routed again, and every
            # other route stands exactly as it is (held for this build), whatever the router thinks
            inside = _nets_in_area(ctx, flat, lay, old, area)
            out_ = {n: {"status": "held", "ents": ents} for n, ents in old.items()
                    if n not in inside and n not in held and n in flat.nets}
            lay, stood, stood_lines = _held_nets(ctx, flat, lay, out_)
            lines += [f"{factory}: {ln.replace('held ', 'stands ', 1)}" for ln in stood_lines
                      if "left out" in ln]
            for net in stood:
                pinned.pop(net, None)
                again.pop(net, None)
            for net in sorted(inside):
                if net in flat.nets and net not in held:
                    pinned.pop(net, None)
                    again[net] = "in the area (route --area)"
            lines.append(f"{factory}: route --area {o['area']}: {len(inside)} nets there routed "
                         f"again, {len(stood)} outside stand as they are")
        # fk seed: carriers the player pinned; the router lays the rest of the net through them
        seeds = {n: design.seed_of(r) for n, r in recs.items()
                 if r["seed"] and _known(flat, n) and n not in held}
        if ctx.fresh:
            # a fresh build reads no earlier route, but the designer's seeds of this build (the
            # source's and the script's ``seed`` words, written just now as ``seeded``) stand
            # all the same (SPEC S4): they were dropped with nothing said
            for n, r in rekey.records(design.read_all(ctx.out, factory),
                                      ctx.renames.get(factory)).items():
                if r["seed"] and r["status"] == "seeded" and _known(flat, n):
                    seeds[n] = design.seed_of(r)
                    again[n] = "seeded by you (fk seed)"
        for net, rec in sorted(recs.items()):
            if net in seeds and rec["status"] == "seeded":
                pinned.pop(net, None)
                again[net] = "seeded by you (fk seed)"
            elif net in seeds and rec["status"] == "unrouted" and net in pinned:
                # exp10, 12-09: a seed the last route step could not lay through. What the
                # committed .fkp has of the net is the route that stood before it (route --failed
                # keep), never one through the seed; kept as pinned, with the seed passed as its
                # own (kept_seeds), the next build said "its seed stands" and laid the old route
                # with nothing else said. It is tried again, and fails again saying why
                pinned.pop(net, None)
                again[net] = "seeded by you (fk seed); the last build could not lay it through " \
                    "the seed"
        if o["again"]:
            asked, unknown = _asked(flat, str(o["again"]))
            for net in sorted(asked):
                if pinned.pop(net, None) is not None:
                    again[net] = "asked (--again / fk build --reroute)"
            if unknown:
                lines.append(f"{factory}: --again names no net here: {', '.join(unknown)}")
        blocked = _frame_blocked(ctx, factory, lay.size)
        lines += [f"{factory}: {ln}" for ln in
                  dict.fromkeys(getattr(ctx, "keep_out_lines", {}).get(factory, ()))]
        kept_src = _source_keep_out(ctx, factory, lay.size)
        if kept_src:
            # a net's own ends are never kept off (a row's out belt ends on one): the source's
            # keep-out leaves them to the router, as a route footprint does; the terrain stays
            ends_all = {tuple(t) for j in stepsmod.route_jobs(flat, lay, ctx.cat).values()
                        for t in j.ends()}
            blocked = blocked - ((kept_src - _terrain_blocked(ctx, factory, lay.size))
                                 & ends_all)
            under = sorted({e.key.split("/")[0] for e in lay.entities.values()
                            if not e.key.startswith("~") and ctx.cat.has_entity(e.name)
                            and lay.cells(ctx.cat, e) & kept_src}, key=fkp.natural_key)
            if under:
                lines.append(f"{factory}: keep-out: instances you placed stand on it ("
                             f"{', '.join(under[:8])}{' ...' if len(under) > 8 else ''}); they "
                             "stay (fk layout --avoid moves them), the routes, poles and "
                             "roboports keep off")
        regions = _factory_regions(ctx, factory, lay, flat, fps + net_fps, lines)
        for net, why in _off_footprint(ctx, factory, flat, lay, pinned, regions).items():
            pinned.pop(net, None)
            again[net] = why
        # the finish, W11: a net that rides another net's carriers (its file's ``rides``) is
        # laid again when its host is: what it rode may not stand as it did
        moved = True
        while moved:
            moved = False
            for net, rec in sorted(recs.items()):
                gone = [h for h in rec.get("rides") or () if h in flat.nets
                        and h not in pinned and h not in held and h not in yours]
                if net in pinned and gone:
                    pinned.pop(net)
                    again[net] = f"its host {gone[0]} is laid again (it rides {gone[0]}'s carriers)"
                    moved = True
        # 2.1.19: a long route says how far it is, every route.PROGRESS_EVERY seconds
        saved = route.PROGRESS
        if ctx.echo is not None:
            import time
            route._progress_at[:] = [time.monotonic()] * 2
            route._progress_net[:] = [None, 0.0]
            route.PROGRESS = lambda msg, f=factory: ctx.echo(f"      {f}: {msg}")
        # SPEC S7: a row of the committed layout a patch marked (``patch=``, script.PATCH_ATTR)
        # is a seed of its net, as ``fk seed``'s carriers are: a net laid again goes through it
        # and the piece comes out of the route as the designer's patch left it
        route_seeds = {n: list(s) for n, s in seeds.items()}
        prev = ctx.previous.get(factory)
        for e in (prev.entities.values() if prev is not None else ()):
            net = e.owner[1:] if e.owner.startswith("~") else None
            if net is None or not e.attrs.get(script_patch_attr()) or not _known(flat, net) \
                    or net in pinned or net in held or net in yours:
                continue
            have = route_seeds.setdefault(net, [])
            if all(s.key != e.key for s in have):
                have.append(_own_copy(e))
        memo = {n: {"key": r["key"], "why": r["why"]} for n, r in recs.items()
                if r["status"] == "unrouted" and r["key"]}
        design.write_base(ctx.out, factory, lay)
        began = time.time()

        def on_net(net, status, ents, why, took, f=factory, seeds=seeds, used=used):
            sd = seeds.get(net) or ()
            if sd and status == "unrouted":
                ents = sd                          # a seed stays, routed or not
            design.write_net(ctx.out, f, net, status, ents, why, took, seed=[e.key for e in sd],
                             stamp=True, used=used(net))

        def on_reach(net, which, k, n, f=factory):
            design.write_now(ctx.out, f, f"route, {which}: {k + 1} of {n}, {net}")
            path = design.net_path(ctx.out, f, net)
            try:
                if os.path.getmtime(path) < began:
                    return None
            except OSError:
                return None
            rec = design.read_net(path)        # the player held it while this build runs
            return rec["ents"] if rec and rec["status"] == "held" else None
        try:
            r = stepsmod.route(flat, lay, ctx.cat, limit=limit, retries=retries,
                                   blocked=blocked, hand=hand, patch=pinned, ug=ug, pipe=pipe,
                                   standing=_frame_standing(ctx, factory, lay.size),
                                   pinned_hand=not availmod.is_any(ctx.hand_requested),
                                   hand_size=_hands(ctx, {})[:2], hands_allow=hands_allow,
                                   group_budget=float(o["group_budget"]),
                                   first=[p for p in str(o["first"]).split(",") if p],
                                   skip=[p for p in str(o["skip"]).split(",") if p],
                                   memo=memo,
                                   again=sorted((_asked(flat, str(o["again"]))[0]
                                                 if o["again"] else set()) | inside),
                                   on_net=on_net, on_reach=on_reach,
                                   seeds={n: s for n, s in route_seeds.items()
                                          if n not in pinned},
                                   # exp10 finding 20: a committed route keeps its seed
                                   kept_seeds={n: s for n, s in route_seeds.items()
                                               if n in pinned},
                                   retry=str(o["retry_failed"]), store=store,
                                   keep={n for n in pinned if not _inside(n, changed)}
                                   if keep else (),
                                   stale={n: w for n, w in stale_kept.items() if n in pinned},
                                   regions=regions, costs=costs, manual=yours, net_settings=lads,
                                   asks=ctx.asks.get(factory))
        finally:
            route.PROGRESS = saved
            design.clear_now(ctx.out, factory)
        # SPEC S5: ``hold`` seeds the net's whole current route. A held route that is whole
        # stands as held (a seed of every piece lays nothing more); one that does not connect
        # is laid through its pieces by the router, which completes it around them
        apart = None
        for net in sorted(held):
            if recs.get(net, {}).get("status") != "held" or not _seedable(flat, net, ctx.cat):
                continue
            if apart is None:
                # the whole layout's judge (a held net inside a sealed unit is counted kept by
                # the unit's own pass whatever it joins)
                rep = stepsmod.connect_layout(r.layout, ctx.cat, connect.endpoints(flat))
                apart = {n for n, x in rep.nets.items() if x.status != "connected"}
            if net not in apart:
                continue
            why = r.failed.get(net) or "its route does not connect"
            if "does not connect" not in why:
                continue
            mine = list(held[net])
            keys = {e.key for e in mine}
            lay2 = r.layout.copy()
            for k in keys:
                lay2.entities.pop(k, None)
            r2 = stepsmod.route(flat, lay2, ctx.cat, limit=limit, blocked=blocked, hand=hand,
                                ug=ug, pipe=pipe,
                                standing=_frame_standing(ctx, factory, lay.size),
                                pinned_hand=not availmod.is_any(ctx.hand_requested),
                                hand_size=_hands(ctx, {})[:2], seeds={net: mine},
                                hands_allow=hands_allow,
                                regions=regions, costs=costs, net_settings=lads,
                                asks=ctx.asks.get(factory), only=("net", [net]))
            line = next((k for k, ln in enumerate(r.lines)
                         if ln.startswith(("FAILED", "kept")) and ln.split()[1] == f"{net}:"),
                        None)
            if net in r2.failed:
                r.failed[net] = (f"{why}; the router could not complete it around your "
                                 f"{len(mine)} pieces ({r2.failed[net]})")
                if line is not None:
                    r.lines[line] = f"FAILED    {net}: {r.failed[net]}"
                continue
            more = [e for e in r2.layout.entities.values()
                    if e.owner == "~" + net and e.key not in keys]
            r.layout = r2.layout
            r.failed.pop(net, None)
            text = (f"held      {net}: {why}: the router completed it around your "
                    f"{len(mine)} pieces with {len(more)} of its own")
            if line is not None:
                r.lines[line] = text
            else:
                r.lines.append(text)
        # every net as this step left it, the nets that failed with the ground they failed on: the
        # next build does not search them again while it stands (route --again NET does)
        standing = {}
        if o["failed"] == "keep":
            r.layout, standing = _keep_failed(ctx, r, old)
            lines += [f"  standing  {n}: unrouted"
                      + (" through your seed" if seeds.get(n) else "")
                      + f"; its last route ({k} carriers) stands until it routes (route --failed "
                      "keep)" + ("; your seed's pieces are not in it" if seeds.get(n) else "")
                      for n, k in sorted(standing.items())]
        rose = ask_rose(r, recs)
        # 5.0.1 (Rory 12-08: "put nets where they go"): a toolkit route kept from an earlier
        # build whose ends' lanes carry an item not of their net (the lane trace, never the
        # net= labels) is laid again; where nothing legal is left it fails and is not kept. A
        # route the designer holds is theirs: the judge grades it (a foreign item reads short)
        mixed = {}
        if r.kept:
            from . import lanes as lanesmod
            pe = expand.port_edges(flat, r.layout, ctx.cat) if flat.ports else None
            for (n, end, role), (node, extra, _via) in sorted(stepsmod.foreign_ends(
                    r.layout, ctx.cat, flat, pe).items()):
                e = r.layout.entities.get(node[0])
                own = e.owner[1:] if e is not None and e.owner.startswith("~") else None
                for k in (own, n):
                    if k in r.kept and k not in held and k not in mixed:
                        mixed[k] = lanesmod.foreign_text(n, end, role, node, extra)
        if rose or mixed:
            # SPEC S2: a kept route is judged against the net's ask as it is now; one that no
            # longer carries it is laid again. SPEC A3: the build's stored table where it has
            # one, read with the build's hands
            table = ctx.asks.get(factory) or stepsmod.asks(flat, ctx.cat)
            s2_hand, s2_bulk, s2_note = _hands(ctx, {})
            s2_force = stepsmod.Force(s2_hand, s2_bulk, note=s2_note)
            for net in sorted(set(rose) | set(mixed)):
                was, now = rose.get(net, (0.0, 0.0))
                head = f"kept      {net}:"
                at = next((k for k, ln in enumerate(r.lines) if ln.startswith(head)), None)
                if net not in mixed and all(
                        x.met for x in stepsmod.judge(flat, r.layout, ctx.cat, table,
                                                      force=s2_force, only=[net]).of(net)):
                    if at is not None:
                        r.lines[at] = (f"{head} its ask rose from {was:.2f} to {now:.2f}/s; "
                                       "its route carries it")
                    continue
                mine = {k for k, e in r.layout.entities.items() if e.owner == "~" + net}
                lay2 = r.layout.copy()
                for k in mine:
                    lay2.entities.pop(k, None)
                r2 = stepsmod.route(flat, lay2, ctx.cat, limit=limit, blocked=blocked,
                                    hand=hand, ug=ug, pipe=pipe,
                                    standing=_frame_standing(ctx, factory, lay.size),
                                    pinned_hand=not availmod.is_any(ctx.hand_requested),
                                    hand_size=_hands(ctx, {})[:2], regions=regions,
                                    costs=costs, net_settings=lads, only=("net", [net]),
                                    hands_allow=hands_allow, asks=ctx.asks.get(factory))
                if net in r2.failed and net in mixed:
                    # never a mix: the route goes, and the net fails with both reasons
                    r.layout = lay2
                    r.kept = [n for n in r.kept if n != net]
                    r.failed[net] = (f"its kept route puts items on another net's lane "
                                     f"({mixed[net]}), and laid again it does not route "
                                     f"({r2.failed[net]})")
                    text = f"FAILED    {net}: {r.failed[net]}"
                    if at is not None:
                        r.lines[at] = text
                    else:
                        r.lines.append(text)
                    continue
                if net in r2.failed:
                    if at is not None:
                        r.lines[at] = (f"{head} its ask rose from {was:.2f} to {now:.2f}/s and "
                                       "its route carries less; laid again it does not route "
                                       f"({r2.failed[net]}), so it stands as laid")
                    continue
                r.layout = r2.layout
                r.kept = [n for n in r.kept if n != net]
                r.routed = sorted(set(r.routed) | {net})
                how = next((ln.split(":", 1)[1].strip() for ln in r2.lines
                            if ln.startswith("routed") and ln.split()[1] == f"{net}:"), "")
                text = (f"routed    {net}: its kept route put items on another net's lane "
                        f"({mixed[net]}): laid again: {how}" if net in mixed else
                        f"routed    {net}: its ask rose from {was:.2f} to {now:.2f}/s and its "
                        f"kept route carries less: laid again: {how}")
                if at is not None:
                    r.lines[at] = text
                else:
                    r.lines.append(text)
        _write_nets(ctx, factory, r, held, seeds, stood, said, used)
        lines += [f"{factory}: held {n}: the source holds it (net {n} hold): routed this build, "
                  "it stands as laid from now on" for n in sorted(said)
                  if n in r.routed and n not in r.failed and n not in r.passthrough]
        # R2: what the negotiation fought over, for `fk layout --from`
        design.write_pressure(ctx.out, factory, r.pressure, routed=bool(r.routed))
        # 3.1: what the compile store did for each sealed unit (route.Routed.compiled)
        through = set(r.passthrough)
        comp = {n for c in r.compiled.values() if c["from"] == "store"
                for n in c.get("laid", c["nets"])} - through
        lines += _compiled_lines(factory, r)
        _write_units(ctx, factory, r)
        r.layout, rehanded = _rehand(r.layout, ctx.cat, hand)
        dnp = stepsmod.tag_dnp(flat, r.layout, ctx.cat)
        again.update(r.again)
        ctx.layouts[factory] = r.layout
        lines.append(f"{factory}: {len(set(r.routed) - through)} routed, {len(r.kept)} kept"
                     + (f", {len(r.patched)} patched" if r.patched else "")
                     # 3.1.5: pass-through nets apart (an agent read "584 routed" on a no-op)
                     + (f", {len(through)} pass-through" if through else "")
                     + f" ({len(pinned)} pinned from the committed .fkp"
                     + (f", {len(comp)} laid from the compiled store" if comp else "")
                     + f"), {len(r.failed)} failed, "
                     f"{r.passes} pass{'es' if r.passes != 1 else ''}"
                     + (f"; {len(blocked)} terrain tiles kept clear" if ctx.ground is not None
                        else ""))
        lines.append(_reused_line(ctx, factory, r, through, comp, from_last, held, stood,
                                  {n for n in seeds if n not in pinned}, standing))
        # PLAN-ORGANIC D5: each level that searched, its nets, seconds and frame; one past the
        # limits is `flat`, a check the report carries and `stop_on flat` holds the paste on
        level_lines, level_checks = _level_lines(factory, flat, lay, r, ctx.cat)
        lines += level_lines
        checks += level_checks
        lines += [f"  stale     {n}: routed again: {why}" for n, why in sorted(again.items())]
        if dnp:
            lines.append(f"  dnp       {dnp} entities laid but not built (DNP: "
                         f"{', '.join(sorted(p for p in flat.dnp if not any(p.startswith(q + '/') for q in flat.dnp)))}"
                         ")")
        if rehanded:
            lines.append(f"  rehanded  {rehanded} standing inserter"
                         f"{'s' if rehanded != 1 else ''} robots cannot build, to {hand}")
        lines += [f"  {l}" for l in r.lines]
        lines += _chain_lines(flat, r)
        lines += _one_inserter(ctx, factory, flat, r.layout)
        checks += [Check("no-route", f"{factory} net {n}", why) for n, why in r.failed.items()]
        checks += [Check("no-route", f"{factory} net {l.split(':')[0].split()[-1]}",
                         l.split(": ", 1)[1]) for l in r.lines if l.startswith("skipped")]
        checks += _invariant_checks(factory, fkp.invariants(r.layout, ctx.cat, nets=flat.nets))
    if ug_note and any(ln.lstrip().startswith("ribbon ") for ln in lines):
        lines.append(f"  {ug_note}")
    return lines, checks


def _route_hands(ctx, o):
    """The kinds a carry hand may be (5.2.1): ``route --hands A,B``, else the ``--allow`` (or
    ``allow=``) of the build's ``hands`` line, else None (the route's own rungs). A build
    script's ``hands`` call comes after its route: it passes ``hands=`` to ``b.route``."""
    given = o.get("hands")
    if given and given is not True:
        return [t.strip() for t in str(given).split(",") if t.strip()]
    for cmd in getattr(ctx, "steps", None) or ():
        words = str(cmd).split()
        if not words or words[0] != "hands":
            continue
        for k, w in enumerate(words):
            if w == "--allow" and k + 1 < len(words):
                return [t.strip() for t in words[k + 1].split(",") if t.strip()]
            if w.startswith("allow="):
                return [t.strip() for t in w[6:].strip("\"'").split(",") if t.strip()]
    return None


def _route_compile(ctx, module, hand_word, costs=None, ladder=()):
    """``route --compile MODULE`` (``fk compile MODULE``): every placed sealed instance of MODULE
    routed alone (its own nets and its children's, the router's compile units) and stored in
    the one compile store (fkcore.compiled); a twin routes once. Nothing else is laid, written
    or pasted."""
    hand, _note = availmod.choose("hand", hand_word, need=_need(ctx, "inserter"))
    store = compiledmod.Store(ctx.compiled or os.path.join(ctx.out, "compiled"),
                              locked=availmod.locked)
    lines = route.price_lines(costs)
    for factory, lay in ctx.layouts.items():
        flat = ctx.flats[factory]
        mine = sorted(p for p in lay.insts if p in flat.sealed and p in flat.insts
                      and (flat.insts[p].module or flat.insts[p].kind) == module)
        if not mine:
            lines.append(f"{factory}: compile: no sealed instance of {module} is placed here")
            continue
        inside = {n for n in flat.nets if any(n.startswith(p + "/") for p in mine)}
        began = time.time()
        r = stepsmod.route(flat, lay, ctx.cat, hand=hand, pipe=_pipe(ctx, "", []),
                               pinned_hand=not availmod.is_any(hand_word),
                               hand_size=_hands(ctx, {})[:2],
                               blocked=_frame_blocked(ctx, factory, lay.size),
                               standing=_frame_standing(ctx, factory, lay.size),
                               skip=[n for n in flat.nets if n not in inside], store=store,
                               costs=costs, net_settings=wordsmod.resolve(flat, ladder),
                               asks=ctx.asks.get(factory))
        took = time.time() - began
        for path in mine:
            c = r.compiled.get(path)
            if c is None:
                lines.append(f"{factory}: compile {path}: no net of its own to route")
            elif c["from"] == "store":
                lines.append(f"{factory}: compile {path}: already compiled ({module} {c['key']})")
            elif c["from"] == "standing":
                # 3.1.4: its routes stand (pinned); the unit is stored as it stands
                lines.append(f"{factory}: compile {path}: its {len(c['nets'])} nets stand as laid, "
                             + ("stored" if c["stored"] else "already compiled")
                             + f" ({module} {c['key']})")
            elif c["from"] and c["from"].startswith("twin "):
                lines.append(f"{factory}: compile {path}: the same inside as {c['from'][5:]}")
            elif c["stored"]:
                lines.append(f"{factory}: compile {path}: {len(c['nets'])} nets routed and stored "
                             f"({module} {c['key']}, {took:.1f} s); the next build lays them "
                             "from there")
            else:
                failed = sorted(n for n in r.failed if n in c["nets"])
                lines.append(f"{factory}: compile {path}: {len(failed)} of {len(c['nets'])} nets "
                             f"did not route ({', '.join(failed)}), not stored ({took:.1f} s)")
        lines += [f"{factory}: {ln}" for ln in r.lines if ln.startswith("compiled  old")]
    return lines, []


def _write_units(ctx, factory, r):
    """3.1.5: ``out/design/<factory>/units.json``, each sealed unit as the route step keyed it
    (module, key, the key's parts as shas, what it was laid from): the record a build-to-build
    diff of the keys reads (``tools/unit_keys.py``)."""
    try:
        folder = design.folder(ctx.out, factory)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "units.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump({u: {"module": c["module"], "key": c["key"], "from": c["from"],
                           "nets": c["nets"], "laid": c.get("laid", []),
                           "parts": c.get("parts") or {}, "differs": c.get("differs")}
                       for u, c in sorted(r.compiled.items())}, fh, indent=1)
    except OSError:
        pass


#: the `level` lines a route step prints at most (the slowest; the rest are counted)
_LEVELS_SHOWN = 12


def _level_lines(factory, flat, lay, r, cat):
    """The route step's `level` lines (PLAN-ORGANIC D5): one per level that searched this build
    (the top level, or one sealed unit; a twin or a stored unit searched nothing), the most nets
    first,
    with the nets it searched (pass-through nets apart), how many failed, the seconds and the
    frame. A level past ``route.LEVEL_SECONDS`` or ``elaborate.LEVEL_NETS`` is a `flat` check:
    the hierarchy is missing there (the megabelt flower's eight levels of 67 to 118 nets took 35
    minutes a build, and nothing said which level). -> (lines, [Check])"""
    through = set(r.passthrough)
    rows = []
    for u, lv in r.levels.items():
        searched = [n for n in lv["nets"] if n not in through]
        if not searched:
            continue
        bad = sum(1 for n in searched if n in r.failed)
        if u:
            inst = flat.insts.get(u)
            name = (inst.module or inst.kind) if inst is not None else u
            try:
                w, h = cells.box_size(expand.frame_shape_of(flat, lay, u, cat).box)
                frame = f"{w}x{h}"
            except Exception:            # noqa: BLE001 - a frame the layout lost says so
                frame = "?"
            where = f"{u} ({name})"
        else:
            w, h = lay.size or (0, 0)
            name, frame, where = factory, f"{w}x{h}", "the top level"
        rows.append((float(lv["took"]), len(searched), bad, where, frame, u, name))
    # by what the level searched, then its name: the seconds differ run to run, and a report
    # ordered by them was another report each build (SPEC U4)
    rows.sort(key=lambda t: (-t[1], t[3]))
    lines, checks = [], []
    for took, n, bad, where, frame, u, name in rows[:_LEVELS_SHOWN]:
        # ``>=`` so a level at the limit is flat too; with the kernel a two-net level can take
        # exactly 0.0 s on Windows' clock, and test_levels' LEVEL_SECONDS = 0 then held nothing
        over = n > LEVEL_NETS or took >= route.LEVEL_SECONDS
        lines.append(f"  level     {where}: {n} nets searched, {bad} failed, {took:.1f} s, frame "
                     f"{frame}" + (f"; flat: over {LEVEL_NETS} nets or {route.LEVEL_SECONDS:.0f} s"
                                   if over else ""))
        if over:
            checks.append(Check(
                "flat", f"{factory} {u or 'top level'}",
                f"{name} routes {n} nets at one level in {took:.0f} s ({frame} frame; the limit is "
                f"{LEVEL_NETS} nets or {route.LEVEL_SECONDS:.0f} s a level): seal a sub-unit "
                "(`module NAME size WxH { port ... }`) so each level routes a handful, build it "
                "alone, then compose (BUILDING.md \"Hierarchy\")"))
    if len(rows) > _LEVELS_SHOWN:
        rest = rows[_LEVELS_SHOWN:]
        lines.append(f"  level     ... {len(rest)} more levels, {sum(r_[1] for r_ in rest)} nets, "
                     f"none over {max(r_[0] for r_ in rest):.1f} s")
    return lines, checks


def _compiled_lines(factory, r):
    """The route step's lines on the compile store: what each sealed unit was laid from, the
    entries written, the entries refused (an entity the force can't build)."""
    lines = []
    for path, c in sorted(r.compiled.items()):
        if c["from"] == "store":
            laid = c.get("laid", c["nets"])
            lines.append(f"{factory}: compiled  {path}: {len(laid)} nets laid from the store "
                         f"({c['module']} {c['key']})"
                         + (f", {len(c['nets']) - len(laid)} stand" if len(laid) < len(c["nets"])
                            else ""))
        elif c["refused"]:
            lines.append(f"{factory}: compiled  {path}: its stored entry ({c['module']}) holds "
                         f"{', '.join(c['refused'])}, not researched here: routed again")
        elif c.get("differs"):
            # 3.1.5: a unit routed again says which part of its key changed since the module's
            # last entry, so the player can tell a real change from one that should not count
            cur, names = c["differs"]
            lines.append(f"{factory}: compiled  {path}: not in the store; {c['module']}'s last "
                         f"entry ({cur[:8]}) differs in {', '.join(names) or 'nothing named'}")
    stored = sorted(p for p, c in r.compiled.items() if c["stored"])
    if stored:
        lines.append(f"{factory}: compiled  stored {', '.join(stored)} (out/compiled): laid from "
                     "there wherever each stands next")
    return lines


def _compiled_dirs(ctx, lab):
    """The stores the route step reads besides its own: with ``route --reuse-lab`` every lab
    build's (``<run>/lab/<name>/out/compiled``, fkcore.lab; a lab build of the game folder
    writes the game's own store, so this is for a lab built elsewhere)."""
    dirs = []
    if lab:
        labs = os.path.join(os.path.dirname(os.path.abspath(ctx.root)), "lab")
        if os.path.isdir(labs):
            dirs += [os.path.join(labs, d, "out", "compiled") for d in sorted(os.listdir(labs))
                     if os.path.isdir(os.path.join(labs, d, "out", "compiled"))]
    return dirs


def _area(spec):
    """``route --area X0,Y0,X1,Y1`` -> the box, its first and last cells."""
    try:
        return cells.area(spec)
    except ValueError as exc:
        raise FlowError(f"route --area: {exc}") from None


def _inside(net, paths):
    """``net`` (a lane pair: either of its nets) is a net inside one of the instances ``paths``."""
    return any(m.startswith(q + "/") for m in fkp.net_names(net) or [net] for q in paths)


def _reused_line(ctx, factory, r, through, comp, from_last, held, stood, seeded, standing):
    """67-router-keep R5 (FRICTION 11-11, "Same masters, different route outcome", "A module's
    route depends on the routes before it"): the route depends on the builds before it, so the
    step says what it took from them: routes kept as they stood (and how many of those the last
    route step's net files gave, not the committed .fkp), routes patched, nets laid from the
    compiled store, failures not searched again, nets you hold or seeded, and failed nets whose
    last route stands. A clean build (``fk build --fresh``) reads none of it."""
    if ctx.fresh:
        return f"{factory}: reused   nothing: fk build --fresh reads no earlier build"
    kept = set(r.kept) - set(through) - set(held) - set(stood)
    last = from_last & (kept | set(r.patched))
    memo = sorted(n for n, w in r.failed.items() if "; not searched again:" in str(w))
    parts = []
    if kept:
        parts.append(f"{len(kept)} route{'s' if len(kept) != 1 else ''} as earlier builds laid "
                     f"{'them' if len(kept) != 1 else 'it'}"
                     + (f" ({len(last)} from the last route step's net files, newer than the "
                        "committed .fkp)" if last else ""))
    if r.patched:
        parts.append(f"{len(r.patched)} patched onto what stood")
    if comp:
        parts.append(f"{len(comp)} laid from the compiled store")
    if memo:
        parts.append(f"{len(memo)} failure{'s' if len(memo) != 1 else ''} of the last build not "
                     f"searched again ({', '.join(memo[:4])}{' ...' if len(memo) > 4 else ''})")
    if held:
        parts.append(f"{len(held)} held by you")
    if stood:
        parts.append(f"{len(stood)} outside route --area")
    # exp10, 12-09: a seed the route could not lay is no route through it. The line said
    # "1 through your seed; 1 failed with the last route standing" for the one net, and the
    # world came out as before with the seed in none of it
    laid = {n for n in seeded if n not in r.failed}
    if laid:
        parts.append(f"{len(laid)} through your seed")
    if seeded - laid:
        missed = sorted(seeded - laid)
        parts.append(f"{len(missed)} seed{'s' if len(missed) != 1 else ''} not laid ("
                     f"{', '.join(missed[:4])}{' ...' if len(missed) > 4 else ''}: "
                     + ("the last route stands without it" if set(missed) & set(standing)
                        else "unrouted") + "; FAILED below says why)")
    if standing:
        parts.append(f"{len(standing)} failed with the last route standing (--failed keep)")
    if not parts:
        return f"{factory}: reused   nothing: every net was laid this build"
    return (f"{factory}: reused   {'; '.join(parts)}. A clean build (fk build --fresh) lays every "
            "net anew and may route them otherwise")


def _keep_standing(ctx, factory, lay, old, pinned, again, held, changed=(), stale=None):
    """``route --keep standing`` (67-router-keep R4): each net the committed layout has a route
    for that this build would lay again whole (its ends moved, its module changed kind, the
    layout took some of its tiles) stands as it is instead, on the tiles still free: it goes to
    the router as pinned, which keeps it, patches it, or holds it with the net failing
    (``route._standing``, keep_all). A net the player unrouted, seeded or held is theirs; one
    ``--again`` names is laid anew (the caller pops it after); a net inside an instance that is
    new or ``changed`` (stale, a new kind) is laid with that instance's insides. ``stale`` (a
    dict) gets {net: why} of each: the router judges its route faulty for that reason. -> report
    lines."""
    taken = {t for e in lay.entities.values() for t in lay.cells(ctx.cat, e)}
    for ents in pinned.values():
        for e in ents:
            taken |= _cells(ctx.cat, e)
    kept = {}
    for net in sorted(again):
        why = again[net]
        if net in held or why.startswith("unrouted by you") or net not in old \
                or _inside(net, changed):
            continue
        ents = [e for e in old[net] if not _cells(ctx.cat, e) & taken]
        if not ents:
            continue
        for e in ents:
            taken |= _cells(ctx.cat, e)
        pinned[net] = ents
        kept[net] = why
    for net in kept:
        again.pop(net)
    if stale is not None:
        stale.update(kept)
    if not kept:
        return [f"{factory}: route --keep standing: every standing route goes to the router as "
                "it stands (kept, patched, or held with its net failing)"]
    return [f"{factory}: route --keep standing: {len(kept)} standing "
            f"net{'s' if len(kept) != 1 else ''} the build would lay again stand instead "
            "(kept, patched, or held with the net failing; fk build --reroute NET lays one anew)"
            ] + [f"  standing  {n}: was {w}" for n, w in sorted(kept.items())]


def _seedable(flat, net, cat):
    """SPEC S5: a held net whose route the router completes through its pieces: a net of one
    belt, or a lane pair (``A|B``: its two nets' belts and the trunk they share, laid through
    as a seed of the pair is); a ribbon of several belts and a fluid net stand as held."""
    if net in (getattr(flat, "pairs", None) or {}):
        return all(_seedable(flat, m, cat) for m in flat.pairs[net])
    fn = flat.nets.get(net)
    if fn is None or getattr(fn, "width", 1) > 2:
        return False
    return not fn.items or not all(cat.is_fluid(i) for i in fn.items)


def script_patch_attr():
    """The attribute a script's patch marks its rows with (``script.PATCH_ATTR``)."""
    from . import script as scriptmod
    return scriptmod.PATCH_ATTR


def _old_routes(ctx, factory, recs):
    """{net: carriers} of the routes that stand before this route step: the committed .fkp's,
    and over them the net files' (routed, kept, patched, held: newer when the last build stopped
    before its paste)."""
    out = {}
    prev = ctx.previous.get(factory)
    if prev is not None:
        for e in prev.entities.values():
            if e.owner.startswith("~"):
                out.setdefault(e.owner[1:], []).append(e)
    for net, rec in recs.items():
        if rec["status"] in ("routed", "kept", "patched", "held") and rec["ents"]:
            out[net] = list(rec["ents"])
    return {n: [_own_copy(e) for e in ents] for n, ents in out.items()}


def _nets_in_area(ctx, flat, lay, old, area):
    """The nets with a carrier of their standing route, or a machine at one of their ends, on a
    tile of ``area``."""
    def hit(e):
        return any(cells.in_box(area, t) for t in _cells(ctx.cat, e))
    out = {n for n, ents in old.items() if any(hit(e) for e in ents)}
    for name, net in flat.nets.items():
        for key, _item in list(net.drivers) + list(net.consumers):
            e = lay.entities.get(key)
            if e is not None and hit(e):
                out.add(name)
                break
    return out


def _chain_lines(flat, r):
    """3.0 chained nets: one line per chain, its segments and how they stand, so the chain reads
    as the one net it is written as."""
    chains = {}
    for name, net in flat.nets.items():
        if net.chain:
            chains.setdefault(net.chain, []).append(name)
    out = []
    for chain, segs in sorted(chains.items()):
        failed = [s for s in segs if s in r.failed]
        out.append(f"  chain     {chain}: {len(segs)} segments ({', '.join(segs)}), "
                   + (f"{len(failed)} unrouted: {', '.join(failed)}" if failed else "all laid"))
    return out


def _keep_failed(ctx, r, old):
    """``route --failed keep`` (the default; Rory, 2026-11-01: "in a live game its better to
    paste and fix after"): a net that fails keeps the route that stood before, where every tile of
    it is still free, so the paste doesn't take up a belt that works. -> (layout, {net: carriers
    put back})."""
    lay = r.layout
    have = {e.owner[1:] for e in lay.entities.values() if e.owner.startswith("~")}
    back = {}
    for net in sorted(r.failed):
        ents = old.get(net)
        if not ents or net in have:
            continue
        taken = {t for e in lay.entities.values() for t in lay.cells(ctx.cat, e)}
        if any(_cells(ctx.cat, e) & taken or e.key in lay.entities for e in ents):
            continue
        if not back:
            lay = lay.copy()
        for e in ents:
            lay.entities[e.key] = _as_own(lay, e)
        back[net] = len(ents)
    return lay, back


def _route_try(ctx, spec):
    """``route --try X,Y:X,Y`` (3.0, the question mode): how a belt would go from A to B on the
    design as it stands (the net files on its base); nothing is laid or written."""
    try:
        a, b = (tuple(int(v) for v in end.split(",")) for end in spec.split(":"))
        if len(a) != 2 or len(b) != 2:
            raise ValueError
    except ValueError:
        raise FlowError(f"route --try X,Y:X,Y (a belt from tile A to tile B), got {spec!r}")
    import time
    lines = []
    for factory, lay in list(ctx.layouts.items()):
        now = design.layout(ctx.out, factory) or lay
        ctx.layouts[factory] = now
        t0 = time.monotonic()
        got, how = stepsmod.try_route(ctx.flats[factory], now, ctx.cat, a, b,
                                      blocked=_frame_blocked(ctx, factory, now.size))
        took = f"{time.monotonic() - t0:.1f} s"
        where = f"{a[0]},{a[1]} -> {b[0]},{b[1]}"
        if got is None:
            lines.append(f"{factory}: try {where}: no belt: {how} ({took})")
            continue
        lines.append(f"{factory}: try {where}: {len(got)} carriers, {how} ({took}); nothing laid")
        lines += ["  {} {},{} {}".format(e.name, *now.xy(e), fkp.DIRS[now.dir(e)]) for e in got]
    return lines, []


def _asked(flat, spec):
    """The nets ``route --again`` names: NET[,NET...], each a net's name, or an instance's path
    for every net inside it (``mall1`` is mall1/fe, mall1/g, ...), or ``all``. -> (nets, the
    names that matched none)."""
    nets, unknown = set(), []
    for name in (s.strip() for s in spec.split(",")):
        if not name:
            continue
        # 5.0.24 (exp10, 12-09): a net of a lane pair is laid under the pair's name (``A|B``,
        # route_name), so ``again="fe_c2"`` popped nothing and ``again="fe_c2|fe_o2"`` named no
        # net. Either half, or the pair's own name, asks for the pair
        parts = fkp.net_names(name) if "|" in name else [name]
        hit = {route_name(flat, n) for n in flat.nets
               if any(p == "all" or n == p or n.startswith(p + "/") for p in parts)}
        nets |= hit
        if not hit:
            unknown.append(name)
    return nets, unknown


def _rehand(lay, cat, hand):
    """The standing route's inserters that robots cannot build now take ``hand`` instead: -> (new
    layout, how many changed). A route that stands keeps its carriers (2.0), so ``--hand any`` alone
    would leave the fast inserter a run pasted while none was researched exactly where it was: the
    2026-10-25 run's four needs-research ghosts, on a net that never changes. Only a short hand becomes
    another short hand (the footprint is one tile either way), only one the network cannot build
    now is touched, and only when it can build ``hand``: an inserter that stands built is left
    alone, since it works and its speed is not worth losing."""
    out = dict(lay.entities)
    n = 0
    for key, e in lay.entities.items():
        if not e.owner.startswith("~") or not cat.has_entity(e.name) \
                or cat.kind(e.name) != "inserter" or e.name == hand:
            continue
        if connect.REACH.get(e.name, 1) != 1 or connect.REACH.get(hand, 1) != 1:
            continue
        if availmod.buildable(e.name) or not availmod.buildable(hand):
            continue
        out[key] = dataclasses.replace(e, name=hand, attrs=dict(e.attrs))
        n += 1
    if not n:
        return lay, 0
    return lay.copy(entities=out), n


def s_hands(ctx, args):
    """Every short hand by what its connector carries (``fkcore.hands``): the lowest rung the
    network can build, raised only where the routed model says the connector cannot pass the flow
    (2.0.15, Rory 2026-10-25). ``--allow inserter,fast-inserter,bulk-inserter`` names the rungs (a
    short hand: reach 1), ``maximize`` takes the top one everywhere, ``--downgrade`` may put a hand
    below the one that stands in the committed .fkp, ``--hand N`` / ``--bulk-hand N`` the force's
    hand sizes the rates are computed with."""
    from . import hands as handsmod
    o = _opts(args, allow=",".join(handsmod.HANDS), downgrade=False, hand="auto", bulk_hand="auto")
    mode = (o.get("_") or ["minimize"])[0]
    allow = [t.strip() for t in str(o["allow"]).split(",") if t.strip()] \
        if o["allow"] is not True else []
    stepsmod.check_hands(ctx.cat, mode, allow)
    if mode != "maximize" and allow and not set(handsmod.HANDS) <= set(allow):
        ctx.allow_caps["hands"] = f"hands --allow {','.join(allow)}"
    else:
        ctx.allow_caps.pop("hands", None)
    hand, bulk, note = _hands(ctx, o)
    # a rung is only skipped when something was read: an empty snapshot is not "the network holds
    # nothing", it is "nobody looked yet" (a lab, a paper game, `fk build --to report_checks`)
    gate = availmod.buildable if availmod.snapshot().sup is not None else None
    said, lacks = _research(ctx, o)
    got = ctx.last = stepsmod.hands(ctx.layouts, ctx.flats, ctx.cat, mode=mode, allow=allow, hand=hand,
                         bulk_hand=bulk, downgrade=o.get("downgrade") is True,
                         previous=ctx.previous, models=_models(ctx),
                         route_hand=ctx.hand_requested, buildable=gate, note=note,
                         tables=ctx.asks, research=lacks)
    ctx.layouts.update(got.layouts)
    if lacks:
        said += "; a hand the committed layout has keeps its rung (a read would judge it)"
    return got.lines + [said], got.checks


def _research(ctx, o):
    """(the line saying which research reads the hand and tier steps used, with their ticks;
    None when what robots can build was read, else the sentence saying it was not). 5.0.23 (exp10 12-09): a
    copy of a game folder lacks ``out/`` (git keeps no reads), and its build chose other hands
    than the original's with nothing said; the reads are ``out/avail.json`` (what robots can
    build: a rung that needs research or is short is skipped) and the hand sizes (a ``--hand``,
    the game link, else ``out/force.json``)."""
    snap = availmod.snapshot()
    given = o.get("hand", "auto") != "auto" and o.get("bulk_hand", "auto") != "auto"
    src = "given" if given else getattr(ctx, "hands_from", None)
    if src == "file":
        f = getattr(ctx, "hands_file", {}) or {}
        hands = (f"hand sizes from out/{_FORCE_FILE}"
                 + (f" (tick {f['tick']}" + (f", {f['from']}" if f.get("from") else "") + ")"
                    if f.get("tick") is not None else " (no tick saved)"))
    elif src == "link":
        hands = "hand sizes read over the game link now"
    elif src == "given":
        hands = "hand sizes as given (--hand, --bulk-hand)"
    else:
        hands = f"no hand sizes read (no game link, no out/{_FORCE_FILE}): hands of 1 assumed"
    if snap.sup is not None:
        avail = (f"what robots can build from out/avail.json (tick {snap.tick}"
                 + (f", {snap.when}" if snap.when else "") + ")")
    else:
        avail = ("no out/avail.json: what robots can build is not known, every rung taken as "
                 "buildable")
    line = f"research: {hands}; {avail}"
    if snap.sup is None:
        # hands of 1 are the toolkit's own default (a lab, a paper game); what robots can build
        # is the read a hand is lowered by, so without it nothing that stands is judged again
        return line, "research not known (no out/avail.json)"
    return line, None


def s_tier(ctx, args):
    """Belt tiers per connector (CORE-V2, ``fkcore.tiers``): ``tier minimize|maximize|yellow``
    (default minimize) ``--allow yellow,red,blue,turbo`` (the tiers it may use; required unless
    the mode is yellow, which says its tier outright: 5.0.29, no default) ``--red N --blue N
    --turbo N`` (at most N entities gain a tier),
    ``--downgrade`` (minimize and maximize may go below the tier a belt has; without it they
    never do), ``--hand N`` / ``--bulk-hand N`` (the inserter hand sizes, as for report_rates)."""
    from . import tiers
    o = _opts(args, allow=None, hand="auto", bulk_hand="auto", all=False)
    mode = (o.get("_") or ["minimize"])[0]
    if o["allow"] is None:
        stepsmod.check_tier(mode, None)         # an error unless mode yellow
        o["allow"] = "yellow"
    allow = [t.strip() for t in str(o["allow"]).split(",") if t.strip()] \
        if o["allow"] is not True else []
    stepsmod.check_tier(mode, allow)
    if mode == "yellow" or not set(tiers.TIERS) <= set(allow):
        ctx.allow_caps["tier"] = ("tier --allow yellow" if mode == "yellow"
                                  else f"tier --allow {','.join(allow)}")
    else:
        ctx.allow_caps.pop("tier", None)
    budgets = {t: _count(o, t) for t in tiers.TIERS if o.get(t) is not None}
    hand, bulk, note = _hands(ctx, o)
    got = ctx.last = stepsmod.tier(ctx.layouts, ctx.flats, ctx.cat, mode=mode, allow=allow,
                        budgets=budgets, hand=hand, bulk_hand=bulk,
                        downgrade=o.get("downgrade") is True, every=o.get("all") is True,
                        models=_models(ctx), note=note, tables=ctx.asks)
    ctx.layouts.update(got.layouts)
    return got.lines + [_research(ctx, o)[0]], got.checks


def _trim(o, step):
    """``--trim on|off`` of a cover step (91-stage-cover) -> bool; on when not given."""
    return stepsmod._trim(o, step)


def s_cover_power(ctx, args):
    """Poles for every electric entity (``fkcore.cover``). 1.7 (Rory, 2026-10-21: pin and patch):
    the committed poles stay where they still fit and new ones go only where coverage is missing;
    ``--fresh`` lays every pole anew, as before. 3.1 (Rory 11-08: the world never feeds a step):
    what the diff found built does not reach here; a pinned pole of another kind than ``--pole``
    is laid again in the new kind, and what stands is the diff's difference.

    3.5 (PLAN-POWER P1+P2, Rory 11-11): ``--pole`` is a comma list of the kinds allowed, first
    preferred (``any``: the avail pick, then the other buildable kinds), mixed where the first
    has no spot or cannot join (``power.PowerProblem``); and with a grid read (the surface's
    ``power grid X,Y``, ``read-terrain --entities``) the grid's poles near each plot are the
    cover's roots, so a plot's poles wire back to the world's grid.

    P7 (PLAN-POWER, Rory 11-12: "some level of robustness option"): ``--robust 1|2`` (tiers:
    any one, or any two, poles can go and only what they alone power goes dark) or ``--robust
    x%`` (no pole's loss darkens more than x% of the draw); ``--seed X,Y`` (factory frame) or
    ``--seed`` alone (the ``power grid`` pole): every box round the seed is one network. Poles
    are connected by distance (wire reach), never by the wires laid. What cannot be held is a
    ``power-fragile`` check (``stop_on power-fragile`` gates).

    91-stage-cover (Rory 11-22: "one grid, that has got extra poles removed for the earlier
    stages, or just always there"): the grid is the committed design's, sealed modules' poles
    included: a pole stays where it stands while it fits, a build with parts DNP lays the poles
    of the build without them, and new poles go only where a machine has none. ``--trim on``
    (the default, 2.0.63's behaviour) marks the poles that power nothing built and join nothing
    built ``dnp=1``; ``--trim off`` builds every pole. Power domains are not trimmed apart from
    what their own cover does (``fkcore.domains``, unchanged). ``--check`` (Rory: "the plan
    simply takes responsibility for planning power"): no pole is laid and the cover's own are
    taken out; the design's poles are judged, ``NO_POWER`` naming each built machine none
    powers and ``power-split`` each network apart (``cover.check_power``)."""
    o = _opts(args, pole="medium-electric-pole")
    got = ctx.last = stepsmod.cover_power(
        ctx.layouts, ctx.flats, ctx.cat, pole=o["pole"], robust=o.get("robust"),
        seed=o.get("seed"), area=o.get("area"), trim=o.get("trim", True),
        fresh=o.get("fresh") is True, flat=o.get("flat") is True, check=o.get("check") is True,
        surface=ctx.surface, ground=ctx.ground, previous=ctx.previous, blocked=_Blocked(ctx))
    ctx.layouts.update(got.layouts)
    olines, ochecks = _over_stock(ctx, "cover power", "power", _why_poles)
    return got.lines + olines, got.checks + ochecks


def _build_stock(ctx):
    """The stock a cover step counts against: the one this build's stock lines read
    (``buildstock.stock``), else the last saved read; never a game read of its own."""
    from . import material
    got = getattr(ctx, "_fk_stock", False)
    return got if got is not False else material.last_stock(ctx.root)


def _over_stock(ctx, step, kind, why):
    """5.0.23 (exp10 12-09: the robots step laid a sixth roboport on a kit of five, and nothing
    said so): the cover's own entities (``kind``: its covers' owners) counted against the stock
    (``stock.over``), a loud ``over-stock`` check and a line per item past it; never a stop. The
    build's stock lines after the cover say them again with the bill (``buildstock``).
    ``why(ctx, factory, layout, Over)``: what the step laid them for. -> (lines, checks)"""
    from . import stock as stockmod
    st = _build_stock(ctx)
    if st is None:
        return [], []
    lines, checks = [], []
    for factory, lay in ctx.layouts.items():
        owners = {o for o, c in lay.covers.items() if c.kind == kind}
        laid = [e for e in lay.entities.values() if e.owner in owners]
        said = []
        for o in stockmod.over(lay, ctx.cat, st, laid=laid,
                               previous=(ctx.previous or {}).get(factory)):
            text = o.text(step, why(ctx, factory, lay, o))
            lines.append(f"{factory}: {text}")
            checks.append(Check("over-stock", f"{factory} {o.item}", text))
            said.append((o, text))
        if getattr(ctx, "_fk_over", None) is None:
            ctx._fk_over = {}
        ctx._fk_over.setdefault(factory, {})[step] = said
    return lines, checks


def _map_at(ctx, factory, lay, x, y):
    """`` (map X,Y)`` of a cell of ``factory``'s frame, the surface cell it lands on, or '' off
    a surface."""
    p = ctx.surface.places.get(factory) if ctx.surface is not None else None
    if p is None:
        return ""
    mx, my = terrainmod.from_frame((x, y), p, terrainmod.frame_size(p))
    return f" (map {mx},{my})"


def _why_poles(ctx, factory, lay, o):
    return f"{len(o.laid)} of them the cover's own, laid to power what the design built"


def _why_ports(ctx, factory, lay, o):
    """What each roboport the robots step laid is for: the first chest (or ``logistic=`` gate)
    inside its logistic area and outside every other's."""
    from . import robots
    cat = ctx.cat
    r = robots._radius(cat, o.item, "logistic_radius") if cat.has_entity(o.item) else 0
    ports = [e for e in lay.entities.values() if cat.has_entity(e.name)
             and cat.kind(e.name) == "roboport" and not (e.attrs or {}).get("dnp")]
    # reach is worked in doubled whole numbers: an entity's middle (``cells.centre2``) against
    # a roboport's, and a radius twice over
    def mid2(e):
        return cells.centre2(lay.xy(e), cat.size(e.name), lay.dir(e))

    def inside2(c, x2, y2, r2):
        cx2, cy2 = mid2(c)
        return abs(cx2 - x2) <= r2 and abs(cy2 - y2) <= r2
    sq = [(e.key, *mid2(e), 2 * robots._radius(cat, e.name, "logistic_radius")) for e in ports]
    near = robots.served(ctx.surface.places if ctx.surface is not None else {},
                         _infra(ctx) if ctx.surface is not None and not ctx.surface.free else (),
                         ctx.layouts, factory, cat)
    # ``robots.served``: (x, y, radius), a roboport's middle in the factory's frame (a
    # roboport's sides are even, so its middle is a corner of cells: whole numbers)
    sq += [(None, 2 * x, 2 * y, 2 * rr) for x, y, rr in near]
    # the gates the step covered: the circuits are laid after it, so the source says (as there)
    gates = stepsmod._gates(ctx.flats.get(factory), lay, cat,
                            _Blocked(ctx).get(factory, frozenset()))
    chests = sorted((e for e in lay.entities.values() if not (e.attrs or {}).get("dnp")
                     and (e.name in robots.LOGISTIC_CHESTS
                          or (e.attrs.get("logistic") if gates is None else e.key in gates))
                     and not (cat.has_entity(e.name) and cat.kind(e.name) == "roboport")),
                    key=lambda e: fkp.natural_key(e.key))
    out = []
    for key in o.laid:
        e = lay.entities[key]
        mine = [c for c in chests
                if inside2(c, *mid2(e), 2 * r)
                and not any(inside2(c, x2, y2, rr2) for k, x2, y2, rr2 in sq if k != key)]
        if mine:
            c = mine[0]
            cx, cy = lay.xy(c)
            what = "the logistic= gate" if c.name not in robots.LOGISTIC_CHESTS else c.name
            out.append(f"{key} added for {what} {c.key} at {cx},{cy}"
                       f"{_map_at(ctx, factory, lay, cx, cy)} outside every other logistic area"
                       + (f", and {len(mine) - 1} more" if len(mine) > 1 else ""))
        else:
            out.append(f"{key} reaches no chest another roboport misses")
    return "; ".join(out[:3]) + (f"; and {len(out) - 3} more" if len(out) > 3 else "")


def _infra(ctx):
    """The surface .fkp's own entities (shared infrastructure: the kit's roboport, the bridge),
    as last written; [] before the first floorplan."""
    path = os.path.join(ctx.root, f"{ctx.surface.name}.fkp") if ctx.surface is not None else None
    if path is None or not os.path.exists(path):
        return []
    return list(fkp.load(path).entities.values())


def s_cover_robots(ctx, args):
    """Roboports so every logistic chest of a factory is in a logistic area (``fkcore.robots``);
    before ``cover power`` in the script, so the poles power them. A chest the surface's network
    already reaches (the kit's roboport and every roboport joined to it) needs none (1.2). 1.7 (pin
    and patch): the committed roboports stay where they still fit and reach a chest; ``--fresh``
    places them all anew, as before. 3.0 (U5, Rory): no storage chest beside a roboport any more;
    ``--storage`` is ignored with one line. 3.1 (Rory 11-08): the roboports that stand in the
    world never decide where new ones go (2.1.3's chain from the last diff's read is gone); the
    design says, and ``fk robots`` reports what stands against it. 91-stage-cover: roboports
    are laid for DNP chests too, where the full design has them; ``--trim on`` (the default)
    leaves one that only DNP chests need ``dnp=1``, ``--trim off`` builds them all."""
    o = _opts(args, roboport="roboport", storage=None)
    free = ctx.surface is not None and ctx.surface.free
    got = ctx.last = stepsmod.cover_robots(
        ctx.layouts, ctx.flats, ctx.cat, roboport=o["roboport"], storage=o["storage"],
        trim=o.get("trim", True), fresh=o.get("fresh") is True, surface=ctx.surface,
        infra=() if free else _infra(ctx), previous=ctx.previous, blocked=_Blocked(ctx))
    ctx.layouts.update(got.layouts)
    olines, ochecks = _over_stock(ctx, "cover robots", "robots", _why_ports)
    return got.lines + olines, got.checks + ochecks


def s_floorplan(ctx, args):
    sf = ctx.surface
    o = _opts(args)
    infra_path = os.path.join(ctx.root, f"{sf.name}.fkp")
    infra = fkp.load(infra_path) if os.path.exists(infra_path) else None
    got = ctx.last = stepsmod.floorplan(sf, ctx.layouts, ctx.flats, ctx.cat,
                             bridge_power=o.get("bridge_power"), infra=infra, ground=ctx.ground,
                             previous=ctx.previous, blocked=_Blocked(ctx))
    ctx.layouts.update(got.layouts)
    ctx.surface_lay, ctx.composed = got.surface_layout, got.composed
    _write_domains(ctx, got.domains)
    return got.lines, got.checks


def _write_domains(ctx, got):
    """2.1: ``out/power-domains.json``, each power domain's poles where they stand on the surface
    ({"domains": {name: [[x, y], ...]}}: ``steps.Floorplan.domains``), for run stats to split
    power by domain (``fkcore.runstats``); taken away when no factory has domains."""
    path = os.path.join(ctx.root, "out", "power-domains.json")
    if not got:
        if os.path.exists(path):
            os.remove(path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"domains": got}, fh, sort_keys=True)
        fh.write("\n")


def s_report_checks(ctx, args):
    """Connectivity of every net and the invariants, now; then every check line of the run.
    ``--checks a,b``: only those of ``steps.DEFAULT_CHECKS`` (SPEC B10)."""
    o = _opts(args)
    which = tuple(o["checks"].split(",")) if o.get("checks") else stepsmod.DEFAULT_CHECKS
    got = ctx.last = stepsmod.checks(ctx.layouts, ctx.flats, ctx.cat, composed=ctx.composed,
                                     surface=ctx.surface, prior=ctx.checks, which=which,
                                     extra=ctx.check_extra)
    return got.lines, got.checks


def _to_build(ctx):
    """{entity: count} still to build: after a diff its not-placed, ghost and other-entity entities, else
    the whole composed design."""
    need = {}
    if ctx.last_diff is not None:
        for v in ctx.last_diff.verdicts:
            if v.verdict.split()[0] in ("not-placed", "ghost", "other-entity"):
                need[v.name] = need.get(v.name, 0) + 1
        return need, "what the last diff found missing, ghosted or wrong"
    for e in (ctx.composed.entities.values() if ctx.composed is not None else ()):
        if not e.attrs.get("dnp"):                   # 2.0.63: never built
            need[e.name] = need.get(e.name, 0) + 1
    return need, "the whole design (no diff before this step)"


def _to_build_entities(ctx):
    """The composed entities :func:`_to_build` counts: after a diff those it found missing,
    ghosted or wrong (by name and position), else every one the design builds."""
    es = [e for e in ctx.composed.entities.values() if not e.attrs.get("dnp")]
    if ctx.last_diff is None:
        return es
    todo = {(v.name, v.x, v.y) for v in ctx.last_diff.verdicts
            if v.verdict.split()[0] in ("not-placed", "ghost", "other-entity")}
    return [e for e in es if (e.name, e.x, e.y) in todo]  # scan: a composed entity's origin cell


def _bom_live(ctx):
    """report_bom --stock live: what still has to be built against the network's stock, and every
    item and machine recipe against what is researched (short-stock, needs-research). The first V1 run
    (2026-10-20) waited on 295 ghosts the network held nothing for."""
    from . import supply
    r = _link(ctx)
    if r is None:
        return [f"report_bom --stock live: skipped, no game link ({ctx.link_error})"], []
    need, what = _to_build(ctx)
    # a pack with landfill: one landfill under each entity tile on water (the paste lays it)
    if packmod.landfill() and ctx.ground is not None and ctx.composed is not None:
        todo = _to_build_entities(ctx)
        n = len(landfill_tiles(todo, ctx.ground, ctx.cat))
        if n:
            need[packmod.landfill_item()] = need.get(packmod.landfill_item(), 0) + n
    used = sorted({e.attrs["recipe"] for e in (ctx.composed.entities.values() if ctx.composed
                                                else ()) if e.attrs.get("recipe")
                   and ctx.cat.kind(e.name) == "assembling-machine"})
    # the availability families too: this is the read the next (linkless) build's inserter=any,
    # --hand any and --pole any choose from (out/avail.json, beside out/force.json)
    # 3.0: and every entity laid, and every one read before (it stays read): a compiled inside is
    # only reused when none of its entities needs research (compiled.reuse, avail.locked)
    laid = sorted({e.name for e in ctx.composed.entities.values()}) if ctx.composed else []
    before = list(availmod.snapshot().sup.entities) if availmod.snapshot().sup else []
    sup = supply.read(r, _force(ctx), ctx.surface.name,
                      list(dict.fromkeys(list(need) + list(availmod.CANDIDATES) + laid + before)),
                      used)
    availmod.save(ctx.root, sup, "report_bom --stock live")
    lines, checks = supply.bom(need, sup, used)
    # 3.0 (fair play): an inserter set to vectors the force has not researched (Bob's adjustable
    # inserters: the GUI's own limits) waits on that research like an unresearched entity
    for tech, keys in sorted(armsmod.locked(ctx.composed.entities.values() if ctx.composed
                                            else (), armsmod.of(sup)).items()):
        checks.append(Check("needs-research", f"inserter vectors ({tech})",
                            f"{len(keys)} inserter{'s' if len(keys) != 1 else ''} "
                            f"({', '.join(keys[:4])}{' ...' if len(keys) > 4 else ''}) reach "
                            f"further or wider than the force may set: research {tech}"))
    lines = ([lines[0], f"  to build: {what}; {sum(need.values())} entities",
              f"  {supply.research_line(sup.research)}"] + lines[1:])
    # the first lead run (2026-10-21): a paste took up the burner row before the 137 belts its
    # replacement needed were made (23 in stock), and iron stood still until they were
    short = [c.where for c in checks if c.code == "short-stock"]
    running = _machines_taken_up(ctx) if short else []
    if running:
        warn = (f"the paste takes up {len(running)} machine{'s' if len(running) != 1 else ''} "
                f"that stand now while {len(short)} kind{'s' if len(short) != 1 else ''} it lays "
                f"are SHORT ({', '.join(short[:6])}): what they make stops until those are made; "
                "`stop_on short-stock` in the build script holds the paste until the network has them")
        lines.append(f"  {warn}")
        checks.append(Check("taken-up", ctx.surface.name, warn))
    # 2.0.73 (live 10-30): a net laid again pasted 549 belts SHORT, and the robots took the old
    # mains up before the new ones could be built, which stopped the base
    carrying = _carriers_taken_up(ctx) if short else 0
    if carrying and any(s in _CARRIER_KINDS_SHORT for s in short):
        kinds = [s for s in short if s in _CARRIER_KINDS_SHORT]
        warn = (f"the paste takes up {carrying} belts and pipes that carry now while "
                f"{', '.join(kinds)} for their new route are SHORT: those nets stop until the "
                "new route is built; `stop_on short-stock` in the build script holds the paste, "
                "and out/fkp-history/ keeps the layout before this one")
        lines.append(f"  {warn}")
        checks.append(Check("taken-up", ctx.surface.name, warn))
    far = _reach(ctx)
    if far is not None:
        lines += far[0]
        checks.append(far[1])
    return lines, checks


#: how many ghosts out of reach report_bom names one by one
_REACH_SHOWN = 40


def _reach(ctx):
    """``REACH`` (2.1.3): the ghosts the paste lays outside every construction area that stands
    with power, or that its own roboports give it (``robots.paste_reach``): robots never build
    them.
    -> (report lines, Check), or None when every ghost is in reach or the diff read nothing. The
    runs: a cover-robots roboport out of every area stood a ghost with the 47 entities it was to
    cover, and 26 ghosts of a big paste waited out of reach until the player found them."""
    from . import robots
    if ctx.last_diff is None or ctx.roboports is None or ctx.surface.free:
        return None
    rows = [(v.key, v.name, v.x, v.y) for v in ctx.last_diff.verdicts
            if v.verdict.split()[0] in _TO_LAY]
    far = robots.paste_reach(rows, ctx.roboports, ctx.cat)
    if not far:
        return None

    def name(row):
        return f"{(row[0] or row[1]).split(':', 1)[-1]} ({row[1]} {fkp.fmt(row[2])},{fkp.fmt(row[3])})"
    ports = [row for row in far if ctx.cat.kind(row[1]) == "roboport"]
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
    return lines, Check("REACH", ctx.surface.name, msg)


#: the carriers whose shortage leaves a re-laid net cut (inserters stay with their machine)
_CARRIER_KINDS_SHORT = ("transport-belt", "fast-transport-belt", "express-transport-belt",
                        "underground-belt", "fast-underground-belt", "express-underground-belt",
                        "splitter", "fast-splitter", "express-splitter", "pipe",
                        "pipe-to-ground")


def _carriers_taken_up(ctx):
    """How many built belts and pipes the last diff says the paste takes up (the toolkit's own
    dropped from the design, or under a other-entity verdict)."""
    if ctx.last_diff is None:
        return 0
    n = 0
    for v in ctx.last_diff.verdicts:
        head = v.verdict.split()[0]
        if head == "unowned" and not v.ghost and v.name in _CARRIER_KINDS_SHORT:
            n += 1
        elif head == "other-entity":
            n += sum(1 for u in v.under if len(u) > 4 and not u[4]
                     and u[0] in _CARRIER_KINDS_SHORT)
    return n


#: what a paste that takes it up stops (2.0, report_bom's warning)
_MACHINE_KINDS = ("assembling-machine", "furnace", "mining-drill", "lab", "boiler", "generator",
                  "rocket-silo")


def _machines_taken_up(ctx):
    """The built machines the last diff says the paste takes up: a unowned one that is no ghost,
    and what stands built under a other-entity verdict. [name]."""
    if ctx.last_diff is None:
        return []

    def machine(name):
        try:
            return ctx.cat.kind(name) in _MACHINE_KINDS
        except (KeyError, ValueError):
            return False
    out = []
    for v in ctx.last_diff.verdicts:
        head = v.verdict.split()[0]
        if head == "unowned" and not v.ghost and machine(v.name):
            out.append(v.name)
        elif head == "other-entity":
            out += [u[0] for u in v.under if len(u) > 4 and not u[4] and machine(u[0])]
    return out


def s_report_bom(ctx, args):
    o = _opts(args, stock="none")
    if o["stock"] == "live":
        return _bom_live(ctx)
    stock = None
    if o["stock"] != "none":
        with open(os.path.join(ctx.root, o["stock"]), encoding="utf-8") as fh:
            stock = json.load(fh)
    got = ctx.last = stepsmod.report_bom(ctx.layouts, ctx.flats, ctx.cat, composed=ctx.composed,
                                         stock=stock, stock_name=o["stock"])
    return got.lines, got.checks


#: how many earlier copies of each .fkp out/fkp-history keeps
KEEP_PRIOR = 8


def _keep_prior(ctx, path, text):
    """``steps.keep_prior`` into this build's ``out/fkp-history``."""
    stepsmod.keep_prior(path, text, os.path.join(ctx.out, "fkp-history"), keep=KEEP_PRIOR)


def s_write_layout(ctx, args):
    lines = []
    if ctx.surface is not None and ownmod.load(ctx.root, ctx.surface.name) is None:
        # 1.2: the toolkit's own entities start as the .fkp files last written (what was built
        # from them), before this step writes the new ones; each play apply keeps it after that
        record = ownmod.seed(ctx.root, ctx.surface.name, ctx.cat)
        ownmod.save(ctx.root, ctx.surface.name, record)
        lines.append(f"own: {len(record)} entities of the last written .fkp files are the "
                     f"toolkit's own (out/own/{ctx.surface.name}.json)")
    got = ctx.last = stepsmod.write_layout(ctx.layouts, _modules(ctx), ctx.cat, root=ctx.root,
                                surface=ctx.surface, surface_layout=ctx.surface_lay,
                                history=os.path.join(ctx.out, "fkp-history"))
    # 2.0.4: the source these .fkp files were laid from, for the look (layout_source_changes)
    os.makedirs(ctx.out, exist_ok=True)
    with open(os.path.join(ctx.out, _LAID_FILE), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"files": ctx.source}, fh, indent=0, sort_keys=True)
        fh.write("\n")
    # SPEC B3: what fk diff and fk apply need to know of the build that wrote the layout
    with open(os.path.join(ctx.out, LAYOUT_FILE), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"script": os.path.basename(ctx.script), "terrain": ctx.terrain_name,
                   "surface": ctx.surface.name if ctx.surface is not None else None,
                   "files": sorted(os.path.basename(f[0]) for f in got.files)}, fh,
                  indent=0, sort_keys=True)
        fh.write("\n")
    return lines + got.lines, got.checks


def _link(ctx):
    """The game link, opened on first use; None (``ctx.link_error`` says why) without one."""
    if ctx.game_off:
        # SPEC B2: a build reads no game, whatever FK_LINK says and whatever link it was lent
        ctx.link_error = ctx.link_error or "a build reads no game: fk diff and fk apply do"
        return None
    if ctx.link is None and ctx.link_error is None:
        from . import link
        ctx.link, ctx.link_error = link.open_from_env()
    return ctx.link


def _scope(ctx, o):
    """(area, key prefixes) from --area X0,Y0,X1,Y1 and --plot NAME[,NAME]; None, None = all."""
    area = _area(o["area"]) if isinstance(o.get("area"), str) else None
    keys = None
    if isinstance(o.get("plot"), str):
        keys = [f"{ctx.surface.name}:{p}/" for p in o["plot"].split(",")]
        if area is None:
            boxes = [ctx.composed.plots[p].box() for p in o["plot"].split(",")
                     if p in ctx.composed.plots]
            if boxes:
                area = (min(b[0] for b in boxes) - 2, min(b[1] for b in boxes) - 2,
                        max(b[2] for b in boxes) + 2, max(b[3] for b in boxes) + 2)
    return area, keys


def _net_items(ctx):
    if ctx.net_items is not None:
        return ctx.net_items
    return {f"{factory}/{n}": list(net.items) for factory, flat in ctx.flats.items()
            for n, net in flat.nets.items()}


def s_diff(ctx, args):
    o = _opts(args, scope="all", confirm=False, yes=False, over_foreign=False)
    if ctx.composed is None:
        return ["diff: no composed surface yet (floorplan first)"], []
    r = _link(ctx)
    if r is None:
        return [f"diff: skipped, no game link ({ctx.link_error})"], []
    from . import apply as applymod
    area, keys = _scope(ctx, o)
    own = ownmod.load(ctx.root, ctx.surface.name)
    if area is None:
        area = applymod.default_area(ctx.composed, ctx.cat, keys, own)
    if area is None:
        return ["diff: nothing is designed on this surface"], []
    rep = applymod.diff(r, ctx.composed, ctx.cat, area, ctx.surface, _net_items(ctx), own=own,
                        force=_force(ctx), confirm=bool(o["confirm"]),
                        placements=_placements(ctx))
    try:
        _save_hands(ctx, r)            # for the next build's rates and tiers, on the laptop
    except Exception:                  # noqa: BLE001 - they fall back to hand 1, and say so
        pass
    if not ctx.surface.free:
        ctx.roboports = _read_roboports(ctx, r)      # REACH and UNREACHED, this build only
    ghosts = sorted({v.name for v in rep.verdicts if v.verdict == "ghost"})
    if ghosts:
        from . import supply
        supply.mark_ghosts(rep.verdicts, supply.read(r, _force(ctx), ctx.surface.name, ghosts))
    ctx.last_diff = rep
    checks = [Check("diff", ctx.surface.name, f"{k} {n}") for k, n in sorted(rep.counts().items())
              if k != "ok"]
    lines = rep.lines()
    from . import paste as pastemod, sense
    # 68-paste: what the paste will do, a verdict a row (fkcore.paste); a design row something
    # foreign stands on is held (3.1's MISMATCH, Rory 11-12: friction with two ways out), a
    # `foreign` check, and `stop_on foreign` holds the whole build on it
    plan = pastemod.classify(rep, ctx.composed, ctx.cat, own=own, free=ctx.surface.free,
                             over_foreign=bool(o["over_foreign"]))
    ctx.last_plan = plan
    lines.append(plan.line())
    bad = plan.of("refuse")
    if bad:
        lines.append(pastemod.foreign_summary(bad))
        lines += [f"  {pastemod.foreign_line(m)}" for m in bad]
        checks += [Check("foreign", ctx.surface.name, pastemod.foreign_line(m)) for m in bad]
    elif o["over_foreign"]:
        took = pastemod.classify(rep, ctx.composed, ctx.cat, own=own,
                                 free=ctx.surface.free).of("refuse")
        if took:
            lines.append(f"over-foreign: {len(took)} design rows paste over foreign things "
                         "(taken as the toolkit's for this build)")
    # 2.0 (Rory, 2026-10-21): a hand change the build would replace is said before the paste
    hand = sense.hand_edits(rep)
    if hand:
        lines.append(f"hand: {len(hand)} hand edits that the apply would replace, remove or set "
                     "back:")
        lines += [f"  {line}" for line in hand]
        # 3.0 (the retro: builds undid pumps, hand upgrades and filters set in the game): with
        # `stop_on by-hand` the paste waits; `fk build --yes` (diff --yes) is the player's OK for
        # this one build, and adopting the change into the design keeps it
        code = "by-hand-ok" if o["yes"] is True else "by-hand"
        if code == "by-hand":
            lines.append("  keep one: put it in the design (fk adopt, a Literal, a set line); "
                         "paste over them: fk build --yes")
        checks += [Check(code, ctx.surface.name, line) for line in hand]
    turned = _turned(ctx, rep)
    if turned:
        lines.append(f"  {turned.msg}")
        checks.append(turned)
    if not ctx.surface.free:
        far = _unreached(ctx, r, rep)
        if far:
            lines.append(f"  {far.msg}")
            checks.append(far)
    pts = applymod.rip_points(rep)
    if pts and not ctx.surface.free:
        # 1.1: what the apply will take up, and how long the robots need for it (before it starts)
        from . import link
        try:
            load = applymod.rip_load(r, ctx.surface.name, _force(ctx), pts)
        except (ValueError, OSError, link.LinkError) as exc:
            lines.append(f"rip: not estimated ({type(exc).__name__}: {exc})")
        else:
            line, warn = applymod.rip_report(load, applymod.moved(rep))
            lines.append(line)
            if warn:
                checks.append(Check("taken-up", ctx.surface.name, warn))
    return lines, checks


#: the diff's verdicts the paste lays an entity for
_TO_LAY = ("not-placed", "ghost", "other-entity")


def _turned(ctx, rep):
    """A ``re-laid`` check for the belts, undergrounds, splitters, inserters (and pipes-to-ground,
    pumps, drills) that stand, or wait as ghosts, on their design entity's position under its name
    but facing another way or as the other underground end, or None. Their lines stop there. 2.0.5
    (the 2.0 run's south iron array, 2026-10-22): a factory built over another kept the old one's
    belts wherever the names matched, facing the old ways; on uncharted ground the paste turns
    nothing, so every build kept them, and the diff's settings-changed count said so only as a number. The
    apply now orders them out and lays them fresh as designed."""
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
    return Check("re-laid", ctx.surface.name, msg)


def _unreached(ctx, r, rep, batch=80):
    """An ``UNREACHED`` check for what the paste would lay where no powered roboport's
    construction area reaches, or None: robots never build it. 2.0.1 (the first lead run's
    plates worker): the coal site's power bridge ran through ground no powered roboport reached,
    and the relay roboport that would have reached it was powered only through that bridge: its
    poles stood as ghosts for ever. The world line says the same after the paste; this says it
    before."""
    from . import link
    lay = [v for v in rep.verdicts if v.verdict.split()[0] in _TO_LAY]
    if not lay:
        return None
    far = []

    def mid2(v):
        return cells.centre2((v.x, v.y), ctx.cat.size(v.name), v.d)
    try:
        for i in range(0, len(lay), batch):
            part = lay[i:i + batch]
            # the game boundary: the Lua read takes each entity's game position
            at = [ctx.cat.centre_of(v.name, (v.x, v.y), v.d) for v in part]
            got = json.loads(r.lua(link.lua_unreached(ctx.surface.name, _force(ctx),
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
        for v in [v for v in lay if v not in far and ctx.cat.kind(v.name) == "roboport"
                  and mid2(v) not in {(x, y) for x, y, _r in reach}]:
            row = ctx.cat.entity(v.name) if ctx.cat.has_entity(v.name) else {}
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
    return Check("UNREACHED", ctx.surface.name, msg)


def _force(ctx):
    return ctx.surface.force_name


def _placements(ctx):
    """3.1: the registry's records that explain what stands and is not this design's own."""
    return placementsmod.explaining(placementsmod.load(ctx.root, ctx.surface.name), ctx.composed)


def s_apply(ctx, args):
    o = _opts(args, scope="all", confirm=False, over_foreign=False, hold=False,
              relay_hands=False)
    if ctx.composed is None:
        return ["apply: no composed surface yet (floorplan first)"], []
    if ctx.composed.problems:
        return [f"apply: refused, the composed surface has {len(ctx.composed.problems)} invariant "
                "problems"], _invariant_checks(ctx.surface.name, ctx.composed.problems)
    r = _link(ctx)
    if r is None:
        return [f"apply: skipped, no game link ({ctx.link_error})"], []
    from . import apply as applymod
    area, keys = _scope(ctx, o)
    rep = applymod.apply(r, ctx.composed, ctx.cat, area, free=ctx.surface.free,
                         force=ctx.surface.force_name, policy=ctx.surface,
                         keys=keys, net_items=_net_items(ctx),
                         label=f"fk build {os.path.basename(ctx.script)}",
                         seed=ctx.ground is None, own=ownmod.load(ctx.root, ctx.surface.name),
                         confirm=bool(o["confirm"]), placements=_placements(ctx),
                         over_foreign=bool(o["over_foreign"]), hold=bool(o["hold"]),
                         relay_hands=bool(o["relay_hands"]))
    if rep.own is not None:
        ownmod.save(ctx.root, ctx.surface.name, rep.own)
    _save_held(ctx, rep.held_carriers)
    # 4.0.16: the paste says its stock where the build is watched, not only in out/apply.txt
    if rep.stock is not None:
        from . import material
        material.save_stock(ctx.root, rep.stock, "apply")
    for line in rep.stock_lines:
        if ctx.echo is not None:
            ctx.echo(f"apply: {line.strip()}")
    if rep.rows:
        # 3.1: one placement per factory in the paste (fkcore.placements), replaced on a rebuild
        modules = {p.factory: p.module for p in ctx.surface.places.values()}
        placementsmod.put_all(ctx.root, ctx.surface.name, placementsmod.from_apply(
            ctx.composed, rep.rows, ctx.cat, modules, ctx.out, rep.tick,
            f"fk build {os.path.basename(ctx.script)}"))
    from . import paste as pastemod
    checks = [Check("foreign", ctx.surface.name, pastemod.foreign_line(m)) for m in rep.refused]
    checks += [Check("stuck", ctx.surface.name, f"{m.name} at {fkp.fmt(m.x)},{fkp.fmt(m.y)}: "
                                                f"{m.why}") for m in rep.stuck]
    if rep.hand:
        # 2.0: what this build replaced or removed that was placed by hand, for the player (the
        # Claude loop hands out/hand.txt's new lines to the lead the way it hands it chat)
        checks += [Check("by-hand", ctx.surface.name, line) for line in rep.hand]
        _hand_file(ctx, rep.hand)
    if rep.misplaced:
        checks.append(Check("not-where-designed", ctx.surface.name, f"{rep.misplaced} ghosts are not where "
                                                           "the design says"))
    if rep.present < rep.design:
        checks.append(Check("no-position", ctx.surface.name, f"{rep.design - rep.present} of "
                                                          f"{rep.design} designed entities are not "
                                                          "there as ghost or entity"))
    return rep.lines(), checks


def _save_held(ctx, held):
    """68-paste P4 (``apply --hold``): the old carriers left up until the new rows stand, in
    ``out/held/<surface>.json``, for ``fk wait built`` to take up; none: the file goes."""
    path = os.path.join(ctx.root, "out", "held", f"{ctx.surface.name}.json")
    if not held:
        if os.path.exists(path):
            os.remove(path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"surface": ctx.surface.name, "force": ctx.surface.force_name, "free": False,
                   "held": [[n, float(x), float(y)] for n, x, y in held]}, fh)


def _hand_file(ctx, lines):
    """Append a build's hand edits to ``out/hand.txt`` (never rewritten: the loop reads what is
    new since its last look)."""
    import time
    with open(os.path.join(ctx.out, "hand.txt"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# {time.strftime('%Y-%m-%d %H:%M')} fk build ({os.path.basename(ctx.script)}): "
                 f"{len(lines)} hand edits this build replaced, removed or set back\n")
        fh.writelines(f"  {line}\n" for line in lines)


#: what a script may still say for a check renamed in 2.0.52: the old word keeps its meaning, so an
#: upgraded run's script (or a pinned one) stops on the same things it did before
_OLD_STOPS = {"invariant": "malformed", "unrouted": "no-route", "no_sink": "no-destination",
              "unfed": "no-feed", "underfed": "short-feed", "unconsumed": "no-taker",
              "unlimited": "no-limit", "low_stock": "short-stock", "locked": "needs-research",
              "no_robots": "no-robots", "off_ore": "no-ore", "off_water": "no-water",
              "on_terrain": "on-water-or-cliff", "mismatch": "foreign"}


def _stop_code(word):
    """A ``stop_on`` word as the check code it names (case folded, old names mapped)."""
    w = str(word).strip().lower()
    return _OLD_STOPS.get(w, w)


def _stopping(ctx, checks):
    """The checks a ``stop_on`` word names. 2.1.3: a dash and an underscore are one, so
    ``stop_on no-power`` holds the paste on cover power's ``NO_POWER`` as ``stop_on NO_POWER``
    does (2.0.52 named the new checks with dashes; the older ones kept their capitals)."""
    want = {s.replace("_", "-") for s in ctx.stop_on}
    return [c for c in checks if c.code.lower().replace("_", "-") in want]


def s_stop_on(ctx, args):
    # the first lead run (2026-10-21): "stop_on: INVARIANT" as a full build's last line read as
    # the failure behind a nonzero exit, which came from the worker's own shell chain
    codes = ", ".join(sorted(ctx.stop_on))
    return [f"stop_on {codes}: a check of these stops the run; none has stopped it so far"], []


STEPS = {
    "read_surface": s_read_surface, "read_terrain": s_read_terrain, "run_models": s_run_models,
    "elaborate": s_elaborate, "size": s_size, "asks": s_asks, "report_rates": s_report_rates,
    "place": s_place, "judge": s_judge, "ends": s_ends, "seed": s_seed, "unroute": s_unroute, "hold": s_hold,
    "route": s_route, "hands": s_hands, "tier": s_tier,
    "cover_power": s_cover_power, "cover_robots": s_cover_robots, "floorplan": s_floorplan,
    "report_checks": s_report_checks, "report_bom": s_report_bom, "write_layout": s_write_layout,
    "diff": s_diff, "apply": s_apply, "stop_on": s_stop_on,
}
_SOURCE = ("read_surface", "read_terrain", "run_models", "elaborate", "size", "stop_on")
_LAYOUT = ("place", "route", "hands", "tier", "cover_power", "cover_robots")
#: the steps a `later:` section may not hold: they lay out, write or paste
_NOT_LATER = tuple(s for s in _SOURCE if s != "stop_on") + _LAYOUT + (
    "floorplan", "write_layout", "diff", "apply")


def _write_checkpoint(ctx, step, upto):
    """``out/<step>/``: each factory's layout as the step left it, and (2.0.4) ``source.json``:
    the source it was laid from (the files as the run began, and the script's lines ``upto``
    and including the step), so a later run that starts after it can tell it is stale."""
    folder = os.path.join(ctx.out, step)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, _STAMP_FILE), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"line": upto[-1].n, "script": _script_sha(upto), "files": ctx.source}, fh,
                  indent=0, sort_keys=True)
        fh.write("\n")
    for factory, lay in ctx.layouts.items():
        with open(os.path.join(folder, f"{factory}.fkp"), "w", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(fkp.dumps(lay))
    if step == "floorplan" and ctx.surface_lay is not None:
        with open(os.path.join(folder, f"{ctx.surface.name}.fkp"), "w", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(fkp.dumps(ctx.surface_lay))


def _stale_checkpoint(ctx, step, upto):
    """Why ``out/<step>/`` was not laid from the source as it is now (the script's lines ``upto``
    and including the step, the source files as this run began): a list of reasons, [] when it
    was. A checkpoint with no ``source.json`` (an older toolkit's) is stale: nothing says what it
    was laid from."""
    try:
        with open(os.path.join(ctx.out, step, _STAMP_FILE), encoding="utf-8") as fh:
            stamp = json.load(fh)
        files, script, line = dict(stamp["files"]), stamp["script"], stamp["line"]
    except (OSError, ValueError, KeyError, TypeError):
        return ["it does not say what source it was laid from"]
    why = _changed(files, ctx.source)
    if line != upto[-1].n or script != _script_sha(upto):
        why.append(f"{os.path.basename(ctx.script)} changed")
    return why


def _load_checkpoint(ctx, step):
    folder = os.path.join(ctx.out, step)
    for p in _factories(ctx):
        path = os.path.join(folder, f"{p.factory}.fkp")
        if not os.path.exists(path):
            raise FlowError(f"no checkpoint {path}: run the steps before it first")
        ctx.layouts[p.factory] = fkp.load(path)


def with_options(lines, extra):
    """``lines`` with ``extra`` (["STEP OPTS", ...]: ``fk build --with``) added to every line of
    each STEP, for this build only; options given later win (``_opts``). 2.0.62 (the opus run:
    "one build with --fresh, then restore the line"): one build's options without editing the
    script. -> the new lines."""
    add = {}
    for spec in extra or ():
        t = shlex.split(spec)
        if not t:
            continue
        cmd, args = t[0], t[1:]
        if cmd == "cover" and args:
            cmd, args = f"cover_{args[0]}", args[1:]
        if cmd not in STEPS:
            raise FlowError(f"--with {spec!r}: unknown step {t[0]!r}")
        add.setdefault(cmd, []).extend(args)
    missing = sorted(set(add) - {ln.cmd for ln in lines})
    if missing:
        raise FlowError(f"--with: the script has no {', '.join(missing)} step")
    return [Line(ln.n, ln.cmd, ln.args + add[ln.cmd], ln.text + "  " + " ".join(add[ln.cmd]),
                 ln.later) if ln.cmd in add else ln for ln in lines]


def run(script, frm=None, to=None, cat=None, echo=print, link=None, extra=None,
        compiled=None, fresh=False, watch=None, game=True) -> tuple:
    """Run ``script`` (a .fkb path). -> (exit code, Ctx). 0 = ran to the end (or to ``to``), 1 =
    stopped by a stop_on check, 2 = malformed script or source. ``link``: an open game link the
    steps use instead of opening their own (``fkcore.lab``, 2.0.3), and the caller closes.
    ``extra``: options for this build only (``with_options``). ``compiled``: the compiled-module
    store the route step uses when its line names none (``fkcore.lab``: the game folder's).
    ``fresh`` (``fk build --fresh``, Rory 11-11): the build reads nothing of the builds before it
    (the committed .fkp, the last route step's nets, the failure memo, the compiled store), so a
    module is tested as if from a clean slate: the route is path-dependent, and a module that
    routed on top of its own last routes could fail built anew (the bootstrap's Oil2).

    ``watch``: the build's watch (``fkcore.background.Watch``): told before and after every
    step, and a stop it takes ends the build with ``STOPPED`` (3). ``game=False``: the steps
    that read or write a game say they are left to ``fk diff`` and ``fk apply`` (SPEC B2).

    2.1.19: the whole build reads the source as it began (``fkcore.snapshot``). A file edited
    while it runs is left for the next build, and the build says which ones were."""
    # 5.0: the process's availability snapshot is the caller's again when the build returns
    # (``_run`` reads this root's out/avail.json into it): left standing, a later bare
    # ``route_layout`` or ``expand`` in this process sized and chose its hands by this build's game
    # The notes are not put back: the build drains them into its report, and a list put back
    # here said the same lines again in every later build's report.
    saved_avail = availmod._snapshot
    with snapshot.held() as snap:
        try:
            return _run(script, frm, to, cat, echo, link, extra, compiled, fresh, watch, game)
        finally:
            availmod._snapshot = saved_avail
            moved = snapshot.changed(snap)
            if moved:
                names = ", ".join(os.path.relpath(p, os.path.dirname(os.path.abspath(script)))
                                  for p in moved)
                echo(f"changed while this build ran: {names}. It was laid from them as the "
                     "build began; build again to lay the new source")


def _run(script, frm, to, cat, echo, link, extra, compiled=None, fresh=False, watch=None,
         game=True):
    root = os.path.dirname(os.path.abspath(script))
    with open(script, encoding="utf-8") as fh:
        lines = with_options(parse(fh.read(), script), extra)
    ctx = Ctx(root, script, cat or Catalog.load(), os.path.join(root, "out"))
    ctx.compiled = compiled
    ctx.fresh = bool(fresh)
    ctx.echo = echo
    ctx.watch, ctx.game_off = watch, not game
    availmod.use(root)          # what the game can build, as the host last read it (out/avail.json)
    if link is not None:
        ctx.link, ctx.link_lent = link, True
    ctx.steps = [ln.cmd for ln in lines]
    for ln in lines:
        if ln.cmd == "stop_on":
            ctx.stop_on |= {_stop_code(a) for a in ln.args}
    names = [ln.cmd for ln in lines]
    first = _at(names, frm) if frm else 0
    last = _at(names, to) if to else len(lines) - 1
    if ctx.fresh and first > 0:
        raise FlowError("fk build --fresh lays everything anew: it takes no --from but the first "
                        "step")
    os.makedirs(ctx.out, exist_ok=True)
    # the source as the run begins, before any step reads it: a file edited while the run goes
    # on makes its checkpoints stale, never the other way round
    ctx.source = _source_files(root)
    for ln in lines[:first]:
        if ln.cmd in _SOURCE:
            STEPS[ln.cmd](ctx, ln.args)
    before = [k for k, ln in enumerate(lines[:first]) if ln.cmd in _LAYOUT]
    notes = []
    if before:
        k = before[-1]
        why = _stale_checkpoint(ctx, lines[k].cmd, lines[:k + 1])
        if not why:
            _load_checkpoint(ctx, lines[k].cmd)
        else:
            # 2.0.4 (the second lead run, 2026-10-22): a recipe changed in red.fk, the build
            # resumed on checkpoints laid from the old source, and the paste laid the old
            # recipe. A stale checkpoint is laid out again from the source, never taken
            notes.append(f"out/{lines[k].cmd} was laid from other source ({'; '.join(why)}): the "
                         f"layout steps before {lines[first].cmd} ran again on the source as it is")
            echo(notes[-1])
            for j, ln in enumerate(lines[:first]):
                if ln.cmd not in _LAYOUT and ln.cmd != "floorplan":
                    continue
                _report, checks = STEPS[ln.cmd](ctx, ln.args)
                ctx.checks += [(ln.cmd, c) for c in checks]
                _write_checkpoint(ctx, ln.cmd, lines[:j + 1])
                stops = _stopping(ctx, checks)
                if stops:
                    echo(f"stopped at line {ln.n} ({ln.cmd}), laid out again: {len(stops)} "
                         f"{stops[0].code} line(s), first: {stops[0]}")
                    _close(ctx)
                    return 1, ctx
    plans = [k for k, ln in enumerate(lines[:first]) if ln.cmd == "floorplan"]
    if plans and ctx.layouts and not notes:
        STEPS["floorplan"](ctx, lines[plans[-1]].args)
    width = len(lines)
    written = set()
    # 2.1.26: each step's time, in out/timings.txt and on its summary line when it is slow (the
    # 20261030-2352 run's dry builds ran 20+ min, and nothing said where the time went)
    timings = open(os.path.join(ctx.out, "timings.txt"), "w", encoding="utf-8", newline="\n")
    try:
        return _steps(ctx, script, lines, first, last, width, written, notes, timings)
    finally:
        timings.close()


#: the exit code of a build stopped on request (``StopRequest``): 0 ran, 1 a stop_on finding, 2 a
#: malformed script or source
STOPPED = 3

#: a step this slow (s) says its time on its summary line
SLOW_STEP = 10.0


def _stock_say(ctx, fn):
    """4.0.16 (fkcore.buildstock): the build's stock and material lines, echoed; a report only,
    so a failure is one line and the build goes on."""
    from . import buildstock
    try:
        got = getattr(buildstock, fn)(ctx)
    except Exception as exc:                 # noqa: BLE001 - a report, never a stop
        got = [f"stock: not said ({type(exc).__name__}: {exc})"]
    for line in got:
        ctx.echo(line)


def _stock_points(lines, first, last):
    """(the route step before which the build says its stock, the last layout step after which it
    says it exactly): indices, or None."""
    pre = next((k for k in range(first, last + 1) if lines[k].cmd == "route"
                and not lines[k].later and not any(str(a).startswith("--try")
                                                   or str(a).startswith("--compile")
                                                   for a in lines[k].args)), None)
    lay = [k for k in range(first, last + 1) if lines[k].cmd in _LAYOUT and not lines[k].later]
    return pre, (lay[-1] if pre is not None and lay else None)


def _one(ctx, script, ln, upto, label, written, timings, began, notes=(), where=None):
    """One step of a build, run: timed, its report written to ``out/<step>.txt`` (added to the
    file when the script ran the step before), its findings kept, its checkpoint written, its
    summary line said. ``upto``: the script's lines up to and including this one. ``label``:
    what stands in the summary's brackets. ``where``: how the report's first line names the
    step's place (a script line by default). -> (the step's findings, the ones that stop the
    build). Shared by ``_steps`` and ``fkcore.script``."""
    if ctx.watch is not None:
        ctx.watch.before(ln, label)             # a stop asked for is taken here: StopRequest
    t0 = time.monotonic()
    if ctx.game_off and game_line(ln):
        report, checks = [_left_to_game(ln)], []
    elif ln.later:
        try:
            report, checks = STEPS[ln.cmd](ctx, ln.args)
        except FlowError:
            raise                         # a malformed line is still the script's error
        except Exception as exc:      # noqa: BLE001 - off the critical path: it reports
            report, checks = [f"failed (a later step; the build goes on): "
                              f"{type(exc).__name__}: {exc}"], []
    else:
        pre = source_words(ctx) if ln.cmd == "route" else ([], [])
        try:
            report, checks = STEPS[ln.cmd](ctx, ln.args)
        except ValueError as exc:
            # an out/frames.json or out/territories.json from before first and last cells
            # (hull._read_form): a finding that stops the build, in the file's own words
            old = _OLD_FORM.search(str(exc))
            if old is None:
                raise
            report, checks = [f"stopped: {exc}"], [Check("malformed", f"out/{old.group(1)}",
                                                          str(exc))]
        report, checks = report + pre[0], checks + pre[1]
    took = time.monotonic() - t0
    timings.write(f"{ln.cmd:<14} line {ln.n:>3}  {took:8.1f} s  (at {t0 - began:7.1f} s)\n")
    timings.flush()
    report = report + availmod.drain()      # what inserter=any / --hand any / --pole any chose
    report = report + list(notes)
    ctx.checks += [(ln.cmd, c) for c in checks]
    where = where or f"line {ln.n} of {os.path.basename(script)}"
    text = [f"# {ln.text}   ({where})"] + report
    if checks:
        text += ["", "checks:"] + [f"  {c}" for c in checks]
    # a step the script runs again adds its report to the same file, after the first's
    with open(os.path.join(ctx.out, f"{ln.cmd}.txt"), "a" if ln.cmd in written else "w",
              encoding="utf-8", newline="\n") as fh:
        fh.write(("\n" if ln.cmd in written else "") + "\n".join(text) + "\n")
    written.add(ln.cmd)
    if ln.cmd in _LAYOUT or ln.cmd == "floorplan":
        _write_checkpoint(ctx, ln.cmd, upto)
    stops = [] if ln.later else _stopping(ctx, checks)
    head = report[0] if report else ""
    dead = sum(1 for c in ([c for _s, c in ctx.checks] if ln.cmd == "report_checks"
                           else checks) if c.code == "logistic-out-of-range")
    summary = (f"[{label}] {ln.text:<44} {head[:70]}"
               + (f"  ({len(checks)} check lines)" if checks else "")
               + (f"  !! LOGISTIC OUT OF RANGE: {dead} never fire" if dead else "")
               + (f"  [{took:.0f} s]" if took >= SLOW_STEP else ""))
    ctx.log.append(summary)
    ctx.echo(summary)
    if ctx.watch is not None:
        ctx.watch.after(ln, label, summary, took)
    return checks, stops


#: the file a ValueError of ``hull._read_form`` names: an out/ file written before boxes and
#: runs were first and last cells
_OLD_FORM = re.compile(r"((?:frames|territories)\.json): its boxes and runs leave their last "
                       r"column and row out")


class StopRequest(BaseException):
    """A stop asked for from outside (``fk build --stop``), taken between two steps or between
    two nets of the route step. Not an ``Exception``: no step's own handler takes it."""


#: SPEC B2, B3: the steps that read or write a game. ``fk diff`` and ``fk apply`` run them
GAME_STEPS = ("diff", "apply")


def game_line(ln):
    """Whether a script line reads or writes a game: ``diff``, ``apply`` and the live
    ``report_bom`` (``--stock live``)."""
    return ln.cmd in GAME_STEPS or (ln.cmd == "report_bom"
                                    and _opts(ln.args, stock="none")["stock"] == "live")


def _left_to_game(ln):
    cmd = "apply" if ln.cmd == "apply" else "diff"
    return (f"{ln.text.split()[0]}: not part of the build (it reads no game and writes none); "
            f"fk {cmd} runs it on the written layout")


def stop_requested(ctx, script, ln, rest, written, why):
    """A stop request taken at ``ln``: said; ``ln`` (when it wrote no report) and the steps of
    ``rest`` say they did not run."""
    said = f"stopped on request at line {ln.n} ({ln.cmd}): {why}"
    ctx.echo(said)
    for later in [ln] + list(rest):
        if later.cmd in written:
            continue
        with open(os.path.join(ctx.out, f"{later.cmd}.txt"), "w", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(f"# {later.text}   (line {later.n} of {os.path.basename(script)})\n"
                     f"not run: the build {said}\n")
        written.add(later.cmd)


def _stopped(ctx, script, ln, stops, rest, written):
    """The build stops at ``ln``: said, with every hand edit a held paste names; the steps of
    ``rest`` (the ones the run would have reached) say they did not run."""
    echo = ctx.echo
    why = (f"stopped at line {ln.n} ({ln.cmd}): {len(stops)} {stops[0].code} "
           f"line(s), first: {stops[0]}")
    echo(why)
    # 3.0: a held paste over hand edits names every one (the player says yes to a list)
    hand = [c for c in stops if c.code == "by-hand"]
    for c in hand[:30]:
        echo(f"  by-hand: {c.msg}")
    if hand:
        echo(("  ... and more in out/diff.txt; " if len(hand) > 30 else "  ")
             + "keep one: put it in the design; paste over them: fk build --yes")
    # the steps this run would have reached say so, instead of keeping an earlier run's
    # report (the first lead run's mall2 designer read stale report_checks and route
    # lines after a build stopped at elaborate, 2026-10-21)
    for later in rest:
        if later.cmd in written:
            continue
        with open(os.path.join(ctx.out, f"{later.cmd}.txt"), "w", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(f"# {later.text}   (line {later.n} of {os.path.basename(script)})\n"
                     f"not run: the build {why}\n")
        written.add(later.cmd)


def _steps(ctx, script, lines, first, last, width, written, notes, timings):
    began = time.monotonic()
    pre, post = _stock_points(lines, first, last)
    for i in range(first, last + 1):
        ln = lines[i]
        if i == pre and ctx.layouts:
            _stock_say(ctx, "before_route")
        try:
            _checks, stops = _one(ctx, script, ln, lines[:i + 1], f"{i + 1:>2}/{width}", written,
                                  timings, began, notes if i == first else ())
        except StopRequest as exc:
            stop_requested(ctx, script, ln, lines[i + 1:last + 1], written, str(exc))
            _close(ctx)
            return STOPPED, ctx
        if i == post and ctx.layouts and not stops:
            _stock_say(ctx, "after_cover")
        if stops:
            _stopped(ctx, script, ln, stops, lines[i + 1:last + 1], written)
            _close(ctx)
            return 1, ctx
    _close(ctx)
    return 0, ctx


def _at(names, spec):
    """The index of the step ``spec`` names: ``route``, or ``report_rates:2`` for the second
    report_rates of the script."""
    name, _, k = spec.partition(":")
    where = [i for i, n in enumerate(names) if n == name]
    try:
        k = int(k or 1)
        if k < 1:
            raise ValueError(k)
        return where[k - 1]
    except (ValueError, IndexError):
        raise FlowError(f"--from/--to must name a step of the script, NAME or NAME:K for its K-th "
                        f"time ({spec!r}): {', '.join(names)}") from None


def _close(ctx):
    if ctx.link is not None and not ctx.link_lent:
        ctx.link.close()
        ctx.link = None
