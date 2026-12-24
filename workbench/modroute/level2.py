import json, sys, time
from emit import *
base = json.load(open('lib.json')); own = {**json.load(open('macro0.json')), **json.load(open('macro1.json'))}
W, H = 100, 130; n = int(sys.argv[2]); which = sys.argv[1]; lib = {**base, **own} if which == 'own' else base
class Big(Solver): pass
if which == 'own':                                                              # only whole factories at this level
    pick0 = Solver.pick; Solver.pick = lambda self, p, r: (q for q in pick0(self, p, r) if 'per' in q[1])
goals = []
for i in range(n): goals += [((W - 1, 8 + i * 30, 3), 'automation-science-pack', 0.2, ('edge', f'red{i}')), ((W - 1, 22 + i * 30, 3), 'logistic-science-pack', 0.25, ('edge', f'green{i}'))]
t = time.time(); S, k = run(lib, goals, W, H, tries=12); dt = time.time() - t; T = f'big_{which}'
print(f'{T}: try {k}, {len(S.makers)} pieces placed, {len(S.roads)} roads, looked at {S.looked} (last try), {dt:.1f} s in all'); emit(S, goals, W, H, T); print(compile_(T, W, H))
