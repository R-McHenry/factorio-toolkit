"""Goal 4 from the kept frontiers: which quality of machine is worth it, after how many hours, and at which prices the answer flips. study.json"""
import json, math, os, pickle, sys; import numpy as np
from rules import QS
RC = json.load(open('recipes.json')); SUN = json.load(open('sun.json')); HS = np.exp(np.linspace(math.log(.1), math.log(10000), 300)); COAL = .25e-6
def cost(P, pr, m, r, q, H, energy=COAL, floor=0., k=1., prem=0.):
    """Raw items a product, best way with this quality of machine. energy: raw a joule, or 'sun' (panels written off over the same hours). k: price of everything that stands there. prem: added to the machine's price."""
    per, N, _ = P[m, r, q]; i = sum(x['amount'] * pr.get(x['name'] + '|normal', 0) for x in RC[r]['i']); h = H * 3600; e = pr['sun'] / h if energy == 'sun' else energy
    return (per[:, 0] * i + per[:, 1] * e + (k * per[:, 3] + prem * N + floor * per[:, 2]) / h).min()
def first(a, b):
    d = b < a * (1 - 1e-9)
    if not d[-1]: return None
    k = len(d) - 1
    while k and d[k - 1]: k -= 1
    return float(HS[k])
def load(st): p = json.load(open(f'prices-{st}.json')); p['sun'] = SUN[st][2]; return pickle.load(open(f'pays-{st}.pkl', 'rb')), p
if __name__ == '__main__':
    out = {}
    for st in ('early', 'middle', 'unlock', 'late'):
        if not os.path.exists(f'pays-{st}.pkl'): continue
        P, pr = load(st)
        for m, r in dict.fromkeys((a, b) for a, b, _ in P):
            qs = [q for q in QS if (m, r, q) in P]; o = out[f'{st}|{m}|{r}'] = {'price': {q: pr[f'{m}|{q}'] for q in qs}}; print(f'== {st}: {m} making {r}; price', {q: round(v) for q, v in o['price'].items()})
            for name, kw in (('sun', {'energy': 'sun'}), ('coal', {}), ('sun, floor 100', {'energy': 'sun', 'floor': 100.}), ('sun, all x0.2', {'energy': 'sun', 'k': .2})):
                C = {q: np.array([cost(P, pr, m, r, q, h, **kw) for h in HS]) for q in qs}; seg = []
                for j, h in enumerate(HS):
                    b = min(qs, key=lambda q: C[q][j])
                    if not seg or seg[-1][1] != b: seg.append((round(float(h), 1), b))
                j10, j50 = (int(np.abs(HS - h).argmin()) for h in (10, 50)); s = {f'{a}>{b}': first(C[a], C[b]) for a, b in list(zip(qs, qs[1:])) + ([('rare', 'legendary')] if 'legendary' in qs else [])}
                o[name] = {'best from': seg, 'pays after': s, 'extra 10 h': {q: float(C[q][j10] / min(C[z][j10] for z in qs) - 1) for q in qs}, 'extra 50 h': {q: float(C[q][j50] / min(C[z][j50] for z in qs) - 1) for q in qs}}
                print(f'  {name:15} best from hour', seg, '| pays after', {k: v and round(v, 1) for k, v in s.items()}, '| extra % at 10 h', {q[:4]: round(v * 100, 1) for q, v in o[name]['extra 10 h'].items()}, '50 h', {q[:4]: round(v * 100, 1) for q, v in o[name]['extra 50 h'].items()})
            top = qs[-1]
            for h in (10, 50):
                for en in ('sun', COAL):
                    B = min(cost(P, pr, m, r, q, h, en) for q in qs[:-1]); f = lambda x: cost(P, pr, m, r, top, h, en, prem=x) < B; full = pr[f'{m}|{top}']
                    if not f(-full): v = 0.
                    else:
                        lo, hi = -full, 50 * full
                        for _ in range(50): x = (lo + hi) / 2; lo, hi = (x, hi) if f(x) else (lo, x)
                        v = full + lo
                    o[f'worth of {top} at {h} h, {en if en == "sun" else "coal"}'] = v; print(f'  at {h} h, {"sun" if en == "sun" else "coal"}: a {top} one is worth up to {v:.0f} raw, costs {full:.0f} ({v / full:.2f} of it)')
                # the energy price from which the top one is best
                E = np.exp(np.linspace(math.log(1e-10), math.log(1e-5), 200)); ok = [cost(P, pr, m, r, top, h, e) < min(cost(P, pr, m, r, q, h, e) for q in qs[:-1]) for e in E]; k = next((i for i in range(len(E)) if ok[i]), None); o[f'energy price for {top} at {h} h'] = None if k is None else float(E[k] * 1e6); print(f'  at {h} h {top} first best at', None if k is None else f'{E[k] * 1e6:.4f} raw a MJ', '(coal .25, sun', f"{pr['sun'] / h / 3600 * 1e6:.4f})")
    json.dump(out, open('study.json', 'w'), indent=1)
