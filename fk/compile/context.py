"""The run context ``fk compile`` puts around a script, and the ``step`` wrapper (B6, B17, B20,
B21, J5, J6, U6, B10, B15).

``fk compile`` runs a script as Python would, with a ``Run`` current. Every toolkit step a script
calls is wrapped by :func:`step`; with a run current the wrapper:

- **saves** each step's result as the step returns, keyed by the content of the step's inputs
  and options, and gives back a saved result in place of running a step whose inputs are as
  they were (B17, B20, U1-U3);
- says a **progress** line and writes a report for every step, with the step's time (U6), and
  takes a **stop** request before a step and between nets (B6);
- keeps the **force** the script stated (``fk.force.force``, F2): every step's key holds it;
- gathers every **finding** of every step, the script's own among them (B10), and each patch
  that misses, by name (B15);
- ends the compile with the **verdict** line; when the script did not call the judge it judges the
  last step's result as saved (J5).

The run context holds no compile data and changes nothing the script computes (B21). With no run
current the wrapper calls the step and returns its result: the same values, nothing saved,
reported or judged.

The toolkit never stops a compile on a finding (J6); a script may (``stop_on``).
"""
from __future__ import annotations

import contextvars
import functools
import os
import time

from ..report import Finding
from . import content
from .store import Store, nodes_of

__all__ = ["Run", "Stopped", "current", "step", "say", "finding", "stop_requested", "run_script",
           "CompileResult"]

_current: contextvars.ContextVar = contextvars.ContextVar("fk_run", default=None)


class Stopped(Exception):
    """The compile was stopped: by a stop request (B6) or by the script's own choice (J6)."""


def current():
    """The run context, or None when a script runs without one (B21)."""
    return _current.get()


