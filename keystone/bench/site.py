"""The core on its real ground: python3.12 keystone/bench/site.py [LAYOUT.fkp]
The core stands in world cells (bench/core_gen.py). Without a layout: what of keystone/fields/core.ground lies under each block of
the grown core as placed, under each piece of ground kept for growth, and under the bench's sources and ports. With a compiled
layout: its pieces on water, cliff or rock (there must be none), on ore and on trees."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
from collections import Counter
from fk.api import *
import core_gen as G
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "core.ground"))
bad = frozenset(set(g.blocking()) | g.cliffs | {c for v in g.rocks.values() for c in v})
ore = {c: k for k, v in g.resources.items() for c in v}
cat = Catalog.load()
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
def under(cells):
    c = Counter()
    for p in cells:
        if p in bad: c["water/cliff/rock"] += 1
        elif p in ore: c[ore[p]] += 1
        elif p in g.trees: c["trees"] += 1
        if not (g.box[0] <= p[0] <= g.box[2] and g.box[1] <= p[1] <= g.box[3]): c["unread"] += 1
    return dict(c)
if len(sys.argv) > 1:
    lay = read_layout(sys.argv[1])
    at = {c: k for k, e in lay.entities.items() for c in lay.cells(cat, e)}
    hit = sorted(c for c in at if c in bad)
    print("pieces", len(lay.entities), "x", min(x for x, y in at), max(x for x, y in at), "y", min(y for x, y in at), max(y for x, y in at))
    print("on water, cliff or rock:", len(hit), [(c, at[c]) for c in hit[:10]])
    print("cells on ore:", dict(Counter(ore[c] for c in at if c in ore)), " on trees:", sum(c in g.trees for c in at))
    print("west of x 66:", sum(x < 66 for x, y in at), " over a kept piece of ground:", {n: len(box(*b) & set(at)) for n, b in G.ROOM.items() if box(*b) & set(at)})
else:
    d = elaborate(os.path.join(ROOT, "keystone", "core_grown.fk")); lay = standing_layout(d)
    cells = {}
    for k, e in lay.entities.items(): cells.setdefault(k.split("/")[0].split(".")[0], []).extend(lay.cells(cat, e))
    for n, c in cells.items():
        x0, y0, x1, y1 = min(x for x, y in c), min(y for x, y in c), max(x for x, y in c), max(y for x, y in c)
        if n in G.BLOCKS: print(f"{n:10} x {x0}..{x1} y {y0}..{y1}: pieces {under(c)}; its box {under(box(x0, y0, x1, y1))}")
        elif under(c): print(f"{n:10} {under(c)}")
    for n, b in G.ROOM.items(): print(f"kept {n:14} {b}: {under(box(*b))}")
    for n in G.NEIGHBOURS:
        p = os.path.join(ROOT, n)
        if not os.path.exists(p): print("not here:", n); continue
        o = read_layout(p); taken = {c for e in o.entities.values() for c in o.cells(cat, e)}
        here = {c for v in cells.values() for c in v}
        print(f"{n}: blocks on {len(here & taken)} of its cells; kept ground", {r: len(box(*b) & taken) for r, b in G.ROOM.items() if box(*b) & taken})
    for n, x in ((f"{gr}{k}", v[1] + k) for gr, v in G.GROUPS.items() if v[3] == "head" for k in range(v[2])):
        print(f"head {n} x {x}: source cells {under(box(x, G.NORTH - 7, x, G.NORTH - 1))}; bus column {under(box(x, G.NORTH, x, G.SOUTH))}")
    for n, fluid, (x, y), side, rate in G.PIPES:
        print(f"head {n} ({x}, {y}): {under([(x, y), (x, y - 1 if side == 'n' else y + 1)])}")
    for px, py in G.PORTS: print(f"bench port {(px, py)}: {under(box(px, py, px + 6, py + 3))}")
