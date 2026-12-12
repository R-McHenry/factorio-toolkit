"""fkcore.script: a build as a Python script (SPEC part 10).

A build script is a function that takes a ``Build`` and calls its steps in order::

    from fkcore import script, steps

    def build(b):
        b.read_surface("nauvis")
        b.read_terrain("map")
        b.elaborate()
        b.place()
        b.route(only="stale", hand="any")
        b.cover_power(pole="any")
        b.floorplan()
        b.checks()
        b.judge()
        b.write_layout()

    code, b = script.run(build, "game", force=steps.Force(hand=3, bulk_hand=4))

``fkcore/default_build.py`` is the build ``fk build`` runs, written this way. ``calls`` reads a
``.fkb`` file (``fkcore.fkb``) into the same calls, ``run_fkb`` runs them, and ``to_python``
writes them out as a script to copy and change. ``build`` is the command ``fk build``: it
runs either kind of script and returns a ``BuildRun``.

**What a Build is.** The build's named values and its runner. The values are the ones the
steps of ``fkcore.steps`` take and return: ``b.surface``, ``b.ground``, ``b.flats``,
``b.previous``, ``b.layouts``, ``b.composed``, ``b.surface_layout``, ``b.tables`` (the ask
tables), ``b.judged`` and ``b.verdict``, ``b.found`` ([(step, finding)]) and ``b.findings``.
A step method gathers its inputs from them, calls the step's function, keeps what it
returned, writes the report (``out/<step>.txt``) and says the summary line; it returns the
step's result (``Netlist``, ``Placement``, ``Laid``, ...). ``b.route`` is
``fkcore.routestep``'s route step and returns the layouts as routed.

**Options** are keywords: ``b.route(only="stale", retry_failed="changed")`` is the ``.fkb``
line ``route --only stale --retry-failed changed``; ``True`` is a bare flag, a list is joined
with commas, and words that take no flag are positional (``b.hands("minimize")``).

**The force** (an input, not a game a step reads). ``Build(force=steps.Force(...))`` gives the
hands the route, hands, tier and rates steps use. Left out, they are the ones ``fk diff``
saved in ``out/force.json`` (``read_force``), else hands of 1.

**Checks are calls the script chooses** (B10). ``b.checks(which=..., extra=...)`` runs the named
checks of ``steps.DEFAULT_CHECKS`` (all of them by default) and the script's own; ``b.find(code,
where, msg)`` adds a finding of the script's, which the next ``b.checks`` reports with the rest.

**Candidates** (B13). A step's result is a value. A script may call ``fkcore.steps`` itself on
``b.flats`` and ``b.layouts`` as often as it likes, compare what comes back, and put the one it
chose in place with ``b.take(layouts=...)``. The placing tools work the same way: ``power.poles``
and ``robots.ports`` return what a layout needs (``layout.with_(result)`` takes it in), ``stock``
weighs their bill, ``b.say`` reports and ``b.stop(reason)`` ends the build
(``agent/docs/examples/build-power.py``).

**Saved steps** (B17, U3). Each step's result is saved as the step returns, keyed by the
content of its inputs (``fkcore.stepstore``); a build run again takes every step whose inputs
are as they were and runs from the first one that differs. A step taken says so on its
summary line. ``resume=False`` saves nothing and takes nothing. The steps that talk to a game
are never saved, and nothing after one is.

**Patches** (B14, B15, S7). ``b.after("route", fn, module="main/belts", at=(0, 2),
kind="inserter")`` registers script code that runs after that step on every build, on the one
piece standing at that place of that module. It gets a ``Piece`` and may re-set or replace the
entity. No piece there, or another kind: a ``patch`` finding by the patch's name, on every
build. The row it set is marked ``patch=<name>`` in the ``.fkp``.

**Stopping** (J6). A finding stops a build only when its code is one of the build's stop
codes: ``malformed`` always (source that does not parse or elaborate, a layout the writer
refuses), and the ones the script names (``stop_on=``). ``Stopped`` is raised out of the
step, ``run`` catches it and returns 1. A stop asked for from outside (``fk build --stop``,
B6) is taken between two steps or between two nets of the route step, and ``run`` returns 3.

**The verdict** (J5). Every build ends with one verdict line. A script that never calls
``judge`` has it run when the script ends; the build's last line is the last judge's verdict.

**The game** (B2, B3). A build reads source files and writes layouts. ``fk diff LAYOUT`` and
``fk apply LAYOUT`` (``fkcore.togame``) are the commands that read and write a game, on the
layout the build wrote. ``b.diff`` and ``b.apply`` are here for a ``.fkb`` that lists them:
they say they are left to those commands unless the build was made with ``game=True``.
"""
from __future__ import annotations

import copyreg
import dataclasses
import hashlib
import json
import os
import pickle
import re
import time

from . import avail as availmod
from . import cells
from . import route as routemod
from . import settingwords as wordsmod
from . import design, fkb, fkp, rates, routestep, snapshot, stepstore, togame
from . import own as ownmod
from . import steps as stepsmod
from . import surface as surfacemod
from . import terrain as terrainmod
from . import transform
from .catalog import Catalog
from .elaborate import Check
from .steps import StepError

__all__ = ["Build", "Stopped", "StopRequest", "run", "run_fkb", "calls",
           "to_python", "read_force", "layout_source_changes", "Call",
           "Target", "Patch", "Piece", "PATCH_ATTR", "PATCH_AFTER", "STOPPED", "SAVED"]


def _piece_args(p):
    """How a saved step's state stores an entity's piece: made again from its numbers, read in
    its own node (a ``transform`` value is immutable, so pickle's default, setting its fields one
    by one, can't rebuild it)."""
    x, y = p.xy(p.node)
    return transform.Piece, (x, y, p.dir(p.node), p.node)


copyreg.pickle(transform.Piece, _piece_args)

#: the steps whose result is saved (B17): the ones that read no game
SAVED = ("read_surface", "read_terrain", "run_models", "elaborate", "size", "asks", "judge",
         "ends",
         "report_rates",
         "place", "route", "hands", "tier", "cover_power", "cover_robots", "cover_beacons",
         "floorplan",
         "report_checks", "write_layout", "stop_on")
#: the build's values a saved step holds: what the steps before left for the ones after
_STATE = ("surface", "flats", "layouts", "previous", "surface_lay", "composed", "terrain",
          "ground", "log", "found", "last", "hand_requested", "allow_caps", "net_settings",
          "rates_runs", "tables", "judged", "verdict", "ends_found", "sized", "models",
          "renames", "terrain_name", "tier_allow")
#: the designer's words (SPEC S4, S5): they write net files, so they run on every build and a
#: saved step never stands in for one; the route step's key reads the files they wrote
DESIGNER = ("seed", "unroute", "hold")
#: a setting of the build that runs on every build, like a designer's word: ``unread`` (what
#: ``any`` takes with no stock read) sets the process's picks, which a saved step does not
ALWAYS = DESIGNER + ("unread",)
#: the steps that may re-set a row under its key: a designer's row (``patch=``) is put back
GUARDED = ("hands", "tier", "cover_power", "cover_robots", "cover_beacons")
_TEXT = {"cover_power": "cover power", "cover_robots": "cover robots",
         "cover_beacons": "cover beacons"}

#: the exit code of a build stopped on request (``StopRequest``): 0 ran, 1 a stop code's
#: finding, 2 a malformed script or source
STOPPED = 3
#: a step this slow (s) says its time on its summary line
SLOW_STEP = 10.0
#: in out/: the source ``write_layout``'s ``.fkp`` files came from
_LAID_FILE = "layout-source.json"
#: the source files of a game codebase (beside the build script): what a layout is laid from
_SOURCE_EXT = (".fk", ".surface", ".json", ".model.py")
_FORCE_FILE = togame.FORCE_FILE


class Stopped(Exception):
    """A finding of a stop code ended the build."""


class StopRequest(BaseException):
    """A stop asked for from outside (``fk build --stop``), taken between two steps or between
    two nets of the route step. Not an ``Exception``: no step's own handler takes it."""


#: the ``.fkp`` row attribute of a piece a patch set: its value is the patch's name
PATCH_ATTR = routestep.PATCH_ATTR
#: the steps a patch may follow: the ones that leave layouts (a patch changes a layout's row)
PATCH_AFTER = ("place", "route", "hands", "tier", "cover_power", "cover_robots",
               "cover_beacons")


@dataclasses.dataclass(frozen=True)
class Target:
    """What a patch changes (SPEC B14): one piece, named by where it stands in its module and
    the kind expected there.

    ``module``: ``<factory>`` or ``<factory>/<instance path>`` (``main/belts``). ``at``: (dx,
    dy), the piece's origin cell as its ``.fkp`` row gives it, less the module's origin (the
    instance's ``at`` in the factory's layout; a factory's is 0, 0), in the factory's axes: the target moves with the module, and a module turned is another target.
    ``kind``: the catalog kind expected (``inserter``, ``transport-belt``, ``splitter``), or an
    entity's name."""
    module: str
    at: tuple
    kind: str


@dataclasses.dataclass
class Patch:
    """A patch as registered (``Build.after``) and what its last run found. ``found``: None
    before its step ran, True when it was applied, False when it was not; ``finding``: the
    ``patch`` finding of a run that was not applied; ``key``: the row it set."""
    name: str
    step: str
    fn: object
    target: Target
    found: bool | None = None
    finding: object = None
    key: str | None = None


class Piece:
    """What a patch's function is given: the piece at its target and the step's data.

    ``entity``: the row (an ``fkp.Entity``; a copy, the layout is changed only through this
    object). ``factory``, ``layout``: where it stands (the layout as the step left it).
    ``origin``: the module's origin there. ``step``, ``result``: the step the patch follows and
    what it returned (``Build.step``'s value: for ``route`` the layouts). ``build``: the Build.
    ``set`` re-sets attributes of the piece; ``replace`` puts another entity on its cell. The
    function may also return an ``fkp.Entity`` of ``layout`` (``layout.entity(...)``) to stand
    in its place (same key)."""

    def __init__(self, build, patch, step, result, factory, layout, entity, origin):
        self.build, self.patch, self.step, self.result = build, patch, step, result
        self.factory, self.layout, self.entity, self.origin = factory, layout, entity, origin

    def set(self, **attrs):
        """Re-set row attributes (``recipe=``, ``filter=``, ...); None takes one away."""
        for k, v in attrs.items():
            if v is None:
                self.entity.attrs.pop(k, None)
            else:
                self.entity.attrs[k] = v
        return self.entity

    def replace(self, name=None, dir=None, **attrs):          # noqa: A002 - the row's word
        """Another entity on the piece's cell: its ``name`` and direction (``dir``, 0 to 12 as
        the layout has it), attributes as ``set``. The key and the origin cell stay."""
        if name is not None:
            self.entity.name = name
        if dir is not None:
            x, y = self.layout.xy(self.entity)
            self.entity.piece = self.layout.node.piece(x, y, dir)
        return self.set(**attrs)


@dataclasses.dataclass(frozen=True)
class Call:
    """One step of a script: the ``Build`` method, its words and options, and (from a ``.fkb``)
    the line it was: its number, its text, whether it stood after ``later:``."""
    step: str
    words: tuple = ()
    options: tuple = ()          # ((name, value), ...) in the order written
    later: bool = False
    line: int = 0
    text: str = ""

    def args(self):
        return _args(self.words, dict(self.options))


def _args(words, options):
    """The ``.fkb`` words of a call: the positional ones, then ``--name value`` for each
    option."""
    out = [str(w) for w in words]
    for name, value in options.items():
        if value is None or value is False:
            continue
        out.append("--" + name.replace("_", "-"))
        if value is True:
            continue
        out.append(",".join(str(v) for v in value) if isinstance(value, (list, tuple))
                   else str(value))
    return out


