"""fkcore.build: the steps a build script calls (SPEC part 10).

A build script is plain Python. It calls step functions and holds what they return::

    from fkcore.build import *

    d = read_surface(game, "nauvis")         # the surface file and the committed layouts
    d = read_terrain(d, "map")
    d = elaborate(d)                          # the netlists
    d = place(d)                              # every instance placed
    d = route(d, only="stale", hand="any", ug="yellow")
    d = cover_power(d, pole="any")
    d = floorplan(d)
    d = judge(d)
    write_layout(d)

**Step data.** Every step returns a ``Draft``: the build's data as that step left it (the
surface, the ground, the netlists, the layouts, the ask tables, the verdict, the findings so
far), with the step's own result (``d.got``: the ``Netlist``, ``Placement``, ``Laid``, ...), its
report lines (``d.report``) and its findings (``d.checks``). A ``Draft`` is a value: a step never
changes the one it was given, so a script may hold several, compare them and pass on the one it
chooses (B13). ``take`` puts layouts of the script's own in a draft (B12).

**Options are Python values**: lists, sets, numbers, objects. ``hands(d, allow=["inserter",
"fast-inserter"])``, ``place(d, overlap=[("a", "b")])``, ``route(d, first=["mall/*"])``.

**Run with ``fk build SCRIPT.py``**, a script reports to a run context (``fkcore.buildrun``):
each step's result is saved and taken again on the next build when its inputs are as they
were, every step says a summary line and writes its report, a stop request is taken between
steps, and the build's last line is the verdict. Run with ``python SCRIPT.py GAME``, the same
calls return the same values and nothing else happens.

**Stopping** (J6). A step's findings stop the build only when their code is one of the draft's
stop codes: ``malformed`` always, and the ones ``stop_on`` adds. ``buildrun.Stopped`` is raised
out of the step. ``stop`` ends the build for the script's own reason.

**The game** (B2, B3). A build reads source files and writes layouts. ``fk diff`` and ``fk
apply`` compare the written layout with a game and paste it, outside the script.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os

from . import avail as availmod
from . import buildrun, cells, design, fkp, rates, routestep, snapshot, togame, transform
from . import own as ownmod
from . import route as routemod
from . import settingwords as wordsmod
from . import steps as stepsmod
from . import surface as surfacemod
from . import terrain as terrainmod
from .buildrun import Stopped, StopRequest, echo as say, step
from .catalog import Catalog
from .elaborate import Check
from .steps import StepError

__all__ = ["Draft", "Target", "Piece", "Stopped", "StopRequest", "StepError", "Check",
           "read_surface", "read_terrain", "run_models", "elaborate", "size", "asks",
           "report_rates", "place", "route", "route_try", "route_compile", "hands", "tier",
           "judge", "ends", "cover_beacons", "cover_robots", "cover_power", "floorplan",
           "checks", "report_bom", "write_layout", "stop_on", "seed", "unroute", "hold",
           "stock", "patch", "take", "find", "add", "search", "stop", "say", "read_force",
           "layout_source_changes", "PATCH_ATTR", "DEFAULT_CHECKS"]

#: the ``.fkp`` row attribute of a piece a patch or the script set: its value is the name
PATCH_ATTR = routestep.PATCH_ATTR
DEFAULT_CHECKS = stepsmod.DEFAULT_CHECKS
#: in out/: the source ``write_layout``'s ``.fkp`` files came from
_LAID_FILE = "layout-source.json"
#: the source files of a game codebase (beside the build script): what a layout is laid from
_SOURCE_EXT = (".fk", ".surface", ".json", ".model.py")
_FORCE_FILE = togame.FORCE_FILE


class _Frozen(dict):
    """A step data mapping: read it, copy it (``dict(m)``), never change it in place (a step's
    result is a value, B13: the drafts before and after a step share their unchanged parts)."""

    def _no(self, *_a, **_k):
        raise TypeError("step data is a value: copy it (dict(d.layouts)) and pass the copy on "
                        "(take, dataclasses.replace)")

    __setitem__ = __delitem__ = clear = pop = popitem = setdefault = update = _no

    def __reduce__(self):
        return (_Frozen, (dict(self),))

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        import copy
        return _Frozen(copy.deepcopy(dict(self), memo))


def _fz(m):
    return m if isinstance(m, _Frozen) else _Frozen(m or {})


_MAPS = ("previous", "flats", "layouts", "renames", "tables", "judged", "ends", "net_settings",
         "allow_caps", "unread", "created", "stock_estimate", "stock_over", "source")


@dataclasses.dataclass(frozen=True, eq=False)
class Draft:
    """The build's data as a step left it (the module's docstring). Every field is a value the
    steps read and return; a step returns a new ``Draft`` and never changes the one it was
    given.

    The game folder: ``root``; ``cat``: the catalog. ``fresh``: nothing of the builds before is
    read. ``force``: the ``steps.Force`` the script gave ``read_surface``, or None for the saved
    one (``force_now``). ``avail``: what robots can build (``out/avail.json``, an
    ``avail.Snapshot``); ``unread``: {family: kind} that ``any`` takes with no stock read.
    ``stops``: the finding codes that stop the build.

    The design: ``surface`` (the ``surface.SurfaceFile``), ``previous`` ({factory: the committed
    layout}), ``ground`` (the ``terrain.Terrain`` or None), ``terrain`` (its blocked tiles),
    ``terrain_name``, ``flats`` ({factory: netlist}), ``sized`` (the size step's ``Sizing``),
    ``layouts`` ({factory: layout}), ``renames`` ({factory: {old path: new path}}), ``tables``
    ({factory: AskTable}), ``judged`` ({factory: Judged}), ``verdict`` (``steps.Verdict``),
    ``ends`` ({factory: Ends}), ``net_settings`` ({factory: {scope: NetSettings}} the route
    step routed under), ``hand_requested`` (the route step's ``hand``), ``allow_caps`` (the
    hands and tier steps' allow lists that leave a rung out, as the judge names them),
    ``tier_allow`` (the tiers the last tier step allowed), ``surface_layout`` and ``composed``
    (the floorplan's), ``found`` (((step, Check), ...) of every step so far), ``own`` (the
    script's findings, ``find``, for the next ``checks``), ``added`` (((factory, text, name),
    ...) the script added to the source, ``add``), ``created`` (what ``add`` named),
    ``source`` ({source file: sha1} as the build began).

    The step's own: ``step`` (its name), ``got`` (its ``fkcore.steps`` result), ``report`` (its
    report lines), ``checks`` (its findings). ``key``: the content key the run context saved it
    under (None outside ``fk build``, or for a draft the script made itself)."""
    root: str
    cat: object = None
    fresh: bool = False
    force: object = None
    avail: object = None
    unread: dict = dataclasses.field(default_factory=dict)
    stops: frozenset = frozenset({"malformed"})
    surface: object = None
    previous: dict = dataclasses.field(default_factory=dict)
    ground: object = None
    terrain: frozenset = frozenset()
    terrain_name: str | None = None
    flats: dict = dataclasses.field(default_factory=dict)
    sized: object = None
    layouts: dict = dataclasses.field(default_factory=dict)
    renames: dict = dataclasses.field(default_factory=dict)
    tables: dict = dataclasses.field(default_factory=dict)
    judged: dict = dataclasses.field(default_factory=dict)
    verdict: object = None
    ends: dict = dataclasses.field(default_factory=dict)
    net_settings: dict = dataclasses.field(default_factory=dict)
    hand_requested: str | None = None
    allow_caps: dict = dataclasses.field(default_factory=dict)
    tier_allow: tuple | None = None
    surface_layout: object = None
    composed: object = None
    rates_runs: int = 0
    found: tuple = ()
    own: tuple = ()
    added: tuple = ()
    created: dict = dataclasses.field(default_factory=dict)
    source: dict = dataclasses.field(default_factory=dict)
    stock_read: object = False
    stock_estimate: dict = dataclasses.field(default_factory=dict)
    stock_over: dict = dataclasses.field(default_factory=dict)
    step: str = ""
    got: object = None
    report: tuple = ()
    checks: tuple = ()
    key: str | None = dataclasses.field(default=None, init=False, repr=False)

    def __post_init__(self):
        for name in _MAPS:
            object.__setattr__(self, name, _fz(getattr(self, name)))
        object.__setattr__(self, "stops", frozenset(self.stops))

    # -- the run context's pickling: the caches are not data --------------------------------------
    def __getstate__(self):
        return {f.name: getattr(self, f.name) for f in dataclasses.fields(self)}

    def __setstate__(self, state):
        for k, v in state.items():
            object.__setattr__(self, k, v)

    # -- reading it ---------------------------------------------------------------------------
    out = property(lambda self: os.path.join(self.root, "out"))
    surface_lay = property(lambda self: self.surface_layout)
    findings = property(lambda self: [c for _s, c in self.found])
    #: what the old build's helpers read: no plan is known ahead in a Python script
    plan = None
    lines = ()
    compiled = None

    def echo(self, line):
        say(line)

    @property
    def modules(self):
        return stepsmod.modules_of(self.surface, self.root)

    def force_now(self):
        """The force's hands (``steps.Force``): ``read_surface``'s ``force``, else the ones saved
        in ``out/force.json``, else hands of 1."""
        if self.force is not None:
            return self.force
        return _saved_force(self.root)[0]

    def model(self, factory):
        """The nominal rate model of ``flats[factory]``, solved once per netlist."""
        cache = self.__dict__.setdefault("_models", {})
        flat = self.flats[factory]
        got = cache.get(factory)
        if got is None or got[0] is not flat:
            got = cache[factory] = (flat, rates.solve(flat))
        return got[1]

    def added_paths(self):
        """{source path: the text the script added to it} (``add``)."""
        if not self.added or self.surface is None:
            return {}
        mods = {m.factory: m.path for m in self.modules}
        out = {}
        for factory, text, _name in self.added:
            if factory in mods:
                out[mods[factory]] = out.get(mods[factory], "") + "\n" + text.rstrip("\n") + "\n"
        return out

    # -- making the next one ------------------------------------------------------------------
    def next(self, name, got, lines, checks, **changes):
        """The draft a step returns: ``changes`` laid over this one, with the step's own."""
        checks = tuple(checks)
        return dataclasses.replace(self, step=name, got=got, report=tuple(lines), checks=checks,
                                   found=self.found + tuple((name, c) for c in checks),
                                   **changes)

    def result(self, got, lines, checks):
        """This draft, unchanged, with a later step's report (``buildrun``: a later step that
        failed)."""
        return self.next(self.step, got, lines, checks)

    def said(self, lines):
        """This draft with its report lines replaced (the run context adds what ``any``
        chose)."""
        d = dataclasses.replace(self, report=tuple(lines))
        object.__setattr__(d, "key", self.key)
        return d


