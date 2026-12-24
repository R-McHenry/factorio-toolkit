import json, sys
from free import *
g = json.load(open(sys.argv[1])); n = g['n']; G = {'rocket-silo': 1, 'rocket-part': 100}; S = Free(G, closure('rocket-silo') | {k for x in EXTRA if x in g['T'] for k in closure(x)}, n).ready(g['T'], g['dt']); print('total', round(sum(g['dt']) / 60, 1), 'goal reached, late', S.fixed(np.array(g['dt'])))
at = np.concatenate([[0], np.cumsum(g['dt'])]) / 60; v = lambda *k: S.v[S.col[k]]
want = ['electronic-circuit', 'advanced-circuit', 'processing-unit', 'low-density-structure', 'rocket-fuel', 'plastic-bar', 'copper-cable', 'iron-gear-wheel', 'steel-plate', 'iron-plate', 'copper-plate']
print('machines working on each recipe (average over the step); hand = by hand'); print('  from   len ' + ' '.join(w[:9].rjust(9) for w in want))
tot = {w: 0 for w in want}; hand = {w: 0 for w in want}
for t in range(n):
    row = []
    for w in want:
        x = sum(v('x', w, k, t) for r, k in S.run if r == w) / g['dt'][t]; row.append(x)
        for r, k in S.run:
            if r == w: tot[w] += v('x', w, k, t) * KIND[k][0] / S.R[w][2] * S.R[w][1][w]
        if w in S.hands: hand[w] += v('h', w, t) / S.R[w][2] * S.R[w][1][w]
    print(f'{at[t]:6.1f} {g["dt"][t] / 60:5.1f} ' + ' '.join(f'{x:9.1f}' for x in row))
print('made in all', {w: round(tot[w]) for w in want}); print('by hand', {w: round(h) for w, h in hand.items() if h > 1})
print('red circuits by machine kind, at the peak:', {k: round(max(v('x', 'advanced-circuit', k, t) / g['dt'][t] for t in range(n)), 1) for r, k in S.run if r == 'advanced-circuit'})
print('stock of red circuits', [round(v('S', 'advanced-circuit', t)) for t in range(n + 1)]); print('opens', {k: round(at[g['T'][k]], 1) for k in ('automation', 'automation-2', 'advanced-circuit', 'processing-unit', 'rocket-silo')})
u = {}
for r, q in S.R.items():
    a = q[0].get('advanced-circuit', 0)
    if a: u[r] = round(sum(v('x', r, k, t) * KIND[k][0] / q[2] * a for rr, k in S.run if rr == r for t in range(n)) + (sum(v('h', r, t) / q[2] * a for t in range(n)) if r in S.hands else 0))
print('red circuits go to', {k: a for k, a in u.items() if a > 0})
