"""route_engines: which router engine laid each net, over a fixed set of builds (5.0 step 0).

    python tools/route_engines.py [SOURCE ...] [--nets] [--short] [--json PATH] [--report-only]
    python tools/route_engines.py --diff A.json B.json

A SOURCE is ``examples`` (every agent/docs/examples/*.fk, built on paper as
tests/test_examples_docs.py builds it), ``example:NAME`` (one of them), a test module
(``tests.test_route`` or ``test_route``, run with unittest, every test's builds counted), or a
``.fk`` file (built on paper in a scratch copy of its folder, plot 200x200). With none: the
examples and ``DEFAULT_MODULES``: the set PLAN-ROUTER section 1 counted, and line11.fk.

How it counts: the router's engine entry points are wrapped from outside (fkcore is not edited):
the tile-state tree (``_tree_job``, forward or reverse), the tile-state hub (``_hub_search``), the
lane search on plain nets (``_lane_job``, was ``_lane_hub``), direct hands (``_direct_plan``), the straight belt
(``_straight``, retired in 5.0 step 1), the pair lane search (``pairs.route_lanes``), ``m2m.route``, ``ribbons.route``,
a seed (``_route_seeded``) and a patch (``_patch_net``). Each call is an event: routed, failed
(it searched and found nothing, with its reason) or not applicable (the net is not its shape,
with the reason). A net's tries are grouped by the outermost ``_route_one`` (or a ribbon, seed or
patch call) and each ``route_layout`` call is one build; for every net a build routed, the engine
that laid it is the one whose result the last successful try returned ("direct+X" when direct
hands took part of it and X the rest). A routed net with no try at all came from the compile
store, a twin, a held net file or a pass-through, and says so.

Prints per engine: nets routed, nets searched and failed (by reason), nets not applicable (by
reason); then the nets per final engine. ``--nets`` adds a line per net. ``--json`` writes it all
(one record per (source, build, net)) for ``--diff``, which lists the nets whose engine or
outcome changed between two runs, and the counts that moved. ``--short`` judges every build too
(``tools/shortfall.py``: each net the judge reports short or too-thin, design- or router-bound)
and puts that in the JSON, where ``--diff`` lists the shortfalls whose verdict changed.

Carriers: every build's router-laid entities are counted from its layout by kind (belts,
underground ends, splitters, inserters, pipes) and written per build in the JSON (version 2).
``--carriers BASE.json`` (and ``--diff`` of two runs that have them) prints each example against
the baseline: the target is belts + underground ends + splitters at or below it; inserters are
printed apart, beside what the example is short of on each side (the rate a rise bought).

Exit status: 1 when a source raised, a build did not exit 0, a test module had failures or
errors, or the judge could not read a build; else 0. ``--report-only`` always exits 0. A failed
net is reported, not counted: the tests make some fail on purpose.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

#: the test modules PLAN-ROUTER section 1's tally ran (with the examples), and the step-0 bench's
#: .fk files that build on paper as they stand (tests/data/mall-shared.fk stops at elaborate:
#: "no netlist")
DEFAULT_MODULES = ["tests.test_route", "tests.test_route_units", "tests.test_stacks",
                   "tests.test_smelter_array", "tests/data/line11.fk"]


def _norm(why):
    """A reason with its numbers and tiles folded, so like failures count together."""
    why = re.sub(r"-?\d+(\.\d+)?", "N", str(why or ""))
    return why[:110]


class Recorder:
    """The engine events of every build, grouped by try and by net."""

    def __init__(self):
        self.source = "?"
        self.builds = collections.Counter()   # source -> builds seen
        self.nets = []                        # one dict per (source, build, net)
        self.depth = 0                        # route_layout nesting
        self.window = None                    # the records of the build in progress
        self.stack = []                       # open tries (records)
        self.wall = collections.Counter()     # source -> seconds
        self.short = False                    # --short: judge each build's shortfalls
        self.falls = []                       # one dict per judged build: its shortfall rows
        self.judge_secs = 0.0
        self.carriers = []                    # one dict per build: what the router laid, by kind

    # -- records --------------------------------------------------------------------------------
    def event(self, net, engine, outcome, why=""):
        if self.window is None:
            return
        ev = {"net": net, "engine": engine, "outcome": outcome, "why": str(why or "")}
        if self.stack:
            self.stack[-1]["events"].append(ev)
        else:
            self.window.append({"kind": "loose", "net": net, "events": [ev], "ok": None,
                                "label": engine, "secs": 0.0})

    def open(self, net, kind):
        rec = {"kind": kind, "net": net, "events": [], "ok": None, "secs": time.perf_counter()}
        self.stack.append(rec)
        return rec

    def close(self, rec, ok, why=""):
        self.stack.remove(rec)
        rec["ok"], rec["why"] = ok, str(why or "")
        rec["secs"] = time.perf_counter() - rec["secs"]
        if rec["kind"] in ("ribbon", "seeded", "patch", "grow"):
            rec["label"] = rec["kind"]
        else:
            rec["label"] = _label(rec["events"]) if ok else None
        if self.stack:                       # a try inside another: its events count there too
            self.stack[-1]["events"].extend(rec["events"])
            if rec["kind"] != "attempt":
                self.stack[-1]["events"].append({"net": rec["net"], "engine": rec["kind"],
                                                 "outcome": "routed" if ok else "failed",
                                                 "why": rec["why"]})
        if self.window is not None:
            self.window.append(rec)

    # -- one build ------------------------------------------------------------------------------
    def build_done(self, r):
        recs, self.window = self.window, None
        self.builds[self.source] += 1
        build = self.builds[self.source]
        self.carriers.append(dict(count_carriers(r), source=self.source, build=build))
        per = collections.defaultdict(list)
        for rec in recs:
            for ev in rec["events"]:
                per[ev["net"]].append(ev)
            if rec["kind"] in ("ribbon", "seeded", "patch", "grow"):
                for net in rec.get("nets") or [rec["net"]]:
                    per[net].append({"net": net, "engine": rec["kind"],
                                     "outcome": "routed" if rec["ok"] else "failed",
                                     "why": rec.get("why", "")})
        compiled = getattr(r, "compiled", {}) or {}
        passthrough = set(getattr(r, "passthrough", []) or [])
        names = list(dict.fromkeys(list(r.routed) + list(r.failed) + list(per)))
        for net in names:
            win = [rec for rec in recs if rec["ok"] and _covers(rec, net)]
            secs = sum(rec["secs"] for rec in recs if rec["kind"] != "loose" and _covers(rec, net))
            if net in r.failed:
                final, outcome, why = "-", "failed", r.failed[net]
            elif net in r.routed:
                outcome, why = "routed", ""
                if win:
                    final = win[-1]["label"] or "other"
                elif net in passthrough:
                    final = "passthrough"
                else:
                    unit = _unit_of(net, compiled)
                    how = str(compiled[unit].get("from") or "unkeyed").split()[0] if unit else ""
                    final = f"no search ({how} unit)" if unit else \
                        "no search (held, offered or direct claim)"
            else:
                continue                  # a try outside this build's nets (a probe, a part)
            tried = []
            for ev in per.get(net, []):
                t = {"engine": ev["engine"], "outcome": ev["outcome"], "why": ev["why"]}
                if t not in tried:
                    tried.append(t)
            self.nets.append({"source": self.source, "build": build, "net": net,
                              "outcome": outcome, "engine": final, "why": why,
                              "secs": round(secs, 3), "tried": tried})


#: the kinds a build's route carriers are counted in. The carriers target (PLAN-ROUTER, 12-06
#: evening; the lead's reading 12-07) is on ``TARGET_KINDS``; inserters are printed apart, since
#: a route at full rate may need hands 4.3.0 left out; pipes are no part of it.
KINDS = ("belts", "undergrounds", "splitters", "inserters", "pipes")
TARGET_KINDS = ("belts", "undergrounds", "splitters")


def _kind(name):
    if name == "underground-belt" or name.endswith("underground-belt"):
        return "undergrounds"
    if name == "splitter" or name.endswith("splitter"):
        return "splitters"
    if "inserter" in name:
        return "inserters"
    if name.endswith("transport-belt"):
        return "belts"
    if "pipe" in name:
        return "pipes"
    return "other"


def count_carriers(r):
    """What the router laid in a build's layout (the ``~`` entities: twins, stored units and
    pass-throughs are in it as they stand), by kind: {belts, undergrounds (ends), splitters,
    inserters, pipes, other}."""
    out = dict.fromkeys(KINDS + ("other",), 0)
    lay = getattr(r, "layout", None)
    for key, e in (getattr(lay, "entities", None) or {}).items():
        if key.startswith("~"):
            out[_kind(e.name)] += 1
    return out


def carriers_by_source(data):
    """{source: {kind: n, builds: n}} summed over a source's builds; None when the run has no
    carrier counts (a JSON older than version 2)."""
    if data.get("carriers") is None:
        return None
    out = {}
    for c in data["carriers"]:
        row = out.setdefault(c["source"], dict.fromkeys(KINDS + ("other", "builds"), 0))
        for k in KINDS + ("other",):
            row[k] += c.get(k, 0)
        row["builds"] += 1
    return out


def carriers_against(base, now, only="example:"):
    """The sources of both runs (``only``: a prefix; the target is per example) -> [row]:
    {source, base, now (TARGET_KINDS summed), more (now - base), kinds {kind: (base, now)},
    hands (base, now), builds (base, now)}, by name; and the sources in one run only."""
    a, b = carriers_by_source(base) or {}, carriers_by_source(now) or {}
    rows, alone = [], []
    for src in sorted(set(a) | set(b)):
        if not src.startswith(only):
            continue
        if src not in a or src not in b:
            alone.append((src, "base" if src in a else "now"))
            continue
        x, y = a[src], b[src]
        bx, by = sum(x[k] for k in TARGET_KINDS), sum(y[k] for k in TARGET_KINDS)
        rows.append({"source": src, "base": bx, "now": by, "more": by - bx,
                     "kinds": {k: (x[k], y[k]) for k in TARGET_KINDS},
                     "hands": (x["inserters"], y["inserters"]),
                     "builds": (x["builds"], y["builds"])})
    return rows, alone


def _rates_by_source(data):
    """{source: (got, asked)} summed over a --short run's shortfall rows with a finite ask."""
    out = {}
    for f in data.get("short") or []:
        g, a = out.get(f["source"], (0.0, 0.0))
        for r in f["rows"]:
            if isinstance(r.get("asked"), (int, float)) and r["asked"] != float("inf"):
                g, a = g + r["got"], a + r["asked"]
        out[f["source"]] = (g, a)
    return out


