"""router_tests: the router test modules in tiers, so a worker picks its seconds first.

    python tools/router_tests.py --smoke                 # fixed subset, under 20 s
    python tools/router_tests.py --changed [--base main] [--files F ...]
    python tools/router_tests.py --full [--jobs N]       # a process per module, in parallel
    python tools/router_tests.py --one-process           # every module in one process (state leaks)
    python tools/router_tests.py --time                  # re-time every test; rewrite the table
    python tools/router_tests.py --retime MODULE ...     # re-time these modules into the table
    python tools/router_tests.py --all --full            # every test module: the whole suite,
                                                         # about 4 minutes (one process: 24)
    python tools/router_tests.py --all --time            # re-time every module (test_times.json)

**The whole suite** (``--all``): every ``tests\\test_*.py`` module, not only the router's, with
its own table (``tools/test_times.json``). ``--all --time`` times a process per module,
``--jobs`` at once, so the seconds already hold what running beside the others costs; ``--all
--full`` then runs it as ``--full`` does (slowest first, slow modules in chunks, a timeout per
job). On the laptop's i9-12900H (6 performance and 8 efficiency cores, 20 threads), 12-12: the
whole suite took 286 s with 12 jobs, 249 s with 16 and 244 s with 18 (the default); a module
runs about 2.2x its one-process time beside 11 others, so past about 16 jobs the suite is
bound by its total work, not by its order. Its slowest single test is about 85 s.

Every mode takes ``--budget SECONDS``: a mode whose estimate (from the timing table) is over it
is refused, with the modes that fit; a run that goes over is killed and what did not finish is
reported. ``--plan`` prints the estimate and what would run, and runs nothing.

**The table** (``tools/router_test_times.json``, rewritten by ``--time``): every router test's
seconds and status from one one-process run, each class's set-up seconds, each module's seconds
and the engine paths each test touched (``tools/route_engines.py``'s hooks: engine and outcome
of every try, and the engine that laid each net). ``--time`` also picks the smoke set, runs it
once cold, and runs ``--full`` once (``--calibrate`` alone) to measure how much slower a module
runs beside the others. ``--retime MODULE ...`` times only those modules (one process each,
one at a time, the same hooks) and puts their rows in the table in place of the old ones: the
seconds for a module whose tests moved, without the whole suite.

**A table behind the tests.** The table is a measurement and the tests move on. A test the
table names that is gone is left out and named in a note (``gone``), not failed. A test the
module's file defines that the table has no seconds for (``untimed``, read from the source)
runs in its module's job (the last chunk of a split module) and is estimated at its module's
mean seconds a test, so the job's timeout has room for it. A job killed at its timeout says
which tests it had finished.

**Smoke** is fixed in the table: the cheapest tests that together touch every engine path the
suite touches (greedy, seconds per new path), then the cheapest test of each module not yet in
it where that costs at most ``MODULE_PICK``, while the warm estimate stays under half of 20 s
(a fresh process runs it about 1.5x slower). One process.

**Changed:** the files changed against ``--base`` (``git diff --name-only BASE...HEAD``, plus
uncommitted and untracked ones; or ``--files``) mapped to modules: a changed router test module
runs itself; a source file maps to areas (``FILE_AREAS``; ``route.py`` by the section its
changed lines are in, ``ROUTE_SECTIONS``), and an area to the modules that touch its engine in
the table plus its own unit tests (``AREA_MODULES``). A source file not in the table maps to the
router modules that import it. Then the smoke tests of the other modules. Modules run as in
``--full``.

**Full:** one process per module, slowest first, ``--jobs`` at once (cores minus 2), each with a
timeout of 3x its timed seconds (plus start-up). A module over ``SPLIT`` seconds runs as chunks
(its last chunk is the module less the other chunks' tests, so a test added since the table
still runs). Modules that race the router's wall-clock budgets (``QUIET``) start beside at most
``QUIET_COMPANY`` others. One line per job and a total, and any test whose pass/fail differs
from the timed one-process run; a known flaky test (``FLAKY``) says so where it fails.

**One process:** today's ``python -m unittest`` of every router module, the only run that catches
state leaking between modules; for once before a report.

**Busy:** a ``--full`` or ``--one-process`` (or ``--time``) run registers itself in
``%LOCALAPPDATA%\\fk-router-tests`` (``~/.cache/fk-router-tests`` elsewhere), one file per run,
dropped when its process is gone. Another one started meanwhile says what is running and for
how long, then waits (``--if-busy wait``, the default), exits with status 4 (``--if-busy exit``)
or runs anyway (``--if-busy go``). Smoke and changed only say so. Child processes get no console
window.

Exit status: 0 every test passed (expected failures count as passed), 1 a test failed or a
module crashed or timed out, 2 refused by the budget, 3 killed over the budget, 4 busy.
"""
from __future__ import annotations

import argparse
import ast
import collections
import fnmatch
import functools
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TABLE = os.path.join(HERE, "router_test_times.json")
#: ``--all``: every test module's seconds, timed in parallel as ``--full`` runs them
ALL_TABLE = os.path.join(HERE, "test_times.json")
SMOKE_TARGET = 20.0          # seconds, quiet laptop, the whole smoke run
WIN = sys.platform == "win32"
NO_WINDOW = 0x08000000 if WIN else 0          # CREATE_NO_WINDOW

# The router test modules (notes-50-step2: the one-process set, plus the rest of test_route*,
# test_lane*).
ROUTER_GLOBS = ["test_route*", "test_router_*", "test_lane*", "test_m2m", "test_pair*",
                "test_ribbons", "test_stacks", "test_smelter_array", "test_net_contract",
                "test_native", "test_compile_once", "test_direct_share", "test_burner_row",
                "test_routed", "test_carry", "test_hand*", "test_steiner*", "test_port_pairs",
                "test_stack*", "test_split_lanes", "test_bob_inserters", "test_circuit_stack",
                "test_template_frames", "test_state_leaks", "test_patch_ends",
                "test_sink_side", "test_driver_side", "test_drill_cells", "test_unitroute",
                "test_unit_hosts", "test_flowcut", "test_settings_words",
                # (review 12-07: modules that route and judge, which went red with the 5.0
                # branch while the suite was green: balancer nets, circuits on routed hands)
                "test_balance", "test_circuits", "test_inserter_moves"]

# Modules with a test that raced the router's wall-clock budgets (``GROUP_BUDGET``, gone with
# W10's group try; not measured again since). They start
# early beside at most QUIET_COMPANY other jobs, and nothing else starts until they finish:
# test_redgreen_dear_belts failed in 1 of 1 --full runs with 17 modules beside it, 1 of 4 with
# 2, 1 of 2 alone; it costs nothing measurable, so it stays.
QUIET = {"test_route_cost"}
QUIET_COMPANY = 2
# Tests that fail now and then wherever they run (marked in the output, still counted):
# test_redgreen_dear_belts gave [367, 299] against < 293.6 in 1 of 4 one-process runs and in a
# --full where it ran alone, under outside load on the laptop (2026-12-07).
FLAKY = {"tests.test_route_cost.RouteLayout.test_redgreen_dear_belts":
         "raced GROUP_BUDGET (gone in W10, not measured since); failed ~1 in 4 runs under load"}

