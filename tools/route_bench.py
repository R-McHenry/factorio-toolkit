"""route_bench: the fixed router bench, unit-sized jobs with a time budget each (5.0 step 0).

    python tools/route_bench.py [JOB ...] [--json PATH] [--diff A.json B.json] [--list]

Each job in ``JOBS`` is a small .fk the size a sealed unit should be (one shape the router plan
cares about: one-to-one, fan-out, many-to-one, a lane pair, a machine fed from a belt, a machine
into a chest, drills, direct hands, a sealed module with ports, two nets side by side), routed by
``route.route_layout`` as it stands and judged:

- ``connect``: fkcore.connect on the routed layout: ``ok`` when every net is connected with no
  leak, else what is open;
- ``throughput``: fkcore.routed (the V2 flow solver on the lane graph): ``ok`` when every
  consumer of every net gets what the design asks of it (1% slack) and no ``too-thin`` or
  ``WRONG-LANE`` check fires, else the shortest net (got/asked) and the checks.

Per job it prints routed or not, the seconds it took (routing and judging), the route carriers
(belts, underground ends, splitters, inserters), the engine that laid each net (as
tools/route_engines.py names it) and the two verdicts. The budget beside each job is its timeout:
the jobs run one after another in a worker process (started once, its imports outside every
budget), and a job still running at its budget is killed and reported ``TIMEOUT`` (Rory's
practice: choose the seconds first; a hit timeout means the job, or the router, needs to shrink).
The whole bench's budget is ``sum(budget)`` plus the worker's start: ``BENCH_BUDGET``.

``--json`` writes the results for ``--diff A B``, which lists the jobs whose verdicts, carriers,
engines or outcome changed, and the seconds side by side.
"""
from __future__ import annotations

import argparse
import json
import os
import queue
import subprocess
import sys
import threading
import time
from dataclasses import dataclass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


@dataclass(frozen=True)
class Job:
    name: str
    shape: str
    budget: float          # seconds: the job's timeout
    text: str


