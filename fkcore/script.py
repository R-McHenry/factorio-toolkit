"""fkcore.script: a build as a Python script (SPEC B5, B10, B13, B17).

A build script is a function that takes a ``Build`` and calls its steps in order::

    from fkcore import script, steps

    def build(b):
        b.read_surface("nauvis")
        b.read_terrain("map")
        b.elaborate()
        b.place(keep="pinned")
        b.route(only="stale", hand="any")
        b.cover_power(pole="any")
        b.floorplan()
        b.checks()
        b.write_layout()

    code, ctx = script.run(build, "game", force=steps.Force(hand=3, bulk_hand=4))

``fkcore/default_build.py`` is the build ``fk build`` runs, written this way. ``calls`` reads a
``.fkb`` file into the same calls, ``run_fkb`` runs them, and ``to_python`` writes them out as a
script to copy and change.

**What a Build is.** The build's named values and its runner. The values are the ones the steps
of ``fkcore.steps`` take and return: ``b.surface``, ``b.ground``, ``b.flats``, ``b.previous``,
``b.layouts``, ``b.composed``, ``b.surface_layout``, ``b.findings``. A step method gathers its
inputs from them, calls the step's function, keeps what it returned, writes the report
(``out/<step>.txt``) and says the summary line; it returns the step's result (``Netlist``,
``Placement``, ``Laid``, ...). The route step and the two that need a game (``diff``,
``apply``) are still ``fkcore.flow``'s: ``b.route`` returns the layouts as routed.

**Options** are keywords: ``b.route(only="stale", retry_failed="changed")`` is the ``.fkb``
line ``route --only stale --retry-failed changed``; ``True`` is a bare flag, a list is joined
with commas, and words that take no flag are positional (``b.hands("minimize")``).

**The force** (SPEC part 10: an input, not a file a step reads). ``Build(force=steps.Force(...))``
gives the hands the route, hands, tier and rates steps use. Left out, the hands are found as a
``.fkb`` build finds them (a live read over the game link, else ``out/force.json``, else 1):
that is the reader's way, for a script that was a ``.fkb``; ``read_force`` does the offline part
of it for a script that wants the value.

**Checks are calls the script chooses** (B10). ``b.checks(which=..., extra=...)`` runs the named
checks of ``steps.DEFAULT_CHECKS`` (all of them by default) and the script's own; ``b.find(code,
where, msg)`` adds a finding of the script's, which the next ``b.checks`` reports with the rest.

**Candidates** (B13). A step's result is a value. A script may call ``fkcore.steps`` itself on
``b.flats`` and ``b.layouts`` as often as it likes, compare what comes back, and put the one it
chose in place with ``b.take(layouts=...)``. The placing tools work the same way: ``power.poles``
and ``robots.ports`` return what a layout needs (``layout.with_(result)`` takes it in), ``stock``
weighs their bill, ``b.say`` reports and ``b.stop(reason)`` ends the build
(``agent/docs/examples/build-power.py``).

**Saved steps** (B17). With ``resume=True`` each step's result is saved as the step returns,
keyed by the content of its inputs (``fkcore.stepstore``); a build run again takes every step
whose inputs are as they were and runs from the first one that differs. A step taken says so on
its summary line. The steps that talk to a game are never saved, and nothing after one is.

**Patches** (B14, B15, S7). ``b.after("route", fn, module="main/belts", at=(0, 2),
kind="inserter")`` registers script code that runs after that step on every build, on the one
piece standing at that place of that module. It gets a ``Piece`` and may re-set or replace the
entity. No piece there, or another kind: a ``patch`` finding by the patch's name, on every
build. The row it set is marked ``patch=<name>`` in the ``.fkp``.

**Stopping.** A finding of a ``stop_on`` code ends the build: ``Stopped`` is raised out of the
step, ``run`` catches it and returns 1. A stop asked for from outside (``fk build --stop``, B6)
is taken between two steps or between two nets of the route step, and ``run`` returns 3.

**The game** (B2, B3). A build reads source files and writes layouts. ``b.diff`` and ``b.apply``
are here for a ``.fkb`` that lists them, and ``fk build`` runs neither inside the build
(``game=False``): ``fk diff LAYOUT`` and ``fk apply LAYOUT`` (``fkcore.togame``) are the
commands, on the layout the build wrote.
"""
from __future__ import annotations

import copyreg
import dataclasses
import os
import pickle
import time

