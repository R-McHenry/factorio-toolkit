import json, sys
from free import *
for f in sys.argv[1:]:
    g = json.load(open(f)); S = Free({'rocket-silo': 1, 'rocket-part': 100}, closure('rocket-silo') | {k for x in EXTRA if x in g['T'] for k in closure(x)}, g['n']).ready(g['T'], g['dt']); d = S.fixed(np.array(g['dt'])); N = lambda k: S.v[S.col['N', k, g['n'] - 1]]
    put = sum(S.v[S.col['put', k, t]] * (1 + sum(WITH.get(k, {}).values())) for k in S.kinds for t in range(g['n'])); belts = sum(S.v[S.col['put', k, t]] * WITH.get(k, {}).get('transport-belt', 0) for k in S.kinds for t in range(g['n'])); ins = sum(S.v[S.col['put', k, t]] * WITH.get(k, {}).get('inserter', 0) for k in S.kinds for t in range(g['n']))
    print(f, round(g['total'], 1), 'min, check', [round(float(x), 4) for x in d[:2]], {k: round(N(k)) for k in S.kinds if N(k) > 0.5}, f'things placed {put:.0f}, belts {belts:.0f}, inserters {ins:.0f}')