def _saved_force(root):
    """(``steps.Force``, the saved record or None) of ``<root>/out/force.json``."""
    try:
        with open(os.path.join(root, "out", _FORCE_FILE), encoding="utf-8") as fh:
            saved = json.load(fh)
        hand, bulk = int(saved["hand"]), int(saved["bulk_hand"])
    except (OSError, ValueError, KeyError, TypeError):
        return stepsmod.Force(note=f"inserter hands 1 (no out/{_FORCE_FILE}: no diff has saved "
                                   "the force's yet; --hand N sets them)"), None
    # `fk sim play` writes it too, where the plan pastes this build's layout
    when = (f"in the plan's sim at tick {saved['tick']}" if saved.get("from") == "fk sim play"
            and "tick" in saved else "at the last diff")
    return stepsmod.Force(hand, bulk, note=(
        f"inserter hands {hand}, bulk {bulk} (force {saved.get('force', '?')}'s research "
        f"{when}, out/{_FORCE_FILE})")), saved


def read_force(root):
    """The force's hands as the last ``fk diff`` (or ``fk sim play``) saved them in
    ``<root>/out/force.json``, or ``Force()`` (hands of 1) with none saved: what a build
    uses when its script gives no ``force=``."""
    return _saved_force(root)[0]


class Build:
    """One build of the game folder ``root`` (the module's docstring). Use it as a context
    manager, or through ``run``.

    ``name``: what the reports call the script. ``force``: a ``steps.Force``, or None for the
    saved one (``read_force``). ``stop_on``: the finding codes that end the build
    (``malformed`` always). ``sized``: whether the script has a size step (``elaborate`` then
    reads the counts the last build sized). ``fresh``: nothing of the builds before is read.
    ``resume``: save each step and take the saved ones (B17); on unless given False.
    ``watch``: the build's watch (``fkcore.background.Watch``): told before and after every
    step; a stop it takes ends the build with ``STOPPED``. ``game``: False (B2, B3): ``diff``,
    ``apply`` and the live ``report_bom`` say they are left to ``fk diff`` and ``fk apply``;
    True runs them inside the build, over ``link`` or the environment's game link. ``plan``:
    the script's lines when they are known ahead (a ``.fkb``): the reports then count the
    steps and name the lines as ``fk build`` does. ``compiled``: the compile store the route
    step uses when its line names none.

    **The values.** ``root``, ``out``, ``script``, ``cat``: the game folder, its ``out``, the
    script's path and the catalog. ``surface``: the surface file. ``ground``, ``terrain``,
    ``terrain_name``: the terrain read, its blocked tiles, its file's name. ``flats``:
    {factory: netlist}. ``previous``: {factory: the committed layout}. ``layouts``: {factory:
    the layout as the steps left it}. ``surface_lay`` (``surface_layout``), ``composed``: the
    floorplan's. ``sized``: the size step's ``Sizing``. ``tables``: {factory: AskTable}.
    ``judged``: {factory: Judged}; ``verdict``: the build's ``Verdict``. ``ends_found``:
    {factory: Ends}. ``net_settings``: {factory: {scope: NetSettings}} the route step routed
    under. ``renames``: {factory: {old path: new path}}. ``found``: [(step, finding)] of
    every step run; ``findings``: the findings alone. ``log``: one summary line a step.
    ``last``: the last step's result. ``stops``: the stop codes. ``code``: the exit code.
    ``lines``: the ``fkb.Line`` of every step run. ``taken``: the steps taken from the store.
    ``patches``: every ``Patch`` registered. ``created``: what ``add`` added. ``kept``: the
    designer's rows a step re-set and the build put back."""

    def __init__(self, root, *, name="build.py", cat=None, echo=print, force=None, stop_on=(),
                 sized=True, fresh=False, resume=True, link=None, compiled=None, plan=None,
                 script=None, watch=None, game=False):
        self.root = root = os.path.abspath(root)
        self.out = os.path.join(root, "out")
        self.name = name
        self.script = script or os.path.join(root, name)
        self.cat = cat or Catalog.load()
        self.echo = echo
        self.plan = list(plan) if plan is not None else None
        self.upto = None             # how many of the plan's lines this build runs (None: all)
        self.compiled, self.fresh, self.watch, self.game = compiled, bool(fresh), watch, bool(game)
        self.plan_steps = [ln.cmd for ln in self.plan] if self.plan is not None else (
            ["size"] if sized else [])
        self.stops = {"malformed"} | {fkb.stop_code(c) for c in stop_on}
        self.force = force
        # -- what the steps read and leave
        self.surface = None
        self.flats, self.layouts, self.previous = {}, {}, {}
        self.surface_lay = self.composed = None
        self.terrain, self.ground, self.terrain_name = set(), None, None
        self.log, self.found = [], []
        self.last = None
        self.check_extra = ()        # a script's own findings for the next checks step
        self.hand_requested = None   # the route step's --hand, as written
        self.allow_caps = {}         # {"tier" | "hands": the --allow list that leaves a rung out}
        self.tier_allow = None       # the belt tiers the last tier step allowed (route --ug any)
        self.net_settings = {}
        self.rates_runs = 0
        self.tables, self.judged, self.ends_found = {}, {}, {}
        self.verdict = None
        self.sized = None
        self.source = {}             # {source file: sha1} as the build began
        self.models = {}             # factory -> (flat, its rates.solve), solved once
        self.renames = {}
        self.avail = None            # what robots can build (out/avail.json), read as it opens
        # -- the runner's own
        self.code = 0
        self.lines = []              # the fkb.Line of every step run so far
        self.written = set()
        self.taken = []              # the steps taken from the store this run
        self.patches = []            # every Patch registered (``after``), in order
        self.created = {}            # factory -> {"insts": {name: by}, "nets": {name: by}} (add)
        self.kept = []               # (step, factory, key): a designer's row a step reset
        self._own = []               # the script's findings the next checks reports
        self._began = time.monotonic()
        self._timings = self._held = self._avail = None
        self._force = self._force_file = None
        self._judges = 0             # judge steps run or taken
        self._ends = False           # the step just run ends the build (route --compile)
        self.stock_read = False      # the stock the build's stock lines read (False: not yet)
        self.stock_over = {}         # {factory: {step: what a cover step said of the stock}}
        self.stock_estimate = {}     # {factory: the carriers' estimate said before the route}
        self.keep_out_lines = {}     # {factory: lines of the source's keep-out the route says}
        self._link = link
        self._game = None            # the togame.Game of a build made with game=True
        self._store = stepstore.Store(root) if resume else None
        self._key = None

    # -- the build's values -------------------------------------------------------------------
    surface_layout = property(lambda self: self.surface_lay)
    findings = property(lambda self: [c for _step, c in self.found])
    last_diff = property(lambda self: self._game.last_diff if self._game else None)
    last_plan = property(lambda self: self._game.last_plan if self._game else None)

    @property
    def modules(self):
        return stepsmod.modules_of(self.surface, self.root)

    def model(self, factory):
        """The nominal rate model of ``flats[factory]``, solved once per netlist."""
        flat = self.flats[factory]
        got = self.models.get(factory)
        if got is None or got[0] is not flat:
            got = self.models[factory] = (flat, rates.solve(flat))
        return got[1]

    def force_now(self):
        """The force's hands this build uses (``steps.Force``): the script's ``force=``, else
        the ones saved in ``out/force.json``, else hands of 1. Read once a build."""
        if self._force is None:
            if self.force is not None:
                self._force = self.force
            else:
                self._force, self._force_file = _saved_force(self.root)
        return self._force

    # -- open and close -----------------------------------------------------------------------
    def __enter__(self):
        self._avail = availmod.state()
        self._held = snapshot.held()
        self._snap = self._held.__enter__()
        self.avail = availmod.use(self.root)
        _pre_unread(self.plan)              # a .fkb's unread line holds from its first step
        os.makedirs(self.out, exist_ok=True)
        self.source = _source_files(self.root)
        self._timings = open(os.path.join(self.out, "timings.txt"), "w", encoding="utf-8",
                             newline="\n")
        if self._store is not None:
            parts = stepstore.base_parts(self.root, fresh=self.fresh, force=self.force,
                                         stop_on=self.stops, compiled=self.compiled)
            self._key = stepstore.parts_key(parts)
            said = stepstore.said_inputs(self.root, parts)
            if said:
                self.echo(said)
        return self

    def __exit__(self, kind, exc, tb):
        stopped = kind is not None and issubclass(kind, Stopped)
        if kind is None:
            for p in self.patches:
                if p.found is None:            # B15: never skipped silently
                    p.finding = Check("patch", p.name, f"not applied: the build ran no "
                                                       f"{p.step} step")
                    self.found.append((p.step, p.finding))
                    self.echo(f"patch {p.name}: NOT APPLIED: the build ran no {p.step} step")
            try:
                self._judge_at_end()
            except Stopped:
                stopped = True
        if self._timings is not None:
            self._timings.close()
        if self._game is not None:
            togame._close(self._game)
        availmod.restore(self._avail)
        moved = snapshot.changed(self._snap)
        self._held.__exit__(kind, exc, tb)
        if moved:
            names = ", ".join(os.path.relpath(p, self.root) for p in moved)
            self.echo(f"changed while this build ran: {names}. It was laid from them as the "
                      "build began; build again to lay the new source")
        if kind is None or stopped:
            self.echo(self.verdict_line())
        return stopped

    def _judge_at_end(self):
        """SPEC J5: a script that never called ``judge`` has it run here, on what is laid
        out."""
        if self._judges or not any(self.layouts.get(f) is not None for f in self.flats):
            return
        last = self.last
        self.step("judge", text="judge   (the build's verdict)")
        self.last = last

    def verdict_line(self):
        """The build's one verdict line (SPEC J5): the last judge's, or what kept the build
        from one."""
        if self.verdict is not None:
            return self.verdict.line
        if self.code:
            at = self.lines[-1].cmd if self.lines else "its start"
            return f"verdict: none (the build stopped at {at}, before a judge)"
        return "verdict: none (no factory is laid out)"

    # -- the runner ---------------------------------------------------------------------------
    def step(self, cmd, *words, later=False, line=0, text=None, **options):
        """Run one step by its ``.fkb`` name. The methods below are this, by name."""
        if cmd not in fkb.STEPS:
            raise StepError(f"unknown step {cmd!r}")
        args = _args(words, options)
        k = len(self.lines) + 1
        text = text or " ".join([_TEXT.get(cmd, cmd)] + args)
        ln = fkb.Line(line or k, cmd, args, text, later)
        self.lines.append(ln)
        if self.plan is not None:
            label, where = f"{k:>2}/{max(k, len(self.plan))}", None
        else:
            label, where = f"{k:>2}", f"step {k} of {self.name}"
        if self._key is not None and cmd not in SAVED and cmd not in ALWAYS:
            self._key = None                    # a game step: nothing after it is saved
        rec = pre = None
        if self._key is not None:
            self._key = stepstore.step_key(self._key, cmd, args)
            rec = self._store.get(cmd, self._key) if cmd not in ALWAYS else None
            if cmd == "route":
                # the design files are the route step's input (SPEC U2): a saved result is
                # taken when they are as the step read them, or as it left them
                pre = None if self.fresh else stepstore.design_hash(self.root)
                if rec is not None and pre not in (rec["design"][0], rec["design"][1]):
                    rec = None
        if rec is not None:
            try:
                if self.watch is not None:
                    self.watch.before(ln, label)
            except StopRequest as exc:
                self._stop(ln, k, exc)
            got = self._take(ln, rec)
            self._judges += cmd == "judge"
            if self.watch is not None:
                self.watch.after(ln, label, self.log[-1], 0.0)
            self._routed(cmd)
            self._patch(ln, k, got)
            return got
        self._judges += cmd == "judge"
        self.last = None
        mine = self._marked() if cmd in GUARDED else {}
        before = (stepstore.stat_tree(self.root)
                  if self._key is not None and cmd not in ALWAYS else None)
        try:
            _checks, stops = self._one(ln, label, where)
        except StopRequest as exc:
            self._stop(ln, k, exc)
        if stops:
            rest = self.plan[k:self.upto] if self.plan is not None else []
            _stopped(self, ln, stops, rest)
            self.code = 1
            raise Stopped(f"{cmd}: {stops[0]}")
        if self._ends:
            # a step that answers and lays nothing (route --compile, route --try): the build
            # ends here, and the steps after it say they did not run
            rest = self.plan[k:self.upto] if self.plan is not None else []
            _not_run(self, rest, f"ended at line {ln.n} ({ln.text.strip()}): the step lays "
                                 "nothing")
            raise Stopped(f"{cmd}: the build ends with this step")
        self._created()
        if mine:
            self._keep(ln, mine)
        if before is not None:
            self._save(ln, before, pre)
        self._routed(cmd)
        got = dict(self.layouts) if cmd == "route" else self.last
        self._patch(ln, k, got)
        return dict(self.layouts) if cmd == "route" else self.last

    def _one(self, ln, label, where=None):
        """One step, run: timed, its report written to ``out/<step>.txt`` (added to the file
        when the script ran the step before), its findings kept, its checkpoint written, its
        summary line said. ``label``: what stands in the summary's brackets. ``where``: how
        the report's first line names the step's place (a script line by default).
        -> (the step's findings, the ones that stop the build)."""
        if self.watch is not None:
            self.watch.before(ln, label)            # a stop asked for is taken here
        t0 = time.monotonic()
        do = getattr(self, "_do_" + ln.cmd)
        fkb.check_opts(ln.cmd, ln.args)
        if not self.game and fkb.game_line(ln):
            report, checks = [_left_to_game(ln)], []
        elif ln.later:
            try:
                report, checks = do(ln.args)
            except StepError:
                raise                         # a malformed line is still the script's error
            except availmod.AvailError as exc:
                raise StepError(f"{ln.cmd}: {exc}") from None
            except Exception as exc:      # noqa: BLE001 - off the critical path: it reports
                report, checks = [f"failed (a later step; the build goes on): "
                                  f"{type(exc).__name__}: {exc}"], []
        else:
            pre = routestep.source_words(self) if ln.cmd == "route" else ([], [])
            try:
                report, checks = do(ln.args)
            except availmod.AvailError as exc:
                # any with nothing read and no unread pick is the script's error
                raise StepError(f"{ln.cmd}: {exc}") from None
            except ValueError as exc:
                # an out/frames.json or out/territories.json whose boxes leave their last
                # column and row out (hull._read_form): a finding that stops the build, in
                # the file's own words
                old = _OLD_FORM.search(str(exc))
                if old is None:
                    raise
                report, checks = [f"stopped: {exc}"], [Check("malformed", f"out/{old.group(1)}",
                                                              str(exc))]
            report, checks = report + pre[0], checks + pre[1]
        took = time.monotonic() - t0
        self._timings.write(f"{ln.cmd:<14} line {ln.n:>3}  {took:8.1f} s  "
                            f"(at {t0 - self._began:7.1f} s)\n")
        self._timings.flush()
        report = report + availmod.drain()      # what inserter=any / --hand any / --pole any chose
        self.found += [(ln.cmd, c) for c in checks]
        where = where or f"line {ln.n} of {os.path.basename(self.script)}"
        text = [f"# {ln.text}   ({where})"] + report
        if checks:
            text += ["", "checks:"] + [f"  {c}" for c in checks]
        # a step the script runs again adds its report to the same file, after the first's
        with open(os.path.join(self.out, f"{ln.cmd}.txt"), "a" if ln.cmd in self.written else "w",
                  encoding="utf-8", newline="\n") as fh:
            fh.write(("\n" if ln.cmd in self.written else "") + "\n".join(text) + "\n")
        self.written.add(ln.cmd)
        if ln.cmd in fkb.LAYOUT or ln.cmd == "floorplan":
            _write_checkpoint(self, ln.cmd)
        stops = [] if ln.later else _stopping(self, checks)
        head = report[0] if report else ""
        dead = sum(1 for c in (self.findings if ln.cmd == "report_checks" else checks)
                   if c.code == "logistic-out-of-range")
        summary = (f"[{label}] {ln.text:<44} {head[:70]}"
                   + (f"  ({len(checks)} check lines)" if checks else "")
                   + (f"  !! LOGISTIC OUT OF RANGE: {dead} never fire" if dead else "")
                   + (f"  [{took:.0f} s]" if took >= SLOW_STEP else ""))
        self.log.append(summary)
        self.echo(summary)
        if self.watch is not None:
            self.watch.after(ln, label, summary, took)
        return checks, stops

    def _stop(self, ln, k, exc):
        """A stop request taken at step ``k``: said, the build ends with ``STOPPED``."""
        rest = self.plan[k:self.upto] if self.plan is not None else []
        stop_requested(self, ln, rest, str(exc))
        self.code = STOPPED
        raise Stopped(f"{ln.cmd}: stopped on request") from None

    # -- patches (SPEC B14, B15, S7) ----------------------------------------------------------
    def after(self, step, fn, target=None, *, module=None, at=None, kind=None, name=None):
        """Register a patch: ``fn`` runs after every run of the step ``step`` (one of
        ``PATCH_AFTER``), on every build, on the piece at ``target`` (a ``Target``, or its
        ``module``, ``at`` and ``kind`` as keywords). ``fn(piece)`` gets a ``Piece`` and may
        re-set or replace the entity. ``name``: what the reports call the patch.

        A patch that finds nothing at its target, or another kind, is a ``patch`` finding by
        its name on every build (B15), in the step's report and with the build's findings; the
        function is not called. The piece a patch set carries ``patch=<name>`` in its ``.fkp``
        row: it is the designer's (S7), and the patch finds it again by that mark whatever
        kind it now is. -> the ``Patch``."""
        step = {"checks": "report_checks"}.get(step, step)
        if step not in PATCH_AFTER:
            raise StepError(f"a patch follows a step that leaves layouts "
                                 f"({', '.join(PATCH_AFTER)}), not {step!r}")
        if target is None:
            if module is None or at is None or kind is None:
                raise StepError("a patch names its target: the module, the position in it "
                                     "and the kind expected there")
            target = Target(module, (at[0], at[1]), kind)
        name = name or (f"{getattr(fn, '__name__', 'patch')}@{target.module}:"
                        f"{target.at[0]:g},{target.at[1]:g}")
        if any(p.name == name for p in self.patches):
            raise StepError(f"two patches are named {name!r}")
        p = Patch(name, step, fn, target)
        self.patches.append(p)
        return p

    def _find(self, target):
        """(factory, layout, origin, entity) at ``target``, or (.., None) with why not."""
        factory, _slash, path = target.module.partition("/")
        lay = self.layouts.get(factory)
        if lay is None:
            return factory, None, None, None, f"no factory {factory!r} is laid out"
        if path and path not in lay.insts:
            return factory, lay, None, None, f"{factory} has no instance {path!r}"
        # ``target.at`` is a cell of the instance's own, where its placement puts it
        at = lay.insts[path].transform() if path else transform.IDENTITY
        x, y = at.cell(*target.at)
        ox, oy = at.x, at.y
        for e in lay.entities.values():
            if lay.xy(e) == (x, y):
                return factory, lay, (ox, oy), e, None
        return (factory, lay, (ox, oy), None,
                f"nothing stands at {target.at[0]:g},{target.at[1]:g} of {target.module} "
                f"({x:g},{y:g} in {factory})")

    def _patch(self, ln, k, result):
        """Apply the patches registered after the step ``ln`` (run or taken): each on its
        target, or a ``patch`` finding; the layouts changed are new layouts, the step's
        checkpoint and report follow, and a saved step after it is keyed by them."""
        todo = [p for p in self.patches if p.step == ln.cmd]
        if not todo:
            return
        from . import fkp
        lines, found = [], []
        for p in todo:
            factory, lay, origin, e, why = self._find(p.target)
            if e is not None and e.attrs.get(PATCH_ATTR) != p.name:
                kind = self.cat.kind(e.name) if self.cat.has_entity(e.name) else None
                if p.target.kind not in (kind, e.name):
                    why = (f"{e.name} ({kind or 'no catalog kind'}) stands at "
                           f"{p.target.at[0]:g},{p.target.at[1]:g} of {p.target.module} "
                           f"({e.key}), not a {p.target.kind}")
                    e = None
            if e is None:
                p.found, p.key = False, None
                p.finding = Check("patch", p.name, f"not applied after {ln.cmd}: {why}")
                found.append(p.finding)
                lines.append(f"patch {p.name}: NOT APPLIED: {why}")
                continue
            mine = dataclasses.replace(e, attrs=dict(e.attrs))
            piece = Piece(self, p, ln.cmd, result, factory, lay, mine, origin)
            got = p.fn(piece)
            if isinstance(got, fkp.Entity):
                mine = dataclasses.replace(got, key=e.key, attrs=dict(got.attrs))
            else:
                mine = piece.entity
            mine.attrs[PATCH_ATTR] = p.name
            self.layouts[factory] = lay.with_([mine], without=[e.key])
            p.found, p.finding, p.key = True, None, e.key
            was = f"{e.name}" + ("" if e.name == mine.name else f" -> {mine.name}")
            lines.append(f"patch {p.name}: {factory} {e.key} ({was}) at "
                         f"{p.target.at[0]:g},{p.target.at[1]:g} of {p.target.module}")
        self.found += [(ln.cmd, c) for c in found]
        with open(os.path.join(self.out, f"{ln.cmd}.txt"), "a", encoding="utf-8",
                  newline="\n") as fh:
            fh.write("\n".join(["", "patches:"] + [f"  {line}" for line in lines]) + "\n")
        for line in lines:
            self.echo(f"      {line}")
        _write_checkpoint(self, ln.cmd)
        if self._key is not None:
            self._key = stepstore.step_key(self._key, "patch", [
                p.name for p in todo] + [f + "\n" + fkp.dumps(lay)
                                         for f, lay in sorted(self.layouts.items())])
        stops = _stopping(self, found)
        if stops:
            rest = self.plan[k:self.upto] if self.plan is not None else []
            _stopped(self, ln, stops, rest)
            self.code = 1
            raise Stopped(f"{ln.cmd}: {stops[0]}")

    # -- what the script changed is the designer's (SPEC B12, S3) --------------------------------
    def _marked(self):
        """{(factory, key): the row} of every row marked the designer's (``patch=``)."""
        return {(f, e.key): e for f, lay in self.layouts.items()
                for e in lay.entities.values() if e.attrs.get(PATCH_ATTR)}

    def _keep(self, ln, mine):
        """After the step ``ln``: a designer's row the step re-set (another kind, direction or
        setting under the same key) is put back as it was (S3). A row the step removed is not
        (the route step lays a net anew; SPEC S7 is the router's)."""
        back = {}
        for (f, key), was in mine.items():
            now = self.layouts[f].entities.get(key) if f in self.layouts else None
            if now is not None and now != was:
                back.setdefault(f, {})[key] = was
        if not back:
            return
        lines = []
        for f, rows in back.items():
            lay = self.layouts[f]
            for key, was in rows.items():
                now = lay.entities[key]
                lines.append(f"{f} {key}: {was.name} stands as {was.attrs[PATCH_ATTR]!r} left "
                             f"it ({ln.cmd} had " + (f"laid {now.name}" if now.name != was.name
                                                     else "re-set it") + ")")
                self.kept.append((ln.cmd, f, key))
            self.layouts[f] = lay.copy(entities=dict(lay.entities, **rows))
        with open(os.path.join(self.out, f"{ln.cmd}.txt"), "a", encoding="utf-8",
                  newline="\n") as fh:
            fh.write("\n".join(["", "the designer's pieces:"] + [f"  {x}" for x in lines]) + "\n")
        for line in lines:
            self.echo(f"      {line}")
        _write_checkpoint(self, ln.cmd)

    def _created(self):
        """Each netlist says what the script added to its source (``Flat.by_script``)."""
        for f, made in self.created.items():
            flat = self.flats.get(f)
            if flat is not None:
                flat.by_script = {"insts": dict(made["insts"]), "nets": dict(made["nets"])}

    def add(self, factory, text, name=None):
        """Source the script writes (SPEC B12): ``text`` (``.fk`` lines: instances, nets,
        asserts, the designer's words) is added to the end of ``factory``'s source as this
        build reads it, and every step from here on treats it as source; the file on disk is
        not touched, and the script adds it again on every build. Called after ``elaborate``,
        the factory's netlist is elaborated again here (and the steps since, ``size`` and
        ``place`` among them, are the script's to call again). What was added is in the
        netlist's ``by_script``, under ``name`` (default: the script's name).
        -> the names added, {"insts": [...], "nets": [...]}."""
        from . import lang, snapshot
        mods = {m.factory: m for m in self.modules} if self.surface is not None else {}
        if factory not in mods:
            raise StepError(f"add: no factory {factory!r} (after read_surface: "
                                 f"{', '.join(sorted(mods)) or 'none read yet'})")
        name = name or self.name
        try:
            body = lang.parse(text, f"<{name}>").body
        except lang.FkSyntaxError as exc:
            raise StepError(f"add to {factory}: {exc}") from None
        snapshot.add(mods[factory].path, "\n" + text.rstrip("\n") + "\n")
        made = self.created.setdefault(factory, {"insts": {}, "nets": {}})
        got = {"insts": [i.name for i in body.insts], "nets": [n.name for n in body.nets]}
        made["insts"].update((n, name) for n in got["insts"])
        made["nets"].update((n, name) for n in got["nets"])
        if self._key is not None:
            self._key = stepstore.step_key(self._key, "add", [factory, text])
        if factory in self.flats:
            net = stepsmod.elaborate([mods[factory]], self.cat, self.previous,
                                     sized="size" in self.plan_steps)
            if net.failed:
                raise StepError(f"add to {factory}: {net.checks[0].msg}")
            self.flats.update(net.flats)
            self.found += [("add", c) for c in net.checks]
        self._created()
        return got

    def _routed(self, cmd):
        """After the route step the chain is keyed by what was routed (the layouts' text): the
        route reads its own net files, which are not in its key, so the steps after it are
        keyed by its result."""
        if cmd == "route" and self._key is not None:
            self._key = stepstore.step_key(self._key, "routed", [
                f + "\n" + fkp.dumps(lay) for f, lay in sorted(self.layouts.items())])

    def _state(self):
        return {name: getattr(self, name) for name in _STATE}

    def _save(self, ln, before, pre):
        try:
            state = pickle.dumps(self._state(), protocol=5)
        except (pickle.PicklingError, TypeError, AttributeError) as exc:
            self.echo(f"  {ln.cmd}: not saved for a later build ({type(exc).__name__}: {exc})")
            self._key = None
            return
        files = stepstore.written(self.root, before, stepstore.stat_tree(self.root))
        post = stepstore.design_hash(self.root) if ln.cmd == "route" else None
        self._store.put(ln.cmd, self._key, {
            "summary": self.log[-1], "files": files, "state": state, "design": (pre, post),
            "written": ln.cmd})

    def _take(self, ln, rec):
        """A saved step in place of the step: its files back, the build's state as it left it,
        its summary said again."""
        self._store.restore(rec)
        for name, value in pickle.loads(rec["state"]).items():
            setattr(self, name, value)
        self.written.add(ln.cmd)
        self.taken.append(ln.cmd)
        said = rec["summary"].split("]", 1)[-1]
        k = len(self.lines)
        label = f"{k:>2}/{len(self.plan)}" if self.plan is not None else f"{k:>2}"
        self.log[-1] = f"[{label}]{said}  (saved: its inputs are as they were)"
        self.echo(self.log[-1])
        return dict(self.layouts) if ln.cmd == "route" else self.last

    # -- what each step does: (report lines, findings) ---------------------------------------
    def _do_read_surface(self, args):
        name = args[0] if args else None
        if not name:
            raise StepError("read_surface <name>")
        got = self.last = stepsmod.read_surface(self.root, name, fresh=self.fresh)
        self.surface = got.surface
        self.previous.update(got.previous)
        return got.lines, got.checks

    def _do_read_terrain(self, args):
        o = fkb.opts(args)
        got = self.last = stepsmod.read_terrain(self.root, (o.get("_") or ["none"])[0], self.cat,
                                               reach=bool(o.get("reach")), surface=self.surface)
        if got.terrain is not None:
            self.ground = got.terrain
            self.terrain = set(got.blocked)
            self.terrain_name = (o.get("_") or ["none"])[0]
        return got.lines, got.checks

    def _do_run_models(self, args):
        found = [p.module for p in _factories(self)
                 if os.path.exists(os.path.join(self.root, f"{p.module}.model.py"))]
        if not found:
            return ["no model scripts (<module>.model.py); parameters are as written in the .fk"], []
        return [f"model scripts found and not run (the toolkit runs none): {', '.join(found)}"], [
            Check("model", ", ".join(found), "model scripts are not run yet")]

    def _do_elaborate(self, args):
        got = self.last = stepsmod.elaborate(_modules(self), self.cat, self.previous, sized="size" in self.plan_steps)
        self.flats.update(got.flats)
        return got.lines, got.checks

    def _do_size(self, args):
        """The counts of the ``n=auto`` rows (``fkcore.size``): the fewest machines that meet the
        surface's targets, the factories' asserts and what each row's consumers ask, every factory
        together. The report says what each count serves; a constraint no count can meet is a
        ``size`` line, a sized row that runs past its plot or into another instance a ``does-not-fit`` line.
        Rows grow; where they stand is the player's (and ``place`` stops on two entities on a
        tile)."""
        _factories(self)
        o = fkb.opts(args)
        payback = 0.0
        if o.get("payback") not in (None, True):
            from .wait import parse_duration
            try:
                payback = parse_duration(o["payback"])
            except ValueError as exc:
                raise StepError(f"size --payback {o['payback']}: {exc}") from None
        got = self.last = stepsmod.size(self.flats, _modules(self), self.cat, self.previous, surface=self.surface,
                            ground=self.ground, payback=payback)
        if got.sizing is not None:
            self.flats.update(got.flats)
            self.sized = got.sizing
        return got.lines, got.checks

    def _do_report_rates(self, args):
        """The nominal rate model per factory (V1); once a factory is laid out (after ``place`` and
        ``route``), also its routed rates (``steps.report_rates``). ``--hand N`` / ``--bulk-hand N``:
        the inserter hand sizes (1 + the research bonus); ``auto`` (the default) the force's
        (``_hands``). Run again later in the script, it adds as checks only what is new."""
        o = fkb.opts(args, hand="auto", bulk_hand="auto")
        for key in ("hand", "bulk_hand"):
            if o[key] != "auto":
                fkb.count(o, key, lo=1)
        self.rates_runs += 1
        force = None
        if any(self.layouts.get(factory) is not None for factory in self.flats):
            hand, bulk, note = _hands(self, o)
            force = stepsmod.Force(hand, bulk, note=note)
        got = self.last = stepsmod.report_rates(
            self.flats, self.cat, models=_models(self), layouts=self.layouts, surface=self.surface,
            sizing=self.sized, force=force, again=self.rates_runs > 1, tables=self.tables)
        return got.lines, got.checks

    def _do_asks(self, args):
        """The ask table of each factory (SPEC part 5, ``steps.asks``): a figure for each connection of
        each net and a total for each net, worked from the netlist alone, so before any route. Kept
        as ``self.tables`` {factory: AskTable}; the report is the table."""
        fkb.opts(args)
        lines, checks = [], []
        self.tables = {}
        for factory, flat in self.flats.items():
            t = self.tables[factory] = stepsmod.asks(flat, self.cat)
            lines.append(f"{factory}: {t.lines[0]}")
            lines += t.lines[1:]
            checks += [Check(c.code, f"{factory}: {c.where}", c.msg, c.line) for c in t.checks]
        self.last = self.tables
        return lines, checks

    def _do_judge(self, args):
        """Every laid-out factory's routes graded against its ask table (SPEC part 6,
        ``steps.judge``), and the build's verdict line. The table is the ``asks`` step's, worked
        here where the script has no such step. ``--hand N`` / ``--bulk-hand N``: the hand sizes
        (``auto``: the force's). ``--capped "A,B"``: settings that cap the toolkit's effort in this
        build, beside the one read from the script (``route --hand X`` naming one hand; ``any`` is
        where the route starts and the ``hands`` step raises it, so no cap): with any, a shortfall no
        stated bound proves reads limited by setting. Kept as ``self.judged`` and ``self.verdict``.
        What it finds is findings: it stops nothing unless the script's ``stop_on`` names a code."""
        o = fkb.opts(args, hand="auto", bulk_hand="auto", capped="")
        for key in ("hand", "bulk_hand"):
            if o[key] != "auto":
                fkb.count(o, key, lo=1)
        hand, bulk, note = _hands(self, o)
        capped = [w.strip() for w in str(o["capped"]).split(",") if w.strip()]
        # a named hand is never raised; `any` starts low and the hands step raises it: no cap
        if self.hand_requested and not availmod.is_any(self.hand_requested):
            capped.insert(0, f"route --hand {self.hand_requested}")
        # the tier and hands steps' --allow lists: each counts where a lane (a hand) of the net binds
        capped += [w for w in self.allow_caps.values() if w not in capped]
        lines, checks, nets = [], [], []
        self.judged = {}
        for factory, flat in self.flats.items():
            lay = self.layouts.get(factory)
            if lay is None:
                continue
            table = self.tables.get(factory) or stepsmod.asks(flat, self.cat)
            lead = f"{factory} net "
            failed = {c.where[len(lead):]: c.msg for step, c in self.found
                      if step == "route" and c.code == "no-route" and c.where.startswith(lead)}
            lads = self.net_settings.get(factory) or wordsmod.resolve(flat)
            sctx = routemod.RouteCtx(net_settings=dict(lads))
            limits = {n: lim for n in flat.nets
                      for lim in [wordsmod.limits(sctx.settings_of(n))] if lim}
            j = self.judged[factory] = stepsmod.judge(
                flat, lay, self.cat, table, force=stepsmod.Force(hand, bulk, note=note),
                failed=failed, capped=capped, settings=limits,
                seeds=routestep.designer_keys(self.out, factory, lay))
            nets += j.nets.values()
            lines.append(f"{factory}: {j.lines[0]}")
            lines += j.lines[1:]
            checks += [Check(c.code, f"{factory} {c.where}", c.msg, c.line) for c in j.checks]
        self.verdict = stepsmod.Verdict.of(nets)
        self.last = self.judged
        lines.append(self.verdict.line)
        return lines, checks

    def _do_ends(self, args):
        """Every end of each laid-out factory (SPEC E1, ``steps.ends``): the cells an inserter
        takes from into a machine that nothing else leaves, and the ones something else leaves
        too, marked not ends. Kept as ``self.ends_found`` {factory: Ends}; the report lists them."""
        fkb.opts(args)
        lines, checks = [], []
        self.ends_found = {}
        for factory, flat in self.flats.items():
            lay = self.layouts.get(factory)
            if lay is None:
                continue
            got = self.ends_found[factory] = stepsmod.ends(flat, lay, self.cat)
            lines.append(f"{factory}: {got.lines[0]}")
            lines += got.lines[1:]
            checks += [Check(c.code, f"{factory} {c.where}", c.msg, c.line) for c in got.checks]
        self.last = self.ends_found
        return lines, checks

    def _do_place(self, args):
        allowed = _overlap_pairs(fkb.opts(args))
        got = self.last = stepsmod.place(self.flats, _modules(self), self.cat, self.previous, ground=self.ground,
                             allowed=allowed)
        for factory, flat in got.flats.items():
            # the netlist under its placed port tables (a copy): the model solved for the one given
            # stands for it, the rates reading none of them
            was = self.models.get(factory)
            if was is not None and was[0] is self.flats.get(factory):
                self.models[factory] = (flat, was[1])
        self.flats.update(got.flats)
        self.previous.update(got.previous)
        self.renames.update(got.renames)
        self.layouts.update(got.layouts)
        return got.lines, got.checks

    def _do_hands(self, args):
        """Every short hand by what its connector carries (``fkcore.hands``): the lowest rung the
        network can build, raised only where the routed model says the connector cannot pass the
        flow. ``--allow inserter,fast-inserter,bulk-inserter`` names the rungs (a
        short hand: reach 1; required, in every mode), ``maximize`` takes the top one everywhere, ``--downgrade`` may put a hand
        below the one that stands in the committed .fkp, ``--hand N`` / ``--bulk-hand N`` the force's
        hand sizes the rates are computed with."""
        from . import hands as handsmod
        o = fkb.opts(args, allow=None, downgrade=False, hand="auto", bulk_hand="auto")
        mode = (o.get("_") or ["minimize"])[0]
        if o["allow"] is None:
            raise stepsmod.hands_allow_missing(mode)        # no default list
        allow = [t.strip() for t in str(o["allow"]).split(",") if t.strip()] \
            if o["allow"] is not True else []
        stepsmod.check_hands(self.cat, mode, allow)
        if mode != "maximize" and allow and not set(handsmod.HANDS) <= set(allow):
            self.allow_caps["hands"] = f"hands --allow {','.join(allow)}"
        else:
            self.allow_caps.pop("hands", None)
        hand, bulk, note = _hands(self, o)
        # a rung is only skipped when something was read: an empty snapshot is not "the network holds
        # nothing", it is "nobody looked yet" (a lab, a paper game)
        gate = availmod.buildable if availmod.snapshot().sup is not None else None
        said, lacks = _research(self, o)
        got = self.last = stepsmod.hands(self.layouts, self.flats, self.cat, mode=mode, allow=allow, hand=hand,
                             bulk_hand=bulk, downgrade=o.get("downgrade") is True,
                             previous=self.previous, models=_models(self),
                             route_hand=self.hand_requested, buildable=gate, note=note,
                             tables=self.tables, research=lacks,
                             net_settings=self.net_settings)
        self.layouts.update(got.layouts)
        if lacks:
            said += "; a hand the committed layout has keeps its rung (a read would judge it)"
        return got.lines + [said], got.checks

    def _do_tier(self, args):
        """Belt tiers per connector (``fkcore.tiers``): ``tier minimize|maximize|yellow``
        (default minimize) ``--allow yellow,red,blue,turbo`` (the tiers it may use; required unless
        the mode is yellow, which says its tier outright) ``--red N --blue N
        --turbo N`` (at most N entities gain a tier),
        ``--downgrade`` (minimize and maximize may go below the tier a belt has; without it they
        never do), ``--hand N`` / ``--bulk-hand N`` (the inserter hand sizes, as for report_rates)."""
        from . import tiers
        o = fkb.opts(args, allow=None, hand="auto", bulk_hand="auto", all=False)
        mode = (o.get("_") or ["minimize"])[0]
        if o["allow"] is None:
            stepsmod.check_tier(mode, None)         # an error unless mode yellow
            o["allow"] = "yellow"
        allow = [t.strip() for t in str(o["allow"]).split(",") if t.strip()] \
            if o["allow"] is not True else []
        stepsmod.check_tier(mode, allow)
        self.tier_allow = ["yellow"] if mode == "yellow" else list(allow)
        if mode == "yellow" or not set(tiers.TIERS) <= set(allow):
            self.allow_caps["tier"] = ("tier --allow yellow" if mode == "yellow"
                                      else f"tier --allow {','.join(allow)}")
        else:
            self.allow_caps.pop("tier", None)
        budgets = {t: fkb.count(o, t) for t in tiers.TIERS if o.get(t) is not None}
        hand, bulk, note = _hands(self, o)
        got = self.last = stepsmod.tier(self.layouts, self.flats, self.cat, mode=mode, allow=allow,
                            budgets=budgets, hand=hand, bulk_hand=bulk,
                            downgrade=o.get("downgrade") is True, every=o.get("all") is True,
                            models=_models(self), note=note, tables=self.tables)
        self.layouts.update(got.layouts)
        return got.lines + [_research(self, o)[0]], got.checks

    def _do_cover_power(self, args):
        """Poles for every electric entity (``fkcore.cover``, SPEC part 16): laid from this build's
        layout alone every build, the same poles for the same layout; nothing of the committed
        layout is kept. The design's own poles stand, power and join. The world never feeds the
        step: what a diff found built does not reach here.

        ``--pole`` is a comma list of the kinds allowed, first
        preferred (``any``: the avail pick, then the other buildable kinds), mixed where the first
        has no spot or cannot join (``power.PowerProblem``); and with a grid read (the surface's
        ``power grid X,Y``, ``read-terrain --entities``) the grid's poles near each plot are the
        cover's roots, so a plot's poles wire back to the world's grid.

        ``--robust 1|2`` (tiers:
        any one, or any two, poles can go and only what they alone power goes dark) or ``--robust
        x%`` (no pole's loss darkens more than x% of the draw); ``--seed X,Y`` (factory frame) or
        ``--seed`` alone (the ``power grid`` pole): every box round the seed is one network. Poles
        are connected by distance (wire reach), never by the wires laid. What cannot be held is a
        ``power-fragile`` check (``stop_on power-fragile`` gates).

        A build with parts DNP lays the poles for the whole layout. ``--trim on``
        (the default) marks the poles that power nothing built and join nothing built ``dnp=1``;
        ``--trim off`` builds every pole. Power domains are not trimmed apart from what their own
        cover does (``fkcore.domains``). ``--check`` (the design plans its own power): no pole is
        laid and the cover's own are taken out; the design's poles are judged, ``NO_POWER`` naming each built machine none
        powers and ``power-split`` each network apart (``cover.check_power``)."""
        o = fkb.opts(args, pole="medium-electric-pole")
        if "fresh" in o:
            raise StepError("cover power --fresh is gone (5.8, SPEC part 16): the poles are laid "
                            "from this build's layout alone every build; a pole the design keeps "
                            "is one it places")
        got = self.last = stepsmod.cover_power(
            self.layouts, self.flats, self.cat, pole=o["pole"], robust=o.get("robust"),
            seed=o.get("seed"), area=o.get("area"), trim=o.get("trim", True),
            flat=o.get("flat") is True, check=o.get("check") is True,
            surface=self.surface, ground=self.ground, blocked=_Blocked(self))
        self.layouts.update(got.layouts)
        olines, ochecks = _over_stock(self, "cover power", "power", _why_poles)
        return got.lines + olines, got.checks + ochecks

    def _do_cover_robots(self, args):
        """Roboports for each factory (``steps.cover_robots``, SPEC part 16): ``cover robots
        logistic`` (every logistic chest and logistic= gate in a logistic area) or ``cover robots
        build`` (every entity in a construction area); the mode is required. ``--roboport KIND``.
        The roboports are laid again from this build's layout, joined into one network; the
        design's own roboports and the surface's network serve and join. Before ``cover power``
        in the script, so the poles power them."""
        o = fkb.opts(args, roboport="roboport", mode=None)
        for gone in ("fresh", "storage", "trim"):
            if gone in o:
                raise StepError(f"cover robots --{gone} is gone (5.7, SPEC part 16): the cover "
                                "is laid from this build's layout alone, with no storage chests "
                                "and nothing marked dnp; a roboport the design keeps is one it "
                                "places")
        mode = (o.get("_") or [o.get("mode")])[0]
        free = self.surface is not None and self.surface.free
        got = self.last = stepsmod.cover_robots(
            self.layouts, self.flats, self.cat, mode=mode, roboport=o["roboport"],
            surface=self.surface, infra=() if free else _infra(self), blocked=_Blocked(self))
        self.layouts.update(got.layouts)
        olines, ochecks = _over_stock(self, "cover robots", "robots", _why_ports)
        return got.lines + olines, got.checks + ochecks

    def _do_cover_beacons(self, args):
        """Beacons for every machine whose source asks for them (``beacons=N``, ``beacon=MODULE``;
        ``steps.cover_beacons``, SPEC part 16), laid from this build's layout alone. After
        ``place`` and before ``route``. ``--beacon KIND``."""
        o = fkb.opts(args, beacon="beacon")
        got = self.last = stepsmod.cover_beacons(self.layouts, self.flats, self.cat,
                                                 beacon=o["beacon"], blocked=_Blocked(self))
        self.layouts.update(got.layouts)
        return got.lines, got.checks

    def _do_floorplan(self, args):
        sf = self.surface
        o = fkb.opts(args)
        infra_path = os.path.join(self.root, f"{sf.name}.fkp")
        infra = fkp.load(infra_path) if os.path.exists(infra_path) else None
        got = self.last = stepsmod.floorplan(sf, self.layouts, self.flats, self.cat,
                                 bridge_power=o.get("bridge_power"), infra=infra, ground=self.ground,
                                 previous=self.previous, blocked=_Blocked(self))
        self.layouts.update(got.layouts)
        self.surface_lay, self.composed = got.surface_layout, got.composed
        _write_domains(self, got.domains)
        return got.lines, got.checks

    def _do_report_checks(self, args):
        """Connectivity of every net and the invariants, now; then every check line of the run.
        ``--checks a,b``: only those of ``steps.DEFAULT_CHECKS`` (SPEC B10)."""
        o = fkb.opts(args)
        which = tuple(o["checks"].split(",")) if o.get("checks") else stepsmod.DEFAULT_CHECKS
        got = self.last = stepsmod.checks(self.layouts, self.flats, self.cat, composed=self.composed,
                                         surface=self.surface, prior=self.found, which=which,
                                         extra=self.check_extra)
        return got.lines, got.checks

    def _do_route(self, args):
        """``routestep.route_step``. ``route --compile MODULE`` and ``route --try A:B`` answer
        and lay nothing: the build ends with that step."""
        o = fkb.opts(args)
        self._ends = bool(o.get("compile") or o.get("try"))
        return routestep.route_step(self, args)

    def _do_seed(self, args):
        return routestep.designer_step(self, args, "seed")

    def _do_unroute(self, args):
        return routestep.designer_step(self, args, "unroute")

    def _do_hold(self, args):
        return routestep.designer_step(self, args, "hold")

    def _game_now(self):
        """The ``togame.Game`` of a build made with ``game=True``: the design as the steps
        left it, held against the game."""
        g = self._game
        if g is None:
            g = self._game = togame.Game(self.root, self.script, self.cat, self.out,
                                         echo=self.echo)
            if self._link is not None:
                g.link, g.link_lent = self._link, True
        g.surface, g.surface_lay, g.composed = self.surface, self.surface_lay, self.composed
        g.ground, g.terrain, g.terrain_name = self.ground, self.terrain, self.terrain_name
        g.flats, g.stops, g.found = self.flats, self.stops, self.found
        return g

    def _do_diff(self, args):
        return togame.diff_step(self._game_now(), args)

    def _do_apply(self, args):
        return togame.apply_step(self._game_now(), args)

    def _do_report_bom(self, args):
        o = fkb.opts(args, stock="none")
        if o["stock"] == "live":
            return togame.bom_live(self._game_now())
        stock = None
        if o["stock"] != "none":
            with open(os.path.join(self.root, o["stock"]), encoding="utf-8") as fh:
                stock = json.load(fh)
        got = self.last = stepsmod.report_bom(self.layouts, self.flats, self.cat, composed=self.composed,
                                             stock=stock, stock_name=o["stock"])
        return got.lines, got.checks

    def _do_write_layout(self, args):
        lines = []
        if self.surface is not None and ownmod.load(self.root, self.surface.name) is None:
            # the toolkit's own entities start as the .fkp files last written (what was built from
            # them), before this step writes the new ones; each apply keeps it after that
            record = ownmod.seed(self.root, self.surface.name, self.cat)
            ownmod.save(self.root, self.surface.name, record)
            lines.append(f"own: {len(record)} entities of the last written .fkp files are the "
                         f"toolkit's own (out/own/{self.surface.name}.json)")
        got = self.last = stepsmod.write_layout(self.layouts, _modules(self), self.cat, root=self.root,
                                    surface=self.surface, surface_layout=self.surface_lay,
                                    history=os.path.join(self.out, "fkp-history"))
        # the source these .fkp files were laid from, for the look (layout_source_changes)
        os.makedirs(self.out, exist_ok=True)
        with open(os.path.join(self.out, _LAID_FILE), "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"files": self.source}, fh, indent=0, sort_keys=True)
            fh.write("\n")
        # SPEC B3: what fk diff and fk apply need to know of the build that wrote the layout
        with open(os.path.join(self.out, togame.LAYOUT_FILE), "w", encoding="utf-8", newline="\n") as fh:
            # the route step each committed .fkp was laid after (routestep.read_design)
            routes = {f: design.base_info(self.out, f).get("seq") for f in self.layouts}
            json.dump({"script": os.path.basename(self.script), "terrain": self.terrain_name,
                       "surface": self.surface.name if self.surface is not None else None,
                       "files": sorted(os.path.basename(f[0]) for f in got.files),
                       "routes": {f: q for f, q in routes.items() if q}}, fh,
                      indent=0, sort_keys=True)
            fh.write("\n")
        return lines + got.lines, got.checks

    def _do_unread(self, args):
        """``unread hand=fast-inserter pole=medium-electric-pole``: what ``any`` takes for a
        family (``inserter=any`` and a row without ``inserter=``, ``route --hand any``, ``cover
        power --pole any``, ``floorplan --bridge-power any``) while no stock was read (no
        out/avail.json). With a read, the read decides and this says so. A ``.fkb``'s line
        holds from the first step, wherever it stands."""
        try:
            picks = availmod.set_unread(_unread_picks(args))
        except availmod.AvailError as exc:
            raise StepError(str(exc)) from None
        said = ", ".join(f"{f}={n}" for f, n in sorted(picks.items()))
        if availmod.snapshot().sup is not None:
            return [f"unread {said}: not used (the stock was read: any chooses from it)"], []
        return [f"unread {said}: what any takes, since no stock was read (out/avail.json)"], []

    def _do_stop_on(self, args):
        # the line says the codes stop the build and that none has so far, so it never reads as
        # the failure behind an exit code
        codes = ", ".join(sorted(self.stops))
        return [f"stop_on {codes}: a check of these stops the run; none has stopped it so far"], []

    # -- the steps ----------------------------------------------------------------------------
    def read_surface(self, name, **o):
        """``steps.read_surface``: the surface file and the committed layouts. -> SurfaceRead"""
        return self.step("read_surface", name, **o)

    def read_terrain(self, name="none", **o):
        """``steps.read_terrain``: the ground (``none``: paper). ``reach=True``. -> Ground"""
        return self.step("read_terrain", name, **o)

    def run_models(self, **o):
        return self.step("run_models", **o)

    def elaborate(self, **o):
        """``steps.elaborate``: the source to netlists. -> Netlist"""
        return self.step("elaborate", **o)

    def size(self, **o):
        """``steps.size``: the ``n=auto`` rows counted. ``payback=``. -> Sized"""
        return self.step("size", **o)

    def asks(self, **o):
        """``steps.asks`` for each factory: the ask table (SPEC part 5). -> {factory: AskTable}"""
        return self.step("asks", **o)

    def seed(self, net, *pieces, **o):
        """The designer's ``seed`` (SPEC S4): ``pieces`` (``"splitter 11,30 S"``, as a net file
        writes its carriers) stand, and the route step completes ``net`` around them. Call it
        before ``route``; the same as ``seed NET "PIECE"`` in the ``.fk`` source. ``factory=``."""
        return self.step("seed", net, *pieces, **o)

    def unroute(self, net, **o):
        """The designer's ``unroute`` (SPEC S4): discard ``net``'s route; the route step lays it
        again. The same as ``unroute NET`` in the source."""
        return self.step("unroute", net, **o)

    def hold(self, net, **o):
        """Hold ``net``'s whole current route: every piece of it is the designer's and stands
        (``fk hold``'s status, SPEC S5)."""
        return self.step("hold", net, **o)

    def judge(self, **o):
        """``steps.judge`` for each factory laid out, and the build's verdict (SPEC part 6).
        ``capped=``. -> {factory: Judged}; the verdict is ``b.self.verdict``."""
        return self.step("judge", **o)

    def ends(self, **o):
        """``steps.ends`` for each factory laid out: every end (SPEC E1), and the cells an
        inserter takes from into a machine that are not ends. -> {factory: Ends}"""
        return self.step("ends", **o)

    def report_rates(self, **o):
        """``steps.report_rates``: the nominal rates, and the routed ones once laid. -> Rates"""
        return self.step("report_rates", **o)

    def place(self, **o):
        """``steps.place``: every instance placed. ``overlap=``. -> Placement"""
        return self.step("place", **o)

    def route(self, **o):
        """The nets routed (``fkcore.routestep``: ``steps.route`` for each factory, with the net
        files, what stands, what is stale). -> {factory: Layout}"""
        return self.step("route", **o)

    def hands(self, mode="minimize", **o):
        """``steps.hands``: the short hands chosen. -> Laid"""
        return self.step("hands", mode, **o)

    def tier(self, mode="minimize", **o):
        """``steps.tier``: the belt tiers chosen. -> Laid"""
        return self.step("tier", mode, **o)

    def cover_robots(self, *words, **o):
        """``steps.cover_robots``: ``b.cover_robots("logistic")`` or ``("build")``. -> Laid"""
        return self.step("cover_robots", *words, **o)

    def cover_beacons(self, **o):
        """``steps.cover_beacons``: beacons for the machines whose source asks for them. -> Laid"""
        return self.step("cover_beacons", **o)

    def cover_power(self, **o):
        """``steps.cover_power``: poles over what needs power. -> Laid"""
        return self.step("cover_power", **o)

    def floorplan(self, **o):
        """``steps.floorplan``: the plots composed on the surface. -> Floorplan"""
        return self.step("floorplan", **o)

    def checks(self, which=stepsmod.DEFAULT_CHECKS, extra=(), **o):
        """``steps.checks``: the checks named in ``which`` and the script's own (``extra``, and
        what ``find`` added), in one report. -> Checked"""
        mine, self._own = self._own, []
        mine = tuple(mine) + tuple(extra)
        if mine and self._key is not None:
            # the script's own findings are part of what the step is keyed by; a function has
            # no content to key by, so nothing from here on is saved
            self._key = (stepstore.step_key(self._key, "find", [str(c) for c in mine])
                         if all(isinstance(c, Check) for c in mine) else None)
        if tuple(which) != stepsmod.DEFAULT_CHECKS:
            o = dict(o, checks=list(which))
        self.check_extra = mine
        try:
            return self.step("report_checks", **o)
        finally:
            self.check_extra = ()

    report_checks = checks

    def report_bom(self, **o):
        """``steps.report_bom``: the bill (``stock="live"`` reads the game). -> Bom"""
        return self.step("report_bom", **o)

    def write_layout(self, **o):
        """``steps.write_layout``: the ``.fkp`` files written. -> Written"""
        return self.step("write_layout", **o)

    def diff(self, **o):
        """What stands in the game against the design (``togame.diff_step``; a build made
        with ``game=True``)."""
        return self.step("diff", **o)

    def apply(self, **o):
        """The paste (``togame.apply_step``; a build made with ``game=True``)."""
        return self.step("apply", **o)

    def unread(self, *words, **picks):
        """``unread``: what ``any`` takes for a family while no stock was read, e.g.
        ``b.unread(hand="fast-inserter", pole="medium-electric-pole")`` (or the ``.fkb``'s
        words, ``b.unread("hand=fast-inserter")``). Call it first: a row's ``inserter=any``
        is chosen when the row is placed."""
        return self.step("unread", *words, **picks)

    def stop_on(self, *codes, **o):
        """Says which findings stop the build. The codes themselves are the Build's
        ``stop_on=``: they hold from the first step."""
        return self.step("stop_on", *codes, **o)

    # -- what is not a step -------------------------------------------------------------------
    def find(self, code, where, msg):
        """A finding of the script's own: the next ``checks`` reports it with the rest, and a
        ``stop_on`` code stops the build there."""
        self._own.append(Check(code, where, msg))

    def say(self, line):
        """One line of the script's own in the build's output (``fk build`` shows it, and a
        background build's log keeps it)."""
        self.echo(str(line))

    def stop(self, msg, code="script-stop"):
        """End the build here, for the script's own reason: a ``code`` finding with ``msg`` is
        said and kept with the build's findings, nothing after this line runs (no layout is
        written unless the script wrote one before), and ``run`` returns 1."""
        c = Check(code, self.name, str(msg))
        self.found.append(("stop", c))
        self.echo(f"stopped by {self.name}: {msg}")
        self.code = 1
        raise Stopped(f"{self.name}: {msg}")

    def stock(self, when):
        """The build's stock and material lines, said (``before_route`` or ``after_cover``)."""
        if self.layouts:
            _stock_say(self, when)

    def search(self, factory, **by):
        """``steps.search`` over ``factory``'s layout as the steps left it (SPEC B11): ``net=``,
        ``role=``, ``kind=``, ``area=``. -> [fkp.Entity]"""
        return stepsmod.search(self.layouts[factory], self.cat,
                               flat=self.flats.get(factory), **by)

    def take(self, *, layouts=None, flats=None, name=None, own=True):
        """Put a candidate in place: the layouts (and netlists) the steps after this read. A
        saved step is keyed by what was taken (the layouts' ``.fkp`` text).

        What the script changed is the designer's (SPEC B12): every row of a taken layout that
        is new or differs from the row the steps left is marked ``patch=<name>`` (default: the
        script's name) in the layout that goes on, as a patch's row is; ``design.owners`` reads
        it as the designer's and the steps after leave it as it is (S3). The layouts handed in
        are not changed. A row the script removed leaves no mark. ``own=False``: the layout is
        a toolkit step's own result that the script only chose between (a candidate of
        ``steps.route``): nothing is marked and it stays the toolkit's."""
        from . import fkp
        if flats:
            self.flats.update(flats)
        if layouts and own:
            marked = {}
            for f, lay in layouts.items():
                old = self.layouts.get(f)
                was = old.entities if old is not None else {}
                ents = {}
                for key, e in lay.entities.items():
                    # the same row: its numbers, each read in its own layout
                    same = old is not None and key in was and \
                        was[key].row(old.node) == e.row(lay.node)
                    if e.attrs.get(PATCH_ATTR) or same:
                        ents[key] = e
                    elif old is None:
                        ents[key] = e                  # a whole layout of the script's: no base
                    else:
                        ents[key] = dataclasses.replace(
                            e, attrs=dict(e.attrs, **{PATCH_ATTR: name or self.name}))
                marked[f] = lay.copy(entities=ents)
            layouts = marked
        if layouts:
            self.layouts.update(layouts)
        if self._key is not None:
            if flats:
                self._key = None        # a netlist has no text to key by: nothing after is saved
            else:
                self._key = stepstore.step_key(self._key, "take", [
                    f + "\n" + fkp.dumps(lay) for f, lay in sorted((layouts or {}).items())])


# -- the helpers -----------------------------------------------------------------------------------
def _unread_picks(args):
    """``unread``'s arguments -> {family: prototype}: ``hand=fast-inserter`` words, or
    ``--hand fast-inserter`` options (a build script's ``b.unread(hand=...)``). Raises
    ``avail.AvailError``."""
    o = fkb.opts(args)
    words = list(o.pop("_", []))
    words += [f"{k}={v}" for k, v in o.items()]
    return availmod.parse_unread(words)


def _pre_unread(lines):
    """Set a script's ``unread`` picks before its first step (a ``.fkb``'s lines), as its
    ``stop_on`` codes are: a row's ``inserter=any`` is chosen when the row is placed."""
    for ln in lines or ():
        if ln.cmd == "unread":
            try:
                availmod.set_unread(_unread_picks(ln.args))
            except availmod.AvailError as exc:
                raise StepError(f"line {ln.n}: {exc}") from None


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


def layout_source_changes(game):
    """What changed in the source of the placed factories (their modules' ``.fk``, the surface
    file) since write_layout last wrote the ``.fkp`` files, one line each; [] when nothing did or
    no build has said what it wrote from. ``fk look`` judges against the ``.fkp`` files, so a
    look says when the .fkp is not the source's."""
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


def _hands(b, o):
    """(hand, bulk hand, note) for ``--hand N|auto`` and ``--bulk-hand N|auto``: a number as
    given; ``auto`` (the default) the force's (``Build.force_now``)."""
    want = {}
    for key in ("hand", "bulk_hand"):
        if o.get(key, "auto") != "auto":
            want[key] = fkb.count(o, key, lo=1)
    hand, bulk, note = (1, 1, "")
    if len(want) < 2:
        f = b.force_now()
        hand, bulk, note = f.hand, f.bulk_hand, f.note
    if want:
        note = "inserter hands as given" if len(want) == 2 else note
    return want.get("hand", hand), want.get("bulk_hand", bulk), note


def _factories(b):
    if b.surface is None:
        raise StepError("no surface read yet: the script needs read_surface first")
    return [p for p in b.surface.places.values() if p.lifecycle != "retired"]


def _modules(b):
    """The build's factories as the steps take them (``steps.Module``)."""
    _factories(b)
    return stepsmod.modules_of(b.surface, b.root)


def _models(b):
    """factory -> its nominal rate model (solved once per flat), solved as a
    step asks for it."""
    return _Lazy(lambda factory: b.model(factory) if factory in b.flats else None)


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


def _Blocked(b):
    """factory -> the tiles nothing may be laid on in its frame (``_frame_blocked`` at its
    layout's size), read as a step asks for it."""
    def make(factory):
        lay = b.layouts.get(factory)
        return routestep.frame_blocked(b, factory, lay.size) if lay is not None else frozenset()
    return _Lazy(make)


def _overlap_pairs(o):
    """``place --overlap a+b,c+d``: the pairs of sealed modules the build script lets overlap
    -> {frozenset({a, b})}."""
    v = o.get("overlap")
    if not v:
        return set()
    if v is True:
        raise StepError("place --overlap names pairs of sealed instances: --overlap a+b[,c+d]")
    out = set()
    for part in str(v).split(","):
        two = [x.strip() for x in part.split("+") if x.strip()]
        if len(two) != 2:
            raise StepError(f"place --overlap {part!r}: a pair is two instance paths, a+b")
        out.add(frozenset(two))
    return out


def _research(b, o):
    """(the line saying which research reads the hand and tier steps used, with their ticks;
    None when what robots can build was read, else the sentence saying it was not). A copy of a
    game folder lacks ``out/`` (git keeps no reads), so its build may choose other hands than
    the original's: the line says what was read. The reads are ``out/avail.json`` (what robots
    can build: a rung that needs research or is short is skipped) and the hand sizes (a
    ``--hand``, the build's force, else ``out/force.json``)."""
    snap = availmod.snapshot()
    given = o.get("hand", "auto") != "auto" and o.get("bulk_hand", "auto") != "auto"
    if given:
        hands = "hand sizes as given (--hand, --bulk-hand)"
    elif b.force is not None:
        hands = "hand sizes as the build was given them (force=)"
    else:
        b.force_now()
        f = b._force_file
        if f is not None:
            hands = (f"hand sizes from out/{_FORCE_FILE}"
                     + (f" (tick {f['tick']}" + (f", {f['from']}" if f.get("from") else "") + ")"
                        if f.get("tick") is not None else " (no tick saved)"))
        else:
            hands = f"no hand sizes read (no out/{_FORCE_FILE}): hands of 1 assumed"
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


def _build_stock(b):
    """The stock a cover step counts against: the one this build's stock lines read
    (``buildstock.stock``), else the last saved read; never a game read of its own."""
    from . import material
    got = getattr(b, "stock_read", False)
    return got if got is not False else material.last_stock(b.root)


def _over_stock(b, step, kind, why):
    """The cover's own entities (``kind``: its covers' owners) counted against the stock
    (``stock.over``), a loud ``over-stock`` check and a line per item past it; never a stop. The
    build's stock lines after the cover say them again with the bill (``buildstock``).
    ``why(b, factory, layout, Over)``: what the step laid them for. -> (lines, checks)"""
    from . import stock as stockmod
    st = _build_stock(b)
    if st is None:
        return [], []
    lines, checks = [], []
    for factory, lay in b.layouts.items():
        owners = {o for o, c in lay.covers.items() if c.kind == kind}
        laid = [e for e in lay.entities.values() if e.owner in owners]
        said = []
        for o in stockmod.over(lay, b.cat, st, laid=laid,
                               previous=(b.previous or {}).get(factory)):
            text = o.text(step, why(b, factory, lay, o))
            lines.append(f"{factory}: {text}")
            checks.append(Check("over-stock", f"{factory} {o.item}", text))
            said.append((o, text))
        if getattr(b, "stock_over", None) is None:
            b.stock_over = {}
        b.stock_over.setdefault(factory, {})[step] = said
    return lines, checks


def _map_at(b, factory, lay, x, y):
    """`` (map X,Y)`` of a cell of ``factory``'s frame, the surface cell it lands on, or '' off
    a surface."""
    p = b.surface.places.get(factory) if b.surface is not None else None
    if p is None:
        return ""
    mx, my = terrainmod.from_frame((x, y), p, terrainmod.frame_size(p))
    return f" (map {mx},{my})"


def _why_poles(b, factory, lay, o):
    return f"{len(o.laid)} of them the cover's own, laid to power what the design built"


def _why_ports(b, factory, lay, o):
    """What each roboport the robots step laid is for: the first chest (or ``logistic=`` gate)
    inside its logistic area and outside every other's."""
    from . import robots
    cat = b.cat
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
    near = robots.served(b.surface.places if b.surface is not None else {},
                         _infra(b) if b.surface is not None and not b.surface.free else (),
                         b.layouts, factory, cat)
    # ``robots.served``: (x, y, radius, construction radius), a roboport's middle in the factory's frame (a
    # roboport's sides are even, so its middle is a corner of cells: whole numbers)
    sq += [(None, 2 * x, 2 * y, 2 * rr) for x, y, rr, _cr in near]
    # the gates the step covered: the circuits are laid after it, so the source says (as there)
    gates = stepsmod._gates(b.flats.get(factory), lay, cat,
                            _Blocked(b).get(factory, frozenset()))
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
                       f"{_map_at(b, factory, lay, cx, cy)} outside every other logistic area"
                       + (f", and {len(mine) - 1} more" if len(mine) > 1 else ""))
        else:
            out.append(f"{key} reaches no chest another roboport misses")
    return "; ".join(out[:3]) + (f"; and {len(out) - 3} more" if len(out) > 3 else "")