def carriers_report(base, now, echo=print):
    """Carriers per example against a baseline: belts, underground ends and splitters (the
    target), inserters apart with the shortfall each side has (the rate a rise bought). ->
    {over: [source], of: n, more: total over, hands_up: [source]}."""
    rows, alone = carriers_against(base, now)
    sa, sb = _rates_by_source(base), _rates_by_source(now)
    echo(f"\ncarriers per example against {base.get('head', '?')}: belts, underground ends, "
         "splitters (the target); inserters apart")
    echo(f"  {'example':<26} {'base':>5} {'now':>5} {'':>5}   {'b/u/s base':>12} {'b/u/s now':>12}"
         f"   {'hands':>9}  short of its asks (got/asked): base -> now")
    over, hands_up = [], []
    for r in rows:
        k = r["kinds"]
        name = r["source"].split(":", 1)[1]
        word = f"+{r['more']}" if r["more"] > 0 else (str(r["more"]) if r["more"] else "")
        hb, hn = r["hands"]
        rate = ""
        if hn != hb or r["more"] > 0:
            def w(d, src=r["source"]):
                if src not in d:
                    return "?"
                g, a = d[src]
                return "full" if a <= 0 else f"{g:.2f}/{a:.2f}"
            rate = f"{w(sa)} -> {w(sb)}"
        echo(f"  {name:<26} {r['base']:>5} {r['now']:>5} {word:>5}   "
             f"{'/'.join(str(k[x][0]) for x in TARGET_KINDS):>12} "
             f"{'/'.join(str(k[x][1]) for x in TARGET_KINDS):>12}   {hb:>4}>{hn:<4}  {rate}"
             + ("  (builds differ)" if r["builds"][0] != r["builds"][1] else ""))
        if r["more"] > 0:
            over.append(name)
        if hn > hb:
            hands_up.append(name)
    for src, side in alone:
        echo(f"  {src}: in the {side} run only")
    echo(f"  {len(over)} of {len(rows)} examples above the baseline"
         + (f" ({', '.join(over)})" if over else "")
         + f"; inserters up in {len(hands_up)}"
         + (f" ({', '.join(hands_up)})" if hands_up else ""))
    return {"over": over, "of": len(rows), "more": sum(r["more"] for r in rows if r["more"] > 0),
            "hands_up": hands_up}