# -- the jobs: the budget is stated beside each (seconds), and enforced as its timeout -------------
JOBS = [
    Job("one_to_one", "one-to-one", 3, """
src = Chest<requester, item=iron-plate, rate=2/s> @(0, 0)
dst = Chest<provider> @(14, 8)
net a: src -> dst
"""),
    Job("fan_out", "fan-out 1->3", 3, """
src = Chest<requester, item=iron-plate, rate=6/s> @(0, 6)
b1  = Chest<provider> @(14, 0)
b2  = Chest<provider> @(14, 6)
b3  = Chest<provider> @(14, 12)
net a: src -> b1, b2, b3
"""),
    Job("many_to_one", "many-to-one 3->1", 3, """
s1  = Chest<requester, item=iron-plate, rate=2/s> @(0, 0)
s2  = Chest<requester, item=iron-plate, rate=2/s> @(0, 6)
s3  = Chest<requester, item=iron-plate, rate=2/s> @(0, 12)
dst = Chest<provider> @(14, 6)
net a: s1, s2, s3 -> dst
"""),
    Job("pair_lanes", "pair (two nets, one belt)", 3, """
ore   = Chest<requester, item=iron-ore, rate=2/s> @(18, 0)
coal  = Chest<requester, item=coal, rate=0.5/s> @(18, 2)
smelt = SmelterRow<n=2, recipe=iron-plate> @(2, 4)
box   = Chest<provider> @(0, 12)
net ore_: ore -> smelt
net fuel: coal -> smelt
net plates: smelt -> box
lanes ore_ | fuel
"""),
    Job("machine_from_belt", "machine fed by inserter from a belt", 3, """
src  = Chest<requester, item=iron-plate, rate=2/s> @(0, 0)
gear = Assembler<recipe=iron-gear-wheel> @(12, 6)
box  = Chest<provider> @(16, 7)
net fe: src -> gear
net g:  gear -> box
"""),
    Job("machine_to_chest", "chest source and sink, machine between", 3, """
src  = Chest<requester, item=iron-plate, rate=2/s> @(0, 1)
gear = Assembler<recipe=iron-gear-wheel> @(2, 0)
box  = Chest<provider> @(14, 10)
net fe: src -> gear
net g:  gear -> box
"""),
    Job("drills", "drills onto a belt into furnaces", 3, """
ore   = MinerRow<n=2, resource=iron-ore>   @(17, 7, rot 2)
coal  = Chest<requester, item=coal, rate=0.5/s> @(27, 4)
smelt = SmelterRow<n=2, recipe=iron-plate> @(6, 12)
box   = Chest<provider> @(4, 20)
net ore_: ore -> smelt
net fuel: coal -> smelt
net plates: smelt -> box
"""),
    Job("direct", "direct hands (no belt)", 3, """
fe   = Chest<requester, item=iron-plate, rate=1/s> @(0, 0)
gear = Assembler<recipe=iron-gear-wheel> @(2, 0)
red  = Assembler<recipe=automation-science-pack> @(6, 0)
cu   = Chest<requester, item=copper-plate, rate=1/s> @(6, 4)
box  = Chest<provider> @(10, 1)
net fe:    fe -> gear
net gears: gear -> red
net cu:    cu -> red
net packs: red -> box
"""),
    Job("sealed_module", "a net in a sealed module with ports", 5, """
module Gears size 12x8 {
  port fe_in : in iron-plate @w2
  port g_out : out iron-gear-wheel @e5
  ga = Assembler<recipe=iron-gear-wheel> @(4, 2)
  net fe: fe_in -> ga
  net g: ga -> g_out
}
src = Chest<requester, item=iron-plate, rate=2/s> @(0, 4)
m   = Gears @(4, 2)
box = Chest<provider> @(22, 7)
net fa: src -> m.fe_in
net go: m.g_out -> box
"""),
    Job("alongside", "two nets side by side", 3, """
a1 = Chest<requester, item=iron-plate, rate=5/s> @(0, 0)
a2 = Chest<requester, item=copper-plate, rate=5/s> @(0, 2)
b1 = Chest<provider> @(16, 0)
b2 = Chest<provider> @(16, 2)
net fe: a1 -> b1
net cu: a2 -> b2
"""),
    Job("smelter_cell", "a cell: drills, a lane pair, 8 furnaces, plates out", 5, """
ore   = MinerRow<n=4, resource=iron-ore>   @(16, 9, rot 2)
coal  = MinerRow<n=2, resource=coal>       @(21, 9, rot 2)
smelt = SmelterRow<n=8, recipe=iron-plate> @(10, 12)
box   = Chest<provider, limit=4>           @(4, 22)
net ore_:   ore -> smelt
net fuel:   coal -> smelt
net plates: smelt -> box
lanes ore_ | fuel
"""),
    Job("green_cell", "a cell: cable into circuits, machine to machine", 5, """
fe    = Chest<requester, item=iron-plate, rate=2/s> @(0, 0)
cu    = Chest<requester, item=copper-plate, rate=3/s> @(0, 10)
cable = AsmRow<n=3, recipe=copper-cable> @(4, 9)
circ  = AsmRow<n=2, recipe=electronic-circuit> @(4, 1)
box   = Chest<provider> @(22, 5)
net fe: fe -> circ
net cu: cu -> cable
net w:  cable -> circ
net gc: circ -> box
"""),
]
#: seconds the worker may take to start (imports, the catalog): outside every job's budget
START_BUDGET = 20.0
#: the whole bench: every job's budget and the worker's start
BENCH_BUDGET = START_BUDGET + sum(j.budget for j in JOBS)


# -- one job (in the worker) ----------------------------------------------------------------------
_CTX = {}


def _setup():
    if _CTX:
        return _CTX
    sys.path.insert(0, ROOT)
    import route_engines as re_
    from fkcore.catalog import Catalog
    rec = re_.Recorder()
    hook = re_.hooked(rec)
    hook.__enter__()                       # for the worker's life (kept: a dropped one undoes)
    _CTX.update(cat=Catalog.load(), rec=rec, hook=hook)
    return _CTX


def _kind(name):
    if name == "underground-belt":
        return "undergrounds"
    if name == "splitter":
        return "splitters"
    if "inserter" in name:
        return "inserters"
    if name.endswith("belt"):
        return "belts"
    return "other"


