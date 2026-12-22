"""python lab/grid.py NAME X0 Y0 X1 Y1: a compiled layout as letters (p pipe, u underground, h heat pipe, b belt, i hand, * pole)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
l = read_layout(os.path.join(OUT, sys.argv[1] + ".fkp"))
x0, y0, x1, y1 = map(int, sys.argv[2:6])
sym = {"pipe": "p", "pipe-to-ground": "u", "heat-pipe": "h"}
g = {}
for e in l.entities.values():
    n = e.name
    for c in l.cells(CAT, e):
        g[tuple(c)] = sym.get(n) or ("*" if "pole" in n else "b" if "belt" in n else "i" if "inserter" in n else n[0].upper())
for y in range(y0, y1 + 1):
    print("%5d" % y, "".join(g.get((x, y), ".") for x in range(x0, x1 + 1)))