class Run:
    """One compile's run context. It holds where to save and report, and what was said; it holds
    no compile data (B21): for the closing verdict (J5) only the store keys of the saved results
    to judge, read back from the store at the end."""

    def __init__(self, out: str, store: Store | None = None, fresh: bool = False, echo=print):
        self.out = out
        self.store = store if store is not None else Store(os.path.join(out, "store"))
        if fresh:
            self.store.clear()
        self.echo = echo
        self.findings: list = []        # every finding of every step, in order
        self.steps: list = []           # (name, key, seconds, reused)
        self.misses: list = []          # (patch name, miss) of each target missed (B15)
        self.reported: set = set()      # the findings already gathered (a design edit's are
                                        # gathered when the design is next given to a step)
        self.edits: list = []           # their lines, the report ``edits``
        self.results: list = []         # (step name, path written) of the steps that write files
        self.verdict = None             # the last Judged's verdict
        self.refs: dict = {}            # role -> store key of the saved result the closing judge
                                        # reads (J5): references only, no compile data (B21)
        self.stop_file = os.path.join(out, "stop")
        self.force = None               # the force the script stated (fk.force.force, F2)

    # -- progress and stop (B6) ---------------------------------------------------------------

    def say(self, line: str):
        self.echo(line)
        os.makedirs(self.out, exist_ok=True)
        with open(os.path.join(self.out, "progress.txt"), "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def stop_requested(self) -> bool:
        return os.path.exists(self.stop_file)

    def report(self, name: str, lines):
        """Write a step's report (B20)."""
        os.makedirs(self.out, exist_ok=True)
        with open(os.path.join(self.out, name + ".txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + ("\n" if lines else ""))

    def gather_edits(self, args, kwargs):
        """The findings a design carries that no step returned: those of the calls that change
        step data (``seed``, ``add_instance`` ..., B12), which are not steps. They are gathered
        when the design is given to a step, once each, and written to the report ``edits``."""
        from ..design.model import Design
        new = []
        for a in (*args, *kwargs.values()):
            if isinstance(a, Design):
                new += [f for f in a.findings if f not in self.reported and f not in new]
        if new:
            self.findings.extend(new)
            self.reported.update(new)
            self.edits.extend(f.text() for f in new)
            self.report("edits", self.edits)
            self.say(f"design edits: {len(new)} findings")

    def note(self, name: str, key, result):
        """Remember, by reference, which saved results the closing judge reads (J5): the store
        key of the latest design, ask table, routes and layout-bearing result a step returned
        and saved. Only keys are held (B21); the data is read back from the store at the end."""
        kind = type(result).__name__
        role = {"Design": "design", "AskTable": "table", "Routed": "routed"}.get(kind)
        if role is not None:
            self.refs[role] = key
        if kind not in ("Design", "Cover") and getattr(result, "layout", None) is not None:
            self.refs["layout"] = key       # Routed, Wired, Patched ... carry the layout

    def saved(self):
        """The saved results the closing judge reads: (design, table, layout, routed) or None
        when a step in need was not saved (a stopped step, a step that is not step data)."""
        import pickle
        refs = self.refs
        if not all(k in refs for k in ("design", "table", "layout")):
            return None
        try:
            design = self.store.get("step", refs["design"])
            nodes = nodes_of(design)
            table = self.store.get("step", refs["table"], nodes)
            holder = self.store.get("step", refs["layout"], nodes)
            routed = self.store.get("step", refs["routed"], nodes) if "routed" in refs else None
        except (pickle.UnpicklingError, OSError):
            return None
        if None in (design, table, holder):
            return None
        return design, table, holder.layout, routed

    # -- the closing verdict (J5) ---------------------------------------------------------------

    def _with_script_shortfalls(self, v):
        """The verdict with the script's own shortfall findings counted in their class (B10,
        J5). The toolkit's own are already counted by the judge, so only ``step == "script"``
        findings are added."""
        import dataclasses
        from ..report import DESIGN_BOUND, LIMITED, UNRESOLVED
        mine = [f.cls for f in self.findings if f.step == "script" and f.cls]
        if not mine:
            return v
        return dataclasses.replace(
            v, complete=False,
            design_bound=v.design_bound + mine.count(DESIGN_BOUND),
            limited=v.limited + mine.count(LIMITED),
            unresolved=v.unresolved + mine.count(UNRESOLVED))

    def close(self) -> str:
        """End the compile with the verdict line. When the script did not call the judge, judge
        the last step's result as saved."""
        # TEST: J5 a script that never calls judge still ends with a verdict line
        from ..judge.table import Verdict
        if self.verdict is None:
            got = self.saved()
            if got is not None:
                design, table, layout, routed = got
                from ..judge.calls import judge
                from .. import force as _force
                tok = _force._bare.set(self.force)      # it runs bare, under the stated force
                try:
                    judged = judge(design, layout, table, routed=routed)
                finally:
                    _force._bare.reset(tok)
                self.findings.extend(judged.findings)
                self.report("judge", list(judged.lines))
                self.verdict = judged.verdict
            else:
                # nothing to judge: no step returned a design, an ask table and a layout
                self.verdict = Verdict(True)
        self.verdict = self._with_script_shortfalls(self.verdict)
        self.report("findings", [f.text() for f in self.findings])
        targets = {}                                                # B15: each patch once,
        for name, msg in self.misses:                               # by its targets missed
            targets.setdefault(name, set()).add(msg)
        for name, missed in targets.items():
            n = len(missed)
            self.say(f"patch {name}: missed its target" if n == 1 else
                     f"patch {name}: missed {n} of its targets")
        line = self.verdict.line()
        self.say(line)
        return line


def say(line: str):
    """A progress line from a step or a script."""
    run = current()
    if run is not None:
        run.say(line)


def stop_requested() -> bool:
    """Asked by the router between nets (B6). Always False without a run."""
    run = current()
    return run is not None and run.stop_requested()


def finding(code: str, where: str, msg: str, **kw) -> Finding:
    """A script's own finding (B10): it appears in the same report and verdict as the
    toolkit's."""
    f = Finding(code, where, msg, step=kw.pop("step", "script"), **kw)
    run = current()
    if run is not None:
        run.findings.append(f)
    return f


def out_dir(default: str | None = None) -> str | None:
    """The folder the running compile keeps its files in (``fk compile --out``, B6), or ``default``
    when the script runs without a run context. A script writes its layouts there."""
    run = _current.get()
    return run.out if run is not None else default


def _adopted(args, kwargs):
    """A layout read from a file stands in a node of its own. Where a step is given a design,
    every layout beside it that is not in the design's hierarchy is stood in the design's root
    (``ops.stand_in``), so judge, checks, covers and the rest all take a loaded layout."""
    from ..design.model import Design
    from ..layout.record import Layout
    design = next((a for a in (*args, *kwargs.values()) if isinstance(a, Design)), None)
    if design is None or not any(isinstance(a, Layout) for a in (*args, *kwargs.values())):
        return args, kwargs
    from ..layout.ops import stand_in
    fix = lambda a: stand_in(design, a) if isinstance(a, Layout) else a
    return tuple(fix(a) for a in args), {k: fix(v) for k, v in kwargs.items()}


def step(name: str, *, save: bool = True, judged: bool = False):
    """Wrap a step function for the run context. ``save=False`` for steps that are reports
    (pictures, V9) or that write files."""
    def wrap(fn):
        @functools.wraps(fn)
        def call(*args, **kwargs):
            args, kwargs = _adopted(args, kwargs)
            run = current()
            if run is None:
                return fn(*args, **kwargs)                      # B21
            run.gather_edits(args, kwargs)                      # B10: a design edit's findings
            if run.stop_requested():
                raise Stopped(f"stop requested before {name}")  # B6
            k = None
            got = None
            nodes = nodes_of(args, kwargs) if save else {}
            if save:
                try:
                    # the stated force is an input of every step that reads a hand (F2, U2)
                    k = content.key(name, content.code_key(), run.force, args, kwargs)
                    got = run.store.get("step", k, nodes)
                except TypeError:
                    k = None                                    # not step data: run, do not save
            reused = got is not None
            t0 = time.perf_counter()                            # U6: reported, never stored
            if not reused:
                got = fn(*args, **kwargs)
                if k is not None and getattr(got, "finished", True):   # U5
                    run.store.put("step", k, got, nodes)               # B17
            secs = time.perf_counter() - t0
            run.steps.append((name, k, secs, reused))
            fs = tuple(getattr(got, "findings", ()))
            run.findings.extend(fs)
            run.reported.update(fs)
            run.misses.extend((f.where, f.msg) for f in fs if f.code == "patch-miss")   # B15
            run.report(name, list(getattr(got, "lines", ())))
            run.say(f"{name}: {len(fs)} findings, {secs:.1f}s" + (" (saved)" if reused else ""))
            if k is not None and getattr(got, "finished", True):
                run.note(name, k, got)
            if not save:
                run.results.append((name, getattr(got, "path", None)))
            if judged:
                run.verdict = got.verdict
            return got
        call.step_name = name
        call.plain = fn
        return call
    return wrap


class CompileResult:
    """What ``fk compile`` returns (B3, B7): the layouts written, the findings, the verdict."""

    def __init__(self, written, findings, verdict, steps, stopped=False):
        self.written, self.findings, self.verdict = tuple(written), tuple(findings), verdict
        self.steps, self.stopped = tuple(steps), stopped


def run_script(script: str, out: str | None = None, *, fresh: bool = False, argv=(),
               echo=print, research=None) -> CompileResult:
    """``fk compile SCRIPT``: run a make script under a run context (B6, B20).

    With no script path that exists, the default compile runs (B5). ``research`` (``fk compile
    --research``) states the compile's force before the script runs (F2); a script may state its
    own with ``force(...)``.
    """
    # TEST: B6 progress from every step; a stop request is honoured between steps and nets
    # TEST: B20 the four duties; B21 the script's values equal a bare run's
    # TEST: J6 a finding of any code does not stop the compile
    import runpy
    import sys
    if not script or not os.path.exists(script) or script.endswith(".fk"):      # B5
        source = [script] if script else []
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "default_compile.py")
        argv = tuple(source) + tuple(argv)
        base = os.path.dirname(os.path.abspath(source[0])) if source else os.getcwd()
    else:
        base = os.path.dirname(os.path.abspath(script))
    run = Run(out or os.path.join(base, "out"), fresh=fresh, echo=echo)
    if research is not None:
        from ..force import force_of
        run.force = force_of(research)
    if os.path.exists(run.stop_file):
        os.remove(run.stop_file)                 # a stop request is for the compile it was sent to
    token = _current.set(run)
    old_argv = sys.argv
    stopped = False
    try:
        sys.argv = [script, *argv]
        # FkSyntaxError and Broken propagate: the only things that stop a compile by themselves (J6)
        runpy.run_path(script, run_name="__main__")
    except Stopped as e:
        stopped = True
        run.say(f"stopped: {e}")
    finally:
        sys.argv = old_argv
        _current.reset(token)
    token = _current.set(None)                   # the closing judge runs bare: nothing saved twice
    try:
        run.close()
    finally:
        _current.reset(token)
    written = [p for n, p in run.results if n == "write_layout"]
    return CompileResult(written, run.findings, run.verdict, run.steps, stopped)