def _saved_force(root):
    """(``steps.Force``, the saved record or None) of ``<root>/out/force.json``."""
    try:
        with open(os.path.join(root, "out", _FORCE_FILE), encoding="utf-8") as fh:
            saved = json.load(fh)
        hand, bulk = int(saved["hand"]), int(saved["bulk_hand"])
    except (OSError, ValueError, KeyError, TypeError):
        return stepsmod.Force(note=f"inserter hands 1 (no out/{_FORCE_FILE}: no diff has saved "
                                   "the force's yet; read_surface(force=...) sets them)"), None
    when = (f"in the plan's sim at tick {saved['tick']}" if saved.get("from") == "fk sim play"
            and "tick" in saved else "at the last diff")
    return stepsmod.Force(hand, bulk, note=(
        f"inserter hands {hand}, bulk {bulk} (force {saved.get('force', '?')}'s research "
        f"{when}, out/{_FORCE_FILE})")), saved


def read_force(root):
    """The force's hands as the last ``fk diff`` (or ``fk sim play``) saved them in
    ``<root>/out/force.json``, or ``Force()`` (hands of 1) with none saved."""
    return _saved_force(root)[0]


def _need_draft(d, what):
    if not isinstance(d, Draft):
        raise StepError(f"{what} takes step data first (what read_surface and the steps after "
                        f"it return), got {type(d).__name__}")


def _factories(d):
    if d.surface is None:
        raise StepError("no surface read yet: a build starts with read_surface")
    return [p for p in d.surface.places.values() if p.lifecycle != "retired"]


def _modules(d):
    _factories(d)
    return stepsmod.modules_of(d.surface, d.root)


class _Lazy(dict):
    """A mapping whose values are made on first read."""

    def __init__(self, make):
        super().__init__()
        self._make = make

    def get(self, key, default=None):
        if key not in self:
            self[key] = self._make(key)
        got = self[key]
        return default if got is None else got


def _models(d):
    return _Lazy(lambda factory: d.model(factory) if factory in d.flats else None)


def _blocked(d):
    def make(factory):
        lay = d.layouts.get(factory)
        return routestep.frame_blocked(d, factory, lay.size) if lay is not None else frozenset()
    return _Lazy(make)


def _words(v, what):
    """A list option: a list, tuple or set of names (one name alone is a list of one)."""
    if v is None:
        return None
    if isinstance(v, str):
        return [v]
    try:
        return [str(x) for x in v]
    except TypeError:
        raise StepError(f"{what}: a list of names, got {v!r}") from None


def _count(v, what, lo=0):
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, int):
        raise StepError(f"{what}: a whole number, got {v!r}")
    if v < lo:
        raise StepError(f"{what}: at least {lo}, got {v}")
    return v


def _hands(d, hand=None, bulk_hand=None):
    """(hand, bulk hand, note): a number as given; None the force's (``Draft.force_now``)."""
    want = {k: _count(v, k, lo=1) for k, v in (("hand", hand), ("bulk_hand", bulk_hand))
            if v is not None}
    h, b, note = 1, 1, ""
    if len(want) < 2:
        f = d.force_now()
        h, b, note = f.hand, f.bulk_hand, f.note
    if want:
        note = "inserter hands as given" if len(want) == 2 else note
    return want.get("hand", h), want.get("bulk_hand", b), note


def _research(d, hand=None, bulk_hand=None):
    """(the line saying which research reads the hand and tier steps used; None when what
    robots can build was read, else the sentence saying it was not)."""
    snap = availmod.snapshot()
    if hand is not None and bulk_hand is not None:
        hands_ = "hand sizes as given (hand=, bulk_hand=)"
    elif d.force is not None:
        hands_ = "hand sizes as the build was given them (read_surface(force=))"
    else:
        f = _saved_force(d.root)[1]
        if f is not None:
            hands_ = (f"hand sizes from out/{_FORCE_FILE}"
                      + (f" (tick {f['tick']}" + (f", {f['from']}" if f.get("from") else "") + ")"
                         if f.get("tick") is not None else " (no tick saved)"))
        else:
            hands_ = f"no hand sizes read (no out/{_FORCE_FILE}): hands of 1 assumed"
    if snap.sup is not None:
        avail = (f"what robots can build from out/avail.json (tick {snap.tick}"
                 + (f", {snap.when}" if snap.when else "") + ")")
    else:
        avail = ("no out/avail.json: what robots can build is not known, every rung taken as "
                 "buildable")
    line = f"research: {hands_}; {avail}"
    if snap.sup is None:
        return line, "research not known (no out/avail.json)"
    return line, None


