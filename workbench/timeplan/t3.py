import os, sys
from model import *
G = {'rocket-silo': 1, 'rocket-part': 100}; T = closure('rocket-silo'); n, r, big = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
for total in map(float, sys.argv[4:]):
    P = Plan(G, T, grid(total * 60, n, r), early=True, big=big); d = P.solve(limit=100); m = max((P.g('x', q, k, t), q, k) for q, k in P.run if k not in ('offshore-pump',) for t in range(n)); print(f'{ACT} s a thing: at best, {total:.0f} min, {n} steps: {P.status} {d:.3f} of the goal, {P.secs:.0f} s; most machines on one recipe {m[0]:.0f} ({m[1]})', flush=True)
