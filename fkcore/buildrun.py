"""fkcore.buildrun: the run context ``fk build`` gives a build script (SPEC part 10).

A build script is plain Python (``fkcore.build``): it calls step functions and holds what they
return. ``fk build SCRIPT.py [ARGS]`` runs it as ``python SCRIPT.py GAME [ARGS]`` would, with a
``Run`` around it that every step call reports to. The run holds no build data: no netlist, no
layout, no ask table. It keeps names, keys and counts, and does these things:

- **saving and resuming** (B17, U3). Each step's result is saved as the step returns
  (``fkcore.stepstore``), keyed by the content of its inputs: the step data it was given (by
  that value's own key, ``Draft.key``) and its options. A step whose key was saved before is
  taken from the store instead of run: its files back, its result as it returned it. A value
  the script made itself has no key, and the steps it feeds run every build.
- **progress** (B6). A summary line for every step, its report in ``out/<step>.txt``, the
  layout steps' checkpoints in ``out/<step>/``, and the build's state files
  (``fkcore.background.Watch``).
- **the stop request** (B6). ``fk build --stop`` is taken before a step and between two nets of
  the route step (``StopRequest``); the build ends with exit 3.
- **patches** (B14, B15). ``build.patch`` reports through the run like any step: a patch that
  missed is said by name, in its report and with the findings, on every build.
- **findings and the verdict** (B10, J5). The run counts every step's findings, says the last
  judge's verdict as the build's last line, and when the script never called ``judge`` it
  judges the last step's result as saved (it reads it back from the store: the run holds no
  layout of its own).

Without a run (the script run with ``python``, or a test calling steps) every step works the
same and returns the same values; nothing is saved, written to ``out/``, or said.
"""
from __future__ import annotations

import contextlib
import contextvars
import dataclasses
import functools
import hashlib
import inspect
import marshal
import os
import pickle
import re
import runpy
import sys
import time

from . import avail as availmod
from . import snapshot, stepstore
from .elaborate import Check
from .steps import StepError

__all__ = ["Run", "Stopped", "StopRequest", "BuildRun", "step", "current", "echo", "run",
           "call", "build", "STOPPED", "SLOW_STEP"]

#: the exit code of a build stopped on request: 0 ran, 1 a stop code's finding (or the script's
#: own stop), 2 a malformed script or source
STOPPED = 3
#: a step this slow (s) says its time on its summary line
SLOW_STEP = 10.0
#: the steps that leave layouts: each writes its checkpoint, ``out/<step>/``
LAYOUT_STEPS = ("place", "route", "hands", "tier", "cover_power", "cover_robots",
                "cover_beacons", "patch", "take", "floorplan")


class Stopped(Exception):
    """A finding of one of the build's stop codes, or the script's own ``stop``, ended the
    build."""


class StopRequest(BaseException):
    """A stop asked for from outside (``fk build --stop``), taken before a step or between two
    nets of the route step. Not an ``Exception``: no step's own handler takes it."""


_current = contextvars.ContextVar("fk_run", default=None)
#: every step's name (``step``): the report files a build that stopped marks not run
STEP_NAMES = set()


def current():
    """The ``Run`` the steps report to, or None (a script run with ``python``)."""
    return _current.get()


def echo(line):
    """A line of the build's output: said through the run (``fk build`` prints it and a
    background build's log keeps it), or nowhere without one."""
    r = current()
    if r is not None:
        r.say(line)


# -- keys ------------------------------------------------------------------------------------------
class _Unkeyed(Exception):
    """A value with no content to key by: the step runs on every build."""


def _code_text(fn):
    try:
        return inspect.getsource(fn)
    except (OSError, TypeError):
        code = getattr(fn, "__code__", None)
        if code is None:
            raise _Unkeyed(repr(fn)) from None
        return hashlib.sha1(marshal.dumps(code)).hexdigest()


