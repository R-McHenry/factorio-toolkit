"""Compile the links (water, crude, stone brick and the poles that join the base) -> .game/mod/links.fkp
    python3.12 keystone/bench/links_make.py [route]
The router keeps off water, cliffs, rocks, the room core_gen.py keeps for growth and every cell of the five standing layouts
and of the grown power plant."""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
from fk.api import *
import core_gen as G
force(research="logistics")
T = time.time()
def say(*a): print(f"[{time.time() - T:6.1f}]", *a, flush=True)
MOD = os.path.join(ROOT, ".game", "mod")
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "links.ground"))
ground = set(g.blocking()) | g.cliffs | {c for cells in g.rocks.values() for c in cells}
cat = Catalog.load()
def cells_of(layout): return {c for e in layout.entities.values() for c in layout.cells(cat, e)}
others = {}
for name in ("core", "iron-east", "copper-east", "trunks-east", "power-4-4", "power-6-4"):
    p = os.path.join(MOD, name + ".fkp")
    if os.path.exists(p): others.update({c: name for c in cells_of(read_layout(p))})
    else: say("not here:", name)
room = set().union(*(box(*v) for v in G.ROOM.values()))
off = frozenset(ground | set(others) | room)
d = elaborate(os.path.join(ROOT, "keystone", "fields", "links.fk")); t = asks(d)
say("elaborated", len(d.findings), "findings")
opts = Options(keep_off=off, effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt", inserters=("inserter", "fast-inserter"))))
start = standing_layout(d)
for k, e in start.entities.items():
    both = set(start.cells(cat, e)) & off
    if both: say("  a piece stands on kept ground:", k, e.name, sorted(both)[:3], {others.get(c) for c in both})
r = route(d, start, t, options=opts)
say("routed")
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if x.code != "unmated": print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:400])
say("verdict", j.verdict)
layout = r.layout
hit = [(k, c) for k, e in layout.entities.items() for c in layout.cells(cat, e) if c in off]
say("pieces on kept ground:", len(hit), hit[:8])
for f in check_ground(layout, g)[:10]: say("  ground", f.where, f.msg[:200])
os.makedirs(MOD, exist_ok=True)
write_layout(layout, os.path.join(MOD, "links.routed.fkp"))
say("written", len(layout.entities))
if os.environ.get("ROWS"):
    print([a for a in dir(j) if not a.startswith("_")])
    for n in j.nets: 
        if "more" in str(n) or "fuel" in str(n): print(n)