# --full and --changed: a module over SPLIT seconds runs as chunks of about CHUNK seconds (a
# class, or a class's tests, each chunk paying its classes' set-up).
SPLIT = 20.0
CHUNK = 15.0
# a job's timeout is never under this (seconds): a table timed while a test was skipped (the
# picture viewer unavailable, 12-12: 5.7 s timed, about 60 s when it starts) cannot say what the
# test costs when it runs, and a job killed mid-start leaves its viewer's lock behind
MIN_TIMEOUT = 120.0
# the child writes what it has so far at most this often (seconds), and after every module
FLUSH_EVERY = 2.0
# smoke: the cheapest test of a module joins only if it costs at most this (set-up included)
MODULE_PICK = 1.0

# Engine paths (route_engines' engine names) -> the area of the router that lays them.
ENGINE_AREA = [("lane search", "lanesearch"), ("direct", "lanesearch"), ("steiner", "steiner"),
               ("m2m", "m2m"), ("ribbon", "ribbons"),
               ("seeded", "compile"), ("no search", "compile"), ("patch", "patch")]

# A changed file -> areas. "route" is every module that routes at all.
FILE_AREAS = {
    "fkcore/lanesearch.py": ["lanesearch"],
    "fkcore/lanephys.py": ["lanesearch"],
    "fkcore/lanes.py": ["lanesearch", "pairs", "judge"],
    "fkcore/steiner.py": ["steiner", "lanesearch"],
    "fkcore/maxflow.py": ["m2m"],
    "native/*": ["lanesearch", "steiner"],
    "fkcore/pairs.py": ["pairs"],
    "fkcore/lanejob.py": ["lanesearch", "pairs"],
    "fkcore/unitroute.py": ["route", "compile"],
    "fkcore/m2m.py": ["m2m"],
    "fkcore/ribbons.py": ["ribbons"],
    "fkcore/compiled.py": ["compile"],
    "fkcore/handopts.py": ["handopts"],
    "fkcore/arms.py": ["handopts", "lanesearch"],
    "fkcore/route.py": ["route"],
    "fkcore/routed.py": ["judge"],
    "fkcore/flowcut.py": ["judge"],
    "fkcore/throughput.py": ["judge"],
    "fkcore/connect.py": ["judge"],
    "fkcore/routestep.py": ["flow"],
    "fkcore/build.py": ["flow"],
    "fkcore/buildrun.py": ["flow"],
    "fkcore/design.py": ["flow"],
    "fkcore/rungs.py": ["flow"],
    "tools/hourglass.py": ["m2m"],
    "tools/route_engines.py": [], "tools/route_bench.py": [], "tools/shortfall.py": [],
    "tools/route_orders.py": ["compile"],
    "tools/route_done.py": [],
    "tools/router_tests.py": [], "tools/router_test_times.json": [],
}

# route.py's sections (its ``# -- title --`` lines) -> areas; lines before the first and in a
# section not named here map to "route". A change given by --files (no lines) is "route".
ROUTE_SECTIONS = [("the ground", "ground"), ("promotion", "promote"), ("trees", "steiner"),
                  ("one net on both lanes", "pairs"),
                  ("the judge", "judge"), ("patching", "patch")]

# An area's own unit tests, run whatever the table says they touch.
AREA_MODULES = {
    "lanesearch": ["test_lane_state", "test_lane_reroute", "test_lanephys", "test_native",
                   "test_route_cost", "test_handopts",
                   "test_sink_side", "test_driver_side", "test_drill_cells", "test_carry"],
    "steiner": ["test_native", "test_route_cost", "test_lane_state"],
    "pairs": ["test_lanes_pairs", "test_pair_leak", "test_pair_ports", "test_lanejob"],
    "m2m": ["test_m2m"],
    "ribbons": ["test_ribbons"],
    "compile": ["test_compile_once", "test_route_units", "test_unitroute", "test_unit_hosts",
                "test_route_orders"],
    "patch": ["test_route_guard", "test_router_keep", "test_route_keep_2074",
              "test_lane_growth_kinds", "test_lane_growth"],
    "handopts": ["test_handopts", "test_sink_side"],
    "ground": ["test_route_guard", "test_route_cost"],
    "promote": ["test_route_promote", "test_route_guard"],
    "judge": ["test_routed", "test_carry", "test_lanes_check", "test_lane_trace",
              "test_flowcut"],
    "flow": ["test_router_keep", "test_route_keep_2074", "test_lane_growth", "test_pair_leak",
             "test_net_contract", "test_direct_share", "test_burner_row", "test_settings_words"],
}


def all_modules():
    return sorted(f[:-3] for f in os.listdir(os.path.join(ROOT, "tests"))
                  if f.startswith("test_") and f.endswith(".py"))


def router_modules():
    return [n for n in all_modules() if any(fnmatch.fnmatch(n, g) for g in ROUTER_GLOBS)]


# -- the child: runs tests in this process, writes JSON ----------------------------------------
PASS = {"ok", "skip", "xfail"}


def _cls_of(test):
    return f"{type(test).__module__}.{type(test).__qualname__}"


