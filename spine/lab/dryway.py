"""The cheapest belt over a planet's wetland: python lab/dryway.py PLANET X,Y X,Y [HOP]: which wet cells want landfill, where the router (dives of
four cells) then finds its way. Cliffs and deep water are never crossed."""
import sys, heapq
sys.path.insert(0, "C:/fk/spine")
from base import *
planet, (s, t), hop = sys.argv[1], [tuple(map(int, a.split(","))) for a in sys.argv[2:4]], int((sys.argv[4:] or ["4"])[0])
H = hard(planet)
rows = {int(l.split()[0]): l.split()[1] for l in open(os.path.join(HERE, f"ground-{planet}-wet.txt")) if len(l.split()) == 2}
at = lambda c: rows.get(c[1], "")[c[0] - WEST.get(planet, -130):][:1] or "#"
came, q = {s: (0, None)}, [(0, s)]
while q:
    c, p = heapq.heappop(q)
    if p == t:
        break
    if c > came[p][0]:
        continue
    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        for n in range(1, hop + 2):
            r = (p[0] + dx * n, p[1] + dy * n)
            if r in H and at(r) not in "wyj":
                if at(r) == "#":
                    break
                continue
            k = c + n + (3 if n > 1 else 0) + (5 if r in H else 0)
            if k < came.get(r, (9e9,))[0]:
                came[r] = (k, p)
                heapq.heappush(q, (k, r))
w = [t]
while came[w[0]][1]:
    w.insert(0, came[w[0]][1])
fill = [c for c in w if c in H]
print(len(w), "cells of belt,", len(fill), "on landfill:", " ".join(f"{x},{y}" for x, y in fill))
print("by way of", " ".join(f"{x},{y}" for x, y in w[::15]))