def canon(v):
    """A value as the text a step's key is made of. Step data is keyed by its own key; a layout
    by its ``.fkp`` text; a function by its code. Raises ``_Unkeyed`` for a value with none."""
    from . import fkp
    from .build import Draft
    if isinstance(v, Draft):
        if v.key is None:
            raise _Unkeyed("step data the script made itself")
        return "draft:" + v.key
    if v is None or isinstance(v, (bool, int, float, str)):
        return repr(v)
    if isinstance(v, (list, tuple)):
        return "[" + ",".join(canon(x) for x in v) + "]"
    if isinstance(v, (set, frozenset)):
        return "{" + ",".join(sorted(canon(x) for x in v)) + "}"
    if isinstance(v, dict):
        return "{" + ",".join(sorted(f"{canon(k)}:{canon(x)}" for k, x in v.items())) + "}"
    if isinstance(v, fkp.Layout):
        return "fkp:" + fkp.dumps(v)
    if isinstance(v, Check):
        return "check:" + str(v)
    from .catalog import Catalog
    if isinstance(v, Catalog):
        return "catalog"                      # the pack is in the base key (FK_PACK)
    if callable(v):
        return "fn:" + getattr(v, "__qualname__", "?") + ":" + _code_text(v)
    if dataclasses.is_dataclass(v):
        return type(v).__name__ + canon({f.name: getattr(v, f.name)
                                         for f in dataclasses.fields(v)})
    raise _Unkeyed(type(v).__name__)


def call_text(name, args, kw):
    """How a summary line names a call: ``route(only='stale', hand='any')``."""
    from .build import Draft
    if name == "read_surface" and args:
        args = args[1:]                       # the game folder: every step's, not this call's
    parts = [repr(a) for a in args if not isinstance(a, Draft)]
    parts += [f"{k}={v!r}" if not callable(v) else f"{k}={getattr(v, '__name__', 'fn')}"
              for k, v in kw.items()]
    text = f"{name}({', '.join(parts)})"
    return text if len(text) <= 100 else text[:97] + "..."


