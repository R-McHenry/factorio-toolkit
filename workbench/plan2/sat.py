"""The Nauvis stretch: shorten one plan for a stock of processing units under one set of choices.  sat.py GOAL LEVEL FULGORA ACT SECONDS OUT [MODE] [WAIT] [LEAD] [PLATE]"""
from search import *
from qworld import *
def layer(w, extra=()):
    S = set(); st = [k for i in w.goal for k in (w.R[i]['tech'] or [])] + list(extra)
    while st:
        k = st.pop()
        if k not in S: S.add(k); st += w.pre[k]
    T = {}
    for _ in range(60): T = {k: max([T.get(p, 0) + (2 if p in w.after.get(k, ()) else 1) for p in w.pre[k]] or [1]) for k in S}
    return T
def start(w, best):
    """Order: as in the best base-game plan where the technology exists here, the rest right after what it needs."""
    g = json.load(open(best)); ex = [k for k in ('electric-mining-drill', 'quality-module', 'effect-transmission', 'automation-3', 'speed-module', 'productivity-module', 'fulgora back', 'research-speed-1', 'research-speed-2') if k in w.techs and (w.level or k != 'quality-module')]; L0 = layer(w, ex); T = {}
    for k in sorted(L0, key=lambda k: L0[k]): T[k] = max([g['T'].get(k, 0)] + [T[p] + (2 if p in w.after.get(k, ()) else 1) for p in w.pre[k]] + [1])
    if 'fulgora trip' in T: T['fulgora trip'] = T['rocket-silo'] + 4; T['fulgora back'] = T['fulgora trip'] + 3             # the silo must be made, put down and fill the rockets first
    return T, g
if __name__ == '__main__':
    goal, level, ful, act, secs, out = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), sys.argv[6]; mode = sys.argv[7] if len(sys.argv) > 7 else 'mb3'; wait = float(sys.argv[8]) if len(sys.argv) > 8 else 40.; lead = sys.argv[9] if len(sys.argv) > 9 else 'plans/lead.json'; plate = float(sys.argv[10]) if len(sys.argv) > 10 else .05
    w = QWorld({'processing-unit': goal}, level=level, fulgora=bool(ful), wait=wait, plate=plate, modules='m' in mode, beacons='b' in mode, am3='3' in mode, ban=('centrifuge', 'nuclear-reactor')); T, g = start(w, lead); n = max(T.values()) + (6 if goal <= 5e4 else 11); b = list(g['dt']); dt = np.array((b + [b[-1]] * n)[:n]) * 1.6; dt[-7:] = 600 * (goal / 20000) ** .5; P = Plan(w, n, act); say = lambda s: print(s, flush=True); say(f'{n} steps, {len(T)} technologies, {len(w.pairs)} pairs')
    if ful: a, z = T['fulgora trip'], T['fulgora back']; dt[a:z] = np.maximum(dt[a:z], (wait + 1) * 60 / (z - a))
    for i in range(14):
        P.solve(T, dt); c = P.price(.03) if i % 2 == 0 else (0, 0)
        if P.ok(): break
        bad = [T[k] for k, v in P.late.items() if v > 1e-4]; f = np.ones(n); f[:max(bad) if bad else 0] = 1.25; f[-6:] = 1.25 if P.done < .9999 else 1.; dt = dt * f
    say(f'first that holds: {sum(dt) / 60:.0f} min, ok {P.ok()}'); assert P.ok(); b = P.shorten(T, dt, secs, log=say, margin=.03); P.run(T, b, rounds=3, margin=.02); say(f'BEST {sum(b) / 60:.1f} min, goal {P.done:.5f}, late {sum(P.late.values()):.5f}'); at = np.cumsum(b) / 60; say('opened: ' + ', '.join(f'{k} {at[T[k] - 1]:.0f}' for k in ('chemical-science-pack', 'quality-module', 'rocket-silo', 'fulgora trip', 'fulgora back', 'effect-transmission', 'automation-3') if k in T)); say('at the end: ' + str({k: round(x) for k, x in zip(P.K, P.N[-1]) if x > .5}))
    json.dump(dict(mode=mode, act=act, T=T, dt=list(map(float, b)), n=n, goal=w.goal, level=level, fulgora=ful, wait=wait, plate=plate, total=float(sum(b) / 60), keep=[sorted(k) for k in P.keep], end={k: float(x) for k, x in zip(P.K, P.N[-1])}), open(out, 'w'))
