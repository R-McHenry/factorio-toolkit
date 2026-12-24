"""From an easy horizon to the shortest: spread the opening moments by the tree, search, shorten, search again."""
from sched import *
def spread(P, n, a=1.0, last=0.82):
    TT = D['technology']; dep = {}
    def depth(k):
        if k not in dep:
            u = TT[k].get('unit'); w = 0.6 if not u else 0.5 + 0.35 * math.log10(1 + u['count'] * len(u['ingredients']) * 1.0)
            dep[k] = w + max([depth(p) for p in L(TT[k].get('prerequisites'))] or [0])
        return dep[k]
    m = max(depth(k) for k in P.techs); return {k: max(1, min(n - 1, round(n * last * (dep[k] / m) ** a))) for k in P.op}
def make(G, TC, total, n, r, T=None):
    S = Sched(G, TC, grid(total * 60, n, r)).build(); T = T or spread(S, n)
    for k, t in T.items(): S.put(k, t)
    return S
if __name__ == '__main__':
    G = {'rocket-silo': 1, 'rocket-part': 100}; TC = closure('rocket-silo'); total = float(sys.argv[1]); n = int(sys.argv[2]); secs = float(sys.argv[3]); r = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0; t0 = time.time(); T = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else None; good = None
    while time.time() - t0 < secs:
        S = make(G, TC, total, n, r, T); v = S.go(); a = v, S.secs; v, tried, got, used = improve(S, min(25, secs - (time.time() - t0)), stop=0.9995); print(f'{total:.0f} min: first {a[0]:.3f} ({a[1]:.1f} s), then {v:.3f} after {tried} moves, {got} good, {used:.0f} s', flush=True); T = dict(S.T)
        if v >= 0.999: good = total, T; json.dump(dict(total=total, n=n, r=r, T=T), open(f'good_{n}_{r}.json', 'w')); total *= 0.93
        elif good is None: total *= 1.2
        elif used < 5: break
    print('shortest', good and good[0], sorted((good or (0, T))[1].items(), key=lambda q: q[1]))