# -- the run ---------------------------------------------------------------------------------------
class Run:
    """The run context of one build (the module's docstring). ``root``: the game folder.
    ``name``: what the reports call the script. ``echo``: where the build's lines go.
    ``resume``: take saved steps (B17); a step is saved either way. ``watch``: the build's
    ``background.Watch``, told before and after every step (a stop it takes ends the build).
    ``until``: a step's name: the build ends once that step returns (a stage's check, a
    measure), and ``BuildRun.load`` gives what it returned. ``before``: step names the build
    ends before (a stage's check writes no layout).

    What it keeps: ``k`` (steps said), ``log`` (their summary lines), ``found`` ([(step,
    Check)] of every step), ``saved`` ([(step, key)] of every result saved, in order),
    ``taken`` (the steps taken from the store), ``verdict`` (the last judge's line),
    ``judged`` (whether the script called ``judge``)."""

    def __init__(self, root, *, name="build.py", echo=print, resume=True, watch=None,
                 until=None, before=()):
        self.root = os.path.abspath(root)
        self.out = os.path.join(self.root, "out")
        self.name, self._echo, self.resume, self.watch, self.until = (
            name, echo, bool(resume), watch, until)
        self.stop_before = frozenset(before or ())
        self.k = 0
        self.log, self.found, self.saved, self.taken = [], [], [], []
        self.verdict = None
        self.judged = False
        self.stopped_at = None
        self.written = set()
        self.store = stepstore.Store(self.root)
        self._bases = {}
        self._began = time.monotonic()
        self._timings = None
        self._token = None
        self._held = None
        self._avail = None
        self._said_inputs = False
        self._unsaved = 0

    def __enter__(self):
        os.makedirs(self.out, exist_ok=True)
        self._timings = open(os.path.join(self.out, "timings.txt"), "w", encoding="utf-8",
                             newline="\n")
        self._avail = availmod.state()
        self._held = snapshot.held()
        self._snap = self._held.__enter__()
        self._token = _current.set(self)
        return self

    def __exit__(self, kind, exc, tb):
        _current.reset(self._token)
        moved = snapshot.changed(self._snap)
        self._held.__exit__(kind, exc, tb)
        availmod.restore(self._avail)
        if self._timings is not None:
            self._timings.close()
        if moved:
            names = ", ".join(os.path.relpath(p, self.root) for p in moved)
            self.say(f"changed while this build ran: {names}. It was laid from them as the "
                     "build began; build again to lay the new source")
        return False

    # -- what the steps tell it ---------------------------------------------------------------
    def say(self, line):
        if self.watch is not None:
            self.watch.echo(str(line))          # a route progress line: a stop is taken there
        else:
            self._echo(str(line))

    def base_key(self, root, fresh, force):
        """The key of everything a build reads that is not a step's result
        (``stepstore.base_parts``), said once when it changed since the last build."""
        k = (os.path.abspath(root), bool(fresh), repr(force))
        if k not in self._bases:
            parts = stepstore.base_parts(root, fresh=fresh, force=force)
            self._bases[k] = stepstore.parts_key(parts)
            if not self._said_inputs and os.path.abspath(root) == self.root:
                self._said_inputs = True
                said = stepstore.said_inputs(root, parts)
                if said:
                    self.say(said)
        return self._bases[k]

    def before(self, name):
        """A step is about to run: a stop asked for is taken here. -> its label."""
        if name in self.stop_before:
            raise _Until(name)
        self.stopped_at = name                # what a stop taken from here on names
        self.k += 1
        label = f"{self.k:>2}"
        if self.watch is not None:
            self.watch.before(name, label)
        return label

    def after(self, name, label, summary, took):
        self.log.append(summary)
        self.say(summary)
        if self.watch is not None:
            self.watch.after(name, label, summary, took)

    def timing(self, name, t0, took):
        if self._timings is not None:
            self._timings.write(f"{name:<14} step {self.k:>3}  {took:8.1f} s  "
                                f"(at {t0 - self._began:7.1f} s)\n")
            self._timings.flush()

    def report(self, name, text):
        """``out/<step>.txt``: a step called again adds its report after the first's."""
        again = name in self.written
        with open(os.path.join(self.out, f"{name}.txt"), "a" if again else "w",
                  encoding="utf-8", newline="\n") as fh:
            fh.write(("\n" if again else "") + "\n".join(text) + "\n")
        self.written.add(name)

    def checkpoint(self, name, d):
        """``out/<step>/``: each factory's layout as the step left it."""
        from . import fkp
        folder = os.path.join(self.out, name)
        os.makedirs(folder, exist_ok=True)
        for factory, lay in d.layouts.items():
            with open(os.path.join(folder, f"{factory}.fkp"), "w", encoding="utf-8",
                      newline="\n") as fh:
                fh.write(fkp.dumps(lay))
        if name == "floorplan" and d.surface_layout is not None and d.surface is not None:
            with open(os.path.join(folder, f"{d.surface.name}.fkp"), "w", encoding="utf-8",
                      newline="\n") as fh:
                fh.write(fkp.dumps(d.surface_layout))

    def noted(self, name, key, d, rec=None):
        """A result returned (run or taken): its findings counted, its record kept for the
        closing judge (``rec``: (the store's name for it, its key)), a judge's verdict kept."""
        if name == "route":
            # the CLOG findings a one-hand route answers are gone from the build's findings
            kept = {(st, str(c)) for st, c in d.found}
            self.found = [(st, c) for st, c in self.found
                          if c.code != "CLOG" or (st, str(c)) in kept]
        self.found += [(name, c) for c in d.checks]
        self.saved.append((name, rec or (name, key)))
        if name == "judge":
            self.judged = True
            if d.verdict is not None:
                self.verdict = d.verdict.line

    def unsaved_key(self):
        """The record key of a result that has no content key, or a step never taken: saved
        under ``UNKEYED`` (the last few only) for the closing judge and ``BuildRun.load``."""
        self._unsaved += 1
        return f"run-{os.getpid()}-{id(self)}-{self._unsaved}"

    def not_run(self, why):
        """A build that stopped: the step reports an earlier build left, of the steps this one
        did not reach, say so instead of standing as this build's."""
        for name in sorted(STEP_NAMES - self.written):
            path = os.path.join(self.out, f"{name}.txt")
            if os.path.exists(path):
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(f"# {name}\nnot run: the build {why}\n")

    def verdict_line(self, code):
        """The build's one verdict line (SPEC J5)."""
        if self.verdict is not None:
            return self.verdict
        if code:
            if self.stopped_at:
                return f"verdict: none (the build stopped at {self.stopped_at}, before a judge)"
            at = self.saved[-1][0] if self.saved else "its start"
            return f"verdict: none (the build stopped after {at}, before a judge)"
        return "verdict: none (no factory is laid out)"

    def load(self, step=None):
        """What the last step (or the last run of ``step``) returned, read back from the store,
        or None."""
        for name, (cmd, key) in reversed(self.saved):
            if step is None or name == step:
                rec = self.store.get(cmd, key)
                return None if rec is None else _loads(rec, key if cmd == name else None)
        return None

    def judge_at_end(self):
        """SPEC J5: a script that never called ``judge`` has the last step's result judged
        here."""
        if self.judged:
            return
        from . import build as buildmod
        d = self.load()
        if d is None or not any(d.layouts.get(f) is not None for f in d.flats):
            return
        buildmod.judge(d)