def child(a):
    os.chdir(ROOT)
    sys.path.insert(0, ROOT)
    t_start = time.perf_counter()
    out = {"tests": {}, "classes": {}, "modules": {}, "loads": {}, "paths": {},
           "crash": None}
    rec = None
    hooks = None
    if a.paths:
        sys.path.insert(0, HERE)
        import route_engines
        rec = route_engines.Recorder()
        hooks = route_engines.hooked(rec)
        hooks.__enter__()

    state = {"last": time.perf_counter(), "cls": None, "t0": 0.0, "flushed": t_start}
    tests = out["tests"]

    class Result(unittest.TestResult):
        def startTest(self, test):
            now = time.perf_counter()
            c = _cls_of(test)
            if c != state["cls"]:
                out["classes"][c] = round(out["classes"].get(c, 0.0) + now - state["last"], 3)
                state["cls"] = c
            state["t0"] = now
            if rec is not None:
                rec.source = test.id()
            super().startTest(test)

        def stopTest(self, test):
            super().stopTest(test)
            now = time.perf_counter()
            tid = test.id()
            if tid in tests:
                tests[tid]["secs"] = round(now - state["t0"], 3)
            state["last"] = now
            if now - state["flushed"] > FLUSH_EVERY:     # a job killed at its timeout still
                state["flushed"] = now                   # says which tests it finished
                _flush(a.out, out, t_start)

        def _put(self, test, status, err=None):
            tid = test.id()
            row = tests.setdefault(tid, {"secs": 0.0, "status": status})
            if status not in PASS or row["status"] in PASS:
                row["status"] = status
            if err is not None:
                try:
                    text = self._exc_info_to_string(err, test)
                except Exception as e:                     # noqa: BLE001
                    text = repr(e)
                row["err"] = text[-1500:]

        def addSuccess(self, test):
            self._put(test, "ok")

        def addFailure(self, test, err):
            self._put(test, "fail", err)

        def addError(self, test, err):
            self._put(test, "error", err)

        def addSkip(self, test, reason):
            self._put(test, "skip")

        def addExpectedFailure(self, test, err):
            self._put(test, "xfail")

        def addUnexpectedSuccess(self, test):
            self._put(test, "unexpected")

        def addSubTest(self, test, sub, err):
            if err is not None:
                self._put(test, "fail" if issubclass(err[0], test.failureException)
                          else "error", err)

    loader = unittest.TestLoader()
    try:
        if a.tests:
            groups = collections.OrderedDict()
            for tid in a.tests:
                groups.setdefault(tid.split(".")[1], []).append(tid)
            plan = [(m, ids) for m, ids in groups.items()]
        else:
            plan = [(m, None) for m in a.modules]
        for mod, ids in plan:
            t0 = time.perf_counter()
            try:
                if ids:
                    # A test the table names may be gone since. The loader does not raise for
                    # a name it cannot find: it hands back a _FailedTest that fails when run.
                    # So the module is imported here (a module that does not import is the
                    # <load> error below), and a name that then does not load is "gone".
                    importlib.import_module("tests." + mod)
                    suite = unittest.TestSuite()
                    for tid in ids:
                        try:
                            one = loader.loadTestsFromName(tid)
                        except AttributeError:
                            one = None
                        if one is None or any(isinstance(t, unittest.loader._FailedTest)
                                              for t in _flat(one)):
                            out.setdefault("gone", []).append(tid)
                        else:
                            suite.addTest(one)
                else:
                    suite = loader.loadTestsFromName("tests." + mod)
                    if a.skip:
                        skip = set(a.skip)
                        suite = unittest.TestSuite(
                            t for t in _flat(suite) if t.id() not in skip)
            except Exception as e:                         # noqa: BLE001
                tests[f"tests.{mod}.<load>"] = {"secs": 0.0, "status": "error",
                                                "err": repr(e)[-1500:]}
                continue
            state["last"] = time.perf_counter()
            out["loads"][mod] = round(state["last"] - t0, 3)
            res = Result()
            suite.run(res)
            # class/module fixture errors come as _ErrorHolder ids
            for holder, err in res.errors + res.failures:
                if not isinstance(holder, unittest.TestCase) or holder.id() not in tests:
                    tests.setdefault(holder.id() if hasattr(holder, "id") else str(holder),
                                     {"secs": 0.0, "status": "error", "err": str(err)[-1500:]})
            out["modules"][mod] = round(time.perf_counter() - t0, 3)
            _flush(a.out, out, t_start)
    except BaseException as e:                             # noqa: BLE001
        out["crash"] = repr(e)
    finally:
        if hooks is not None:
            hooks.__exit__(None, None, None)
            for n in rec.nets:
                keys = out["paths"].setdefault(n["source"], [])
                for t in n["tried"]:
                    k = f"{t['engine']}:{t['outcome']}"
                    if k not in keys:
                        keys.append(k)
                k = f"laid by {n['engine']}" if n["outcome"] == "routed" else "net failed"
                if k not in keys:
                    keys.append(k)
        _flush(a.out, out, t_start)
    return 0


def _flat(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from _flat(t)
        else:
            yield t


def _flush(path, out, t_start):
    out["wall"] = round(time.perf_counter() - t_start, 3)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f)
    os.replace(tmp, path)


# -- running children --------------------------------------------------------------------------
class Job:
    def __init__(self, name, args, timeout, est):
        self.name, self.args, self.timeout, self.est = name, args, timeout, est
        self.proc = None
        self.t0 = 0.0
        self.secs = 0.0
        self.out = None
        self.log = None
        self.result = None
        self.how = "not started"
        self.quiet = name in QUIET


def _kill(proc):
    if proc is None or proc.poll() is not None:
        return
    if WIN:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=NO_WINDOW)
    else:
        proc.kill()
    try:
        proc.wait(10)
    except subprocess.TimeoutExpired:
        pass


def run_jobs(jobs, n, deadline, echo=print):
    """Run the jobs, n at a time, in the order given. Returns when all are done or at deadline."""
    work = tempfile.mkdtemp(prefix="fk-rt-")
    todo = list(jobs)
    running = []
    killed = False
    while todo or running:
        now = time.perf_counter()
        while todo and len(running) < n and not killed:
            if any(r.quiet for r in running) and len(running) > QUIET_COMPANY:
                break
            if todo[0].quiet and len(running) > QUIET_COMPANY:
                break
            j = todo.pop(0)
            stem = f"{len(todo)}-" + re.sub(r"[^\w.-]+", "_", j.name)
            j.out = os.path.join(work, stem + ".json")
            j.log = os.path.join(work, stem + ".log")
            logf = open(j.log, "w", encoding="utf-8", errors="replace")
            j.proc = subprocess.Popen(
                [sys.executable, os.path.abspath(__file__), "--child", "--out", j.out] + j.args,
                cwd=ROOT, stdin=subprocess.DEVNULL, stdout=logf, stderr=subprocess.STDOUT,
                creationflags=NO_WINDOW)
            logf.close()
            j.t0 = time.perf_counter()
            j.how = "running"
            running.append(j)
        for j in list(running):
            code = j.proc.poll()
            over = deadline is not None and now > deadline
            late = j.timeout is not None and now - j.t0 > j.timeout
            if code is None and not (over or late):
                continue
            if code is None:
                _kill(j.proc)
                j.how = "over budget" if over else f"timeout {j.timeout:.0f}s"
                killed = killed or over
            else:
                j.how = "done" if code == 0 else f"exit {code}"
            j.secs = time.perf_counter() - j.t0
            try:
                with open(j.out, encoding="utf-8") as f:
                    j.result = json.load(f)
            except (OSError, ValueError):
                j.result = None
            if j.result and j.result.get("crash"):
                j.how = "crash: " + j.result["crash"][:100]
            running.remove(j)
            echo(job_line(j))
        if deadline is not None and time.perf_counter() > deadline and todo:
            killed = True
            for j in todo:
                j.how = "not started (budget)"
            todo = []
        if running:
            time.sleep(0.1)
    return jobs, killed


