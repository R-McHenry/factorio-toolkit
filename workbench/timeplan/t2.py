import sys
from model import *
G = {'rocket-silo': 1, 'rocket-part': 100}; T = closure('rocket-silo'); n, r = int(sys.argv[1]), float(sys.argv[2])
for total in map(float, sys.argv[3:]):
    P = Plan(G, T, grid(total * 60, n, r)); d = P.solve(limit=100); print(f'{total:.0f} min, {n} steps from {P.dt[0]:.0f} to {P.dt[-1]:.0f} s: {P.status} {d:.3f} of the goal, {P.secs:.0f} s', flush=True)