#: the store's name for the results saved with no content key (the last few of them)
UNKEYED = "_unkeyed"


def _loads(rec, key):
    d = pickle.loads(rec["state"])
    object.__setattr__(d, "key", key)
    return d


# -- the step wrapper ------------------------------------------------------------------------------
def _stopping(stops, checks):
    """The findings a stop code names (a dash and an underscore are one, case does not count)."""
    want = {s.replace("_", "-").lower() for s in stops}
    return [c for c in checks if c.code.lower().replace("_", "-") in want]


@contextlib.contextmanager
def _env(d):
    """What a step reads of the process, from its step data: what robots can build and the
    unread picks (``fkcore.avail``), and the source a script added (``snapshot``)."""
    if d is None:
        yield
        return
    saved = availmod.state()
    availmod.restore((d.avail if d.avail is not None else availmod.Snapshot(),
                      dict(d.unread), True))
    try:
        with snapshot.held(), snapshot.added(d.added_paths()):
            yield
    finally:
        availmod.restore(saved)


def step(name, *, save=True, report=True):
    """Make ``fn`` a step: it takes step data (a ``build.Draft``, first) or a game folder
    (``read_surface``) and returns step data. Under a run (the module's docstring) the call is
    saved, taken, said and stopped as a step; without one it only runs. ``save``: False for a
    step whose result is never taken (it writes net files, or only says lines): it runs on
    every build. ``report``: False for a step with no report file of its own. Every step takes
    ``later=True``: a report off the critical path, whose failure is a line and whose findings
    never stop the build."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*args, later=False, **kw):
            from .build import Draft
            r = current()
            d_in = next((a for a in args if isinstance(a, Draft)), None)
            if r is None:
                with _env(d_in):
                    got = _call(fn, args, kw, later, d_in, name)
                _stop_check(name, got, later)
                return got
            return _run_step(r, name, fn, args, kw, later, d_in, save, report)
        wrapper.step_name = name
        if report:
            STEP_NAMES.add(name)
        return wrapper
    return deco


#: a ValueError of ``hull._read_form``: an out/ file written before boxes and runs were first
#: and last cells
_OLD_FORM = re.compile(r"((?:frames|territories)\.json): its boxes and runs leave their last "
                       r"column and row out")


def _call(fn, args, kw, later, d_in, name):
    try:
        return fn(*args, **kw)
    except availmod.AvailError as exc:
        # any with nothing read and no unread pick is the script's error
        raise StepError(f"{name}: {exc}") from None
    except StepError:
        raise
    except Exception as exc:                  # noqa: BLE001 - see below
        old = _OLD_FORM.search(str(exc)) if isinstance(exc, ValueError) else None
        if old is not None and d_in is not None:
            # an out/ file of the old form: a finding that stops the build, in its own words
            return d_in.next(name, None, [f"stopped: {exc}"],
                             [Check("malformed", f"out/{old.group(1)}", str(exc))])
        if not later or d_in is None:
            raise
        # off the critical path: a report
        return d_in.result(None, [f"failed (a later step; the build goes on): "
                                  f"{type(exc).__name__}: {exc}"], [])


def _stop_check(name, got, later):
    if later:
        return
    stops = _stopping(got.stops, got.checks)
    if stops:
        raise Stopped(f"{name}: {len(stops)} {stops[0].code} line(s), first: {stops[0]}")


def _key(r, name, args, kw, d_in):
    """The step's key, or None when an input has no content to key by."""
    try:
        if d_in is None:                      # read_surface: the game folder's own inputs
            base = r.base_key(args[0], kw.get("fresh", False), kw.get("force"))
        else:
            base = d_in.key
            if base is None:
                return None
        from .build import Draft
        rest = [a for a in args if not isinstance(a, Draft)]
        if d_in is None:
            rest = rest[1:]                   # the folder: its content is the base key (U2)
        return stepstore.step_key(base, name, [canon(rest), canon(kw)])
    except _Unkeyed:
        return None