def _source_files(root):
    """{file: sha1} of the game codebase's source files in ``root`` (as the build holds them)."""
    out = {}
    for name in sorted(os.listdir(root)):
        full = os.path.join(root, name)
        if name.endswith(_SOURCE_EXT) and os.path.isfile(full):
            out[name] = hashlib.sha1(snapshot.read_bytes(full)).hexdigest()
    return out


def layout_source_changes(game):
    """What changed in the source of the placed factories (their modules' ``.fk``, the surface
    file) since write_layout last wrote the ``.fkp`` files, one line each; [] when nothing did or
    no build has said what it wrote from."""
    try:
        with open(os.path.join(game, "out", _LAID_FILE), encoding="utf-8") as fh:
            was = json.load(fh)["files"]
        sf = surfacemod.load_game(game)
    except (OSError, ValueError, KeyError, TypeError, surfacemod.SurfaceError):
        return []
    now = _source_files(game)
    lines = []
    for name in sorted(set(was) | set(now)):
        if was.get(name) == now.get(name):
            continue
        how = "changed" if name in was and name in now else "added" if name in now \
            else "removed"
        mods = sorted({p.module for p in sf.places.values()
                       if p.lifecycle != "retired" and f"{p.module}.fk" == name})
        if mods:
            lines.append(f"{name} {how} since {mods[0]}.fkp was written: this look judges the "
                         f"design as last written, and the next fk build lays out the change")
        elif name.endswith(".surface"):
            lines.append(f"{name} {how} since the .fkp files were written: this look judges the "
                         f"design as last written, and the next fk build lays out the change")
    return lines


# -- the steps -------------------------------------------------------------------------------------
def _unread_picks(picks):
    """``unread={"hand": "fast-inserter", "pole": "medium-electric-pole"}`` checked."""
    out = {}
    for fam, kind in dict(picks or {}).items():
        if fam not in availmod.FAMILIES or not kind or availmod.is_any(str(kind)):
            raise StepError(f"read_surface(unread={{{fam!r}: {kind!r}}}): FAMILY: KIND, the "
                            f"kind any takes when no stock was read, for the families "
                            f"{', '.join(sorted(availmod.FAMILIES))} (e.g. unread={{'hand': "
                            f"'fast-inserter', 'pole': 'medium-electric-pole'}})")
        out[fam] = str(kind)
    return out


@step("read_surface")
def read_surface(root, name, *, fresh=False, force=None, unread=None, cat=None) -> Draft:
    """The surface file ``name`` of the game folder ``root`` and the committed layouts: the
    first step of a build. ``fresh``: nothing of the builds before is read. ``force``: a
    ``steps.Force`` (the hands the route, hands, tier, judge and rates steps use; None: the
    ones ``fk diff`` saved). ``unread``: {family: kind} that ``any`` takes while no stock was
    read (out/avail.json), e.g. ``{"hand": "fast-inserter", "pole": "medium-electric-pole"}``.
    ``cat``: the catalog (loaded when not given)."""
    if not isinstance(root, str) or not os.path.isdir(root):
        raise StepError(f"read_surface: {root!r} is no game folder")
    if not name:
        raise StepError("read_surface(root, name): name the surface file")
    root = os.path.abspath(root)
    picks = _unread_picks(unread)
    avail = availmod.load(root)
    d = Draft(root, cat or Catalog.load(), fresh=bool(fresh), force=force, avail=avail,
              unread=picks)
    with buildrun._env(d):
        got = stepsmod.read_surface(root, name, fresh=bool(fresh))
        source = _source_files(root)
    lines = list(got.lines)
    if picks:
        said = ", ".join(f"{f}={n}" for f, n in sorted(picks.items()))
        lines.append(f"unread {said}: " + ("not used (the stock was read: any chooses from it)"
                                            if avail.sup is not None else
                                            "what any takes, since no stock was read "
                                            "(out/avail.json)"))
    return d.next("read_surface", got, lines, got.checks, surface=got.surface,
                  previous=dict(got.previous), source=source)


@step("read_terrain")
def read_terrain(d, name="none", *, reach=False) -> Draft:
    """The ground: the terrain file ``name`` (``none``: paper). ``reach``: mark the tiles the
    player cannot reach."""
    _need_draft(d, "read_terrain")
    got = stepsmod.read_terrain(d.root, name, d.cat, reach=bool(reach), surface=d.surface)
    ch = {}
    if got.terrain is not None:
        ch = dict(ground=got.terrain, terrain=frozenset(got.blocked), terrain_name=name)
    return d.next("read_terrain", got, got.lines, got.checks, **ch)


@step("run_models")
def run_models(d) -> Draft:
    """The model scripts (``<module>.model.py``): found and said; the toolkit runs none."""
    _need_draft(d, "run_models")
    found = [p.module for p in _factories(d)
             if os.path.exists(os.path.join(d.root, f"{p.module}.model.py"))]
    if not found:
        return d.next("run_models", None, ["no model scripts (<module>.model.py); parameters "
                                           "are as written in the .fk"], [])
    return d.next("run_models", None,
                  [f"model scripts found and not run (the toolkit runs none): "
                   f"{', '.join(found)}"],
                  [Check("model", ", ".join(found), "model scripts are not run yet")])


@step("elaborate")
def elaborate(d, *, sized=True) -> Draft:
    """The source to netlists (``steps.elaborate``). ``sized``: read the counts the last
    build's size step chose for the ``n=auto`` rows (False: a build with no size step)."""
    _need_draft(d, "elaborate")
    got = stepsmod.elaborate(_modules(d), d.cat, dict(d.previous), sized=bool(sized))
    return d.next("elaborate", got, got.lines, got.checks, flats=dict(d.flats, **got.flats))


@step("size")
def size(d, *, payback=0.0) -> Draft:
    """The counts of the ``n=auto`` rows (``steps.size``): the fewest machines that meet the
    surface's targets, the asserts and what each row's consumers ask. ``payback``: seconds, or a
    duration such as ``"30min"``."""
    _need_draft(d, "size")
    _factories(d)
    secs = 0.0
    if payback:
        if isinstance(payback, (int, float)) and not isinstance(payback, bool):
            secs = float(payback)
        else:
            from .wait import parse_duration
            try:
                secs = parse_duration(str(payback))
            except ValueError as exc:
                raise StepError(f"size(payback={payback!r}): {exc}") from None
    got = stepsmod.size(dict(d.flats), _modules(d), d.cat, dict(d.previous), surface=d.surface,
                        ground=d.ground, payback=secs)
    ch = {}
    if got.sizing is not None:
        ch = dict(flats=dict(d.flats, **got.flats), sized=got.sizing)
    return d.next("size", got, got.lines, got.checks, **ch)


@step("report_rates")
def report_rates(d, *, hand=None, bulk_hand=None) -> Draft:
    """The nominal rate model per factory and, once laid out, the routed rates
    (``steps.report_rates``). ``hand``, ``bulk_hand``: the inserter hand sizes (None: the
    force's). Called again, it adds as checks only what is new."""
    _need_draft(d, "report_rates")
    runs = d.rates_runs + 1
    force = None
    if any(d.layouts.get(f) is not None for f in d.flats):
        h, b, note = _hands(d, hand, bulk_hand)
        force = stepsmod.Force(h, b, note=note)
    got = stepsmod.report_rates(dict(d.flats), d.cat, models=_models(d), layouts=dict(d.layouts),
                                surface=d.surface, sizing=d.sized, force=force,
                                again=runs > 1, tables=dict(d.tables))
    return d.next("report_rates", got, got.lines, got.checks, rates_runs=runs)