def _infra(b):
    """The surface .fkp's own entities (shared infrastructure: the kit's roboport, the bridge),
    as last written; [] before the first floorplan."""
    path = os.path.join(b.root, f"{b.surface.name}.fkp") if b.surface is not None else None
    if path is None or not os.path.exists(path):
        return []
    return list(fkp.load(path).entities.values())


def _write_domains(b, got):
    """``out/power-domains.json``, each power domain's poles where they stand on the surface
    ({"domains": {name: [[x, y], ...]}}: ``steps.Floorplan.domains``), for run stats to split
    power by domain (``fkcore.runstats``); taken away when no factory has domains."""
    path = os.path.join(b.root, "out", "power-domains.json")
    if not got:
        if os.path.exists(path):
            os.remove(path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"domains": got}, fh, sort_keys=True)
        fh.write("\n")


#: how many earlier copies of each .fkp out/fkp-history keeps
KEEP_PRIOR = 8


def _keep_prior(b, path, text):
    """``steps.keep_prior`` into this build's ``out/fkp-history``."""
    stepsmod.keep_prior(path, text, os.path.join(b.out, "fkp-history"), keep=KEEP_PRIOR)


def _stopping(b, checks):
    """The checks a ``stop_on`` word names. A dash and an underscore are one and case does
    not count, so ``stop_on no-power`` stops on cover power's ``NO_POWER`` as ``stop_on
    NO_POWER`` does."""
    want = {s.replace("_", "-") for s in b.stops}
    return [c for c in checks if c.code.lower().replace("_", "-") in want]