def _run_step(r, name, fn, args, kw, later, d_in, save, report):
    text = call_text(name, args, kw)
    label = r.before(name)
    key = _key(r, name, args, kw, d_in)
    rec = pre = None
    if key is not None and save and r.resume:
        rec = r.store.get(name, key)
        if name == "route":
            # the design files are the route step's input (SPEC U2): a saved result is taken
            # when they are as the step read them, or as it left them
            fresh = d_in is not None and d_in.fresh
            pre = None if fresh else stepstore.design_hash(r.root)
            if rec is not None and pre not in (rec["design"][0], rec["design"][1]):
                rec = None
    if rec is not None:
        r.store.restore(rec)
        got = _loads(rec, key)
        object.__setattr__(got, "key", _out_key(name, key, got))
        r.written.add(name)
        r.taken.append(name)
        said = rec["summary"].split("]", 1)[-1]
        r.after(name, label, f"[{label}]{said}  (saved: its inputs are as they were)", 0.0)
        r.noted(name, key, got, (name, key))
        if not later and _stopping(got.stops, got.checks):
            r.stopped_at = name
        _stop_check(name, got, later)
        _until(r, name)
        return got
    if save and name == "route" and pre is None and not (d_in is not None and d_in.fresh):
        pre = stepstore.design_hash(r.root)
    before = stepstore.stat_tree(r.root) if save else None
    t0 = time.monotonic()
    with _env(d_in):
        got = _call(fn, args, kw, later, d_in, name)
        lines = list(got.report) + availmod.drain()
    took = time.monotonic() - t0
    r.timing(name, t0, took)
    if lines != list(got.report):
        got = got.said(lines)
    checks = list(got.checks)
    if report:
        body = [f"# {text}   (step {r.k} of {r.name})"] + lines
        if checks:
            body += ["", "checks:"] + [f"  {c}" for c in checks]
        r.report(name, body)
    if name in LAYOUT_STEPS and got.layouts:
        r.checkpoint(name, got)
    head = lines[0] if lines else ""
    dead = sum(1 for c in checks if c.code == "logistic-out-of-range")
    summary = (f"[{label}] {text:<44} {head[:70]}"
               + (f"  ({len(checks)} check lines)" if checks else "")
               + (f"  !! LOGISTIC OUT OF RANGE: {dead} never fire" if dead else "")
               + (f"  [{took:.0f} s]" if took >= SLOW_STEP else ""))
    r.after(name, label, summary, took)
    stops = [] if later else _stopping(got.stops, checks)
    # a step whose findings stop the build is saved too (B17: a build that stops loses
    # nothing), never to be taken: the next build runs it again
    keyed = key is not None and save and not stops
    cmd, rkey = (name, key) if keyed else (UNKEYED, r.unsaved_key())
    try:
        state = pickle.dumps(got, protocol=5)
    except (pickle.PicklingError, TypeError, AttributeError) as exc:
        r.say(f"  {name}: not saved for a later build ({type(exc).__name__}: {exc})")
        state = None
    if state is not None:
        files = (stepstore.written(r.root, before, stepstore.stat_tree(r.root))
                 if before is not None else {})
        post = stepstore.design_hash(r.root) if name == "route" else None
        r.store.put(cmd, rkey, {"summary": summary, "files": files, "state": state,
                                "design": (pre, post)})
    # a step that is never taken (it writes net files, or only says lines) still keys what
    # it returns: the steps after it are taken when their inputs are as they were
    object.__setattr__(got, "key", _out_key(name, key, got))
    r.noted(name, key, got, (cmd, rkey))
    if stops:
        r.stopped_at = name
        raise Stopped(f"stopped at step {r.k} ({name}): {len(stops)} {stops[0].code} "
                      f"line(s), first: {stops[0]}")
    _until(r, name)
    return got