def _judge(self, a, k, r):
    """--short: the build's shortfalls (``shortfall.analyse``), after the build and outside its
    wall time; a judge error is recorded in the rows' place."""
    t0 = time.perf_counter()
    entry = {"source": self.source, "build": self.builds[self.source]}
    try:
        sys.path.insert(0, HERE)
        import shortfall
        flat = a[0] if a else k["flat"]
        cat = a[2] if len(a) > 2 else k["cat"]
        bounds = k.get("bounds", a[3] if len(a) > 3 else None)
        margin = k.get("margin", a[4] if len(a) > 4 else 4)
        more = {}
        if "failed" in shortfall.analyse.__code__.co_varnames:
            more["failed"] = dict(getattr(r, "failed", None) or {})
        entry["rows"] = shortfall.analyse(flat, r.layout, cat, bounds=bounds, margin=margin,
                                          **more)
    except Exception as exc:                  # noqa: BLE001 - one build's judge error is reported
        entry["rows"], entry["error"] = [], f"{type(exc).__name__}: {str(exc)[:160]}"
    entry["secs"] = round(time.perf_counter() - t0, 3)
    self.judge_secs += entry["secs"]
    self.falls.append(entry)


Recorder.judge = _judge


def _covers(rec, net):
    return rec["net"] == net or (rec["kind"] == "ribbon" and net in rec.get("nets", ()))