@step("asks")
def asks(d) -> Draft:
    """The ask table of each factory (SPEC part 5, ``steps.asks``): ``d.tables``."""
    _need_draft(d, "asks")
    lines, checks, tables = [], [], {}
    for factory, flat in d.flats.items():
        t = tables[factory] = stepsmod.asks(flat, d.cat)
        lines.append(f"{factory}: {t.lines[0]}")
        lines += t.lines[1:]
        checks += [Check(c.code, f"{factory}: {c.where}", c.msg, c.line) for c in t.checks]
    return d.next("asks", tables, lines, checks, tables=tables)


@step("judge")
def judge(d, *, hand=None, bulk_hand=None, capped=()) -> Draft:
    """Every laid-out factory's routes graded against its ask table (SPEC part 6,
    ``steps.judge``) and the build's verdict (``d.verdict``; its line ends the report).
    ``capped``: settings that cap the toolkit's effort in this build, as the verdict names them,
    beside the ones the build's own steps imply."""
    _need_draft(d, "judge")
    h, b, note = _hands(d, hand, bulk_hand)
    capped = list(_words(capped, "judge(capped=)") or [])
    if d.hand_requested and not availmod.is_any(d.hand_requested):
        capped.insert(0, stepsmod.Cap("route", (d.hand_requested,)))
    capped += [w for w in d.allow_caps.values() if w not in capped]
    lines, checks, nets, judged = [], [], [], {}
    for factory, flat in d.flats.items():
        lay = d.layouts.get(factory)
        if lay is None:
            continue
        table = d.tables.get(factory) or stepsmod.asks(flat, d.cat)
        lead = f"{factory} net "
        failed = {c.where[len(lead):]: c.msg for st, c in d.found
                  if st == "route" and c.code == "no-route" and c.where.startswith(lead)}
        lads = d.net_settings.get(factory) or wordsmod.resolve(flat)
        sctx = routemod.RouteCtx(net_settings=dict(lads))
        limits = {n: lim for n in flat.nets
                  for lim in [wordsmod.limits(sctx.settings_of(n))] if lim}
        j = judged[factory] = stepsmod.judge(
            flat, lay, d.cat, table, force=stepsmod.Force(h, b, note=note), failed=failed,
            capped=capped, settings=limits,
            seeds=routestep.designer_keys(d.out, factory, lay))
        nets += j.nets.values()
        lines.append(f"{factory}: {j.lines[0]}")
        lines += j.lines[1:]
        checks += [Check(c.code, f"{factory} {c.where}", c.msg, c.line) for c in j.checks]
    verdict = stepsmod.Verdict.of(nets)
    lines.append(verdict.line)
    return d.next("judge", judged, lines, checks, judged=judged, verdict=verdict)


@step("ends")
def ends(d) -> Draft:
    """Every end of each laid-out factory (SPEC E1, ``steps.ends``): ``d.ends``."""
    _need_draft(d, "ends")
    lines, checks, found = [], [], {}
    for factory, flat in d.flats.items():
        lay = d.layouts.get(factory)
        if lay is None:
            continue
        got = found[factory] = stepsmod.ends(flat, lay, d.cat)
        lines.append(f"{factory}: {got.lines[0]}")
        lines += got.lines[1:]
        checks += [Check(c.code, f"{factory} {c.where}", c.msg, c.line) for c in got.checks]
    return d.next("ends", found, lines, checks, ends=found)


def _pairs(overlap):
    out = set()
    for pair in overlap or ():
        two = [str(x) for x in pair] if not isinstance(pair, str) else None
        if two is None or len(two) != 2:
            raise StepError(f"place(overlap=...): pairs of sealed instance paths, "
                            f"[('a', 'b'), ...], got {pair!r}")
        out.add(frozenset(two))
    return out


@step("place")
def place(d, *, overlap=()) -> Draft:
    """Every instance placed by its ``@(x, y)`` hint (``steps.place``). ``overlap``: pairs of
    sealed instances that may overlap, ``[("a", "b"), ...]``."""
    _need_draft(d, "place")
    got = stepsmod.place(dict(d.flats), _modules(d), d.cat, dict(d.previous), ground=d.ground,
                         allowed=_pairs(overlap))
    return d.next("place", got, got.lines, got.checks, flats=dict(d.flats, **got.flats),
                  previous=dict(d.previous, **got.previous),
                  renames=dict(d.renames, **got.renames),
                  layouts=dict(d.layouts, **got.layouts))


@step("route")
def route(d, *, only="all", effort="normal", hand="any", module="", again=(), ug="any",
          group_budget=None, first=(), skip=(), retry_failed="changed", failed="keep",
          area=None, store=None, reuse_lab=False, pipe="", keep="", avoid=None, within=None,
          for_nets=(), cost=None, settings="", hands=None) -> Draft:
    """Every laid-out factory's nets routed (``fkcore.routestep``, SPEC U2): the net files,
    what stands, what is stale.

    ``only``: ``"all"``, or ``"stale"`` (keep every route that still fits, route the rest).
    ``effort``: ``"normal"`` or ``"high"``. ``hand``: the inserter the route lays (``"any"``:
    the lowest the network can build; the hands step may raise it). ``module``: a sealed
    instance whose nets alone are laid again. ``again``: nets laid again (names, instance
    paths, ``"all"``). ``ug``: the fastest belt tier a ribbon's tunnels take (a tier, a list of
    them, or ``"any"``: the tiers the last tier step allowed). ``group_budget``: what a failed
    fluid net's other orders get. ``first``, ``skip``: net patterns routed first, or left to
    the player. ``retry_failed``: ``"changed"``, ``"always"``, ``"never"``. ``failed``:
    ``"keep"`` (a net that fails keeps the route that stood) or ``"drop"``. ``area``: (x0, y0,
    x1, y1), only the nets there are routed. ``store``: the compile store folder (None: the
    game's ``out/compiled``; ``False``: none). ``reuse_lab``: read the lab builds' stores too.
    ``pipe``: the pipe material. ``keep``: ``"standing"`` holds every net with carriers
    standing. ``avoid``, ``within``: footprint expressions (``fk fp``) for ``for_nets``, or
    every net. ``cost``: {price key: price} (``route.PRICE_KEYS``). ``settings``: the build's
    settings (``fkcore.settingwords``: ``"far off, ground weight 2"``). ``hands``: the kinds a
    carry hand may be."""
    _need_draft(d, "route")
    o = dict(only=only, effort=effort, hand=hand, module=module, again=again, ug=ug,
             group_budget=group_budget, first=first, skip=skip, retry_failed=retry_failed,
             failed=failed, area=area, store=store, reuse_lab=reuse_lab, pipe=pipe, keep=keep,
             avoid=avoid, within=within, for_nets=for_nets, cost=cost, settings=settings,
             hands=hands)
    got = routestep.route_step(d, o)
    found = d.found
    if got.clear_clog:
        found = tuple((st, c) for st, c in found
                      if not (c.code == "CLOG" and c.where in got.clear_clog))
    return dataclasses.replace(d, found=found).next(
        "route", got, got.lines, got.checks, layouts=dict(d.layouts, **got.layouts),
        net_settings=dict(d.net_settings, **got.net_settings), hand_requested=got.hand_word)


@step("route_try")
def route_try(d, a, b) -> Draft:
    """How a belt would go from tile ``a`` to tile ``b`` ((x, y) each) on the design as it
    stands: a question; nothing is laid. The draft comes back as it was, with the answer as
    its report."""
    _need_draft(d, "route_try")
    lines = routestep.route_try(d, tuple(a), tuple(b))
    return d.next("route_try", None, lines, [])