def _out_key(name, key, d):
    """The key a step's result carries. The route step reads its own net files, which are not
    in its key (SPEC U1: they are a store): its result is keyed by what it laid, so the steps
    after it run again when it laid something else."""
    if key is None or name != "route":
        return key
    from . import fkp
    return stepstore.step_key(key, "routed", [f + "\n" + fkp.dumps(lay)
                                              for f, lay in sorted(d.layouts.items())])


class _Until(BaseException):
    """The build ends once the step a ``Run``'s ``until`` names has returned."""


def _until(r, name):
    if r.until is not None and r.until == name:
        raise _Until(name)


# -- running a script ------------------------------------------------------------------------------
@dataclasses.dataclass
class BuildRun:
    """What ``run`` and ``build`` return. ``code``: 0 the script ran to its end, 1 a stop
    code's finding or the script's own stop ended it, 2 the script or its source is malformed
    (``error`` says how), 3 it stopped on request. ``verdict``: the build's verdict line (J5).
    ``log``: every step's summary line. ``found``: [(step, Check)] of every step. ``taken``: the
    steps taken from the saved ones. ``load(step=None)``: what the last step (or the last run of
    ``step``) returned, read back from the store. ``value``: what the function returned
    (``call``; None for a script file)."""
    code: int
    error: str | None = None
    verdict: str = ""
    log: list = dataclasses.field(default_factory=list)
    found: list = dataclasses.field(default_factory=list)
    taken: tuple = ()
    run: object = None
    value: object = None

    @property
    def findings(self):
        return [c for _s, c in self.found]

    def load(self, step=None):
        return self.run.load(step) if self.run is not None else None

    def lines(self):
        return list(self.log) + ([f"error: {self.error}"] if self.error else []) \
            + [self.verdict]


def _refuse(script):
    """None, or why ``script`` is no build script ``fk build`` runs."""
    if script.endswith(".fkb"):
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "default_build.py")
        return (f"{os.path.basename(script)}: a .fkb is no build script since the .fkb line "
                f"format went; write a Python build script (the default one is {here}: "
                f"copy it beside the game's source as <surface>.build.py and change it)")
    if not script.endswith(".py"):
        return f"{script}: a build script is a .py file"
    if not os.path.exists(script):
        return f"no build script {script}"
    return None


