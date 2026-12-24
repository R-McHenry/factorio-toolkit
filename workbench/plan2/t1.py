from lp import *
w = World({'rocket-part': 100}); g = json.load(open('../timeplan/e_half.json')); T = straight(w, {k: v for k, v in g['T'].items() if v}, 99); print(sorted(T.items(), key=lambda q: q[1]), max(T.values()))
n = max(T.values()) + 5; dt = np.interp((np.arange(n) + .5) / n, (np.arange(30) + .5) / 30, g['dt']) ; dt *= sum(g['dt']) * 1.1 / sum(dt); P = Plan(w, n, .5); t = time.time(); P.build(T, dt); print('build', time.time() - t); P.solve(T, dt, exact=False); print(P.done, sum(P.late.values()), P.last, 's', P.v.size, [ (k, round(v, 3)) for k, v in P.late.items() if v > 1e-3])
