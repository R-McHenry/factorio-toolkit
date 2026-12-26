"""The kept ground as text, G by G cells a character: python3.12 keystone/lab/ground.py X0,Y0,X1,Y1 [G]
~ water, # cliff, t trees over a quarter of the cells, r rock, the ore's letter, . free. Needs no game."""
import os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(H))
from fk.api import read_terrain
x0, y0, x1, y1 = map(int, sys.argv[1].split(",")); G = int(sys.argv[2]) if len(sys.argv) > 2 else 6
gs = [read_terrain(os.path.join(H, f"ground-{n}.txt")) for n in ("home", "east")]
water = set().union(*(g.blocking() for g in gs)); cliff = set().union(*(g.cliffs for g in gs)); tree = set().union(*(g.trees for g in gs))
rock = {c for g in gs for v in g.rocks.values() for c in v}; ore = {c: k for g in gs for k, v in g.resources.items() for c in v}
print("columns from", x0, "step", G, "; every tenth marked"); print("      " + "".join("|" if i % 10 == 0 else " " for i in range((x1 - x0) // G)))
for y in range(y0, y1, G):
    r = ""
    for x in range(x0, x1, G):
        cs = [(a, b) for a in range(x, x + G) for b in range(y, y + G)]
        r += ("~" if any(c in water for c in cs) else "#" if any(c in cliff for c in cs) else next((ore[c][0] if ore[c] != "crude-oil" else "O" for c in cs if c in ore), None)
              or ("r" if any(c in rock for c in cs) else "t" if sum(c in tree for c in cs) > G * G / 4 else "."))
    print(f"{y:5} {r}")