def job_line(j):
    r = j.result or {}
    ts = r.get("tests", {})
    n = len(ts)
    bad = [t for t, v in ts.items() if v["status"] not in PASS]
    xf = sum(1 for v in ts.values() if v["status"] == "xfail")
    word = "ok" if not bad and j.how == "done" else ("FAIL" if bad else j.how.upper())
    extra = f", {xf} xfail" if xf else ""
    extra += f", {len(bad)} failed" if bad else ""
    if j.how not in ("done",) and not j.how.startswith("exit"):
        extra += f" ({j.how})"
    return f"  {j.name:<28} {word:<5} {n:>3} tests{extra:<22} {j.secs:6.1f}s (est {j.est:.1f})"


def statuses(jobs):
    st = {}
    for j in jobs:
        for t, v in ((j.result or {}).get("tests") or {}).items():
            st[t] = v["status"]
    return st


# -- the table ---------------------------------------------------------------------------------
def load_table():
    try:
        with open(TABLE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_table(table):
    with open(TABLE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(table, f, indent=1, sort_keys=True)
        f.write("\n")


def cost_of(table, ids):
    """Seconds to run these tests in one process: their seconds, their classes' set-up, their
    modules' import, start-up."""
    tests, classes = table["tests"], table["classes"]
    cls = {tests[t]["cls"] for t in ids if t in tests}
    mods = {tests[t]["module"] for t in ids if t in tests}
    return (table["startup"] + sum(tests[t]["secs"] for t in ids if t in tests)
            + sum(classes.get(c, 0.0) for c in cls)
            + sum(table["modules"].get(m, {}).get("load", 0.0) for m in mods))


def lpt(times, n):
    """Makespan of the jobs given longest first onto n workers."""
    loads = [0.0] * max(1, n)
    for t in sorted(times, reverse=True):
        i = loads.index(min(loads))
        loads[i] += t
    return max(loads) if times else 0.0


@functools.lru_cache(maxsize=None)
def file_tests(mod):
    """The test ids a module's file defines, read from the source without importing it: the
    classes at the top of the file, their ``test*`` methods and those of their bases in the
    same file. (A class with no base, a mixin, is not a test class.) An estimate's input, not
    the loader: what runs is what unittest loads."""
    try:
        with open(os.path.join(ROOT, "tests", mod + ".py"), encoding="utf-8") as f:
            tree = ast.parse(f.read())
    except (OSError, SyntaxError, ValueError):
        return frozenset()
    classes = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}

    def base_names(c):
        return [b.id if isinstance(b, ast.Name) else getattr(b, "attr", "") for b in c.bases]

    def methods(c, seen=()):
        out = {n.name for n in c.body
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
               and n.name.startswith("test")}
        for b in base_names(c):
            if b in classes and b not in seen:
                out |= methods(classes[b], seen + (c.name,))
        return out

    def is_case(c, seen=()):
        return any(b == "TestCase" or (b in classes and b not in seen
                                       and is_case(classes[b], seen + (c.name,)))
                   for b in base_names(c))

    return frozenset(f"tests.{mod}.{c.name}.{m}" for c in classes.values() if is_case(c)
                     for m in methods(c))


def untimed(table, mod):
    """The tests the module's file defines that the table has no seconds for."""
    return sorted(t for t in file_tests(mod) if t not in table["tests"])


def untimed_secs(table, mod):
    """Seconds for a module's untimed tests: its mean seconds a test (set-up in), each. 0 for a
    module the table does not know: that one is 30 s whole already."""
    row = table["modules"].get(mod)
    if not row:
        return 0.0
    return len(untimed(table, mod)) * row["secs"] / max(1, row.get("tests", 1))


def module_secs(table, mod, parallel=True):
    t = table["modules"].get(mod, {}).get("secs", 30.0) + untimed_secs(table, mod)
    return t * (table.get("parallel_slowdown", 1.0) if parallel else 1.0) + table["startup"]


def est_full(table, mods, n):
    """The one-process seconds packed onto n workers, scaled by what the timed --full took
    against that packing (``full_factor``), plus the quiet modules run nearly alone."""
    quiet = sum(module_secs(table, m, parallel=False) for m in mods if m in QUIET)
    times = []
    for m in mods:
        if m in QUIET:
            continue
        parts = chunks(table, m)
        times += chunk_costs(table, m, parts) if parts else \
            [module_secs(table, m, parallel=False)]
    raw = lpt(times, n)
    return raw * table.get("full_factor", table.get("parallel_slowdown", 1.0)) + quiet


def est_one(table, mods):
    return table["startup"] + sum(table["modules"].get(m, {}).get("secs", 30.0)
                                  + untimed_secs(table, m) for m in mods)


def pick_smoke(table, target=SMOKE_TARGET, echo=print):
    tests = table["tests"]
    ok = {t: v for t, v in tests.items()
          if v["status"] in PASS and not t.endswith(">") and "(" not in t}
    universe = set()
    for v in ok.values():
        universe |= set(v.get("paths", []))
    chosen, have = [], set()
    budget = target * 0.5          # a fresh process runs the set ~1.5x its warm one-process time

    def add_cost(t):
        return cost_of(table, chosen + [t]) - cost_of(table, chosen)

    while True:
        best, score = None, 0.0
        for t, v in ok.items():
            if t in chosen:
                continue
            new = set(v.get("paths", [])) - have
            if not new:
                continue
            c = add_cost(t)
            if cost_of(table, chosen) + c > budget:
                continue
            s = len(new) / max(c, 0.02)
            if s > score:
                best, score = t, s
        if best is None:
            break
        chosen.append(best)
        have |= set(ok[best].get("paths", []))
    for mod in sorted({v["module"] for v in ok.values()}):
        if any(tests[t]["module"] == mod for t in chosen):
            continue
        cands = sorted((add_cost(t), t) for t, v in ok.items() if v["module"] == mod)
        if cands and cands[0][0] <= MODULE_PICK and \
                cost_of(table, chosen) + cands[0][0] <= budget:
            chosen.append(cands[0][1])
    missed = sorted(universe - have)
    return chosen, missed


# -- changed -------------------------------------------------------------------------------------
def changed_files(base):
    def git(*args):
        p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                           creationflags=NO_WINDOW)
        return [ln.strip() for ln in p.stdout.splitlines() if ln.strip()] if p.returncode == 0 \
            else []
    files = git("diff", "--name-only", f"{base}...HEAD") + git("diff", "--name-only", "HEAD")
    files += git("ls-files", "--others", "--exclude-standard", "fkcore", "tests", "tools",
                 "native")
    return list(dict.fromkeys(f.replace("\\", "/") for f in files))


def changed_lines(base, path):
    """Line numbers (in the working tree, near enough) that changed in path against base."""
    lines = set()
    for rng in (f"{base}...HEAD", "HEAD"):
        p = subprocess.run(["git", "diff", "-U0", rng, "--", path], cwd=ROOT,
                           capture_output=True, text=True, creationflags=NO_WINDOW)
        for m in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", p.stdout, re.M):
            start, n = int(m.group(1)), int(m.group(2) or 1)
            lines |= set(range(start, start + max(n, 1)))
    return lines