@step("route_compile", save=False)
def route_compile(d, module, *, hand="any", cost=None, settings="") -> Draft:
    """Every placed sealed instance of ``module`` routed alone and stored in the compile store
    (``fkcore.compiled``); a twin routes once. Nothing is laid: the draft comes back as it
    was, with the report."""
    _need_draft(d, "route_compile")
    lines, checks = routestep.route_compile(d, str(module), str(hand), cost, settings)
    return d.next("route_compile", None, lines, checks)


def _allow_cap(kind, allow):
    return stepsmod.Cap(kind, tuple(allow))


def _keep_designers(d, laid, step_name):
    """SPEC S3: a row marked the designer's (``patch=``: a patch's, or one ``take`` marked) that
    the step ``step_name`` re-set under its key is put back as it was. A row the step removed is
    not (the route step lays a net anew; S7 is the router's). ``laid``: {factory: the layout
    the step returned}. -> (every factory's layout, the report lines saying what stands)."""
    out, lines = dict(d.layouts, **laid), []
    for f, lay in d.layouts.items():
        new = laid.get(f)
        if new is None:
            continue
        back = {}
        for key, was in lay.entities.items():
            if not was.attrs.get(PATCH_ATTR):
                continue
            now = new.entities.get(key)
            if now is not None and now != was:
                back[key] = was
                lines.append(f"{f} {key}: {was.name} stands as {was.attrs[PATCH_ATTR]!r} left "
                             f"it ({step_name} had " + (f"laid {now.name}" if now.name != was.name
                                                       else "re-set it") + ")")
        if back:
            out[f] = new.copy(entities=dict(new.entities, **back))
    for line in lines:
        say(f"      {line}")
    return out, (["", "the designer's pieces:"] + [f"  {x}" for x in lines] if lines else [])


@step("hands")
def hands(d, mode="minimize", *, allow=None, downgrade=False, hand=None,
          bulk_hand=None) -> Draft:
    """Every short hand by what its connector carries (``steps.hands``): the lowest rung the
    network can build, raised only where the routed flow needs more. ``mode``: ``"minimize"``
    or ``"maximize"`` (the top rung everywhere). ``allow``: the rungs, required (e.g.
    ``["inserter", "fast-inserter", "bulk-inserter"]``). ``downgrade``: a hand may go below the
    committed one. ``hand``, ``bulk_hand``: the force's hand sizes (None: the saved ones)."""
    from . import hands as handsmod
    _need_draft(d, "hands")
    if allow is None:
        raise stepsmod.hands_allow_missing(mode)
    allow = _words(allow, "hands(allow=)")
    stepsmod.check_hands(d.cat, mode, allow)
    caps = dict(d.allow_caps)
    if mode != "maximize" and allow and not set(handsmod.HANDS) <= set(allow):
        caps["hands"] = _allow_cap("hands", allow)
    else:
        caps.pop("hands", None)
    h, b, note = _hands(d, hand, bulk_hand)
    gate = availmod.buildable if availmod.snapshot().sup is not None else None
    said, lacks = _research(d, hand, bulk_hand)
    got = stepsmod.hands(dict(d.layouts), dict(d.flats), d.cat, mode=mode, allow=allow, hand=h,
                         bulk_hand=b, downgrade=bool(downgrade), previous=dict(d.previous),
                         models=_models(d), route_hand=d.hand_requested, buildable=gate,
                         note=note, tables=dict(d.tables), research=lacks,
                         net_settings=dict(d.net_settings))
    if lacks:
        said += "; a hand the committed layout has keeps its rung (a read would judge it)"
    lays, kept = _keep_designers(d, got.layouts, "hands")
    return d.next("hands", got, got.lines + [said] + kept, got.checks, layouts=lays,
                  allow_caps=caps)


@step("tier")
def tier(d, mode="minimize", *, allow=None, red=None, blue=None, turbo=None, every=False,
         downgrade=False, hand=None, bulk_hand=None) -> Draft:
    """Belt tiers per connector (``steps.tier``). ``mode``: ``"minimize"``, ``"maximize"`` or
    ``"yellow"``. ``allow``: the tiers it may use, required unless the mode is yellow (e.g.
    ``["yellow", "red"]``). ``red``, ``blue``, ``turbo``: at most this many entities gain the
    tier. ``every``: every lane, not only the ones a route laid. ``downgrade``: a belt may go
    below the tier it has. ``hand``, ``bulk_hand``: as for ``report_rates``."""
    from . import tiers
    _need_draft(d, "tier")
    if allow is None:
        stepsmod.check_tier(mode, None)
        allow = ["yellow"]
    allow = _words(allow, "tier(allow=)")
    stepsmod.check_tier(mode, allow)
    caps = dict(d.allow_caps)
    if mode == "yellow" or not set(tiers.TIERS) <= set(allow):
        caps["tier"] = (_allow_cap("tier", ["yellow"]) if mode == "yellow"
                        else _allow_cap("tier", allow))
    else:
        caps.pop("tier", None)
    budgets = {t: _count(v, f"tier({t}=)") for t, v in (("red", red), ("blue", blue),
                                                         ("turbo", turbo)) if v is not None}
    h, b, note = _hands(d, hand, bulk_hand)
    got = stepsmod.tier(dict(d.layouts), dict(d.flats), d.cat, mode=mode, allow=allow,
                        budgets=budgets, hand=h, bulk_hand=b, downgrade=bool(downgrade),
                        every=bool(every), models=_models(d), note=note, tables=dict(d.tables))
    lays, kept = _keep_designers(d, got.layouts, "tier")
    return d.next("tier", got, got.lines + [_research(d, hand, bulk_hand)[0]] + kept, got.checks,
                  layouts=lays, allow_caps=caps,
                  tier_allow=tuple(["yellow"] if mode == "yellow" else allow))


@step("cover_power")
def cover_power(d, *, pole="medium-electric-pole", robust=None, seed=None, area=None,
                trim=True, flat=False, check=False) -> Draft:
    """Poles for every electric entity (``steps.cover_power``, SPEC part 16), laid from this
    layout alone. ``pole``: the kinds allowed, first preferred (a name, a list, or ``"any"``).
    ``robust``: 1, 2 or ``"x%"``. ``seed``: (x, y) in the factory's frame, or True for the
    ``power grid`` pole. ``area``: the width a loss blanks. ``trim``: poles that power nothing
    built are marked dnp. ``flat``: one pass, not unit by unit. ``check``: lay nothing and judge
    the design's own poles."""
    _need_draft(d, "cover_power")
    poles = _words(pole, "cover_power(pole=)")
    if seed is not None and seed is not True:
        seed = ",".join(str(int(v)) for v in seed)
    got = stepsmod.cover_power(
        dict(d.layouts), dict(d.flats), d.cat, pole=poles, robust=robust, seed=seed, area=area,
        trim=bool(trim), flat=bool(flat), check=bool(check), surface=d.surface, ground=d.ground,
        blocked=_blocked(d))
    lays, kept = _keep_designers(d, got.layouts, "cover_power")
    d2 = dataclasses.replace(d, layouts=lays)
    olines, ochecks, over = _over_stock(d2, "cover_power", "power", _why_poles)
    return d.next("cover_power", got, got.lines + olines + kept, got.checks + ochecks,
                  layouts=lays, stock_over=over)


def _infra(d):
    """The surface .fkp's own entities (the kit's roboport, the bridge), as last written."""
    path = os.path.join(d.root, f"{d.surface.name}.fkp") if d.surface is not None else None
    if path is None or not os.path.exists(path):
        return []
    return list(fkp.load(path).entities.values())