from . import avail as availmod
from . import flow, snapshot, stepstore
from . import steps as stepsmod
from . import transform
from .catalog import Catalog
from .elaborate import Check

__all__ = ["Build", "Stopped", "run", "run_fkb", "calls", "to_python", "read_force", "Call",
           "Target", "Patch", "Piece", "PATCH_ATTR", "PATCH_AFTER"]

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
         "place", "route", "hands", "tier", "cover_power", "cover_robots", "floorplan",
         "report_checks", "write_layout", "stop_on")
#: the build's state a saved step holds: every field of ``flow.Ctx`` but these
_NOT_STATE = ("cat", "echo", "link", "link_lent", "link_error", "root", "script", "out",
              "compiled", "fresh", "stop_on", "steps", "source", "check_extra", "watch",
              "game_off", "net_items")
#: the designer's words (SPEC S4, S5): they write net files, so they run on every build and a
#: saved step never stands in for one; the route step's key reads the files they wrote
DESIGNER = ("seed", "unroute", "hold")
#: the steps that may re-set a row under its key: a designer's row (``patch=``) is put back
GUARDED = ("hands", "tier", "cover_power", "cover_robots")
_TEXT = {"cover_power": "cover power", "cover_robots": "cover robots"}


class Stopped(Exception):
    """A finding of a ``stop_on`` code ended the build."""


#: the ``.fkp`` row attribute of a piece a patch set: its value is the patch's name
PATCH_ATTR = "patch"
#: the steps a patch may follow: the ones that leave layouts (a patch changes a layout's row)
PATCH_AFTER = ("place", "route", "hands", "tier", "cover_power", "cover_robots")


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


def read_force(root):
    """The force's hands as the last ``diff`` (or ``fk sim play``) saved them in
    ``<root>/out/force.json``, or ``Force()`` (hands of 1) with none saved: the offline part of
    what a ``.fkb`` build does to find them."""
    import json
    try:
        with open(os.path.join(root, "out", "force.json"), encoding="utf-8") as fh:
            saved = json.load(fh)
        hand, bulk = int(saved["hand"]), int(saved["bulk_hand"])
    except (OSError, ValueError, KeyError, TypeError):
        return stepsmod.Force(note="inserter hands 1 (no out/force.json: no diff has saved the "
                                   "force's yet)")
    return stepsmod.Force(hand, bulk, note=f"inserter hands {hand}, bulk {bulk} (force "
                                           f"{saved.get('force', '?')}'s research, "
                                           "out/force.json)")


