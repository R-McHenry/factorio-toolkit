import sys, time
from model import *
G = {'rocket-silo': 1, 'rocket-part': 100}; T = closure('rocket-silo')
if sys.argv[1] == 'lp':
    n = int(sys.argv[2])
    for total in map(float, sys.argv[3:]):
        P = Plan(G, T, grid(total * 60, n)); d = P.solve(limit=50); print(f'{total:.0f} min, {n} steps: {len(P.lo)} columns {len(P.rlo)} rows {P.status} done {d:.3f} {P.secs:.1f} s', flush=True)
else:
    n = int(sys.argv[2]); total = float(sys.argv[3]); P = Plan(G, T, grid(total * 60, n)); d = P.solve(integer=True, limit=float(sys.argv[4])); print(f'on/off {total:.0f} min, {n} steps: {sum(P.int)} switches {P.status} done {d:.3f} {P.secs:.1f} s')
