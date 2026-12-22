"""python lab/ground.py X0 Y0 X1 Y1 [FILE...]: what the plan's districts put there, all together: belts as arrows, splitters S,
u/n under in/out, p pipe, h heat pipe, * pole, i hand, else a letter"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
from make_all import ORDER
x0, y0, x1, y1 = map(int, sys.argv[1:5])
g = {}
for n in sys.argv[5:] or [n for n in ORDER if n not in SCAFFOLD]:
    p = os.path.join(OUT, n + ".fkp")
    if not os.path.exists(p):
        continue
    l = read_layout(p)
    for e in l.entities.values():
        d = {0: "^", 4: ">", 8: "v", 12: "<"}.get(l.dir(e) or 0, "?")
        a = dict(e.attrs)
        s = d if e.name.endswith("transport-belt") else "S" if "splitter" in e.name else ("u" if a.get("type") == "input" else "n") if "underground-belt" in e.name \
            else "h" if e.name == "heat-pipe" else "p" if "pipe" in e.name else "*" if is_pole(e) else "i" if "inserter" in e.name else e.name[0].upper()
        for c in l.cells(CAT, e):
            g[tuple(c)] = s
for y in range(y0, y1 + 1):
    print("%5d %s" % (y, "".join(g.get((x, y), ".") for x in range(x0, x1 + 1))))