@step("cover_robots")
def cover_robots(d, mode=None, *, roboport="roboport") -> Draft:
    """Roboports for each factory (``steps.cover_robots``, SPEC part 16): ``mode``
    ``"logistic"`` (every logistic chest and ``logistic=`` gate in a logistic area) or
    ``"build"`` (every entity in a construction area). ``roboport``: the prototype. Before
    ``cover_power``, so the poles power them."""
    _need_draft(d, "cover_robots")
    free = d.surface is not None and d.surface.free
    got = stepsmod.cover_robots(dict(d.layouts), dict(d.flats), d.cat, mode=mode,
                                roboport=roboport, surface=d.surface,
                                infra=() if free else _infra(d), blocked=_blocked(d))
    lays, kept = _keep_designers(d, got.layouts, "cover_robots")
    d2 = dataclasses.replace(d, layouts=lays)
    olines, ochecks, over = _over_stock(d2, "cover_robots", "robots", _why_ports)
    return d.next("cover_robots", got, got.lines + olines + kept, got.checks + ochecks,
                  layouts=lays, stock_over=over)


@step("cover_beacons")
def cover_beacons(d, *, beacon="beacon") -> Draft:
    """Beacons for every machine whose source asks for them (``steps.cover_beacons``), laid from
    this layout alone. After ``place`` and before ``route``."""
    _need_draft(d, "cover_beacons")
    got = stepsmod.cover_beacons(dict(d.layouts), dict(d.flats), d.cat, beacon=beacon,
                                 blocked=_blocked(d))
    lays, kept = _keep_designers(d, got.layouts, "cover_beacons")
    return d.next("cover_beacons", got, got.lines + kept, got.checks, layouts=lays)


def _write_domains(d, got):
    """``out/power-domains.json``: each power domain's poles on the surface, for run stats."""
    path = os.path.join(d.root, "out", "power-domains.json")
    if not got:
        if os.path.exists(path):
            os.remove(path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"domains": got}, fh, sort_keys=True)
        fh.write("\n")


@step("floorplan")
def floorplan(d, *, bridge_power=None) -> Draft:
    """The plots composed on the surface (``steps.floorplan``): one owner of every tile.
    ``bridge_power``: None, True (medium poles) or a pole kind: the networks are joined by a
    pole bridge."""
    _need_draft(d, "floorplan")
    sf = d.surface
    infra_path = os.path.join(d.root, f"{sf.name}.fkp")
    infra = fkp.load(infra_path) if os.path.exists(infra_path) else None
    got = stepsmod.floorplan(sf, dict(d.layouts), dict(d.flats), d.cat,
                             bridge_power=bridge_power, infra=infra, ground=d.ground,
                             previous=dict(d.previous), blocked=_blocked(d))
    _write_domains(d, got.domains)
    return d.next("floorplan", got, got.lines, got.checks,
                  layouts=dict(d.layouts, **got.layouts), surface_layout=got.surface_layout,
                  composed=got.composed)


@step("report_checks")
def checks(d, which=DEFAULT_CHECKS, extra=()) -> Draft:
    """The checks the script chose (SPEC B10): ``which`` names some of ``DEFAULT_CHECKS`` (all
    of them by default); ``extra``, the script's own (each a ``Check``, or a function
    ``(layouts, flats, cat) -> [Check]``), and the findings ``find`` added, are reported with
    the rest; then every finding of the build so far."""
    _need_draft(d, "checks")
    mine = tuple(d.own) + tuple(extra or ())
    got = stepsmod.checks(dict(d.layouts), dict(d.flats), d.cat, composed=d.composed,
                          surface=d.surface, prior=list(d.found), which=tuple(which),
                          extra=mine)
    return d.next("report_checks", got, got.lines, got.checks, own=())


@step("report_bom")
def report_bom(d, *, stock=None) -> Draft:
    """The bill of the layout (``steps.report_bom``). ``stock``: a stock file in the game
    folder (JSON) to set it against, or None. The live stock is ``fk diff --stock``'s (B2)."""
    _need_draft(d, "report_bom")
    st = None
    if stock == "live":
        raise StepError("report_bom(stock='live'): a build reads no game (SPEC B2); fk diff "
                        "--stock reads the network's stock against the written layout")
    if stock:
        with open(os.path.join(d.root, stock), encoding="utf-8") as fh:
            st = json.load(fh)
    got = stepsmod.report_bom(dict(d.layouts), dict(d.flats), d.cat, composed=d.composed,
                              stock=st, stock_name=stock or "none")
    return d.next("report_bom", got, got.lines, got.checks)


@step("write_layout")
def write_layout(d) -> Draft:
    """The ``.fkp`` files written beside the source: the design the next build keeps to, and
    what ``fk diff`` and ``fk apply`` hold against a game (``steps.write_layout``)."""
    _need_draft(d, "write_layout")
    lines = []
    if d.surface is not None and ownmod.load(d.root, d.surface.name) is None:
        record = ownmod.seed(d.root, d.surface.name, d.cat)
        ownmod.save(d.root, d.surface.name, record)
        lines.append(f"own: {len(record)} entities of the last written .fkp files are the "
                     f"toolkit's own (out/own/{d.surface.name}.json)")
    got = stepsmod.write_layout(dict(d.layouts), _modules(d), d.cat, root=d.root,
                                surface=d.surface, surface_layout=d.surface_layout,
                                history=os.path.join(d.out, "fkp-history"))
    os.makedirs(d.out, exist_ok=True)
    with open(os.path.join(d.out, _LAID_FILE), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"files": dict(d.source)}, fh, indent=0, sort_keys=True)
        fh.write("\n")
    r = buildrun.current()
    with open(os.path.join(d.out, togame.LAYOUT_FILE), "w", encoding="utf-8",
              newline="\n") as fh:
        routes = {f: design.base_info(d.out, f).get("seq") for f in d.layouts}
        json.dump({"script": r.name if r is not None else None, "terrain": d.terrain_name,
                   "surface": d.surface.name if d.surface is not None else None,
                   "files": sorted(os.path.basename(f[0]) for f in got.files),
                   "routes": {f: q for f, q in routes.items() if q}}, fh,
                  indent=0, sort_keys=True)
        fh.write("\n")
    return d.next("write_layout", got, lines + got.lines, got.checks)


@step("stop_on", report=False)
def stop_on(d, *codes) -> Draft:
    """The finding codes that stop the build from here on (J6), beside ``malformed``: e.g.
    ``stop_on(d, "no-route", "power-fragile")``."""
    _need_draft(d, "stop_on")
    words = []
    for c in codes:
        w = str(c).strip().lower()
        if w in _OLD_STOPS:
            raise StepError(f"stop_on({c!r}): the check is {_OLD_STOPS[w]!r} now")
        words.append(w)
    stops = frozenset(d.stops) | frozenset(words)
    return d.next("stop_on", None, [f"stop_on {', '.join(sorted(stops))}: a check of these "
                                    "stops the build"], [], stops=stops)


#: the older words of checks
_OLD_STOPS = {"unrouted": "no-route", "no_sink": "no-destination",
              "unfed": "no-feed", "underfed": "short-feed", "unconsumed": "no-taker",
              "unlimited": "no-limit", "low_stock": "short-stock", "locked": "needs-research",
              "no_robots": "no-robots", "off_ore": "no-ore", "off_water": "no-water",
              "on_terrain": "on-water-or-cliff", "mismatch": "foreign"}


def _designer(d, word, net, pieces, factory):
    lines, checks = routestep.designer_step(d, word, net, pieces, factory)
    return d.next(word, None, lines, checks)


@step("seed", save=False)
def seed(d, net, *pieces, factory="") -> Draft:
    """The designer's ``seed`` (SPEC S4): ``pieces`` (``"splitter 11,30 S"``, as a net file
    writes its carriers) stand, and the route step completes ``net`` around them. Before
    ``route``; the same as ``seed NET "PIECE"`` in the source."""
    _need_draft(d, "seed")
    return _designer(d, "seed", net, pieces, factory)