def run_job(job):
    """Route and judge one job in this process -> its result dict."""
    ctx = _setup()
    cat, rec = ctx["cat"], ctx["rec"]
    from fkcore import connect, expand, lang, route, routed
    from fkcore.elaborate import elaborate
    t0 = time.perf_counter()
    f = lang.parse(job.text, f"{job.name}.fk")
    flat = elaborate(f, dict(f.modules), cat, job.name)
    lay, _notes = expand.expand_factory(flat, cat)
    rec.source, before = job.name, len(rec.nets)
    r = route.route_layout(flat, lay, cat)
    t_route = time.perf_counter() - t0
    carriers = {"belts": 0, "undergrounds": 0, "splitters": 0, "inserters": 0, "other": 0}
    for key, e in r.layout.entities.items():
        if key.startswith("~"):
            carriers[_kind(e.name)] += 1
    carriers = {k: v for k, v in carriers.items() if v or k != "other"}
    carriers["total"] = sum(v for k, v in carriers.items())
    engines = {n["net"]: n["engine"] for n in rec.nets[before:]}
    # the judge: connect
    rep = connect.connect(r.layout, cat, connect.endpoints(flat), route._ports(flat))
    status = {n: x.status for n, x in rep.nets.items()}
    open_ = sorted(n for n, s in status.items() if s != "connected")
    conn = "ok" if not open_ and not rep.leaks else \
        "; ".join(([f"{len(open_)}/{len(status)} open: {', '.join(open_[:4])}"] if open_ else [])
                  + ([f"{len(rep.leaks)} leaks"] if rep.leaks else []))
    # the judge: throughput
    try:
        rr = routed.solve(flat, r.layout, cat)
        _lines, checks = routed.report(rr, job.name)
        rows, short = {}, []
        for net in flat.nets:
            for item in flat.nets[net].items:
                cons = [(k, i) for k, i in flat.nets[net].consumers if i == item
                        and not flat.machines[k].extra.get("port")]
                if not cons:          # into a sealed module's port: judged inside it
                    continue
                asked = sum(routed._took(rr, k, i, True) for k, i in cons)
                got = sum(routed._took(rr, k, i, False) for k, i in cons)
                rows[f"{net}:{item}"] = [round(asked, 3) if asked != float("inf") else "inf",
                                         round(got, 3)]
                if asked != float("inf") and got < asked * 0.99 - 1e-6:
                    short.append((got / asked if asked else 0.0, f"{net} {got:.2f}/{asked:.2f}"))
        bad = sorted({c.code for c in checks if c.code in ("too-thin", "WRONG-LANE")})
        thr = "ok" if not short and not bad else \
            "; ".join(([f"short {min(short)[1]}"] if short else []) + bad)
    except Exception as exc:                # noqa: BLE001 - a judge error is the verdict
        rows, thr = {}, f"error {type(exc).__name__}: {exc}"
    return {"job": job.name, "shape": job.shape, "budget": job.budget,
            "outcome": "routed" if not r.failed else "failed",
            "failed": {n: str(w)[:160] for n, w in r.failed.items()},
            "nets": len(r.routed) + len(r.failed), "secs": round(time.perf_counter() - t0, 3),
            "route_secs": round(t_route, 3), "carriers": carriers, "engines": engines,
            "connect": conn, "throughput": thr, "rates": rows}


def worker():
    """Read job names on stdin, write one JSON line per job on stdout."""
    out = sys.stdout
    sys.stdout = sys.stderr                 # whatever fkcore prints stays off the protocol
    _setup()
    jobs = {j.name: j for j in JOBS}
    out.write("ready\n")
    out.flush()
    for line in sys.stdin:
        name = line.strip()
        if not name:
            continue
        try:
            res = run_job(jobs[name])
        except Exception as exc:            # noqa: BLE001 - reported as the job's outcome
            res = {"job": name, "outcome": "error", "error": f"{type(exc).__name__}: {exc}"}
        out.write(json.dumps(res) + "\n")
        out.flush()


# -- the parent -----------------------------------------------------------------------------------
class Worker:
    def __init__(self, log):
        self.p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--worker"],
                                  cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=log, text=True, bufsize=1)
        self.q = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
        line = self.q.get(timeout=START_BUDGET)
        if line is None or line.strip() != "ready":
            raise RuntimeError(f"the worker did not start: {line!r}")

    def _read(self):
        for line in self.p.stdout:
            self.q.put(line)
        self.q.put(None)

    def ask(self, job):
        self.p.stdin.write(job.name + "\n")
        self.p.stdin.flush()
        line = self.q.get(timeout=job.budget)
        if line is None:
            raise RuntimeError("the worker died")
        return json.loads(line)

    def kill(self):
        try:
            self.p.kill()
            self.p.wait(5)
        except OSError:
            pass


def _carry(c):
    return f"{c.get('belts', 0)}b {c.get('undergrounds', 0)}u {c.get('splitters', 0)}s " \
           f"{c.get('inserters', 0)}i"


def line(res):
    if res["outcome"] in ("TIMEOUT", "error"):
        return f"  {res['job']:<18} {res['outcome']:<7} {res.get('secs', ''):>6}  " \
               f"/{res.get('budget', '')} s  {res.get('error', '')}"
    eng = ", ".join(sorted(set(res["engines"].values()))) or "-"
    return (f"  {res['job']:<18} {res['outcome']:<7} {res['secs']:>6.2f} /{res['budget']:<3g}s "
            f"{res['carriers']['total']:>3} ({_carry(res['carriers'])})  connect {res['connect']}"
            f"; throughput {res['throughput']}; by {eng}")


