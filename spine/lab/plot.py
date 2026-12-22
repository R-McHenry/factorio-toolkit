"""A planet's ground as characters: python lab/plot.py PLANET X0,Y0,X1,Y1 [STEP]"""
import sys
from fk.api import read_terrain
p, (x0, y0, x1, y1), d = sys.argv[1], map(int, sys.argv[2].split(",")), int(sys.argv[3]) if len(sys.argv) > 3 else 2
t = read_terrain(f"ground-{p}.txt")
wet, cl = frozenset(t.blocking()), frozenset(t.cliffs)
rocks = {c for v in t.rocks.values() for c in v} | set(t.trees)
ores = {c: n[0].upper() for n, v in t.resources.items() for c in v}
print("       " + "".join("|" if ((x - x0) // d) % 10 == 0 else " " for x in range(x0, x1 + 1, d)), "from", x0, "step", d)
for y in range(y0, y1 + 1, d):
    l = ""
    for x in range(x0, x1 + 1, d):
        c = {(x + i, y + j) for i in range(d) for j in range(d)}
        l += "~" if c & wet else "#" if c & cl else next((ores[q] for q in c if q in ores), None) or ("," if c & rocks else ".")
    print(f"{y:6d} {l}")