def _write_checkpoint(b, step):
    """``out/<step>/``: each factory's layout as the step left it."""
    folder = os.path.join(b.out, step)
    os.makedirs(folder, exist_ok=True)
    for factory, lay in b.layouts.items():
        with open(os.path.join(folder, f"{factory}.fkp"), "w", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(fkp.dumps(lay))
    if step == "floorplan" and b.surface_lay is not None:
        with open(os.path.join(folder, f"{b.surface.name}.fkp"), "w", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(fkp.dumps(b.surface_lay))


def _stock_say(b, fn):
    """The build's stock and material lines (``fkcore.buildstock``), echoed; a report only,
    so a failure is one line and the build goes on."""
    from . import buildstock
    try:
        got = getattr(buildstock, fn)(b)
    except Exception as exc:                 # noqa: BLE001 - a report, never a stop
        got = [f"stock: not said ({type(exc).__name__}: {exc})"]
    for line in got:
        b.echo(line)


def _stock_points(lines, first, last):
    """(the route step before which the build says its stock, the last layout step after which it
    says it exactly): indices, or None."""
    pre = next((k for k in range(first, last + 1) if lines[k].cmd == "route"
                and not lines[k].later and not any(str(a).startswith("--try")
                                                   or str(a).startswith("--compile")
                                                   for a in lines[k].args)), None)
    lay = [k for k in range(first, last + 1) if lines[k].cmd in fkb.LAYOUT and not lines[k].later]
    return pre, (lay[-1] if pre is not None and lay else None)


#: the file a ValueError of ``hull._read_form`` names: an out/ file written before boxes and
#: runs were first and last cells
_OLD_FORM = re.compile(r"((?:frames|territories)\.json): its boxes and runs leave their last "
                       r"column and row out")


def _left_to_game(ln):
    cmd = "apply" if ln.cmd == "apply" else "diff"
    return (f"{ln.text.split()[0]}: not part of the build (it reads no game and writes none); "
            f"fk {cmd} runs it on the written layout")


def _not_run(b, rest, why):
    """The steps of ``rest`` say they did not run, instead of keeping an earlier build's
    report."""
    for later in rest:
        if later.cmd in b.written:
            continue
        with open(os.path.join(b.out, f"{later.cmd}.txt"), "w", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(f"# {later.text}   (line {later.n} of {os.path.basename(b.script)})\n"
                     f"not run: the build {why}\n")
        b.written.add(later.cmd)


def stop_requested(b, ln, rest, why):
    """A stop request taken at ``ln``: said; ``ln`` (when it wrote no report) and the steps of
    ``rest`` say they did not run."""
    said = f"stopped on request at line {ln.n} ({ln.cmd}): {why}"
    b.echo(said)
    _not_run(b, [ln] + list(rest), said)


def _stopped(b, ln, stops, rest):
    """The build stops at ``ln``: said; the steps of ``rest`` (the ones the build would have
    reached) say they did not run."""
    why = (f"stopped at line {ln.n} ({ln.cmd}): {len(stops)} {stops[0].code} "
           f"line(s), first: {stops[0]}")
    b.echo(why)
    _not_run(b, rest, why)


def run(build, root, **options):                # noqa: F811 - the module's own ``build`` is below
    """Run a build script (a function of one ``Build``) on the game folder ``root``.
    -> (exit code: 0 ran to its end, 1 stopped by a stop code's finding, 3 stopped on request;
    the ``Build``, whose values are the build's results). ``options`` are ``Build``'s."""
    with Build(root, **options) as b:
        build(b)
    return b.code, b


# -- the .fkb reader ----------------------------------------------------------------------------
def calls(text, path="<fkb>", extra=None):
    """A ``.fkb`` script as calls. -> ([Call], stop_on codes, the fkb.Line of each)."""
    lines = fkb.with_options(fkb.parse(text, path), extra)
    out, stops = [], []
    for ln in lines:
        o = fkb.opts(ln.args)
        words = tuple(o.pop("_", ()))
        if ln.cmd == "unread":
            # its FAMILY=KIND words are a build script's keywords, b.unread(hand=...)
            o.update(dict(w.split("=", 1) for w in words if "=" in w))
            words = tuple(w for w in words if "=" not in w)
        if ln.cmd == "stop_on":
            stops += list(ln.args)
        out.append(Call(ln.cmd, words, tuple(o.items()), ln.later, ln.n, ln.text))
    return out, stops, lines


def _stock_calls(lines, last=None):
    """Where a ``.fkb`` build says its stock: before the route step, after the last layout
    step (of the lines up to index ``last``). -> {index of a line: "before_route"}, {index:
    "after_cover"}"""
    pre, post = _stock_points(lines, 0, len(lines) - 1 if last is None else last)
    return ({} if pre is None else {pre: "before_route"},
            {} if post is None else {post: "after_cover"})


def run_fkb(script, cat=None, echo=print, link=None, extra=None, compiled=None, fresh=False,
            resume=True, force=None, watch=None, game=False, to=None):
    """A ``.fkb`` build script read into calls and run on a ``Build``. ``extra``: options for
    this build only (``fkb.with_options``). ``force``: None uses the saved hands
    (``read_force``). ``watch``, ``game``, ``resume``, ``fresh``, ``compiled``, ``link``:
    ``Build``'s. ``to``: the last step run (NAME, or NAME:K for its K-th time); None runs the
    whole script. -> (exit code, the ``Build``)."""
    root = os.path.dirname(os.path.abspath(script))
    with open(script, encoding="utf-8") as fh:
        cs, stops, lines = calls(fh.read(), script, extra)
    last = fkb.at([ln.cmd for ln in lines], to) if to else len(lines) - 1
    before, after = _stock_calls(lines, last)
    with Build(root, name=os.path.basename(script), cat=cat, echo=echo, force=force,
               stop_on=stops, fresh=fresh, resume=resume, link=link, compiled=compiled,
               plan=lines, script=script, watch=watch, game=game) as b:
        b.upto = last + 1
        for i, c in enumerate(cs[:last + 1]):
            if i in before:
                b.stock(before[i])
            b.step(c.step, *c.words, later=c.later, line=c.line, text=c.text,
                   **dict(c.options))
            if i in after:
                b.stock(after[i])
    return b.code, b


def to_python(text, path="<fkb>", name="build"):
    """A ``.fkb`` script written out as a Python build script: the same steps with the same
    options, to copy and change. Its game lines (``diff``, ``apply``, the live stock) are
    ``GAME``, which ``fk apply --script`` runs on the layout the build wrote."""
    cs, stops, lines = calls(text, path)
    before, after = _stock_calls(lines)
    sized = any(c.step == "size" for c in cs)
    game = tuple(" ".join([ln.cmd] + list(ln.args)) for ln in fkb.parse(text, path)
                 if fkb.game_line(ln))
    out = [f'"""{os.path.basename(path)} as a build script (fkcore.script.to_python)."""',
           "from fkcore import script", "", "",
           f"STOP_ON = {tuple(stops)!r}", f"SIZED = {sized!r}",
           "#: the game lines: fk apply LAYOUT --script runs them on the layout build(b) wrote",
           f"GAME = {game!r}", "", "",
           f"def {name}(b):"]
    for i, c in enumerate(cs):
        if i in before:
            out.append(f'    b.stock("{before[i]}")')
        method = "checks" if c.step == "report_checks" else c.step
        parts = [repr(w) for w in c.words]
        options = list(c.options)
        if c.step == "route" and availmod.is_any(str(dict(options).get("ug", "any"))):
            # a build script's route cannot read the tier line after it, as a .fkb's does:
            # --ug any is written as that line's list
            got = routestep.tier_line_list(lines, c.line)
            if got is not None:
                options = [(k, v) for k, v in options if k != "ug"] + [("ug", ",".join(got))]
        parts += [f"{k}={v!r}" for k, v in options]
        if c.later:
            parts.append("later=True")
        out.append(f"    b.{method}({', '.join(parts)})")
        if i in after:
            out.append(f'    b.stock("{after[i]}")')
    out += ["", "",
            'if __name__ == "__main__":', "    import sys",
            f"    code, _b = script.run({name}, sys.argv[1], stop_on=STOP_ON, sized=SIZED,",
            "                          name=__file__)", "    sys.exit(code)", ""]
    return "\n".join(out)


def write_python(script, out=None, force=False):
    """``fk to-python SCRIPT``: the ``.fkb`` written out beside it as a Python build script
    (``to_python``). ``out``: the file to write (the script's name with ``.py`` by default).
    ``force``: write over a file that is there. -> the path written. ``StepError`` for a
    script that does not read, ``FileExistsError`` for a file in the way."""
    out = out or (script[:-len(".fkb")] if script.endswith(".fkb") else script) + ".py"
    if os.path.exists(out) and not force:
        raise FileExistsError(f"{out} is there: --force writes over it")
    with open(script, encoding="utf-8") as fh:
        text = to_python(fh.read(), script)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return out


# -- fk build -----------------------------------------------------------------------------------
@dataclasses.dataclass
class BuildRun:
    """What ``build`` returns. ``code``: 0 the build ran to its end, 1 a stop code's finding
    ended it, 2 the script or its source is malformed (``error`` says how), 3 it stopped on
    request. ``build``: the ``Build`` (its values are the build's results), or None when the
    script did not read. ``verdict``: the build's verdict line (SPEC J5). ``taken``: the steps
    taken from the saved ones (B17)."""
    code: int
    build: object = None
    error: str | None = None
    verdict: str = ""
    taken: tuple = ()

    @property
    def findings(self):
        return self.build.findings if self.build is not None else []

    def lines(self):
        """The summary line of every step, then the verdict line (or the error)."""
        if self.build is None:
            return [f"error: {self.error}"]
        return list(self.build.log) + ([f"error: {self.error}"] if self.error else []) \
            + [self.verdict]


def load_py(path):
    """A ``.py`` build script's module: its ``build(b)`` function, and ``STOP_ON`` and
    ``SIZED`` where it has them (``to_python`` writes both)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "fk_build_" + os.path.splitext(os.path.basename(path))[0].replace(".", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, "build", None)):
        raise StepError(f"{path}: a build script defines build(b)")
    return mod


def build(script, *, extra=(), reroute=None, fresh=False, resume=True, cat=None, echo=print,
          force=None, label=None):
    """``fk build SCRIPT`` (SPEC B6, B17): the build script (a ``.fkb``, or a ``.py`` that
    defines ``build(b)``) run here, in the foreground, under the folder's watch
    (``fkcore.background.Watch``: its status file, its log, a stop asked for with ``fk build
    --stop``). The build reads source files and writes layouts; it reads no game and pastes
    nothing (B2, B3). Steps whose inputs are as they were are taken from the saved ones;
    ``resume=False`` runs every step. ``extra``: options for this build's lines (``"route
    --effort long"``); ``reroute``: nets the route step lays again. ``fresh``: nothing of the
    builds before is read. -> ``BuildRun``."""
    from . import background
    root = os.path.dirname(os.path.abspath(script))
    if not fresh and background.stopped_fresh(root):
        # the nets a stopped --fresh build laid are not the committed layout's: fresh again
        echo("fk build: the last build here was --fresh and did not reach its end; this one is "
             "--fresh too (the nets it laid were not laid for the committed layout)")
        fresh = True
    extra = list(extra) + ([f"route --again {reroute}"] if reroute else [])
    # 5.6: the last build's verdict goes first, so one that stops before its judge leaves no
    # verdict to read; a judge taken from the saved steps brings its file back
    verdict_file = os.path.join(root, "out", "judge.txt")
    if os.path.exists(verdict_file):
        os.remove(verdict_file)
    b = None
    try:
        with background.Watch(root, label=label or os.path.basename(script), echo=echo) as w:
            try:
                if script.endswith(".py"):
                    if extra:
                        raise StepError("a .py build takes no --with or --reroute: it is its "
                                        "own script, change it there")
                    mod = load_py(script)
                    code, b = run(mod.build, root, name=os.path.basename(script), cat=cat,
                                  echo=w.echo, stop_on=getattr(mod, "STOP_ON", ()),
                                  sized=getattr(mod, "SIZED", True), fresh=fresh, watch=w,
                                  resume=resume, force=force, script=script)
                else:
                    code, b = run_fkb(script, cat, echo=w.echo, extra=extra, fresh=fresh,
                                      watch=w, resume=resume, force=force)
            except (StepError, surfacemod.SurfaceError, OSError) as exc:
                w.done(2, str(exc))
                # the build's last line is its verdict, the reason in it, as when it runs to its
                # end (the error itself goes to stderr)
                verdict = f"verdict: none (the build stopped: {exc})"
                w.echo(verdict)
                return BuildRun(2, None, str(exc), verdict)
            w.done(code)
    except OSError as exc:
        return BuildRun(2, b, str(exc))
    return BuildRun(code, b, None, b.verdict_line(), tuple(b.taken))