def run(jobs, log, echo=print):
    out, w = [], None
    for job in jobs:
        if w is None:
            w = Worker(log)
        t0 = time.perf_counter()
        try:
            res = w.ask(job)
        except queue.Empty:
            w.kill()
            w = None
            res = {"job": job.name, "shape": job.shape, "budget": job.budget,
                   "outcome": "TIMEOUT", "secs": round(time.perf_counter() - t0, 1),
                   "error": f"still running at its budget of {job.budget:g} s: killed"}
        except RuntimeError as exc:
            w.kill()
            w = None
            res = {"job": job.name, "budget": job.budget, "outcome": "error", "error": str(exc)}
        res["wall"] = round(time.perf_counter() - t0, 3)
        out.append(res)
        echo(line(res))
    if w is not None:
        w.kill()
    return out


def diff(a, b, echo=print):
    old, new = {r["job"]: r for r in a["jobs"]}, {r["job"]: r for r in b["jobs"]}
    changed = 0
    for name in list(dict.fromkeys(list(old) + list(new))):
        o, n = old.get(name), new.get(name)
        if o is None or n is None:
            echo(f"  {'+' if o is None else '-'} {name}")
            changed += 1
            continue
        what = []
        for k in ("outcome", "connect", "throughput"):
            if o.get(k) != n.get(k):
                what.append(f"{k} {o.get(k)} -> {n.get(k)}")
        if o.get("carriers") != n.get("carriers"):
            what.append(f"carriers {_carry(o.get('carriers', {}))} -> {_carry(n.get('carriers', {}))}")
        if o.get("engines") != n.get("engines"):
            for net in sorted(set(o.get("engines", {})) | set(n.get("engines", {}))):
                if o.get("engines", {}).get(net) != n.get("engines", {}).get(net):
                    what.append(f"{net}: {o.get('engines', {}).get(net)} -> "
                                f"{n.get('engines', {}).get(net)}")
        secs = f"{o.get('secs', '-')} -> {n.get('secs', '-')} s"
        echo(f"  {'~' if what else ' '} {name:<18} {secs:<20} " + "; ".join(what))
        changed += bool(what)
    echo(f"\n{changed} jobs changed ({a.get('head', '?')} -> {b.get('head', '?')}); "
         f"total {a.get('secs')} -> {b.get('secs')} s")
    return changed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("jobs", nargs="*")
    ap.add_argument("--json")
    ap.add_argument("--diff", nargs=2, metavar=("A", "B"))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--log", help="the worker's stderr goes here (default: discarded)")
    ap.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.worker:
        worker()
        return 0
    if a.diff:
        with open(a.diff[0], encoding="utf-8") as fa, open(a.diff[1], encoding="utf-8") as fb:
            diff(json.load(fa), json.load(fb))
        return 0
    if a.list:
        for j in JOBS:
            print(f"  {j.name:<18} {j.budget:>4g} s  {j.shape}")
        print(f"  bench budget {BENCH_BUDGET:g} s (the worker's start {START_BUDGET:g} s)")
        return 0
    unknown = [n for n in a.jobs if n not in {j.name for j in JOBS}]
    if unknown:
        ap.error(f"no job {', '.join(unknown)} (--list)")
    jobs = [j for j in JOBS if not a.jobs or j.name in a.jobs]
    sys.path.insert(0, HERE)
    from route_engines import head
    budget = START_BUDGET + sum(j.budget for j in jobs)
    print(f"route_bench: {len(jobs)} jobs, budget {budget:g} s")
    t0 = time.perf_counter()
    log = open(a.log, "w", encoding="utf-8") if a.log else subprocess.DEVNULL
    try:
        results = run(jobs, log)
    finally:
        if a.log:
            log.close()
    total = round(time.perf_counter() - t0, 1)
    ok = sum(1 for r in results if r["outcome"] == "routed" and r.get("connect") == "ok")
    full = sum(1 for r in results if r.get("throughput") == "ok")
    print(f"\n{ok}/{len(results)} routed and connected, {full}/{len(results)} at full rate; "
          f"{total} s of a {budget:g} s budget")
    if a.json:
        data = {"tool": "route_bench", "version": 1, "head": head(),
                "date": time.strftime("%Y-%m-%d %H:%M"), "secs": total, "budget": budget,
                "jobs": results}
        with open(a.json, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print(f"wrote {a.json}")
    return 0 if total <= budget else 3


if __name__ == "__main__":
    sys.exit(main())
