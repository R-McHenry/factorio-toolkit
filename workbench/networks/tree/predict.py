"""Trips a minute from the load on each block, without the game; and how far that agrees with what was measured (results/*.json).
A trip takes LOAD + ride + waiting. Waiting at a block: as in a queue with one counter, (trips a second) x (seconds held a trip)^2 / 2 / (1 - share of time it is
held), summed over the blocks; K takes care of blocks that are always held together. A station is booked from the moment a train sets out for it."""
import json, glob, sys, statistics as st
import load
K, C = .45, 1.0
def predict(T, S, trains, k=None, c=None):
    k = K if k is None else k; c = C if c is None else c
    if not hasattr(T, 'loads'): T.loads = load.loads(T, S)
    H, ride, _ = T.loads; home = set(T.graph.home); hs = [h for b, h in H.items() if b not in home]; lo, hi = 0., 60 / max(hs) * .999
    def secs(x): x /= 60; return ride + c + k * sum(x * h * h / 2 / (1 - x * h) for h in hs)
    for _ in range(50):
        x = (lo + hi) / 2
        if x * (5 + secs(x)) / 60 > trains: hi = x
        else: lo = x
    return lo, secs(lo)
if __name__ == '__main__':
    import evens, blockplan as bp, blocks, autosignal
    data = []
    for f in ('q3twin', 'fat48', 'q3new'):
        for r in json.load(open(f'results/{f}.json')): data.append(r)
    nets = {}
    for r in data:
        if r['name'] not in evens.SHAPES: continue
        S, T = nets.get(r['name']) or evens.make(r['name']); autosignal.verify(T) if not hasattr(T, 'graph') else 0; nets[r['name']] = S, T
    def rows(k, c):
        out = {}
        for r in data:
            if r['name'] in nets and abs(r['cost']['track'] - load.__dict__.get('x', r['cost']['track'])) < 1:
                S, T = nets[r['name']]
                if r['cost']['track'] == round(sum(p.length for p in T.pieces.values())): out.setdefault((r['name'], r['trains']), []).append((r['trips'], r['secs'], r['idle'], *predict(T, S, r['trains'], k, c)))
        return out
    best = min(((sum((st.mean(q[1] for q in v) - v[0][4]) ** 2 for v in rows(k / 20, c / 2).values()), k / 20, c / 2) for k in range(1, 25) for c in range(-2, 7)))
    print('best fit: K', best[1], 'C', best[2])
    for (n, t), v in rows(best[1], best[2]).items(): print(f'{n:28} {t:3} trains: measured {st.mean(q[0] for q in v):5.1f} trips, {st.mean(q[1] for q in v):5.1f} s; worked out {v[0][3]:5.1f}, {v[0][4]:5.1f} s')
