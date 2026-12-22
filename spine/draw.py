"""A layout drawn as text, offline: python draw.py NAME X0,Y0,X1,Y1   (belts as arrows, u undergrounds, S splitters)"""
import sys
from base import *
l = read_layout(os.path.join(OUT, sys.argv[1] + ".fkp"))
x0, y0, x1, y1 = map(int, sys.argv[2].split(","))
g = {}
for k, e in l.entities.items():
    ch = {"transport-belt": {0: "^", 4: ">", 8: "v", 12: "<"}.get(l.dir(e), "b"), "underground-belt": "u", "splitter": "S", "pipe": "=", "pipe-to-ground": "H"}.get(e.name, e.name[0].upper())
    for c in l.cells(CAT, e):
        g[tuple(c)] = ch
print("    " + "".join(str(x // 10 % 10) if x % 10 == 0 else " " for x in range(x0, x1 + 1)))
for y in range(y0, y1 + 1):
    print(f"{y:4}", "".join(g.get((x, y), ".") for x in range(x0, x1 + 1)), sep="")
