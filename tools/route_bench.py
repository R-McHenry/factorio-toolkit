"""route_bench: the fixed router bench, unit-sized jobs with a time budget each (5.0 step 0).

    python tools/route_bench.py [JOB ...] [--json PATH] [--diff A.json B.json] [--list]

Each job in ``JOBS`` is a small .fk the size a sealed unit should be (one shape the router plan
cares about: one-to-one, fan-out, many-to-one, a lane pair, a machine fed from a belt, a machine
into a chest, drills, direct hands, a sealed module with ports, two nets side by side), and five
mid-sized ones still one unit's worth (150 to 500 route carriers: a 12-machine row, a 14-cell
furnace column, a 30-net mall cell, a module with eight ports, three nets crossing), and two
in a fixed box that the design bounds on purpose (a chest walled in to one hand tile, a wall with
a one-tile gap: the shortfall report must call them sink- and corridor-bound), and an hourglass
that asks more than one belt carries (10 producers to 10 consumers, 20/s), routed by
``route.route_layout`` as it stands and judged:

- ``connect``: fkcore.connect on the routed layout: ``ok`` when every net is connected with no
  leak, else what is open;
- ``throughput``: fkcore.routed (the V2 flow solver on the lane graph): ``ok`` when every
  consumer of every net gets what the design asks of it (1% slack) and no ``too-thin`` or
  ``WRONG-LANE`` check fires, else the shortest net (got/asked), how many nets are short, and the
  checks. What the design asks comes from V1's nominal rate model, not the solved flows (a
  starved machine asks its nominal still): a machine its need at its nominal utilization, a sink
  with a rate that rate, and the sinks without one (provider chests) together what the model sends
  to sinks; where that is unbounded, getting nothing is short (``tools/shortfall.design_asks``).

The header names what runs the lane search's legs: ``fkroute <version>`` (the kernel
``fkcore.lanesearch.KERNEL`` names, found on the path) or ``python`` with the reason (no kernel,
a stale one found first, FK_NATIVE=0); ``--json`` keeps it as ``engine``.

Per job it prints routed or not, the seconds it took (routing and judging), the route carriers
(belts, underground ends, splitters, inserters), the engine that laid each net (as
tools/route_engines.py names it) and the two verdicts. The budget beside each job is its timeout:
the jobs run one after another in a worker process (started once, its imports outside every
budget), and a job still running at its budget is killed and reported ``TIMEOUT`` (Rory's
practice: choose the seconds first; a hit timeout means the job, or the router, needs to shrink).
The whole bench's budget is ``sum(budget)`` plus the worker's start: ``BENCH_BUDGET``.

``--json`` writes the results for ``--diff A B``, which lists the jobs whose verdicts, carriers,
engines or outcome changed, every net whose asked or delivered rate moved, and the seconds side by
side.

Exit status: 0 when every job routed, connected, was judged and finished within its budget and
the bench within its own; 1 when any job failed a route, left a net open, hit a judge or worker
error or a TIMEOUT; 3 when only the time budget was exceeded. ``--report-only`` always exits 0.
A short rate is a finding, not a failure: it does not change the exit status.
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
    bounds: tuple = None   # the router's box (x0, y0, x1, y1); None: the frame and its margin


# -- the jobs: the budget is stated beside each (seconds), and enforced as its timeout -------------
JOBS = [
    Job("one_to_one", "one-to-one", 3, """
src = Chest<requester, item=iron-plate, rate=2/s> @(0, 0)
dst = Chest<provider> @(14, 8)
net a: src -> dst
"""),
    Job("fan_out", "fan-out 1->3", 3, """
src = Chest<requester, item=iron-plate, rate=6/s> @(0, 6)
b1  = Chest<provider, rate=2/s> @(14, 0)
b2  = Chest<provider, rate=2/s> @(14, 6)
b3  = Chest<provider, rate=2/s> @(14, 12)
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
smelt = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(2, 4)
box   = Chest<provider> @(0, 12)
net ore_: ore -> smelt
net fuel: coal -> smelt
net plates: smelt -> box
lanes ore_ | fuel
"""),
    Job("machine_from_belt", "machine fed by inserter from a belt", 3, """