def route_areas(lines):
    """route.py's changed lines -> {area: section titles}."""
    try:
        with open(os.path.join(ROOT, "fkcore", "route.py"), encoding="utf-8") as f:
            text = f.read().splitlines()
    except OSError:
        return {"route": ["?"]}
    heads = [(i + 1, ln[5:].rstrip("- ").strip()) for i, ln in enumerate(text)
             if ln.startswith("# -- ")]
    out = collections.defaultdict(list)
    for ln in sorted(lines) or [0]:
        title = "top"
        for at, t in heads:
            if at <= ln:
                title = t
        area = next((a for key, a in ROUTE_SECTIONS if title.startswith(key)), "route") \
            if lines else "route"
        if title not in out[area]:
            out[area].append(title)
    return out


def area_modules(table, area, mods):
    if area == "route":
        return [m for m in mods if table["modules"].get(m, {}).get("routes")]
    have = set()
    for t, v in table["tests"].items():
        for p in v.get("paths", []):
            name = p.split(":")[0].replace("laid by ", "")
            if any(name.startswith(e) and a == area for e, a in ENGINE_AREA) \
                    and not p.endswith(":n/a"):
                have.add(v["module"])
    have |= set(AREA_MODULES.get(area, []))
    return [m for m in mods if m in have]


def map_changed(table, files, mods, base=None):
    """files -> ({module: why}, notes)"""
    picked, notes = collections.OrderedDict(), []
    for f in files:
        name = os.path.basename(f)
        if f.startswith("tests/") and name[:-3] in mods:
            picked.setdefault(name[:-3], f)
            continue
        if f == "fkcore/route.py":
            per = route_areas(changed_lines(base, f) if base else set())
            for ar, titles in per.items():
                for m in area_modules(table, ar, mods):
                    picked.setdefault(m, f"{f} ({ar}: {', '.join(titles)[:60]})")
            continue
        areas = None
        for pat, ar in FILE_AREAS.items():
            if fnmatch.fnmatch(f, pat):
                areas = ar
                break
        if areas is None and f.startswith("fkcore/") and f.endswith(".py"):
            name = name[:-3]
            pat = re.compile(rf"\bfkcore\.{name}\b|from fkcore import [^\n]*\b{name}\b|"
                             rf"from fkcore\.{name} import")
            hit = []
            for m in mods:
                with open(os.path.join(ROOT, "tests", m + ".py"), encoding="utf-8") as fh:
                    if pat.search(fh.read()):
                        hit.append(m)
            for m in hit:
                picked.setdefault(m, f"{f} (imported)")
            notes.append(f"{f}: not in the table; {len(hit)} router modules import it"
                         + ("" if hit else " (try --full if it matters to routing)"))
            continue
        if areas is None:
            continue
        for ar in areas:
            for m in area_modules(table, ar, mods):
                picked.setdefault(m, f"{f} ({ar})")
    return picked, notes


# -- busy ----------------------------------------------------------------------------------------
# one folder per machine user, whatever TEMP a session sets
LOCKS = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.cache"),
                     "fk-router-tests")


def _alive(pid):
    if WIN:
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259          # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def others():
    out = []
    try:
        names = os.listdir(LOCKS)
    except OSError:
        return out
    for n in names:
        p = os.path.join(LOCKS, n)
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        if d.get("pid") == os.getpid():
            continue
        if _alive(int(d.get("pid", 0))):
            out.append(d)
        else:
            try:
                os.remove(p)
            except OSError:
                pass
    return out


def busy_text(d):
    mins = (time.time() - d["start"]) / 60
    return f"router_tests --{d['mode']} (pid {d['pid']}, {d['cwd']}) running for {mins:.1f} min"


class Registered:
    def __init__(self, mode):
        self.mode = mode
        self.path = os.path.join(LOCKS, f"{os.getpid()}.json")

    def __enter__(self):
        os.makedirs(LOCKS, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "mode": self.mode, "start": time.time(),
                       "cwd": ROOT}, f)
        return self

    def __exit__(self, *exc):
        try:
            os.remove(self.path)
        except OSError:
            pass


def wait_turn(how, echo=print):
    seen = None
    t0 = time.time()
    while True:
        busy = others()
        if not busy:
            if seen:
                echo(f"busy run finished; waited {time.time() - t0:.0f}s")
            return True
        text = "; ".join(busy_text(d) for d in busy)
        if how == "go":
            echo(f"note: {text}; running anyway (--if-busy go)")
            return True
        if how == "exit":
            echo(f"busy: {text}. Exiting (--if-busy exit).")
            return False
        if text.split(" running")[0] != (seen or "").split(" running")[0]:
            echo(f"busy: {text}. Waiting (--if-busy wait); --if-busy exit or go to change that.")
            seen = text
        time.sleep(5)


