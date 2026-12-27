"""Compile the western copper trunk on its real ground.
    python3.12 keystone/bench/trunk_west_make.py      -> .game/mod/trunk-west.fkp   (after copper_west_make.py)
The router keeps off water, cliffs, rocks and ore (keystone/fields/trunk_west.ground), phase one, the nuclear piece and the
district (read from their layouts), the kit's corner, the ground west and south of the bus kept for later, and the two free
iron places of the iron join."""
import os, sys, time
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research=["logistics", "advanced-material-processing-2"])
T = time.time()
def say(*a): print(f"[{time.time() - T:6.1f}]", *a, flush=True)
MOD = os.path.join(ROOT, ".game", "mod")
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
cat = Catalog.load()
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "trunk_west.ground"))
ground = set(g.blocking()) | g.cliffs | {c for v in g.rocks.values() for c in v}
ore = {c for v in g.resources.values() for c in v}
def cells_of(layout): return {c for e in layout.entities.values() for c in layout.cells(cat, e)}
others = set()
for name in ("whole2", "nuclear_new", "copper-west"):
    others |= cells_of(read_layout(os.path.join(MOD, name + ".fkp")))
kit = box(-60, -24, 70, 92)
# kept: the bus and its way south, the core's ground, the clean ground just west of the bus, the iron join's free places
# (from the east, rows -299 and -290) and the eastern way the plan keeps for the district's second half
later = {(80, -296), (80, -290)}
kept = kit | box(-60, -240, 140, 255) | box(64, -255, 128, 255) | later | box(-293, 252, -200, 300)
off = frozenset(ground | ore | others | kept)
d = elaborate(os.path.join(ROOT, "keystone", "fields", "trunk_west.fk")); t = asks(d)
say("elaborated", len(d.findings), "findings")
opts = Options(keep_off=off, effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))
r = route(d, standing_layout(d), t, options=opts)
say("routed")
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if x.code != "unmated": print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
say("verdict", "complete" if j.verdict.complete else j.verdict)
layout = r.layout
found = check_ground(layout, g)
for f in found[:10]: print("  ground", f.where, f.msg[:250])
say("ground findings", len(found))
hit = [(k, c) for k, e in layout.entities.items() for c in layout.cells(cat, e) if c in off]
say("pieces on water, cliff, rock, ore, kept ground or another's cells:", hit[:8] or "none")
write_layout(layout, os.path.join(MOD, "trunk-west.fkp"))
c = [c for e in layout.entities.values() for c in layout.cells(cat, e)]
say("x", min(x for x, y in c), max(x for x, y in c), "y", min(y for x, y in c), max(y for x, y in c))
say("written", len(layout.entities), dict(Counter(e.name for e in layout.entities.values())))