src  = Chest<requester, item=iron-plate, rate=2/s> @(0, 0)
gear = Assembler<recipe=iron-gear-wheel> @(13, 7)
box  = Chest<provider> @(16, 7)
net fe: src -> gear
net g:  gear -> box
"""),
    Job("machine_to_chest", "chest source and sink, machine between", 3, """
src  = Chest<requester, item=iron-plate, rate=2/s> @(0, 1)
gear = Assembler<recipe=iron-gear-wheel> @(3, 1)
box  = Chest<provider> @(14, 10)
net fe: src -> gear
net g:  gear -> box
"""),
    Job("drills", "drills onto a belt into furnaces", 3, """
ore   = MinerRow<n=2, resource=iron-ore>   @(16, 6, rot 2)
coal  = Chest<requester, item=coal, rate=0.5/s> @(27, 4)
smelt = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(6, 12)
box   = Chest<provider> @(4, 20)
net ore_: ore -> smelt
net fuel: coal -> smelt
net plates: smelt -> box
"""),
    Job("direct", "direct hands (no belt)", 3, """
fe   = Chest<requester, item=iron-plate, rate=1/s> @(0, 0)
gear = Assembler<recipe=iron-gear-wheel> @(3, 1)
red  = Assembler<recipe=automation-science-pack> @(7, 1)
cu   = Chest<requester, item=copper-plate, rate=1/s> @(6, 4)
box  = Chest<provider> @(10, 1)
net fe:    fe -> gear
net gears: gear -> red
net cu:    cu -> red
net packs: red -> box
"""),
    Job("sealed_module", "a net in a sealed module with ports", 5, """