# -- modes ---------------------------------------------------------------------------------------
def chunks(table, mod):
    """A module's tests in about CHUNK-second groups: whole classes where a class fits, else
    its tests; packed longest first. [] when the module runs whole."""
    if table["modules"].get(mod, {}).get("secs", 0.0) <= SPLIT:
        return []
    order = [t for t, v in table["tests"].items() if v["module"] == mod and "(" not in t]
    by_cls = collections.OrderedDict()
    for t in order:
        by_cls.setdefault(table["tests"][t]["cls"], []).append(t)
    units = []
    for c, ids in by_cls.items():
        whole = cost_of(table, ids) - table["startup"]
        # a class that is mostly set-up stays whole: each chunk of it would pay the set-up
        # again (test_route's Spm10Test: 39 s of set-up, 0.2 s of tests)
        if whole <= CHUNK or 2 * table["classes"].get(c, 0.0) > whole:
            units.append((whole, ids))
        else:
            units += [(cost_of(table, [t]) - table["startup"], [t]) for t in ids]
    total = sum(u[0] for u in units)
    k = max(2, min(len(units), int(-(-total // CHUNK))))
    bins = [[0.0, []] for _ in range(k)]
    for cost, ids in sorted(units, key=lambda u: -u[0]):
        b = min(bins, key=lambda b: b[0])
        b[0] += cost
        b[1] += ids
    bins = [b for b in bins if b[1]]
    while len(bins) > 2:                 # a chunk of a few seconds is not worth its process
        bins.sort(key=lambda b: b[0])
        if bins[0][0] >= CHUNK / 3:
            break
        bins[1][0] += bins[0][0]
        bins[1][1] += bins[0][1]
        bins.pop(0)
    rank = {t: i for i, t in enumerate(order)}
    parts = [sorted(b[1], key=rank.get) for b in bins if b[1]]
    parts.sort(key=lambda ids: -cost_of(table, ids))
    return parts


def chunk_costs(table, mod, parts):
    """One-process seconds of each chunk. The last one is run as the module less the others,
    so the module's untimed tests are its."""
    costs = [cost_of(table, ids) for ids in parts]
    if costs:
        costs[-1] += untimed_secs(table, mod)
    return costs


def module_jobs(table, mods, slack=3.0):
    jobs = []
    for m in mods:
        parts = chunks(table, m)
        if not parts:
            e = module_secs(table, m)
            jobs.append(Job(m, ["--modules", m], timeout=max(slack * e + 10, MIN_TIMEOUT),
                            est=e))
            continue
        costs = chunk_costs(table, m, parts)
        for i, ids in enumerate(parts, 1):
            e = costs[i - 1] * table.get("parallel_slowdown", 1.0)
            if i < len(parts):
                args = ["--tests", *ids]
            else:                     # the last chunk: the module less the other chunks' tests,
                other = [t for p in parts[:-1] for t in p]       # so a new test still runs
                args = ["--modules", m, "--skip", *other]
            jobs.append(Job(f"{m}[{i}/{len(parts)}]", args,
                            timeout=max(slack * e + 10, MIN_TIMEOUT), est=e))
            jobs[-1].quiet = m in QUIET
    jobs.sort(key=lambda j: -j.est)
    quiet = [j for j in jobs if j.quiet]
    rest = [j for j in jobs if not j.quiet]
    return rest[:QUIET_COMPANY] + quiet + rest[QUIET_COMPANY:]


def summary(jobs, wall, est, killed, echo=print, table=None, compare=True):
    st = statuses(jobs)
    n = len(st)
    bad = sorted(t for t, s in st.items() if s not in PASS)
    xf = sum(1 for s in st.values() if s == "xfail")
    unfinished = [j.name for j in jobs if j.how not in ("done",) and not j.how.startswith("exit")]
    echo(f"total: {n} tests, {n - len(bad)} passed ({xf} expected failures), {len(bad)} failed;"
         f" {len(jobs) - len(unfinished)}/{len(jobs)} jobs finished; {wall:.1f}s (est {est:.1f})")
    for t in bad[:30]:
        echo(f"  FAILED {t}: {st[t]}" + (f" (known flaky: {FLAKY[t]})" if t in FLAKY else ""))
    if len(bad) > 30:
        echo(f"  ... {len(bad) - 30} more")
    for j in jobs:
        if j.name in unfinished:
            echo(f"  NOT FINISHED {j.name}: {j.how}")
    gone = sorted({t for j in jobs for t in (j.result or {}).get("gone", [])})
    if gone:
        echo(f"  note: {len(gone)} tests the table names are gone (left out; --time or"
             f" --retime {' '.join(sorted({t.split('.')[1] for t in gone}))} drops them):")
        for t in gone[:30]:
            echo(f"    gone {t}")
    if compare and table:
        ref = {t: v["status"] for t, v in table["tests"].items()}
        diff = [t for t in st if t in ref and (st[t] in PASS) != (ref[t] in PASS)]
        if diff:
            echo(f"  differs from the timed one-process run ({table.get('timed_at', '?')}):")
            for t in sorted(diff):
                echo(f"    {t}: {ref[t]} then, {st[t]} now")
    shown = set()
    for j in jobs:
        for t, v in ((j.result or {}).get("tests") or {}).items():
            if v["status"] not in PASS and v.get("err") and t not in shown:
                shown.add(t)
                tail = v["err"].strip().splitlines()[-1][:160]
                echo(f"  {t}: {tail}")
    if killed:
        return 3
    if bad or unfinished:
        return 1
    return 0


def plan_for(mode, table, mods, a):
    """(jobs, est, what) for a mode."""
    n = a.jobs
    if mode == "smoke":
        ids = table["smoke"]
        e = table.get("smoke_secs") or cost_of(table, ids)
        return [Job("smoke", ["--tests", *ids], timeout=None, est=e)], \
            e, f"{len(ids)} tests from {len({i.split('.')[1] for i in ids})} modules"
    if mode == "one":
        e = est_one(table, mods)
        return [Job("one-process", ["--modules", *mods], timeout=None, est=e)], e, \
            f"{len(mods)} modules, {table['count']} tests, one process"
    if mode == "full":
        return module_jobs(table, mods), est_full(table, mods, n), \
            f"{len(mods)} modules over {n} processes"
    if mode == "changed":
        files = a.files if a.files else changed_files(a.base)
        picked, notes = map_changed(table, files, mods, None if a.files else a.base)
        jobs = module_jobs(table, list(picked))
        rest = [t for t in table["smoke"] if t.split(".")[1] not in picked]
        est = est_full(table, list(picked), n)
        if rest:
            e = cost_of(table, rest)
            jobs.append(Job("smoke (rest)", ["--tests", *rest], timeout=3 * e + 10, est=e))
            est = max(est, e)
        what = [f"{len(files)} changed files -> {len(picked)} modules"
                + (f" + {len(rest)} smoke tests" if rest else "")]
        what += [f"  {f}" for f in files[:20]] + (["  ..."] if len(files) > 20 else [])
        what += [f"  {m}: {why}" for m, why in picked.items()]
        what += [f"  note: {x}" for x in notes]
        return jobs, est, "\n".join(what)
    raise ValueError(mode)


def run_mode(mode, table, mods, a, echo=print):
    jobs, est, what = plan_for(mode, table, mods, a)
    echo(f"router_tests --{mode if mode != 'one' else 'one-process'}: {what}")
    budget = a.budget
    echo(f"estimate {est:.1f}s" + (f", budget {budget:.0f}s" if budget else ", no budget")
         + f" (table {table.get('timed_at', '?')})")
    if mode == "smoke":
        echo("  " + " ".join(i.replace("tests.", "") for i in table["smoke"]))
    if budget and est > budget:
        fits = []
        for m in ("smoke", "changed", "full", "one"):
            if m == mode:
                continue
            try:
                _j, e, _w = plan_for(m, table, mods, a)
            except Exception:                              # noqa: BLE001
                continue
            if e <= budget:
                fits.append(f"--{m if m != 'one' else 'one-process'} ({e:.0f}s)")
        echo(f"refused: estimate {est:.0f}s is over the budget {budget:.0f}s. "
             + ("Fits: " + ", ".join(fits) if fits else "No mode fits."))
        return 2
    if a.plan:
        return 0
    heavy = mode in ("full", "one")
    busy = others()
    if busy and not heavy:
        echo("note: " + "; ".join(busy_text(d) for d in busy) + " (times will be longer)")
    if heavy and not wait_turn(a.if_busy, echo):
        return 4
    with Registered(mode if mode != "one" else "one-process"):
        t0 = time.perf_counter()
        deadline = t0 + budget if budget else None
        jobs, killed = run_jobs(jobs, a.jobs if mode in ("full", "changed") else 1, deadline,
                                echo=echo if len(jobs) > 1 else (lambda s: None))
        wall = time.perf_counter() - t0
    if len(jobs) == 1:
        j = jobs[0]
        mods_secs = (j.result or {}).get("modules", {})
        if mode == "one":
            for m in mods:
                ts = {t: v for t, v in ((j.result or {}).get("tests") or {}).items()
                      if t.split(".")[1] == m}
                bad = sum(1 for v in ts.values() if v["status"] not in PASS)
                if m in mods_secs:
                    echo(f"  {m:<28} {'ok' if not bad else 'FAIL':<5} {len(ts):>3} tests"
                         f"{(', %d failed' % bad) if bad else '':<12} {mods_secs[m]:6.1f}s")
    return summary(jobs, wall, est, killed, echo=echo, table=table)


def table_rows(r):
    """The table's test and module rows from a child's result (run with ``--paths``)."""
    tests = {}
    for t, v in r["tests"].items():
        parts = t.split(".")
        tests[t] = {"secs": v["secs"], "status": v["status"], "module": parts[1],
                    "cls": ".".join(parts[:-1]) if len(parts) > 3 else ".".join(parts),
                    "paths": sorted(r["paths"].get(t, []))}
    modules = {}
    for m, s in r["modules"].items():
        mt = [v for v in tests.values() if v["module"] == m]
        modules[m] = {"secs": s, "tests": len(mt), "load": r["loads"].get(m, 0.0),
                      "routes": any(v["paths"] for v in mt)}
    return tests, modules


def do_retime(a, mods, table, echo=print):
    """Re-time the named modules, a process each and one at a time (the table's seconds are
    one-process seconds), and put their rows in the table in place of the old ones. The smoke
    set loses the tests that are gone and is otherwise as it was; the calibration stays."""
    unknown = [m for m in a.retime if m not in mods]
    if unknown:
        echo(f"not router test modules: {' '.join(unknown)}")
        return 1
    busy = others()
    if busy:
        echo("note: " + "; ".join(busy_text(d) for d in busy) + " (times will be longer)")
    jobs = [Job(m, ["--paths", "--modules", m], timeout=None,
                est=module_secs(table, m, parallel=False)) for m in a.retime]
    t0 = time.perf_counter()
    jobs, killed = run_jobs(jobs, 1, t0 + a.budget if a.budget else None, echo=echo)
    done = []
    for j in jobs:
        m = j.name
        r = j.result or {}
        if j.how != "done" or m not in r.get("modules", {}):
            echo(f"  {m}: not re-timed ({j.how}); its rows stay as they were")
            continue
        tests, modules = table_rows(r)
        old = {t for t, v in table["tests"].items() if v["module"] == m}
        for t in old:
            del table["tests"][t]
        for c in [c for c in table["classes"] if c.startswith(f"tests.{m}.")]:
            del table["classes"][c]
        table["tests"].update(tests)
        table["classes"].update(r["classes"])
        was = table["modules"].get(m, {}).get("secs")
        table["modules"][m] = modules[m]
        table.setdefault("retimed", {})[m] = time.strftime("%Y-%m-%d %H:%M")
        gone = sorted(old - set(tests))
        bad = sum(1 for v in tests.values() if v["status"] not in PASS)
        echo(f"  {m}: {len(tests)} tests ({len(set(tests) - old)} new, {len(gone)} gone"
             + (f", {bad} failing" if bad else "") + f"), {modules[m]['secs']:.1f}s"
             + (f" (was {was:.1f}s)" if was is not None else " (not in the table before)"))
        done.append(m)
    if done:
        for key in ("smoke", "full_differs"):
            table[key] = [t for t in table.get(key, [])
                          if t.split(".")[1] not in done or t in table["tests"]]
        table["count"] = len(table["tests"])
        write_table(table)
        echo(f"wrote {TABLE}: {len(done)} modules re-timed, {table['count']} tests")
    return 3 if killed else (0 if len(done) == len(jobs) else 1)


def do_time(a, mods, echo=print):
    """Re-time every router test in one process (with the engine hooks), then --full once."""
    if not wait_turn(a.if_busy, echo):
        return 4
    with Registered("time"):
        echo(f"timing {len(mods)} modules in one process (with route_engines' hooks)...")
        t_py = time.perf_counter()
        subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.');"
                        " import fkcore.route, unittest"], cwd=ROOT, creationflags=NO_WINDOW)
        startup = time.perf_counter() - t_py
        job = Job("time", ["--paths", "--modules", *mods], timeout=None, est=0)
        run_jobs([job], 1, None, echo=lambda s: None)
        r = job.result or {}
        if not r.get("tests"):
            echo(f"timing run failed: {job.how}; log {job.log}")
            return 1
        tests, modules = table_rows(r)
        table = {"timed_at": time.strftime("%Y-%m-%d %H:%M"), "count": len(tests),
                 "startup": round(startup, 2), "one_process_secs": round(job.secs, 1),
                 "parallel_slowdown": 2.0, "jobs": a.jobs,
                 "modules": modules, "classes": r["classes"], "tests": tests, "smoke": []}
        table["smoke"], missed = pick_smoke(table, echo=echo)
        table["smoke_missed"] = missed
        sm = Job("smoke", ["--tests", *table["smoke"]], timeout=None, est=0)
        t0 = time.perf_counter()
        run_jobs([sm], 1, None, echo=lambda s: None)
        table["smoke_secs"] = round(time.perf_counter() - t0, 1)     # cold, as it is run
        echo(f"one process: {len(tests)} tests, {job.secs:.1f}s; python start {startup:.2f}s")
        write_table(table)              # kept if the calibration below fails
    return calibrate(a, mods, table, echo, missed)


def do_time_all(a, mods, echo=print):
    """``--all --time``: every test module timed as ``--full`` runs it, a process per module and
    ``--jobs`` at once (the slowest first, by the last table where there is one), so a module's
    seconds already hold what running beside the others costs (``parallel_slowdown`` 1). No
    engine hooks and no smoke set: those are the router table's."""
    if not wait_turn(a.if_busy, echo):
        return 4
    old = load_table() or {"modules": {}}
    order = sorted(mods, key=lambda m: -old["modules"].get(m, {}).get("secs", 1e9))
    with Registered("time"):
        echo(f"timing {len(mods)} modules, a process each, {a.jobs} at once...")
        t_py = time.perf_counter()
        subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.');"
                        " import fkcore.route, unittest"], cwd=ROOT, creationflags=NO_WINDOW)
        startup = time.perf_counter() - t_py
        jobs = [Job(m, ["--modules", m], timeout=1800, est=0) for m in order]
        t0 = time.perf_counter()
        jobs, _k = run_jobs(jobs, a.jobs, None, echo=lambda s: None)
        wall = time.perf_counter() - t0
    table = {"timed_at": time.strftime("%Y-%m-%d %H:%M"), "startup": round(startup, 2),
             "parallel_slowdown": 1.0, "full_factor": 1.0, "jobs": a.jobs, "modules": {},
             "classes": {}, "tests": {}, "smoke": [], "timed_parallel": True}
    for j in jobs:
        r = j.result or {}
        if j.how != "done" or not r.get("modules"):
            echo(f"  {j.name}: not timed ({j.how}); log {j.log}")
            continue
        tests, modules = table_rows(dict(r, paths=r.get("paths") or {}))
        table["tests"].update(tests)
        table["classes"].update(r["classes"])
        table["modules"].update(modules)
    table["count"] = len(table["tests"])
    table["one_process_secs"] = round(sum(v["secs"] for v in table["modules"].values()), 1)
    table["full_secs"], table["full_jobs"] = round(wall, 1), a.jobs
    base = est_full(table, mods, a.jobs)
    write_table(table)
    bad = sorted(t for t, v in table["tests"].items() if v["status"] not in PASS)
    echo(f"{table['count']} tests in {len(table['modules'])} modules, {wall:.1f}s with {a.jobs}"
         f" jobs, a module each; --all --full packs them (chunks, slowest first) into an "
         f"estimated {base:.0f}s")
    for t in bad:
        echo(f"  failed: {t}")
    slowest(table, echo)
    echo(f"wrote {TABLE}")
    return 0


