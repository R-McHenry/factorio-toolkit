import sys
from lp import *
mode, act, secs, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
w = World({'rocket-part': 100}, modules='m' in mode, beacons='b' in mode, am3='3' in mode); g = json.load(open('../timeplan/e_half.json')); T = straight(w, {k: v for k, v in g['T'].items() if v}, 99)
if '3' in mode: T['automation-3'] = T['production-science-pack'] + 1
if 'b' in mode: T['effect-transmission'] = T['production-science-pack'] + 1
T = straight(w, T, 99); n = max(T.values()) + 4; dt = np.interp((np.arange(n) + .5) / n, (np.arange(30) + .5) / 30, g['dt']); dt *= sum(g['dt']) * 1.3 / sum(dt); P = Plan(w, n, act); print(mode, act, 'steps', n, flush=True); b = P.shorten(T, dt, secs, log=lambda s: print(s, flush=True))
if b is not None:
    P.run(T, b); print(mode, act, 'best', round(sum(b) / 60, 2), P.done, sum(P.late.values()), 'ways used', len({w.names[a] for t in range(n) for a, x in zip(P.ids[t], P.v[P.xo[t]:P.xo[t + 1]]) if x > 1})); json.dump(dict(mode=mode, act=act, T=T, dt=list(b), n=n, keep=[sorted(k) for k in P.keep]), open(out, 'w'))
