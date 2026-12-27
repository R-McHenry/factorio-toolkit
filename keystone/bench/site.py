"""Where the core can stand on the real ground: python3.12 keystone/bench/site.py [X,Y ...]
Lays the grown core's blocks, their growth room and the bus over keystone/fields/middle.ground and counts what lies under them
(water and cliffs, ore of the fields, the opening's ground by the kit). With offsets given it says what lies under which block."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
from collections import Counter
from fk.api import *
import core_gen as G
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "middle.ground")); bx = g.box
ore = {c: k for k, v in g.resources.items() for c in v}; bad = set(g.blocking()) | set(g.cliffs)
d = elaborate(os.path.join(ROOT, "keystone", "core_grown.fk")); lay = standing_layout(d); cat = Catalog.load()
ext = {}
for k, e in lay.entities.items():
    n = k.split("/")[0].split(".")[0]
    for x, y in lay.cells(cat, e):
        a = ext.get(n, (x, y, x, y)); ext[n] = (min(a[0], x), min(a[1], y), max(a[2], x), max(a[3], y))
box = {n: b for n, b in ext.items() if n in G.BLOCKS}
box["bus"] = (118, 0, 210, G.HEIGHT)
box["circuits row 2"] = (212, 44, 280, 65); box["red rows"] = (212, 150, 350, 186); box["plastic row 2"] = (214, 111, 260, 122)
box.update(G.GROWTH)
cells = {n: [(x, y) for x in range(b[0], b[2] + 1) for y in range(b[1], b[3] + 1)] for n, b in box.items()}
HOME = (-60, -24, 78, 92)   # the opening's small fields and the kit
def under(ox, oy, n):
    c = Counter()
    for x, y in cells[n]:
        p = (x + ox, y + oy)
        if p in bad: c["blocked"] += 1
        if p in ore: c[ore[p]] += 1
        if HOME[0] <= p[0] <= HOME[2] and HOME[1] <= p[1] <= HOME[3]: c["home"] += 1
        if not (bx[0] <= p[0] <= bx[2] and bx[1] <= p[1] <= bx[3]): c["unseen"] += 1
    return c
if len(sys.argv) > 1:
    for n, b in box.items(): print(n, b)
    for a in sys.argv[1:]:
        ox, oy = map(int, a.split(","))
        print(a, {n: dict(u) for n in box if (u := under(ox, oy, n))})
else:
    pts = {p for v in cells.values() for p in v}; w = {p: 1 for p in bad} | {p: 1 for p in ore}
    w = {(x, y): 1 for x, y in w} ; s = []
    for ox in range(-64, 0, 4):
        for oy in range(-400, 0, 4):
            s.append((sum((x + ox, y + oy) in pts or 0 for x, y in ()) + sum((x - ox, y - oy) in pts for x, y in w), ox, oy))
    for r in sorted(s)[:25]: print(*r)