def calibrate(a, mods, table=None, echo=print, missed=None):
    """Run --full once against the table: how much slower a module runs beside the others
    (``parallel_slowdown``, for timeouts) and what the run took against its packing
    (``full_factor``, for estimates); and which tests' pass/fail differs from one process."""
    table = table or load_table()
    tests = table["tests"]
    with Registered("time"):
        echo(f"calibrating --full with {a.jobs} jobs...")
        table["parallel_slowdown"] = table.get("parallel_slowdown", 2.0)
        jobs = module_jobs(table, mods, slack=6.0)
        t0 = time.perf_counter()
        jobs, _k = run_jobs(jobs, a.jobs, None, echo=lambda s: None)
        wall = time.perf_counter() - t0
        ratios = sorted((j.secs - table["startup"]) / table["modules"][j.name]["secs"]
                        for j in jobs if j.how == "done" and j.name in table["modules"]
                        and table["modules"][j.name]["secs"] > 2.0)
        slow = ratios[len(ratios) // 2] if ratios else 1.0
        table["parallel_slowdown"] = round(max(1.0, slow), 2)
        table["full_secs"] = round(wall, 1)
        table["full_jobs"] = a.jobs
        table["full_factor"] = 1.0
        base = est_full(table, mods, a.jobs)
        table["full_factor"] = round(max(1.0, wall / base), 2) if base else 1.0
        st = statuses(jobs)
        diff = [t for t in st if t in tests and (st[t] in PASS) != (tests[t]["status"] in PASS)]
        table["full_differs"] = sorted(diff)
        write_table(table)
    echo(f"--full: {wall:.1f}s with {a.jobs} jobs; a module runs {table['parallel_slowdown']}x"
         f" its one-process time beside the others; {len(diff)} tests differ from one process")
    for t in diff:
        echo(f"  differs: {t}")
    if missed is not None:
        echo(f"smoke: {len(table['smoke'])} tests, {table.get('smoke_secs')}s cold;"
             f" paths not covered: {len(missed)}")
        for m in missed:
            echo(f"  not in smoke: {m}")
        slowest(table, echo)
    echo(f"wrote {TABLE}")
    return 0


def slowest(table, echo=print, k=15):
    rows = sorted(table["tests"].items(), key=lambda kv: -kv[1]["secs"])[:k]
    echo(f"slowest {k} tests:")
    for t, v in rows:
        echo(f"  {v['secs']:6.1f}s  {t.replace('tests.', '')}  [{v['status']}]")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--smoke", action="store_true")
    g.add_argument("--changed", action="store_true")
    g.add_argument("--full", action="store_true")
    g.add_argument("--one-process", action="store_true")
    g.add_argument("--time", action="store_true")
    g.add_argument("--retime", nargs="+", metavar="MODULE",
                   help="re-time these modules (test_route ...) into the table")
    g.add_argument("--calibrate", action="store_true",
                   help="re-run only --time's --full calibration against the table")
    g.add_argument("--slowest", action="store_true", help="print the table's slowest tests")
    g.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--all", action="store_true",
                    help="every test module, not only the router's (its own table, "
                         "tools/test_times.json): --full, --time, --retime, --plan, --slowest")
    ap.add_argument("--budget", type=float, default=None, help="seconds")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 4) - 2))
    ap.add_argument("--base", default="main")
    ap.add_argument("--files", nargs="+", help="--changed: these files instead of git's")
    ap.add_argument("--if-busy", choices=("wait", "exit", "go"), default="wait")
    ap.add_argument("--plan", action="store_true", help="print the estimate; run nothing")
    ap.add_argument("--out", help=argparse.SUPPRESS)
    ap.add_argument("--modules", nargs="*", default=[], help=argparse.SUPPRESS)
    ap.add_argument("--tests", nargs="*", default=[], help=argparse.SUPPRESS)
    ap.add_argument("--paths", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--skip", nargs="*", default=[], help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.child:
        return child(a)
    sys.stdout.reconfigure(line_buffering=True)
    mods = router_modules()
    if a.all:
        if a.smoke or a.changed or a.calibrate:
            print("--all runs with --full, --time, --retime, --one-process, --plan or --slowest;"
                  " --smoke and --changed are the router modules' (no --all)")
            return 2
        global TABLE
        TABLE = ALL_TABLE
        mods = all_modules()
        if a.time:
            return do_time_all(a, mods)
    if a.time:
        return do_time(a, mods)
    table = load_table()
    if table is None:
        print(f"no timing table at {TABLE}: run --time first")
        return 1
    if a.calibrate:
        if not wait_turn(a.if_busy):
            return 4
        return calibrate(a, mods, table)
    if a.retime:
        return do_retime(a, mods, table)
    new = [m for m in mods if m not in table["modules"]]
    if new:
        print(f"note: {len(new)} modules not in the table (est 30s each): {' '.join(new)}")
    late = {m: len(untimed(table, m)) for m in mods if m in table["modules"]}
    late = {m: k for m, k in late.items() if k}
    if late:
        print(f"note: {sum(late.values())} tests in {len(late)} modules have no seconds in the"
              " table (est at their module's mean): "
              + " ".join(f"{m}+{k}" for m, k in sorted(late.items())))
    if a.slowest:
        slowest(table)
        return 0
    mode = "smoke" if a.smoke else "changed" if a.changed else "full" if a.full else \
        "one" if a.one_process else None
    if mode is None:
        ap.print_help()
        return 0
    return run_mode(mode, table, mods, a)


if __name__ == "__main__":
    sys.exit(main())