class Build:
    """One build of the game folder ``root`` (the module's docstring). Use it as a context
    manager, or through ``run``.

    ``name``: what the reports call the script. ``force``: a ``steps.Force``, or None for the
    reader's way. ``stop_on``: the finding codes that end the build (``malformed`` always).
    ``sized``: whether the script has a size step (``elaborate`` then reads the counts the last
    build sized). ``fresh``: nothing of the builds before is read. ``resume``: save each step
    and take the saved ones (B17). ``watch``: the build's watch (``fkcore.background.Watch``):
    told before and after every step; a stop it takes ends the build with ``flow.STOPPED``.
    ``game=False``: ``diff``, ``apply`` and the live ``report_bom`` say they are left to ``fk
    diff`` and ``fk apply`` (B2, B3). ``plan``: the script's lines when they are known ahead (a
    ``.fkb``): the reports then count the steps and name the lines as ``fk build`` does."""

    def __init__(self, root, *, name="build.py", cat=None, echo=print, force=None, stop_on=(),
                 sized=True, fresh=False, resume=False, link=None, compiled=None, plan=None,
                 script=None, watch=None, game=True):
        root = os.path.abspath(root)
        self.name = name
        self.plan = list(plan) if plan is not None else None
        self.upto = None             # how many of the plan's lines this build runs (None: all)
        self.ctx = ctx = flow.Ctx(root, script or os.path.join(root, name), cat or Catalog.load(),
                                  os.path.join(root, "out"))
        ctx.compiled, ctx.fresh, ctx.echo = compiled, bool(fresh), echo
        ctx.watch, ctx.game_off = watch, not game
        if link is not None:
            ctx.link, ctx.link_lent = link, True
        ctx.steps = [ln.cmd for ln in self.plan] if self.plan is not None else (
            ["size"] if sized else [])
        ctx.stop_on |= {flow._stop_code(c) for c in stop_on}
        self.force = force
        if force is not None:
            ctx.hands = (force.hand, force.bulk_hand, force.note)
        self.code = 0
        self.lines = []              # the flow.Line of every step run so far
        self.written = set()
        self.taken = []              # the steps taken from the store this run
        self.patches = []            # every Patch registered (``after``), in order
        self.created = {}            # factory -> {"insts": {name: by}, "nets": {name: by}} (add)
        self.kept = []               # (step, factory, key): a designer's row a step reset
        self._own = []               # the script's findings the next checks reports
        self._began = time.monotonic()
        self._timings = self._held = self._avail = None
        from . import link as linkmod
        live = link is not None or linkmod.mode() != "off"
        self._store = stepstore.Store(root) if resume and not (force is None and live) else None
        self._key = None

    # -- the build's values -------------------------------------------------------------------
    surface = property(lambda self: self.ctx.surface)
    ground = property(lambda self: self.ctx.ground)
    flats = property(lambda self: self.ctx.flats)
    previous = property(lambda self: self.ctx.previous)
    layouts = property(lambda self: self.ctx.layouts)
    composed = property(lambda self: self.ctx.composed)
    surface_layout = property(lambda self: self.ctx.surface_lay)
    cat = property(lambda self: self.ctx.cat)
    root = property(lambda self: self.ctx.root)
    findings = property(lambda self: [c for _step, c in self.ctx.checks])

    @property
    def modules(self):
        return stepsmod.modules_of(self.ctx.surface, self.ctx.root)

    # -- open and close -----------------------------------------------------------------------
    def __enter__(self):
        ctx = self.ctx
        self._avail = availmod._snapshot
        self._held = snapshot.held()
        self._snap = self._held.__enter__()
        availmod.use(ctx.root)
        os.makedirs(ctx.out, exist_ok=True)
        ctx.source = flow._source_files(ctx.root)
        self._timings = open(os.path.join(ctx.out, "timings.txt"), "w", encoding="utf-8",
                             newline="\n")
        if self._store is not None:
            self._key = stepstore.base_key(ctx.root, fresh=ctx.fresh, force=self.force,
                                           stop_on=ctx.stop_on, compiled=ctx.compiled)
        return self

    def __exit__(self, kind, exc, tb):
        ctx = self.ctx
        if self._timings is not None:
            self._timings.close()
        flow._close(ctx)
        availmod._snapshot = self._avail
        moved = snapshot.changed(self._snap)
        self._held.__exit__(kind, exc, tb)
        if moved:
            names = ", ".join(os.path.relpath(p, ctx.root) for p in moved)
            ctx.echo(f"changed while this build ran: {names}. It was laid from them as the "
                     "build began; build again to lay the new source")
        if kind is None:
            for p in self.patches:
                if p.found is None:            # B15: never skipped silently
                    p.finding = Check("patch", p.name, f"not applied: the build ran no "
                                                       f"{p.step} step")
                    ctx.checks.append((p.step, p.finding))
                    ctx.echo(f"patch {p.name}: NOT APPLIED: the build ran no {p.step} step")
        return kind is not None and issubclass(kind, Stopped)

    # -- the runner ---------------------------------------------------------------------------
    def step(self, cmd, *words, later=False, line=0, text=None, **options):
        """Run one step by its ``.fkb`` name. The methods below are this, by name."""
        if cmd not in flow.STEPS:
            raise flow.FlowError(f"unknown step {cmd!r}")
        args = _args(words, options)
        k = len(self.lines) + 1
        text = text or " ".join([_TEXT.get(cmd, cmd)] + args)
        ln = flow.Line(line or k, cmd, args, text, later)
        self.lines.append(ln)
        ctx = self.ctx
        if self.plan is not None:
            label, where = f"{k:>2}/{len(self.plan)}", None
        else:
            label, where = f"{k:>2}", f"step {k} of {self.name}"
        if self._key is not None and cmd not in SAVED and cmd not in DESIGNER:
            self._key = None                    # a game step: nothing after it is saved
        rec = pre = None
        if self._key is not None:
            self._key = stepstore.step_key(self._key, cmd, args)
            rec = self._store.get(cmd, self._key) if cmd not in DESIGNER else None
            if cmd == "route":
                pre = None if ctx.fresh else stepstore.design_hash(ctx.root)
                if rec is not None and pre not in (rec["design"][0], rec["design"][1]):
                    rec = None
        if rec is not None:
            try:
                if ctx.watch is not None:
                    ctx.watch.before(ln, label)
            except flow.StopRequest as exc:
                self._stop(ln, k, exc)
            got = self._take(ln, rec)
            if ctx.watch is not None:
                ctx.watch.after(ln, label, ctx.log[-1], 0.0)
            self._routed(cmd)
            self._patch(ln, k, got)
            return got
        ctx.last = None
        mine = self._marked() if cmd in GUARDED else {}
        before = (stepstore.stat_tree(ctx.root)
                  if self._key is not None and cmd not in DESIGNER else None)
        try:
            _checks, stops = flow._one(ctx, ctx.script, ln, list(self.lines), label,
                                       self.written, self._timings, self._began, where=where)
        except flow.StopRequest as exc:
            self._stop(ln, k, exc)
        if stops:
            rest = self.plan[k:self.upto] if self.plan is not None else []
            flow._stopped(ctx, ctx.script, ln, stops, rest, self.written)
            self.code = 1
            raise Stopped(f"{cmd}: {stops[0]}")
        self._created()
        if mine:
            self._keep(ln, mine)
        if before is not None:
            self._save(ln, before, pre)
        self._routed(cmd)
        got = dict(ctx.layouts) if cmd == "route" else ctx.last
        self._patch(ln, k, got)
        return dict(ctx.layouts) if cmd == "route" else ctx.last

    def _stop(self, ln, k, exc):
        """A stop request taken at step ``k``: said, the build ends with ``flow.STOPPED``."""
        rest = self.plan[k:self.upto] if self.plan is not None else []
        flow.stop_requested(self.ctx, self.ctx.script, ln, rest, self.written, str(exc))
        self.code = flow.STOPPED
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
            raise flow.FlowError(f"a patch follows a step that leaves layouts "
                                 f"({', '.join(PATCH_AFTER)}), not {step!r}")
        if target is None:
            if module is None or at is None or kind is None:
                raise flow.FlowError("a patch names its target: the module, the position in it "
                                     "and the kind expected there")
            target = Target(module, (at[0], at[1]), kind)
        name = name or (f"{getattr(fn, '__name__', 'patch')}@{target.module}:"
                        f"{target.at[0]:g},{target.at[1]:g}")
        if any(p.name == name for p in self.patches):
            raise flow.FlowError(f"two patches are named {name!r}")
        p = Patch(name, step, fn, target)
        self.patches.append(p)
        return p

    def _find(self, target):
        """(factory, layout, origin, entity) at ``target``, or (.., None) with why not."""
        factory, _slash, path = target.module.partition("/")
        lay = self.ctx.layouts.get(factory)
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
        ctx = self.ctx
        lines, found = [], []
        for p in todo:
            factory, lay, origin, e, why = self._find(p.target)
            if e is not None and e.attrs.get(PATCH_ATTR) != p.name:
                kind = ctx.cat.kind(e.name) if ctx.cat.has_entity(e.name) else None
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
            ctx.layouts[factory] = lay.with_([mine], without=[e.key])
            p.found, p.finding, p.key = True, None, e.key
            was = f"{e.name}" + ("" if e.name == mine.name else f" -> {mine.name}")
            lines.append(f"patch {p.name}: {factory} {e.key} ({was}) at "
                         f"{p.target.at[0]:g},{p.target.at[1]:g} of {p.target.module}")
        ctx.checks += [(ln.cmd, c) for c in found]
        with open(os.path.join(ctx.out, f"{ln.cmd}.txt"), "a", encoding="utf-8",
                  newline="\n") as fh:
            fh.write("\n".join(["", "patches:"] + [f"  {line}" for line in lines]) + "\n")
        for line in lines:
            ctx.echo(f"      {line}")
        flow._write_checkpoint(ctx, ln.cmd, list(self.lines))
        if self._key is not None:
            self._key = stepstore.step_key(self._key, "patch", [
                p.name for p in todo] + [f + "\n" + fkp.dumps(lay)
                                         for f, lay in sorted(ctx.layouts.items())])
        stops = flow._stopping(ctx, found)
        if stops:
            rest = self.plan[k:self.upto] if self.plan is not None else []
            flow._stopped(ctx, ctx.script, ln, stops, rest, self.written)
            self.code = 1
            raise Stopped(f"{ln.cmd}: {stops[0]}")

    # -- what the script changed is the designer's (SPEC B12, S3) --------------------------------
    def _marked(self):
        """{(factory, key): the row} of every row marked the designer's (``patch=``)."""
        return {(f, e.key): e for f, lay in self.ctx.layouts.items()
                for e in lay.entities.values() if e.attrs.get(PATCH_ATTR)}

    def _keep(self, ln, mine):
        """After the step ``ln``: a designer's row the step re-set (another kind, direction or
        setting under the same key) is put back as it was (S3). A row the step removed is not
        (the route step lays a net anew; SPEC S7 is the router's)."""
        ctx = self.ctx
        back = {}
        for (f, key), was in mine.items():
            now = ctx.layouts[f].entities.get(key) if f in ctx.layouts else None
            if now is not None and now != was:
                back.setdefault(f, {})[key] = was
        if not back:
            return
        lines = []
        for f, rows in back.items():
            lay = ctx.layouts[f]
            for key, was in rows.items():
                now = lay.entities[key]
                lines.append(f"{f} {key}: {was.name} stands as {was.attrs[PATCH_ATTR]!r} left "
                             f"it ({ln.cmd} had " + (f"laid {now.name}" if now.name != was.name
                                                     else "re-set it") + ")")
                self.kept.append((ln.cmd, f, key))
            ctx.layouts[f] = lay.copy(entities=dict(lay.entities, **rows))
        with open(os.path.join(ctx.out, f"{ln.cmd}.txt"), "a", encoding="utf-8",
                  newline="\n") as fh:
            fh.write("\n".join(["", "the designer's pieces:"] + [f"  {x}" for x in lines]) + "\n")
        for line in lines:
            ctx.echo(f"      {line}")
        flow._write_checkpoint(ctx, ln.cmd, list(self.lines))

    def _created(self):
        """Each netlist says what the script added to its source (``Flat.by_script``)."""
        for f, made in self.created.items():
            flat = self.ctx.flats.get(f)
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
        ctx = self.ctx
        mods = {m.factory: m for m in self.modules} if ctx.surface is not None else {}
        if factory not in mods:
            raise flow.FlowError(f"add: no factory {factory!r} (after read_surface: "
                                 f"{', '.join(sorted(mods)) or 'none read yet'})")
        name = name or self.name
        try:
            body = lang.parse(text, f"<{name}>").body
        except lang.FkSyntaxError as exc:
            raise flow.FlowError(f"add to {factory}: {exc}") from None
        snapshot.add(mods[factory].path, "\n" + text.rstrip("\n") + "\n")
        made = self.created.setdefault(factory, {"insts": {}, "nets": {}})
        got = {"insts": [i.name for i in body.insts], "nets": [n.name for n in body.nets]}
        made["insts"].update((n, name) for n in got["insts"])
        made["nets"].update((n, name) for n in got["nets"])
        if self._key is not None:
            self._key = stepstore.step_key(self._key, "add", [factory, text])
        if factory in ctx.flats:
            net = stepsmod.elaborate([mods[factory]], ctx.cat, ctx.previous,
                                     sized="size" in ctx.steps)
            if net.failed:
                raise flow.FlowError(f"add to {factory}: {net.checks[0].msg}")
            ctx.flats.update(net.flats)
            ctx.checks += [("add", c) for c in net.checks]
        self._created()
        return got

    def _routed(self, cmd):
        """After the route step the chain is keyed by what was routed (the layouts' text): the
        route reads its own net files, which are not in its key, so the steps after it are
        keyed by its result."""
        if cmd == "route" and self._key is not None:
            from . import fkp
            self._key = stepstore.step_key(self._key, "routed", [
                f + "\n" + fkp.dumps(lay) for f, lay in sorted(self.ctx.layouts.items())])

    def _state(self):
        ctx = self.ctx
        return {f.name: getattr(ctx, f.name) for f in dataclasses.fields(ctx)
                if f.name not in _NOT_STATE}

    def _save(self, ln, before, pre):
        ctx = self.ctx
        try:
            state = pickle.dumps(self._state(), protocol=5)
        except (pickle.PicklingError, TypeError, AttributeError) as exc:
            ctx.echo(f"  {ln.cmd}: not saved for a later build ({type(exc).__name__}: {exc})")
            self._key = None
            return
        files = stepstore.written(ctx.root, before, stepstore.stat_tree(ctx.root))
        post = stepstore.design_hash(ctx.root) if ln.cmd == "route" else None
        self._store.put(ln.cmd, self._key, {
            "summary": ctx.log[-1], "files": files, "state": state, "design": (pre, post),
            "written": ln.cmd})

    def _take(self, ln, rec):
        """A saved step in place of the step: its files back, the build's state as it left it,
        its summary said again."""
        ctx = self.ctx
        self._store.restore(rec)
        for name, value in pickle.loads(rec["state"]).items():
            setattr(ctx, name, value)
        if self.force is not None:
            ctx.hands = (self.force.hand, self.force.bulk_hand, self.force.note)
        self.written.add(ln.cmd)
        self.taken.append(ln.cmd)
        said = rec["summary"].split("]", 1)[-1]
        k = len(self.lines)
        label = f"{k:>2}/{len(self.plan)}" if self.plan is not None else f"{k:>2}"
        ctx.log[-1] = f"[{label}]{said}  (saved: its inputs are as they were)"
        ctx.echo(ctx.log[-1])
        return dict(ctx.layouts) if ln.cmd == "route" else ctx.last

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
        (``fk hold``'s status; see ``flow._hold`` on SPEC S5)."""
        return self.step("hold", net, **o)

    def judge(self, **o):
        """``steps.judge`` for each factory laid out, and the build's verdict (SPEC part 6).
        ``capped=``. -> {factory: Judged}; the verdict is ``b.ctx.verdict``."""
        return self.step("judge", **o)

    def ends(self, **o):
        """``steps.ends`` for each factory laid out: every end (SPEC E1), and the cells an
        inserter takes from into a machine that are not ends. -> {factory: Ends}"""
        return self.step("ends", **o)

    def report_rates(self, **o):
        """``steps.report_rates``: the nominal rates, and the routed ones once laid. -> Rates"""
        return self.step("report_rates", **o)

    def place(self, **o):
        """``steps.place``: every instance placed. ``keep=``, ``overlap=``. -> Placement"""
        return self.step("place", **o)

    def route(self, **o):
        """The nets routed (``steps.route`` for each factory, by ``fkcore.flow``'s route step:
        the net files, what stands, what is stale). -> {factory: Layout}"""
        return self.step("route", **o)

    def hands(self, mode="minimize", **o):
        """``steps.hands``: the short hands chosen. -> Laid"""
        return self.step("hands", mode, **o)

    def tier(self, mode="minimize", **o):
        """``steps.tier``: the belt tiers chosen. -> Laid"""
        return self.step("tier", mode, **o)

    def cover_robots(self, **o):
        """``steps.cover_robots``: roboports over the logistic chests. -> Laid"""
        return self.step("cover_robots", **o)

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
        self.ctx.check_extra = mine
        try:
            return self.step("report_checks", **o)
        finally:
            self.ctx.check_extra = ()

    report_checks = checks

    def report_bom(self, **o):
        """``steps.report_bom``: the bill (``stock="live"`` reads the game). -> Bom"""
        return self.step("report_bom", **o)

    def write_layout(self, **o):
        """``steps.write_layout``: the ``.fkp`` files written. -> Written"""
        return self.step("write_layout", **o)

    def diff(self, **o):
        """What stands in the game against the design (``fkcore.flow``; needs a game)."""
        return self.step("diff", **o)

    def apply(self, **o):
        """The paste (``fkcore.flow``; needs a game)."""
        return self.step("apply", **o)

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
        self.ctx.echo(str(line))

    def stop(self, msg, code="script-stop"):
        """End the build here, for the script's own reason: a ``code`` finding with ``msg`` is
        said and kept with the build's findings, nothing after this line runs (no layout is
        written unless the script wrote one before), and ``run`` returns 1."""
        c = Check(code, self.name, str(msg))
        self.ctx.checks.append(("stop", c))
        self.ctx.echo(f"stopped by {self.name}: {msg}")
        self.code = 1
        raise Stopped(f"{self.name}: {msg}")

    def stock(self, when):
        """The build's stock and material lines, said (``before_route`` or ``after_cover``)."""
        if self.ctx.layouts:
            flow._stock_say(self.ctx, when)

    def search(self, factory, **by):
        """``steps.search`` over ``factory``'s layout as the steps left it (SPEC B11): ``net=``,
        ``role=``, ``kind=``, ``area=``. -> [fkp.Entity]"""
        return stepsmod.search(self.ctx.layouts[factory], self.ctx.cat,
                               flat=self.ctx.flats.get(factory), **by)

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
            self.ctx.flats.update(flats)
        if layouts and own:
            marked = {}
            for f, lay in layouts.items():
                old = self.ctx.layouts.get(f)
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
            self.ctx.layouts.update(layouts)
        if self._key is not None:
            if flats:
                self._key = None        # a netlist has no text to key by: nothing after is saved
            else:
                self._key = stepstore.step_key(self._key, "take", [
                    f + "\n" + fkp.dumps(lay) for f, lay in sorted((layouts or {}).items())])


def run(build, root, **options):
    """Run a build script (a function of one ``Build``) on the game folder ``root``.
    -> (exit code: 0 ran to its end, 1 stopped by a stop_on finding; the build's ``flow.Ctx``).
    ``options`` are ``Build``'s."""
    with Build(root, **options) as b:
        build(b)
    return b.code, b.ctx


# -- the .fkb reader ----------------------------------------------------------------------------
def calls(text, path="<fkb>", extra=None):
    """A ``.fkb`` script as calls. -> ([Call], stop_on codes, the flow.Line of each)."""
    lines = flow.with_options(flow.parse(text, path), extra)
    out, stops = [], []
    for ln in lines:
        o = flow._opts(ln.args)
        words = tuple(o.pop("_", ()))
        if ln.cmd == "stop_on":
            stops += list(ln.args)
        out.append(Call(ln.cmd, words, tuple(o.items()), ln.later, ln.n, ln.text))
    return out, stops, lines


def _stock_calls(lines, last=None):
    """Where a ``.fkb`` build says its stock: before the route step, after the last layout
    step (of the lines up to index ``last``). -> {index of a line: "before_route"}, {index:
    "after_cover"}"""
    pre, post = flow._stock_points(lines, 0, len(lines) - 1 if last is None else last)
    return ({} if pre is None else {pre: "before_route"},
            {} if post is None else {post: "after_cover"})


def run_fkb(script, cat=None, echo=print, link=None, extra=None, compiled=None, fresh=False,
            resume=False, force=None, watch=None, game=True, to=None):
    """A ``.fkb`` build script read into calls and run on a ``Build``: what ``flow.run`` does
    with it, without ``--from`` and ``--to`` (a saved step is how a build resumes here).
    ``force``: None finds the hands as ``fk build`` does. ``watch``, ``game``: ``Build``'s.
    ``to``: the last step run, as ``fk build --to`` names it (NAME, or NAME:K for its K-th
    time). -> (exit code, Ctx)."""
    root = os.path.dirname(os.path.abspath(script))
    with open(script, encoding="utf-8") as fh:
        cs, stops, lines = calls(fh.read(), script, extra)
    last = flow._at([ln.cmd for ln in lines], to) if to else len(lines) - 1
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
    return b.code, b.ctx


def to_python(text, path="<fkb>", name="build"):
    """A ``.fkb`` script written out as a Python build script: the same steps with the same
    options, to copy and change."""
    cs, stops, lines = calls(text, path)
    before, after = _stock_calls(lines)
    sized = any(c.step == "size" for c in cs)
    # 5.0.1: its game lines, which run after build(b) on the layout it wrote
    game = tuple(" ".join([ln.cmd] + list(ln.args)) for ln in flow.parse(text, path)
                 if flow.game_line(ln))
    out = [f'"""{os.path.basename(path)} as a build script (fkcore.script.to_python)."""',
           "from fkcore import script", "", "",
           f"STOP_ON = {tuple(stops)!r}", f"SIZED = {sized!r}",
           "#: the game lines, run after build(b) on the layout it wrote (fk build, fk apply)",
           f"GAME = {game!r}", "", "",
           f"def {name}(b):"]
    for i, c in enumerate(cs):
        if i in before:
            out.append(f'    b.stock("{before[i]}")')
        method = "checks" if c.step == "report_checks" else c.step
        parts = [repr(w) for w in c.words]
        parts += [f"{k}={v!r}" for k, v in c.options]
        if c.later:
            parts.append("later=True")
        out.append(f"    b.{method}({', '.join(parts)})")
        if i in after:
            out.append(f'    b.stock("{after[i]}")')
    out += ["", "",
            'if __name__ == "__main__":', "    import sys",
            f"    code, _ctx = script.run({name}, sys.argv[1], stop_on=STOP_ON, sized=SIZED,",
            "                            name=__file__)", "    sys.exit(code)", ""]
    return "\n".join(out)
