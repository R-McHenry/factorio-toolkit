"""Compile the trunk of the second eastern iron district.
    python3.12 keystone/bench/trunk_iron2_make.py      -> .game/mod/trunk-iron2.fkp   (after iron_east2_make.py)
The router keeps off water, cliffs, rocks and ore (keystone/fields/middle.ground and east.ground), phase one, the nuclear
piece, the western copper and the district (read from their layouts), the kit's corner, the bus and its way south, the ground
core_gen.py keeps for later rows, and the second free iron place of the iron join."""
import os, sys, time
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
T = time.time()
def say(*a): print(f"[{time.time() - T:6.1f}]", *a, flush=True)
MOD = os.path.join(ROOT, ".game", "mod")
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
cat = Catalog.load()
grounds = [read_terrain(os.path.join(ROOT, "keystone", "fields", n + ".ground")) for n in ("middle", "east")]
hard = set().union(*(set(g.blocking()) | g.cliffs for g in grounds))
rocks = {c for g in grounds for v in g.rocks.values() for c in v}
ore = {c for g in grounds for v in g.resources.values() for c in v}
def cells_of(layout): return {c for e in layout.entities.values() for c in layout.cells(cat, e)}
others = set()
for name in ("whole2", "nuclear_new", "copper-west-new", "iron-east2"):
    others |= cells_of(read_layout(os.path.join(MOD, name + ".fkp")))
room = {"kit": (-60, -24, 70, 92), "bus": (64, -255, 128, 480), "circuits row 2": (164, -214, 232, -193),
        "plastic row 2": (162, -134, 208, -123), "red row 2": (172, -69, 310, -52), "refinery +4": (235, -171, 370, -151),
        "plastic +5": (181, -149, 195, -137), "iron place 2": (80, -290, 84, -290)}
kept = set().union(*(box(*b) for b in room.values()))
off = frozenset(hard | rocks | ore | others | kept)
d = elaborate(os.path.join(ROOT, "keystone", "fields", "trunk_iron2.fk")); t = asks(d)
say("elaborated", len(d.findings), "findings")
opts = Options(keep_off=off, effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))
r = route(d, standing_layout(d), t, options=opts)
say("routed")
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if x.code != "unmated": print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
say("verdict", "complete" if j.verdict.complete else j.verdict)
layout = r.layout
found = [f for g in grounds for f in check_ground(layout, g)]
for f in found[:10]: print("  ground", f.where, f.msg[:250])
say("ground findings", len(found))
hit = [(k, c) for k, e in layout.entities.items() for c in layout.cells(cat, e) if c in off]
say("pieces on water, cliff, rock, ore, kept ground or another's cells:", hit[:8] or "none")
write_layout(layout, os.path.join(MOD, "trunk-iron2.fkp"))
c = [c for e in layout.entities.values() for c in layout.cells(cat, e)]
say("x", min(x for x, y in c), max(x for x, y in c), "y", min(y for x, y in c), max(y for x, y in c))
say("written", len(layout.entities), dict(Counter(e.name for e in layout.entities.values())))
