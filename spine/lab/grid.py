"""A stretch of a layout in letters, to find room in it: python lab/grid.py LAYOUT X0,Y0,X1,Y1 [arrows]     (belts as > v < ^, undergrounds in ) / out ])"""
import sys, os
sys.path.insert(0, "C:/fk/spine")
from base import *
S = {"belt": "=", "splitter": "%", "underground": "u", "drill": "D", "recycler": "R", "assembling": "A", "inserter": "i", "pole": "p", "substation": "S", "chest": "c", "chemical": "C", "roboport": "P",
     "accumulator": "a", "tank": "T", "pipe-to": "u", "pipe": "|", "engine": "E", "boiler": "B", "rod": "l", "furnace": "F", "foundry": "F", "beacon": "b", "turret": "t", "lamp": "o"}
l = read_layout(os.path.join(OUT, sys.argv[1] + ".fkp")); x0, y0, x1, y1 = map(int, sys.argv[2].split(",")); g = {}
for e in l.entities.values():
    for c in l.cells(CAT, e):
        g[tuple(c)] = next((v for k, v in S.items() if k in e.name), "?")
if sys.argv[3:]:
    for e in l.entities.values():
        if "belt" in e.name and "splitter" not in e.name:
            d = "NESW"[(l.dir(e) or 0) // 4]
            g[tuple(l.xy(e))] = {"N": "^", "E": ">", "S": "v", "W": "<"}.get(str(d), "=") if "under" not in e.name else ("i" if e.attr("ug") == "in" else "o")
print("     " + "".join(str(abs(x) // 10 % 10) if x % 10 == 0 else " " for x in range(x0, x1 + 1)))
for y in range(y0, y1 + 1):
    print("%4d " % y + "".join(g.get((x, y), ".") for x in range(x0, x1 + 1)))