@step("unroute", save=False)
def unroute(d, net, *, factory="") -> Draft:
    """The designer's ``unroute`` (SPEC S4): ``net``'s route discarded; the route step lays it
    again."""
    _need_draft(d, "unroute")
    return _designer(d, "unroute", net, (), factory)


@step("hold", save=False)
def hold(d, net, *, factory="") -> Draft:
    """``net``'s whole current route held: every piece of it is the designer's (SPEC S5)."""
    _need_draft(d, "hold")
    return _designer(d, "hold", net, (), factory)


class _Scratch:
    """What ``fkcore.buildstock`` reads and writes of a build, for one call."""

    def __init__(self, d):
        self.cat, self.out, self.root = d.cat, d.out, d.root
        self.layouts, self.flats, self.previous = dict(d.layouts), dict(d.flats), dict(d.previous)
        self.stock_read = d.stock_read
        self.stock_estimate = dict(d.stock_estimate)
        self.stock_over = {f: dict(v) for f, v in d.stock_over.items()}


@step("stock", save=False, report=False)
def stock(d, when) -> Draft:
    """The build's stock and material lines (``fkcore.buildstock``): ``"before_route"`` (what
    place laid, the estimate of what routing adds) or ``"after_cover"`` (the exact bill). A
    report: a failure is one line."""
    from . import buildstock
    _need_draft(d, "stock")
    if when not in ("before_route", "after_cover"):
        raise StepError(f"stock(d, when): before_route or after_cover, got {when!r}")
    b = _Scratch(d)
    try:
        lines = getattr(buildstock, when)(b) if d.layouts else []
    except Exception as exc:                  # noqa: BLE001 - a report, never a stop
        lines = [f"stock: not said ({type(exc).__name__}: {exc})"]
    for line in lines:
        say(line)
    return d.next("stock", None, lines, [], stock_read=b.stock_read,
                  stock_estimate=b.stock_estimate)


def _build_stock(d):
    from . import material
    return d.stock_read if d.stock_read is not False else material.last_stock(d.root)


def _over_stock(d, step_name, kind, why):
    """The cover's own entities counted against the stock (``stock.over``): a loud
    ``over-stock`` check and a line per item past it; never a stop. -> (lines, checks, the
    draft's ``stock_over`` with this step's)."""
    from . import stock as stockmod
    over = {f: dict(v) for f, v in d.stock_over.items()}
    st = _build_stock(d)
    if st is None:
        return [], [], over
    lines, checks = [], []
    text_step = step_name.replace("_", " ")
    for factory, lay in d.layouts.items():
        owners = {o for o, c in lay.covers.items() if c.kind == kind}
        laid = [e for e in lay.entities.values() if e.owner in owners]
        said = []
        for o in stockmod.over(lay, d.cat, st, laid=laid, previous=d.previous.get(factory)):
            text = o.text(text_step, why(d, factory, lay, o))
            lines.append(f"{factory}: {text}")
            checks.append(Check("over-stock", f"{factory} {o.item}", text))
            said.append((o, text))
        over.setdefault(factory, {})[text_step] = said
    return lines, checks, over


def _map_at(d, factory, x, y):
    p = d.surface.places.get(factory) if d.surface is not None else None
    if p is None:
        return ""
    mx, my = terrainmod.from_frame((x, y), p, terrainmod.frame_size(p))
    return f" (map {mx},{my})"


def _why_poles(d, factory, lay, o):
    return f"{len(o.laid)} of them the cover's own, laid to power what the design built"


def _why_ports(d, factory, lay, o):
    """What each roboport the robots step laid is for."""
    from . import robots
    cat = d.cat
    r = robots._radius(cat, o.item, "logistic_radius") if cat.has_entity(o.item) else 0
    ports = [e for e in lay.entities.values() if cat.has_entity(e.name)
             and cat.kind(e.name) == "roboport" and not (e.attrs or {}).get("dnp")]

    def mid2(e):
        return cells.centre2(lay.xy(e), cat.size(e.name), lay.dir(e))

    def inside2(c, x2, y2, r2):
        cx2, cy2 = mid2(c)
        return abs(cx2 - x2) <= r2 and abs(cy2 - y2) <= r2
    sq = [(e.key, *mid2(e), 2 * robots._radius(cat, e.name, "logistic_radius")) for e in ports]
    near = robots.served(d.surface.places if d.surface is not None else {},
                         _infra(d) if d.surface is not None and not d.surface.free else (),
                         dict(d.layouts), factory, cat)
    sq += [(None, 2 * x, 2 * y, 2 * rr) for x, y, rr, _cr in near]
    gates = stepsmod._gates(d.flats.get(factory), lay, cat,
                            _blocked(d).get(factory, frozenset()))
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
                       f"{_map_at(d, factory, cx, cy)} outside every other logistic area"
                       + (f", and {len(mine) - 1} more" if len(mine) > 1 else ""))
        else:
            out.append(f"{key} reaches no chest another roboport misses")
    return "; ".join(out[:3]) + (f"; and {len(out) - 3} more" if len(out) > 3 else "")


# -- patches (SPEC B14, B15, S7) -------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class Target:
    """What a patch changes (SPEC B14): one piece, named by where it stands in its module and
    the kind expected there. ``module``: ``<factory>`` or ``<factory>/<instance path>``. ``at``:
    (dx, dy), the piece's origin cell less the module's origin, in the module's own axes (the
    target moves and turns with the module). ``kind``: the catalog kind expected
    (``inserter``, ``transport-belt``), or an entity's name."""
    module: str
    at: tuple
    kind: str


class Piece:
    """What a patch's function is given: the piece at its target. ``entity``: the row (a copy;
    the layout changes only through it). ``factory``, ``layout``, ``origin``: where it stands.
    ``draft``: the step data the patch follows. ``set`` re-sets attributes; ``replace`` puts
    another entity on its cell. The function may also return an ``fkp.Entity`` of ``layout``
    to stand in its place (same key)."""

    def __init__(self, draft, name, factory, layout, entity, origin):
        self.draft, self.name = draft, name
        self.factory, self.layout, self.entity, self.origin = factory, layout, entity, origin

    def set(self, **attrs):
        for k, v in attrs.items():
            if v is None:
                self.entity.attrs.pop(k, None)
            else:
                self.entity.attrs[k] = v
        return self.entity

    def replace(self, name=None, dir=None, **attrs):          # noqa: A002 - the row's word
        if name is not None:
            self.entity.name = name
        if dir is not None:
            x, y = self.layout.xy(self.entity)
            self.entity.piece = self.layout.node.piece(x, y, dir)
        return self.set(**attrs)


#: the steps a patch may follow: the ones that leave layouts
PATCH_AFTER = ("place", "route", "hands", "tier", "cover_power", "cover_robots",
               "cover_beacons", "patch")


def _find(d, target):
    factory, _slash, path = target.module.partition("/")
    lay = d.layouts.get(factory)
    if lay is None:
        return factory, None, None, None, f"no factory {factory!r} is laid out"
    if path and path not in lay.insts:
        return factory, lay, None, None, f"{factory} has no instance {path!r}"
    at = lay.insts[path].transform() if path else transform.IDENTITY
    x, y = at.cell(*target.at)
    for e in lay.entities.values():
        if lay.xy(e) == (x, y):
            return factory, lay, (at.x, at.y), e, None
    return (factory, lay, (at.x, at.y), None,
            f"nothing stands at {target.at[0]:g},{target.at[1]:g} of {target.module} "
            f"({x:g},{y:g} in {factory})")