def _unit_of(net, compiled):
    best = ""
    for u in compiled:
        if u and (net.startswith(u + "/")) and len(u) > len(best):
            best = u
    return best


def _label(events):
    """The engine of a successful try: the last engine that routed, and direct hands before it."""
    ok = [e for e in events if e["outcome"] == "routed"]
    if not ok:
        return "other"
    last = ok[-1]["engine"]
    part = any(e["outcome"] == "part" for e in events)
    return f"direct+{last}" if part and last != "direct" else last


# -- the hooks ------------------------------------------------------------------------------------
@contextlib.contextmanager
def hooked(rec):
    """Wrap the engine entry points of fkcore.route, pairs, m2m and ribbons; undo on exit."""
    sys.path.insert(0, ROOT)
    from fkcore import m2m, pairs, ribbons, route
    saved = []

    def wrap(mod, name, make):
        real = getattr(mod, name, None)
        if real is None:                     # an entry point a later router retired (5.0
            return                           # step 1: ``_straight``, ``_lane_hub``)
        saved.append((mod, name, real))
        setattr(mod, name, make(real))

    def tree(real):
        def f(cat, job, *a, **k):
            res = real(cat, job, *a, **k)
            rec.event(job.net, f"steiner {job.mode}", "routed" if res[0] is not None else "failed",
                      res[1])
            return res
        return f

    def hub(real):
        def f(cat, job, *a, **k):
            res = real(cat, job, *a, **k)
            rec.event(job.net, "steiner hub", "routed" if res[0] is not None else "failed", res[1])
            return res
        return f

    def lane_job(real):
        # 5.0 step 1: ``_lane_job`` (was ``_lane_hub``) takes every plain belt net; a net it is
        # not offered is counted n/a by ``_lanes_first``'s gate (``_lane_na``)
        def f(cat, job, *a, **k):
            res = real(cat, job, *a, **k)
            eng = "lane search (fit)" if k.get("fit") else "lane search"
            text = res[1] or ""
            # 5.0 step 2: the lane search lays machine-to-machine links itself (its inserter
            # move); counted as "direct" as ``_direct_plan``'s hands were
            links = res[0] is not None and "(direct insertion)" in text
            if links and "lane search (" not in text:
                rec.event(job.net, "direct", "routed", text)
            elif res[0] is not None:
                if links:
                    rec.event(job.net, "direct", "part", text.split(", then ")[0])
                rec.event(job.net, eng, "routed", res[1])
            elif res[1] == "":
                rec.event(job.net, eng, "n/a",
                          route._lane_na(job, ctx=k["ctx"]) or "fewer hands than one")
            else:
                rec.event(job.net, eng, "failed", res[1])
            return res
        return f

    def lanes_first(real):
        def f(cat, job, *a, **k):
            later = getattr(route, "_lane_later", None)
            ctx = k["ctx"]                   # 5.0 step 7: the route's settings, handed down
            na = route._lane_na(job, ctx=ctx)
            why = na or (later(job, ctx=ctx) if later else "")
            if why:
                rec.event(job.net, "lane search", "n/a" if na else "later", why)
            res = real(cat, job, *a, **k)
            if why and not na and res[0] is not None \
                    and "lane search (" in (res[1] or ""):
                # 5.0 step 2.3: both engines were asked and the lane search's plan was kept
                # (the old engine's event is the last one otherwise)
                rec.event(job.net, "lane search", "routed", res[1])
            return res
        return f

    def direct(real):
        def f(job, grid, ends=(), **k):
            res = real(job, grid, ends, **k)
            if res is None:
                rec.event(job.net, "direct", "n/a", "no machine pair a hand joins")
            elif res[2] is None:
                rec.event(job.net, "direct", "routed", f"{len(res[0])} hands")
            else:
                rec.event(job.net, "direct", "part", f"{len(res[0])} hands, a belt for the rest")
            return res
        return f

    def straight(real):
        def f(job, grid, **k):
            res = real(job, grid, **k)
            if res is not None:
                rec.event(job.net, "straight", "routed", f"{len(res)} carriers")
            elif len(job.starts) != 1 or len(job.goals) != 1:
                rec.event(job.net, "straight", "n/a", "not one start and one goal")
            else:
                rec.event(job.net, "straight", "failed", "no straight belt fits")
            return res
        return f

    def plain(engine):
        def make(real):
            def f(cat, job, *a, **k):
                res = real(cat, job, *a, **k)
                rec.event(job.net, engine, "routed" if res[0] is not None else "failed", res[1])
                return res
            return f
        return make

    def attempt(real):
        def f(cat, job, *a, **k):
            r = rec.open(job.net, "attempt")
            res = (None, "raised")
            try:
                res = real(cat, job, *a, **k)
            finally:
                rec.close(r, res[0] is not None, res[1])
            return res
        return f

    def seeded(real):
        def f(cat, job, *a, **k):
            r = rec.open(job.net, "seeded")
            res = (None, "raised")
            try:
                res = real(cat, job, *a, **k)
            finally:
                rec.close(r, res[0] is not None, res[1])
            return res
        return f

    def patch(real):
        def f(flat, cat, table, job, *a, **k):
            r = rec.open(job.net, "patch")
            res = (None, "raised", None)
            try:
                res = real(flat, cat, table, job, *a, **k)
            finally:
                rec.close(r, res[0] is not None, res[1])
            return res
        return f

    def grow(real):
        # 5.0 step 3: growth by the lane job over what stands; a net that is no lane job is
        # not its row (the patcher's, which the call falls back to)
        def f(flat, cat, table, job, *a, **k):
            r = rec.open(job.net, "grow")
            res = (None, "raised", None)
            try:
                res = real(flat, cat, table, job, *a, **k)
            finally:
                if res[1] == getattr(route, "_NO_GROW", None):
                    rec.stack.remove(r)
                else:
                    rec.close(r, res[0] is not None, res[1])
            return res
        return f

    def ribbon(real):
        def f(cat, rib, *a, **k):
            r = rec.open(rib.nets[0] if rib.nets else "?", "ribbon")
            r["nets"] = list(rib.nets)
            res = (None, "raised", None)
            try:
                res = real(cat, rib, *a, **k)
            finally:
                ok = res[0] is not None
                rec.close(r, ok, "" if ok else res[1])     # covers every net of the ribbon
            return res
        return f

    def layout(real):
        def f(*a, **k):
            outer = rec.depth == 0
            if outer:
                rec.window = []
            rec.depth += 1
            t0 = time.perf_counter()
            try:
                r = real(*a, **k)
            finally:
                rec.depth -= 1
                if outer:
                    rec.wall[rec.source] += time.perf_counter() - t0
            if outer:
                rec.build_done(r)
                if rec.short:
                    rec.judge(a, k, r)
            return r
        return f

    wrap(route, "route_layout", layout)
    wrap(route, "_route_one", attempt)
    wrap(route, "_route_seeded", seeded)
    wrap(route, "_patch_net", patch)
    wrap(route, "_grow_net", grow)
    wrap(route, "_tree_job", tree)
    wrap(route, "_hub_search", hub)
    wrap(route, "_lane_job", lane_job)
    wrap(route, "_lanes_first", lanes_first)
    wrap(route, "_direct_plan", direct)
    wrap(route, "_direct_rest", direct)       # 5.0 step 2: links for the old engines
    wrap(route, "_straight", straight)
    wrap(pairs, "route_lanes", plain("pairs lanes"))
    wrap(m2m, "route", plain("m2m"))
    wrap(ribbons, "route", ribbon)
    try:
        yield rec
    finally:
        for mod, name, real in reversed(saved):
            setattr(mod, name, real)


