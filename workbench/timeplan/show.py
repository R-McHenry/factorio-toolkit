"""What a plan looks like: machines standing, what is being held back by what, and when things open."""
import json, sys
from free import *
g = json.load(open(sys.argv[1])); n = g['n']; G = {'rocket-silo': 1, 'rocket-part': 100}; S = Free(G, closure('rocket-silo') | {k for x in EXTRA if x in g['T'] for k in closure(x)}, n).ready(g['T'], g['dt']); print('goal reached', S.fixed(np.array(g['dt'])))
at = np.concatenate([[0], np.cumsum(g['dt'])]) / 60; v = lambda *k: S.v[S.col[k]]; KS = ['hand-fed drill', 'hand-fed furnace', 'burner-mining-drill', 'electric-mining-drill', 'stone-furnace', 'steel-furnace', 'electric-furnace', 'assembling-machine-1', 'assembling-machine-2', 'chemical-plant', 'oil-refinery', 'lab', 'steam-engine']
print('min    ' + ' '.join(k.replace('assembling-machine', 'am').replace('mining-', '').replace('electric', 'el').replace('burner', 'bu').replace('furnace', 'furn')[:9].rjust(9) for k in KS) + '  hands  placing digging')
for t in range(0, n, max(1, n // 15)):
    dt = g['dt'][t]; hc = sum(v('h', r, t) for r in S.hands) / dt; dig = sum(v('dig', o, t) for o in ('iron-ore', 'copper-ore', 'coal', 'stone', 'wood')) / dt; put = sum(v('put', k, t) * 0.5 * (1 + sum(WITH.get(k, {}).values())) for k in S.kinds) / dt
    print(f'{at[t]:6.1f} ' + ' '.join(f'{v("N", k, t):9.1f}' for k in KS) + f'  {hc:5.0%} {put:7.0%} {dig:6.0%}')
print('opens (min):', ', '.join(f'{k} {at[t]:.0f}' for k, t in sorted(g['T'].items(), key=lambda q: q[1])))