module Gears box (0,0) (11,7) {
  port fe_in : in iron-plate @(0, 2, w)
  port g_out : out iron-gear-wheel @(11, 5, e)
  ga = Assembler<recipe=iron-gear-wheel> @(5, 3)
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
ore   = MinerRow<n=4, resource=iron-ore>   @(15, 8, rot 2)
coal  = MinerRow<n=2, resource=coal>       @(20, 8, rot 2)
smelt = SmelterRow<n=8, recipe=iron-plate, fuel=coal> @(10, 12)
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
    # -- 50-bench-mid: mid-sized jobs, still one sealed unit's worth (150 to 500 route carriers)
    Job("row12", "a row of 12 machines, two inputs and an output", 5, """
cu   = Chest<requester, item=copper-plate, rate=4/s> @(0, 0)
gear = Chest<requester, item=iron-gear-wheel, rate=4/s> @(0, 24)
box  = Chest<provider> @(62, 12)
r0  = Assembler<recipe=automation-science-pack> @(9, 11)
r1  = Assembler<recipe=automation-science-pack> @(13, 11)
r2  = Assembler<recipe=automation-science-pack> @(17, 11)
r3  = Assembler<recipe=automation-science-pack> @(21, 11)
r4  = Assembler<recipe=automation-science-pack> @(25, 11)
r5  = Assembler<recipe=automation-science-pack> @(29, 11)
r6  = Assembler<recipe=automation-science-pack> @(33, 11)
r7  = Assembler<recipe=automation-science-pack> @(37, 11)
r8  = Assembler<recipe=automation-science-pack> @(41, 11)
r9  = Assembler<recipe=automation-science-pack> @(45, 11)
r10 = Assembler<recipe=automation-science-pack> @(49, 11)
r11 = Assembler<recipe=automation-science-pack> @(53, 11)
net copp:  cu -> r0, r1, r2, r3, r4, r5, r6, r7, r8, r9, r10, r11
net gear:  gear -> r0, r1, r2, r3, r4, r5, r6, r7, r8, r9, r10, r11
net packs: r0, r1, r2, r3, r4, r5, r6, r7, r8, r9, r10, r11 -> box
"""),
    Job("furnace_column", "a stack of 14 furnace cells fed by drills", 5, """
module FurnaceCell box (0,0) (6,2) {
  port ore_in  : in  iron-ore   @(0, 2, s)
  port ore_out : out iron-ore   @(0, 0, n)
  port pl_in   : in  iron-plate @(6, 0, n)
  port pl_out  : out iron-plate @(6, 2, s)
  stack ore_in -> ore_out, pl_out -> pl_in
  f = Furnace<recipe=iron-plate, machine=electric-furnace, modules=productivity-module> @(3, 1)
  net o: ore_in -> f, ore_out
  net p: pl_in, f -> pl_out
}

ore = MinerRow<n=8, resource=iron-ore> @(18, 6, rot 2)
col = Stack<cell=FurnaceCell, n=14>     @(10, 51)
box = Chest<provider>                  @(30, 58)

net ore_:   ore -> col.ore_in
net plates: col.pl_out -> box
"""),
    Job("mall_cell", "a mall cell: 30 nets, shared iron, copper, gears, circuits", 6, """
yu      = Assembler<recipe=underground-belt>                 @(11, 4)
ru      = Assembler<recipe=fast-underground-belt>            @(17, 4)
yb      = Assembler<recipe=transport-belt>                   @(11, 10)
rb      = Assembler<recipe=fast-transport-belt>              @(17, 10)
ys      = Assembler<recipe=splitter>                         @(11, 16)
rs      = Assembler<recipe=fast-splitter>                    @(17, 16)
yu_c    = Chest<provider, limit=2>                           @(11, 1)
ru_c    = Chest<provider, limit=2>                           @(17, 1)
yb_c    = Chest<provider, limit=2>                           @(10, 7)
rb_c    = Chest<provider, limit=2>                           @(16, 7)
ys_c    = Chest<provider, limit=2>                           @(12, 19)
rs_c    = Chest<provider, limit=2>                           @(18, 19)

gy      = Assembler<recipe=iron-gear-wheel>                  @(5, 10)
gr1     = Assembler<recipe=iron-gear-wheel>                  @(23, 4)
gr2     = Assembler<recipe=iron-gear-wheel>                  @(23, 10)
gr3     = Assembler<recipe=iron-gear-wheel>                  @(22, 18)
gi      = Assembler<recipe=iron-gear-wheel>                  @(35, 10)
gl      = Assembler<recipe=iron-gear-wheel>                  @(29, 22)

cy      = Assembler<recipe=electronic-circuit>               @(10, 20)
cr      = Assembler<recipe=electronic-circuit>               @(17, 22)
ci      = Assembler<recipe=electronic-circuit>               @(41, 10)
ky      = Assembler<recipe=copper-cable>                     @(5, 22)
kr      = Assembler<recipe=copper-cable>                     @(23, 22)
ki      = Assembler<recipe=copper-cable>                     @(47, 10)
ki2     = Assembler<recipe=copper-cable>                     @(42, 14)

fins    = Assembler<recipe=fast-inserter>                    @(29, 4)
ins     = Assembler<recipe=inserter>                         @(29, 10)
lins    = Assembler<recipe=long-handed-inserter>             @(29, 16)
asm     = Assembler<recipe=assembling-machine-1>             @(35, 4)
drill   = Assembler<recipe=electric-mining-drill>            @(35, 16)
fins_c  = Chest<provider, limit=2>                           @(29, 1)
ins_c   = Chest<provider, limit=2>                           @(32, 10)
lins_c  = Chest<provider, limit=2>                           @(30, 19)
asm_c   = Chest<provider, limit=2>                           @(35, 1)
drill_c = Chest<provider, limit=2>                           @(35, 19)

pipe    = Assembler<recipe=pipe>                             @(1, 4)
ptg     = Assembler<recipe=pipe-to-ground>                   @(5, 4)
pipe_c  = Chest<provider, limit=2>                           @(1, 1)
ptg_c   = Chest<provider, limit=2>                           @(5, 1)

few     = Chest<requester, item=iron-plate, rate=2/s>        @(8, 9)
fem     = Chest<requester, item=iron-plate, rate=2/s>        @(26, 10)
fee     = Chest<requester, item=iron-plate, rate=2/s>        @(38, 10)
cuin    = Chest<requester, item=copper-plate, rate=1.5/s>    @(8, 22)
cue     = Chest<requester, item=copper-plate, rate=1/s>      @(45, 10)

net few: few -> pipe, ptg, gy, yb, yu, ys, cy
net fem: fem -> gr1, gr2, gr3, cr, gl, ins, fins, lins
net fee: fee -> gi, ci, asm, drill
net cu: cuin -> ky, kr
net cue: cue -> ki, ki2
net caby: ky -> cy
net cabr: kr -> cr
net cabi: ki, ki2 -> ci
net gyo: gy -> yb
net gr1o: gr1 -> ru
net gr2o: gr2 -> rb
net gr3o: gr3 -> rs
net gio: gi -> ins, asm, drill
net glo: gl -> lins
net cyo: cy -> ys
net cro: cr -> rs
net cio: ci -> ins, fins, asm, drill
net ybo: yb -> yu, ys, rb, yb_c
net yuo: yu -> ru, yu_c
net yso: ys -> rs, ys_c
net rbo: rb -> rb_c
net ruo: ru -> ru_c
net rso: rs -> rs_c
net inso: ins -> fins, lins, ins_c
net finso: fins -> fins_c
net linso: lins -> lins_c
net asmo: asm -> asm_c
net drillo: drill -> drill_c
net pipeo: pipe -> ptg, pipe_c
net ptgo: ptg -> ptg_c
"""),
    Job("module_8ports", "a sealed module with eight ports", 3, """
module Parts box (0,0) (23,15) {
  port fe_a  : in iron-plate @(0, 2, w)
  port fe_b  : in iron-plate @(0, 8, w)
  port cu    : in copper-plate @(0, 13, w)
  port g_out : out iron-gear-wheel @(23, 1, e)
  port p_out : out pipe @(23, 4, e)
  port s_out : out iron-stick @(23, 7, e)
  port k_out : out copper-cable @(23, 10, e)
  port c_out : out electronic-circuit @(23, 13, e)
  ga = Assembler<recipe=iron-gear-wheel> @(5, 1)
  pa = Assembler<recipe=pipe> @(11, 1)
  sa = Assembler<recipe=iron-stick> @(17, 1)
  ka = Assembler<recipe=copper-cable> @(5, 12)
  ca = Assembler<recipe=electronic-circuit> @(13, 12)
  net fa: fe_a -> ga, pa
  net fb: fe_b -> sa, ca
  net cu: cu -> ka
  net k:  ka -> ca, k_out
  net g:  ga -> g_out
  net p:  pa -> p_out
  net s:  sa -> s_out
  net c:  ca -> c_out
}
s1 = Chest<requester, item=iron-plate, rate=3/s> @(0, 0)
s2 = Chest<requester, item=iron-plate, rate=3/s> @(0, 12)
s3 = Chest<requester, item=copper-plate, rate=3/s> @(0, 22)
m  = Parts @(8, 4)
b1 = Chest<provider> @(44, 0)
b2 = Chest<provider> @(44, 6)
b3 = Chest<provider> @(44, 12)
b4 = Chest<provider> @(44, 18)
b5 = Chest<provider> @(44, 24)
net a1: s1 -> m.fe_a
net a2: s2 -> m.fe_b
net a3: s3 -> m.cu
net o1: m.g_out -> b1
net o2: m.p_out -> b2
net o3: m.s_out -> b3
net o4: m.k_out -> b4
net o5: m.c_out -> b5
"""),
    Job("crossing", "three nets crossing round a machine", 8, """
w1 = Chest<requester, item=iron-plate, rate=5/s> @(0, 20)
e1 = Chest<provider> @(44, 22)
n1 = Chest<requester, item=copper-plate, rate=5/s> @(20, 0)
s1 = Chest<provider> @(23, 44)
d1 = Chest<requester, item=coal, rate=5/s> @(2, 2)
d2 = Chest<provider> @(42, 42)
x  = Assembler<recipe=iron-gear-wheel> @(22, 22)
net fe: w1 -> e1
net cu: n1 -> s1
net co: d1 -> d2
"""),
    # -- 50-benchfix: one case each that the design truly bounds by its sink and by its corridor,
    # in a fixed box (the shortfall report must call both design-bound, by that bound)
    Job("sink_bound", "a chest walled in to one hand tile (design: sink)", 3, """
src = Chest<requester, item=iron-plate, rate=8/s> @(1, 5)
dst = Chest<provider> @(15, 5)
""" + "".join(f"w{i} = Chest<storage> @({x}, {y})\n" for i, (x, y) in enumerate(
        [(16, 5), (15, 4), (15, 6), (17, 5), (15, 3), (15, 7)])) + """
net a: src -> dst
""", bounds=(0, 0, 20, 12)),
    Job("corridor_bound", "32/s through a one-tile gap in a wall 8 thick (design: corridor)",
        5, "".join(f"s{i} = Chest<requester, item=iron-plate, rate=8/s> @(1, {y})\n"
                   f"d{i} = Chest<provider, rate=8/s> @(27, {y})\n" for i, y in enumerate((2, 5, 9, 12)))
        + "".join(f"w{x}_{y} = Chest<storage> @({x}, {y})\n"
                  for x in range(11, 19) for y in range(16) if y != 7)
        + "net a: s0, s1, s2, s3 -> d0, d1, d2, d3\n", bounds=(0, 0, 30, 16)),
    # -- 5.0 W1: the hourglass (tools/hourglass.py's shape: a column of producers, a column of
    # consumers, one net from every producer to every consumer). The seconds were chosen first
    # (8, the bench's dearest job), then the size to fit them: 10 producers at 2/s to 10
    # consumers 20 tiles away is 20/s, more than one belt carries, so only a route two belts
    # wide somewhere meets it. Routed as every other job is, with no word on the call: one
    # trunk carries 13.5/s, and the short line names the lane and the rung that is off ("design:
    # rung 2 (lanes) is off": since 12-07 only rung 1 climbs by default; the ladder word
    # ``would`` has the line say what width would buy, "width 4 fits and would meet it", and
    # with ``width auto`` and the rungs below it on it is laid, 20 of 20/s). The job for the
    # width rung (the finish, W14).
    Job("hourglass", "an hourglass: 10 producers to 10 consumers, 20/s (above one belt)", 8,
        "".join(f"p{i} = Chest<requester, item=iron-plate, rate=2/s> @(0, {2 * i})\n"
                f"c{i} = Chest<provider, rate=2/s> @(20, {2 * i})\n" for i in range(10))
        + "net plates: " + ", ".join(f"p{i}" for i in range(10)) + " -> "
        + ", ".join(f"c{i}" for i in range(10)) + "\n", bounds=(-8, -8, 29, 28)),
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
    from fkcore import centres, connect, expand, lang, route, routed
    from fkcore.elaborate import elaborate
    t0 = time.perf_counter()
    f = lang.parse(job.text, f"{job.name}.fk")
    flat = elaborate(f, dict(f.modules), cat, job.name)
    lay, _notes = expand.expand_factory(flat, cat)
    lay = centres.enter(lay, cat)        # the router's record; job.bounds are the router's box
    rec.source, before = job.name, len(rec.nets)
    r = route.route_layout(flat, lay, cat, bounds=job.bounds)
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
        import shortfall
        rr = routed.solve(flat, r.layout, cat)
        checks = routed.notes(rr, job.name)
        rows, short = {}, []
        for net in flat.nets:
            for item in flat.nets[net].items:
                per = shortfall.design_asks(flat, rr, net, item, cat)
                if not per:           # into a sealed module's port: judged inside it
                    continue
                asked = sum(a for _k, a, _g in per)
                got = sum(g for _k, _a, g in per)
                rows[f"{net}:{item}"] = [round(asked, 3) if asked != float("inf") else "inf",
                                         round(got, 3)]
                if shortfall.short_of(flat, per):
                    frac = 0.0 if asked == float("inf") else (got / asked if asked else 0.0)
                    ask = "unbounded" if asked == float("inf") else f"{asked:.2f}"
                    short.append((frac, f"{net} {got:.2f}/{ask}"))
        bad = sorted({c.code for c in checks if c.code in ("too-thin", "WRONG-LANE")})
        thr = "ok" if not short and not bad else \
            "; ".join(([f"short {min(short)[1]}" + (f" (+{len(short) - 1} nets)"
                                                    if len(short) > 1 else "")]
                       if short else []) + bad)
        t_judged = time.perf_counter()      # the shortfall's own time is kept out of secs
        try:                                # the shortfall report (--short): design or router
            falls = shortfall.analyse(flat, r.layout, cat, rr=rr, checks=checks,
                                      bounds=job.bounds)
        except Exception as exc:            # noqa: BLE001 - reported in its place
            falls = [{"error": f"{type(exc).__name__}: {exc}"}]
    except Exception as exc:                # noqa: BLE001 - a judge error is the verdict
        rows, thr, falls = {}, f"error {type(exc).__name__}: {exc}", []
        t_judged = time.perf_counter()
    return {"job": job.name, "shape": job.shape, "budget": job.budget,
            "outcome": "routed" if not r.failed else "failed",
            "failed": {n: str(w)[:160] for n, w in r.failed.items()},
            "nets": len(r.routed) + len(r.failed), "secs": round(t_judged - t0, 3),
            "short_secs": round(time.perf_counter() - t_judged, 3),
            "route_secs": round(t_route, 3), "carriers": carriers, "engines": engines,
            "connect": conn, "throughput": thr, "rates": rows, "short": falls}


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
        try:
            line = self.q.get(timeout=START_BUDGET)
        except queue.Empty:
            self.kill()
            raise RuntimeError(f"the worker did not start within {START_BUDGET:g} s") from None
        if line is None or line.strip() != "ready":
            self.kill()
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
        t0 = time.perf_counter()
        try:
            if w is None:                   # a start (or a restart after a TIMEOUT) that fails
                w = Worker(log)             # marks this job and the bench goes on
            res = w.ask(job)
        except queue.Empty:
            if w is not None:
                w.kill()
            w = None
            res = {"job": job.name, "shape": job.shape, "budget": job.budget,
                   "outcome": "TIMEOUT", "secs": round(time.perf_counter() - t0, 1),
                   "error": f"still running at its budget of {job.budget:g} s: killed"}
        except (RuntimeError, OSError, ValueError) as exc:
            if w is not None:
                w.kill()
            w = None
            res = {"job": job.name, "shape": job.shape, "budget": job.budget, "outcome": "error",
                   "error": f"worker: {exc}"}
        res["wall"] = round(time.perf_counter() - t0, 3)
        out.append(res)
        echo(line(res))
    if w is not None:
        w.kill()
    return out


def _falls(res):
    """A job's shortfall rows, without the judge's errors."""
    return [r for r in res.get("short") or [] if "verdict" in r]


def _fall_word(res):
    rows = _falls(res)
    return ", ".join(f"{r['net']}{':' + r['item'] if r['item'] else ''} {r['verdict']}/{r['by']}"
                     for r in rows) or "none"


def short_report(results, echo=print):
    """--short: per job each shortfall, design- or router-bound; then the headline."""
    sys.path.insert(0, HERE)
    import shortfall
    echo("\nshortfalls (design-bound: a bound under the ask; router-bound: the element at "
         "capacity)")
    groups = []
    for res in results:
        if res.get("outcome") not in ("routed", "failed"):
            continue
        rows = _falls(res)
        errs = [r["error"] for r in res.get("short") or [] if "error" in r]
        groups.append(rows)
        echo(f"  {res['job']:<18} " + ("full rate" if not rows and not errs else
                                     f"{len(rows)} short")
             + (f"  (judge error: {errs[0][:100]})" if errs else ""))
        for r in rows:
            echo(f"    {shortfall.line(r)}")
    h = shortfall.headline(groups)
    echo("\n" + shortfall.headline_text(h, "jobs"))
    return h


def _rate(r):
    """[asked, got] -> 'got/asked'."""
    if r is None:
        return "-"
    return f"{r[1]:g}/{r[0]:g}" if r[0] != "inf" else f"{r[1]:g}/unbounded"


def _same_rate(x, y, tol=1e-3):
    if x is None or y is None:
        return x is y
    return all(a == b if "inf" in (a, b) else abs(a - b) <= tol * max(1.0, abs(a), abs(b))
               for a, b in zip(x, y))


def problems(results):
    """[text] per job the exit status counts: a failed route, an open net or a leak, a judge or
    worker error, a TIMEOUT."""
    out = []
    for r in results:
        name = r.get("job", "?")
        if r.get("outcome") in ("TIMEOUT", "error"):
            out.append(f"{name}: {r['outcome']} {r.get('error', '')}"[:160])
            continue
        if r.get("outcome") != "routed":
            out.append(f"{name}: failed {', '.join(r.get('failed') or {})}")
        if r.get("connect") != "ok":
            out.append(f"{name}: connect {r.get('connect')}")
        if str(r.get("throughput", "")).startswith("error"):
            out.append(f"{name}: judge {r['throughput']}"[:160])
        errs = [x["error"] for x in r.get("short") or [] if "error" in x]
        if errs:
            out.append(f"{name}: shortfall judge {errs[0]}"[:160])
    return out


def engine():
    """What runs the lane search's legs here, for the header: ``fkroute <version>`` when the
    kernel found is the one ``lanesearch.KERNEL`` names, else ``python`` with why (no fkroute,
    FK_NATIVE=0); another version found first on the path is ``lanesearch.KernelMismatch``,
    raised here before any job runs. The worker imports the same tree with the same
    environment, so this is its answer too."""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from fkcore import lanesearch
    if lanesearch.native_on():
        return f"fkroute {lanesearch.KERNEL}"
    if os.environ.get("FK_NATIVE", "1") == "0":
        return "python (FK_NATIVE=0)"
    return f"python (no fkroute; lanesearch wants {lanesearch.KERNEL})"


def diff(a, b, echo=print):
    old, new = {r["job"]: r for r in a["jobs"]}, {r["job"]: r for r in b["jobs"]}
    changed = 0
    if a.get("engine") != b.get("engine") and (a.get("engine") or b.get("engine")):
        echo(f"  legs by {a.get('engine') or '?'} -> {b.get('engine') or '?'}")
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
        if "short" in o and "short" in n and _fall_word(o) != _fall_word(n):
            what.append(f"shortfalls {_fall_word(o)} -> {_fall_word(n)}")
        if o.get("carriers") != n.get("carriers"):
            what.append(f"carriers {_carry(o.get('carriers', {}))} -> {_carry(n.get('carriers', {}))}")
        orates, nrates = o.get("rates") or {}, n.get("rates") or {}
        for key in sorted(set(orates) | set(nrates)):
            x, y = orates.get(key), nrates.get(key)
            if not _same_rate(x, y):
                what.append(f"{key} {_rate(x)} -> {_rate(y)}")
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
    ap.add_argument("--short", action="store_true",
                    help="each shortfall, design- or router-bound (always in --json)")
    ap.add_argument("--report-only", action="store_true",
                    help="exit 0 whatever failed (the report is the result)")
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
    legs = engine()
    print(f"route_bench: {len(jobs)} jobs, budget {budget:g} s, legs by {legs}")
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
    head_short = short_report(results, echo=print if a.short else (lambda *_a: None))
    if a.json:
        data = {"tool": "route_bench", "version": 1, "head": head(),
                "date": time.strftime("%Y-%m-%d %H:%M"), "secs": total, "budget": budget,
                "engine": legs,
                "shortfall": head_short, "jobs": results}
        with open(a.json, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print(f"wrote {a.json}")
    bad = problems(results)
    for p in bad:
        print(f"  problem: {p}")
    if a.report_only:
        return 0
    return 1 if bad else (0 if total <= budget else 3)


if __name__ == "__main__":
    sys.exit(main())
