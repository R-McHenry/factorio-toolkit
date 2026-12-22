"""The base's districts drawn as letters from their files: python lab/map.py X0 Y0 X1 Y1"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
from make_all import ORDER
AB = {"transport-belt": "=", "underground-belt": "u", "splitter": "s", "fast-transport-belt": "=", "inserter": "i", "fast-inserter": "i", "long-handed-inserter": "i",
      "small-electric-pole": "o", "medium-electric-pole": "o", "big-electric-pole": "O", "pipe": "~", "pipe-to-ground": "~"}
x0, y0, x1, y1 = map(int, sys.argv[1:])
from fk.facts.catalog import Catalog
CAT = Catalog.load()
occ = {}
for f in ORDER:
    p = os.path.join(OUT, f + ".fkp")
    if os.path.exists(p):
        l = read_layout(p)
        for k, e in l.entities.items():
            for c in l.cells(CAT, e):
                occ[tuple(c)] = AB.get(e.name, e.name[0].upper())
print("     from x", x0)
for y in range(y0, y1 + 1):
    print(f"{y:4} " + "".join(occ.get((x, y), ".") for x in range(x0, x1 + 1)))