# -- the sources ----------------------------------------------------------------------------------
def _examples():
    sys.path.insert(0, ROOT)
    from tests import test_examples_docs as ted
    names = sorted(set(ted.examples()) | set(ted.TERRAIN))
    return ted, names


def run_example(rec, name):
    ted, _names = _examples()
    rec.source = f"example:{name}"
    code, _summary, _checks, d = ted.paper_build(name)
    shutil.rmtree(d, True)
    return f"exit {code}"


def run_module(rec, mod):
    if not mod.startswith("tests.") and not os.path.exists(mod):
        mod = "tests." + mod
    suite = unittest.defaultTestLoader.loadTestsFromName(mod)

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            rec.source = test.id().replace("tests.", "", 1)
            super().startTest(test)

    runner = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0, resultclass=Result)
    res = runner.run(suite)
    return f"{res.testsRun} tests, {len(res.failures)} failed, {len(res.errors)} errors"


def run_fk(rec, path, plot="200x200"):
    sys.path.insert(0, ROOT)
    from fkcore import flow
    from fkcore.catalog import Catalog
    from tests import test_examples_docs as ted
    path = os.path.abspath(path)
    name = os.path.splitext(os.path.basename(path))[0]
    d = tempfile.mkdtemp(prefix="fkengines-")
    try:
        for f in os.listdir(os.path.dirname(path)):
            p = os.path.join(os.path.dirname(path), f)
            if os.path.isfile(p) and (f.endswith(".fk") or f.endswith(".json")):
                shutil.copy(p, d)
        with open(os.path.join(d, "nauvis.build.fkb"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(ted.SCRIPT)
        with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(f"surface nauvis\nterrain none\nplace {name} = {name} plot 0,0 {plot}\n")
        rec.source = f"fk:{os.path.relpath(path, ROOT) if path.startswith(ROOT) else path}"
        said = []
        code, _ctx = flow.run(os.path.join(d, "nauvis.build.fkb"), cat=Catalog.load(),
                              echo=said.append)
        last = next((str(s).strip() for s in reversed(said) if str(s).strip()), "")
        return f"exit {code}" + (f": {last[:120]}" if code else "")
    finally:
        shutil.rmtree(d, True)


def _problem(how):
    """A source's result the exit status counts: an exception, a build that did not exit 0, a
    test module with failures or errors."""
    if how.startswith("error "):
        return True
    if how.startswith("exit "):
        return not how.startswith("exit 0")
    m = re.search(r"(\d+) failed, (\d+) errors", how)
    return bool(m and (int(m.group(1)) or int(m.group(2))))


def problems(data):
    """[text] the exit status counts: sources that raised, failed a build or a test, and builds
    the shortfall judge could not read. A failed net is not one: tests fail some on purpose."""
    out = [f"{d['source']}: {d['result'][:140]}" for d in data["sources"] if d.get("problem")]
    out += [f"{f['source']}#{f['build']}: judge {f['error'][:120]}"
            for f in data.get("short") or [] if f.get("error")]
    return out


def expand_sources(args):
    out = []
    for s in args or (["examples"] + DEFAULT_MODULES):
        if s == "examples":
            out += [f"example:{n}" for n in _examples()[1]]
        else:
            out.append(s)
    return out


def run(sources, echo=print, short=False):
    rec = Recorder()
    rec.short = short
    done = []
    with hooked(rec):
        for s in sources:
            t0 = time.perf_counter()
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    if s.startswith("example:"):
                        how = run_example(rec, s.split(":", 1)[1])
                    elif s.endswith(".fk"):
                        how = run_fk(rec, s)
                    else:
                        how = run_module(rec, s)
                except Exception as exc:          # noqa: BLE001 - one source's error is reported
                    how = f"error {type(exc).__name__}: {exc}"
            secs = time.perf_counter() - t0
            done.append({"source": s, "result": how, "secs": round(secs, 1),
                         "problem": _problem(how)})
            echo(f"  {s:<40} {secs:6.1f} s  {how}")
    return rec, done


# -- the report -----------------------------------------------------------------------------------
def tally(nets):
    """{engine: {routed: n, failed: Counter(reason), na: Counter(reason)}} counting nets, and
    Counter(final engine)."""
    per = collections.defaultdict(lambda: {"routed": 0, "failed": collections.Counter(),
                                           "na": collections.Counter(),
                                           "later": collections.Counter()})
    finals = collections.Counter()
    for n in nets:
        finals[n["engine"] if n["outcome"] == "routed" else "FAILED"] += 1
        if n["outcome"] == "routed":
            for eng in n["engine"].split("+"):
                if not eng.startswith("no search") and eng not in ("other", "passthrough"):
                    per[eng]["routed"] += 1
        seen = set()
        for t in n["tried"]:
            key = (t["engine"], t["outcome"], _norm(t["why"]))
            if key in seen:
                continue
            seen.add(key)
            if t["outcome"] == "failed":
                per[t["engine"]]["failed"][_norm(t["why"])] += 1
            elif t["outcome"] == "n/a":
                per[t["engine"]]["na"][t["why"]] += 1
            elif t["outcome"] == "later":      # 5.0 step 1: offered after the old engine
                per[t["engine"]]["later"][t["why"]] += 1
    return per, finals


def report(data, nets_too=False, top=6, echo=print):
    nets = data["nets"]
    per, finals = tally(nets)
    routed = sum(1 for n in nets if n["outcome"] == "routed")
    echo(f"\n{len(nets)} nets in {data['builds']} builds: {routed} routed, "
         f"{len(nets) - routed} failed ({data.get('head', '?')})")
    echo(f"\n  {'engine':<18} {'routed':>6} {'failed':>6} {'n/a':>6} {'later':>6}   (nets; a net "
         f"counts once per engine and reason; later: offered after the old engine)")
    for eng in sorted(per, key=lambda e: -per[e]["routed"]):
        p = per[eng]
        echo(f"  {eng:<18} {p['routed']:>6} {sum(p['failed'].values()):>6} "
             f"{sum(p['na'].values()):>6} {sum(p['later'].values()):>6}")
    for eng in sorted(per):
        p = per[eng]
        for word, c in (("failed", p["failed"]), ("n/a", p["na"]), ("later", p["later"])):
            for why, k in c.most_common(top):
                echo(f"    {eng} {word} x{k}: {why}")
            if len(c) > top:
                echo(f"    {eng} {word}: {len(c) - top} more reasons")
    echo(f"\n  {'laid by (final)':<44} {'nets':>5}")
    for eng, k in finals.most_common():
        echo(f"  {eng:<44} {k:>5}")
    if nets_too:
        echo("")
        for n in nets:
            tried = ", ".join(f"{t['engine']}:{t['outcome']}" for t in n["tried"])
            echo(f"  {n['source']}#{n['build']} {n['net']}: {n['outcome']} by {n['engine']} "
                 f"({n['secs']:.2f} s) [{tried}]" + (f" -- {n['why'][:100]}" if n["why"] else ""))


def short_report(data, echo=print):
    """--short: every build's shortfalls, design- or router-bound; then the headline."""
    sys.path.insert(0, HERE)
    import shortfall
    falls = data.get("short") or []
    echo("\nshortfalls per build (design-bound: a bound under the ask; router-bound: the element "
         "at capacity); builds at full rate not listed")
    for f in falls:
        if f.get("error"):
            echo(f"  {f['source']}#{f['build']}: judge error {f['error'][:110]}")
        elif f["rows"]:
            echo(f"  {f['source']}#{f['build']}: {len(f['rows'])} short")
            for r in f["rows"]:
                echo(f"    {shortfall.line(r)}")
    judged = [f["rows"] for f in falls if not f.get("error")]
    h = shortfall.headline(judged)
    h["errors"] = sum(1 for f in falls if f.get("error"))
    echo("\n" + shortfall.headline_text(h, "builds")
         + (f"; {h['errors']} builds the judge could not read" if h["errors"] else ""))
    return h


def _fall_key(r):
    return f"{r['net']}{':' + r['item'] if r['item'] else ''}"


def diff_short(a, b, echo=print):
    """The shortfalls whose rates (got/asked) or verdict changed between two --short runs."""
    def rows(d):
        return {(f["source"], f["build"], _fall_key(r)): r for f in d.get("short") or []
                for r in f["rows"]}
    old, new = rows(a), rows(b)
    changed = 0
    for k in sorted(set(old) | set(new)):
        o, n = old.get(k), new.get(k)
        def word(r):
            if not r:
                return "full rate"
            ask = r["asked"] if isinstance(r["asked"], str) else f"{r['asked']:g}"
            return f"{r['got']:g}/{ask} {r['verdict']}/{r['by']}"
        ov, nv = word(o), word(n)
        if ov != nv:
            echo(f"  ~ {k[0]}#{k[1]} {k[2]}: {ov} -> {nv}")
            changed += 1
    echo(f"{changed} shortfalls changed")
    return changed


def diff(a, b, echo=print):
    def key(n):
        return (n["source"], n["build"], n["net"])
    old, new = {key(n): n for n in a["nets"]}, {key(n): n for n in b["nets"]}
    changed = 0
    for k in sorted(set(old) | set(new)):
        o, n = old.get(k), new.get(k)
        name = f"{k[0]}#{k[1]} {k[2]}"
        if o is None:
            echo(f"  + {name}: {n['outcome']} by {n['engine']}")
        elif n is None:
            echo(f"  - {name}: was {o['outcome']} by {o['engine']}")
        elif (o["outcome"], o["engine"]) != (n["outcome"], n["engine"]):
            echo(f"  ~ {name}: {o['outcome']} by {o['engine']} -> {n['outcome']} by {n['engine']}"
                 + (f" -- {n['why'][:90]}" if n["why"] else ""))
        else:
            continue
        changed += 1
    _pa, fa = tally(a["nets"])
    _pb, fb = tally(b["nets"])
    echo(f"\n{changed} nets changed ({a.get('head', '?')} -> {b.get('head', '?')})")
    if a.get("short") is not None and b.get("short") is not None:
        diff_short(a, b, echo)
    for eng in sorted(set(fa) | set(fb), key=lambda e: -(fb.get(e, 0))):
        if fa.get(eng, 0) != fb.get(eng, 0):
            echo(f"  {eng:<44} {fa.get(eng, 0):>5} -> {fb.get(eng, 0):>5}")
    return changed


def head():
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True,
                             capture_output=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "fkcore"], cwd=ROOT,
                               text=True, capture_output=True).stdout.strip()
        return sha + ("-dirty" if dirty else "")
    except OSError:
        return "?"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sources", nargs="*")
    ap.add_argument("--nets", action="store_true", help="a line per net")
    ap.add_argument("--json", help="write the records here")
    ap.add_argument("--diff", nargs=2, metavar=("A", "B"))
    ap.add_argument("--top", type=int, default=6, help="reasons shown per engine and outcome")
    ap.add_argument("--report-only", action="store_true",
                    help="exit 0 whatever failed (the report is the result)")
    ap.add_argument("--short", action="store_true",
                    help="judge every build's shortfalls: design- or router-bound (in --json too)")
    ap.add_argument("--carriers", metavar="BASE.json",
                    help="carriers per example against this run (belts, underground ends and "
                         "splitters; inserters apart)")
    a = ap.parse_args(argv)
    if a.diff:
        with open(a.diff[0], encoding="utf-8") as fa, open(a.diff[1], encoding="utf-8") as fb:
            da, db = json.load(fa), json.load(fb)
        diff(da, db)
        if da.get("carriers") is not None and db.get("carriers") is not None:
            carriers_report(da, db)
        return 0
    os.chdir(ROOT)
    sources = expand_sources(a.sources)
    print(f"route_engines: {len(sources)} sources")
    t0 = time.perf_counter()
    rec, done = run(sources, short=a.short)
    data = {"tool": "route_engines", "version": 2, "head": head(), "carriers": rec.carriers,
            "date": time.strftime("%Y-%m-%d %H:%M"), "secs": round(time.perf_counter() - t0, 1),
            "builds": sum(rec.builds.values()), "sources": done, "nets": rec.nets}
    report(data, a.nets, a.top)
    if a.short:
        data["short"] = rec.falls
        data["shortfall"] = short_report(data)
        print(f"(the judge took {rec.judge_secs:.1f} s of it)")
    if a.carriers:
        with open(a.carriers, encoding="utf-8") as fh:
            data["carriers_against"] = dict(carriers_report(json.load(fh), data),
                                            base=os.path.basename(a.carriers))
    print(f"\n{data['secs']} s")
    if a.json:
        with open(a.json, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print(f"wrote {a.json}")
    bad = problems(data)
    for p in bad:
        print(f"  problem: {p}")
    return 0 if a.report_only or not bad else 1


if __name__ == "__main__":
    sys.exit(main())