def call(fn, root, *args, name="build.py", echo=print, resume=True, watch=None, until=None,
         before=(), judge_at_end=True):
    """Run ``fn(root, *args)`` (a build as a function: a script's own ``build``, a test's
    steps) under a ``Run`` on the game folder ``root``. ``judge_at_end``: SPEC J5, the last
    result judged when ``fn`` called no judge. -> ``BuildRun``, its ``value`` what ``fn``
    returned."""
    root = os.path.abspath(root)
    r = Run(root, name=name, echo=echo, resume=resume, watch=watch, until=until, before=before)
    code, error, value = 0, None, None
    with r:
        try:
            value = fn(root, *args)
            if judge_at_end:
                r.judge_at_end()
        except _Until:
            pass
        except SystemExit as exc:
            c = exc.code
            code = c if isinstance(c, int) else (0 if c is None else 2)
            if code == 0 and judge_at_end:
                r.judge_at_end()
        except Stopped as exc:
            code = 1
            r.say(str(exc))
        except StopRequest as exc:
            code = STOPPED
            r.say(f"stopped on request: {exc}")
        except StepError as exc:
            code, error = 2, str(exc)
    verdict = (f"verdict: none (the build stopped: {error})" if error
               else r.verdict_line(code))
    if code:
        r.not_run({STOPPED: "stopped on request"}.get(code, "stopped")
                  + (f" at {r.stopped_at}" if r.stopped_at else ""))
    echo(verdict)
    return BuildRun(code, error, verdict, list(r.log), list(r.found), tuple(r.taken), r, value)


def run(script, root=None, argv=(), *, echo=print, resume=True, watch=None, until=None,
        before=()):
    """Run the build script ``script`` (a ``.py``) under a ``Run``, as ``python SCRIPT GAME
    ARGV`` would run it: its ``__name__`` is ``"__main__"`` and ``sys.argv`` is [SCRIPT, GAME,
    *ARGV]. ``root``: the game folder (the script's folder by default). ``until``, ``before``:
    ``Run``'s (the build ends after, or before, those steps). -> ``BuildRun``."""
    why = _refuse(script)
    root = os.path.abspath(root or os.path.dirname(os.path.abspath(script)))
    if why:
        return BuildRun(2, why, f"verdict: none (the build stopped: {why})")
    path = os.path.abspath(script)

    def main(game):
        was = sys.argv
        sys.argv = [path, game] + list(argv)
        try:
            runpy.run_path(path, run_name="__main__")
        finally:
            sys.argv = was
    return call(main, root, name=os.path.basename(script), echo=echo, resume=resume,
                watch=watch, until=until, before=before)


def build(script, argv=(), *, resume=True, echo=print, label=None, root=None):
    """``fk build SCRIPT [ARGS]`` (SPEC B6, B17): the script run here, in the foreground, under
    the folder's watch (``fkcore.background.Watch``: its status file, its log, a stop asked for
    with ``fk build --stop``). ``argv``: the script's own arguments. ``resume=False`` takes no
    saved step. -> ``BuildRun``."""
    from . import background
    from . import surface as surfacemod
    why = _refuse(script)
    if why:
        return BuildRun(2, why, f"verdict: none (the build stopped: {why})")
    root = os.path.abspath(root or os.path.dirname(os.path.abspath(script)))
    argv = list(argv)
    if "--fresh" not in argv and background.stopped_fresh(root):
        # the nets a stopped --fresh build laid are not the committed layout's: fresh again
        echo("fk build: the last build here was --fresh and did not reach its end; this one is "
             "--fresh too (the nets it laid were not laid for the committed layout)")
        argv.append("--fresh")
    # 5.6: the last build's verdict goes first, so one that stops before its judge leaves no
    # verdict to read; a judge taken from the saved steps brings its file back
    verdict_file = os.path.join(root, "out", "judge.txt")
    if os.path.exists(verdict_file):
        os.remove(verdict_file)
    try:
        with background.Watch(root, label=label or " ".join([os.path.basename(script)] + argv),
                              echo=echo) as w:
            try:
                got = run(script, root, argv, echo=w.echo, resume=resume, watch=w)
            except (surfacemod.SurfaceError, OSError) as exc:
                w.done(2, str(exc))
                verdict = f"verdict: none (the build stopped: {exc})"
                w.echo(verdict)
                return BuildRun(2, str(exc), verdict)
            w.done(got.code, got.error)
    except OSError as exc:
        return BuildRun(2, str(exc))
    return got