@step("patch")
def patch(d, fn, *, after, module=None, at=None, kind=None, target=None, name=None) -> Draft:
    """A patch (SPEC B14): ``fn(piece)`` runs on the piece at its target, in the layout the
    step ``after`` returned; place the call right after that step. The target is ``target`` (a
    ``Target``) or its ``module``, ``at`` and ``kind``. ``fn`` gets a ``Piece`` and may re-set
    or replace the entity; the row it set is marked ``patch=<name>`` (the designer's, S7), and
    found again by that mark whatever kind it now is.

    A patch that finds nothing at its target, another kind there, or follows another step than
    the one it names, is a ``patch`` finding by its name (B15): in its report and with the
    build's findings, on every build; ``fn`` is not called."""
    _need_draft(d, "patch")
    if after not in PATCH_AFTER:
        raise StepError(f"patch(after=...): a step that leaves layouts "
                        f"({', '.join(PATCH_AFTER[:-1])}), not {after!r}")
    if target is None:
        if module is None or at is None or kind is None:
            raise StepError("a patch names its target: the module, the position in it and the "
                            "kind expected there")
        target = Target(module, (at[0], at[1]), kind)
    name = name or (f"{getattr(fn, '__name__', 'patch')}@{target.module}:"
                    f"{target.at[0]:g},{target.at[1]:g}")
    follows = d.step
    if follows != after:
        why = f"placed after {follows or 'no step'}, not after {after}"
        c = Check("patch", name, f"not applied: {why}")
        return _after(d.next("patch", None, [f"patch {name}: NOT APPLIED: {why}"], [c]), follows)
    factory, lay, origin, e, why = _find(d, target)
    if e is not None and e.attrs.get(PATCH_ATTR) != name:
        k = d.cat.kind(e.name) if d.cat.has_entity(e.name) else None
        if target.kind not in (k, e.name):
            why = (f"{e.name} ({k or 'no catalog kind'}) stands at "
                   f"{target.at[0]:g},{target.at[1]:g} of {target.module} ({e.key}), "
                   f"not a {target.kind}")
            e = None
    if e is None:
        c = Check("patch", name, f"not applied after {after}: {why}")
        return _after(d.next("patch", None, [f"patch {name}: NOT APPLIED: {why}"], [c]), after)
    mine = dataclasses.replace(e, attrs=dict(e.attrs))
    piece = Piece(d, name, factory, lay, mine, origin)
    got = fn(piece)
    if isinstance(got, fkp.Entity):
        mine = dataclasses.replace(got, key=e.key, attrs=dict(got.attrs))
    else:
        mine = piece.entity
    mine.attrs[PATCH_ATTR] = name
    was = f"{e.name}" + ("" if e.name == mine.name else f" -> {mine.name}")
    line = (f"patch {name}: {factory} {e.key} ({was}) at {target.at[0]:g},{target.at[1]:g} "
            f"of {target.module}")
    # the draft still names the step the patch followed, so the next patch may follow it too
    return _after(d.next("patch", None, [line], [],
                         layouts=dict(d.layouts, **{factory: lay.with_([mine], without=[e.key])})),
                  after)


def _after(d, step_name):
    """``d`` naming ``step_name`` as the step it is the result of (a patch is no step a patch
    follows: the one after it follows the same step)."""
    return dataclasses.replace(d, step=step_name)


@step("take")
def take(d, *, layouts=None, flats=None, name=None, own=True) -> Draft:
    """Layouts (and netlists) of the script's own in the draft the next steps read (SPEC B12):
    every row that is new or differs from the draft's is marked ``patch=<name>`` (default: the
    script's), the designer's, and the steps after leave it as it is (S3). ``own=False``: the
    layout is a toolkit step's own result the script only chose between (a candidate): nothing
    is marked. The layouts handed in are not changed."""
    _need_draft(d, "take")
    r = buildrun.current()
    name = name or (r.name if r is not None else "build.py")
    out = dict(d.layouts)
    for f, lay in (layouts or {}).items():
        if own:
            old = d.layouts.get(f)
            was = old.entities if old is not None else {}
            ents = {}
            for key, e in lay.entities.items():
                same = old is not None and key in was and \
                    was[key].row(old.node) == e.row(lay.node)
                if e.attrs.get(PATCH_ATTR) or same or old is None:
                    ents[key] = e
                else:
                    ents[key] = dataclasses.replace(e, attrs=dict(e.attrs, **{PATCH_ATTR: name}))
            lay = lay.copy(entities=ents)
        out[f] = lay
    said = ", ".join(sorted(layouts or {})) or "no layout"
    return d.next("take", None, [f"take: {said} (the script's)"], [], layouts=out,
                  flats=dict(d.flats, **(flats or {})))


@step("find", report=False)
def find(d, code, where, msg) -> Draft:
    """A finding of the script's own (B10): the next ``checks`` reports it with the rest, and
    a ``stop_on`` code stops the build there."""
    _need_draft(d, "find")
    c = Check(str(code), str(where), str(msg))
    return d.next("find", None, [f"found: {c}"], [], own=d.own + (c,))


@step("add")
def add(d, factory, text, name=None) -> Draft:
    """Source the script writes (SPEC B12): ``text`` (``.fk`` lines) is added to the end of
    ``factory``'s source as this build reads it, for every step from here on; the file on disk
    is not touched. Called after ``elaborate``, the factory is elaborated again here (and the
    steps since are the script's to call again). What was added is in the netlist's
    ``by_script``, under ``name`` (default: the script's name)."""
    from . import lang
    _need_draft(d, "add")
    mods = {m.factory: m for m in d.modules} if d.surface is not None else {}
    if factory not in mods:
        raise StepError(f"add: no factory {factory!r} (after read_surface: "
                        f"{', '.join(sorted(mods)) or 'none read yet'})")
    r = buildrun.current()
    name = name or (r.name if r is not None else "build.py")
    try:
        body = lang.parse(text, f"<{name}>").body
    except lang.FkSyntaxError as exc:
        raise StepError(f"add to {factory}: {exc}") from None
    created = {f: {"insts": dict(v["insts"]), "nets": dict(v["nets"])}
               for f, v in d.created.items()}
    made = created.setdefault(factory, {"insts": {}, "nets": {}})
    made["insts"].update((i.name, name) for i in body.insts)
    made["nets"].update((n.name, name) for n in body.nets)
    d2 = dataclasses.replace(d, added=d.added + ((factory, text, name),), created=created)
    flats, checks = dict(d.flats), []
    if factory in d.flats:
        with snapshot.held(), snapshot.added(d2.added_paths()):
            net = stepsmod.elaborate([mods[factory]], d.cat, dict(d.previous), sized=True)
        if net.failed:
            raise StepError(f"add to {factory}: {net.checks[0].msg}")
        flats.update(net.flats)
        checks = list(net.checks)
    for f, m in created.items():
        flat = flats.get(f)
        if flat is not None:
            flat.by_script = {"insts": dict(m["insts"]), "nets": dict(m["nets"])}
    got = {"insts": [i.name for i in body.insts], "nets": [n.name for n in body.nets]}
    return d2.next("add", got, [f"add to {factory}: {', '.join(got['insts'] + got['nets'])}"],
                   checks, flats=flats)


def search(d, factory, **by):
    """``steps.search`` over ``factory``'s layout in ``d`` (SPEC B11): ``net=``, ``role=``,
    ``kind=``, ``area=``. -> [fkp.Entity]"""
    return stepsmod.search(d.layouts[factory], d.cat, flat=d.flats.get(factory), **by)


def stop(d, msg, code="script-stop"):
    """End the build here for the script's own reason: said, and ``Stopped`` raised (``fk
    build`` exits 1). Nothing after the call runs."""
    say(f"stopped by the script: {msg}")
    raise Stopped(f"{code}: {msg}")
