"""Which technologies, in which order, at which moments: a random search with the linear program as its judge.
    search.py MODE ACT how SECONDS SEED START OUT [STEPS]      how: 'kinds' keeps the best plan of every kind, 'plain' only the best plan."""
import copy, random, sys
from lp import *
from audit import need_all, audit
class Search:
    def __init__(self, w, act, seed=1, top=40, log=print, **kw): self.w = w; self.act = act; self.rng = random.Random(seed); self.top = top; self.log = log; self.must = need_all(w); self.kw = kw; self.tried = self.good = self.cut = 0; self.opt = [k for k in w.techs if k not in self.must]; self.desc = {k: {q for q in w.techs if k in w.pre[q]} for k in w.techs}
    def order(self, T, n, fix=None):
        """Mend an order after a move: what a technology needs comes before it, what needs it comes after. `fix`: the one that was moved."""
        w = self.w; T = {k: v for k, v in T.items() if v < n}; gap = lambda k, p: 2 if p in w.after.get(k, ()) else 1
        if fix in T:
            st = [fix]
            while st:                                                         # pull what it needs forward
                k = st.pop()
                for p in w.pre[k]:
                    if T.get(p, 1e9) > T[k] - gap(k, p): T[p] = T[k] - gap(k, p); st.append(p)
        low = min(T.values())
        if low < 1: T = {k: max(1, v) for k, v in T.items()}
        T = straight(w, T, 10 ** 6); return T if max(T.values()) < n - 1 else None
    def move(self, e):
        """A changed order with step lengths and machines to start from: (T, dt, N, keep)."""
        r = self.rng; T = dict(e['T']); dt = list(e['dt']); N = [x.copy() for x in e['N']]; keep = [set(k) for k in e['keep']]; n = len(dt)
        for _ in range(r.choice((1, 1, 1, 2, 3))):
            a = r.random()
            if a < .5: k = r.choice(list(T)); T[k] += r.choice((-1, 1, -2, 2, -1, 1, -3, 3, -5)); T[k] = max(1, min(n - 2, T[k])); T = self.order(T, n, k)
            elif a < .8:
                k = r.choice(self.opt)
                if k in T:
                    st = [k]
                    while st:
                        q = st.pop()
                        if T.pop(q, None) is not None: st += [x for x in self.desc[q] if x in T]
                    if any(x not in T for x in self.must): return None
                else: T[k] = r.randint(2, n - 3); ps = [T.get(p, 0) for p in self.w.pre[k]]; T[k] = min(n - 2, max(T[k], max(ps or [0]) + 1)); T = self.order(T, n, k if r.random() < .5 else None)
            elif a < .92 and n < self.top: t = r.randrange(1, n); f = r.uniform(.3, .7); dt.insert(t, dt[t] * f); dt[t + 1] *= 1 - f; N.insert(t, N[t].copy()); keep.insert(t, set(keep[t])); T = {k: v + (v > t) for k, v in T.items()}; n += 1
            elif n > 22:
                t = r.randrange(1, n - 1); dt[t] += dt[t + 1]; del dt[t + 1], N[t + 1], keep[t + 1]; n -= 1; T = {k: v - (v > t) for k, v in T.items()}; T = self.order(T, n)
            if T is None: return None
        return T, np.array(dt), np.array(N), keep
    def judge(self, T, dt, N, keep, more=1, trust=.2, bar=None):
        """Shorten by a few small moves; the length counts only if the plan holds with the lengths fixed."""
        P = Plan(self.w, len(dt), self.act, **self.kw); P.keep = [set(k) for k in keep]; best = None; dt = np.array(dt)
        for i in range(more):
            P.solve(T, dt, N, trust)
            if sum(P.late.values()) > .05 or P.done < .95: return best
            if bar and i == 0 and sum(P.dt) / 60 > bar(self.kind(P, T, P.dt)): self.cut += 1; return None        # even what it hopes for is not enough
            P.price(.02); P.solve(T, P.dt.copy(), P.N.copy(), .04)                             # put right what the straight lines got wrong
            if sum(P.late.values()) > .05 or P.done < .95: return best
            if bar and i == 0 and sum(P.dt) / 60 > bar(self.kind(P, T, P.dt)): self.cut += 1; return None
            new = P.dt * 1.0005; P.solve(T, new); k = 0
            while not P.ok() and k < 6: k += 1; new = new * (1.002, 1.004, 1.008, 1.015, 1.03, 1.05)[k - 1]; P.solve(T, new)
            if P.ok() and (best is None or sum(new) / 60 < best['total'] - .02):
                used = [{P.w.names[a][:3] for a, x in zip(P.ids[t], P.v[P.xo[t]:P.xo[t + 1]]) if P.w.names[a][2] and x > 1e-3} for t in range(P.n)]; best = dict(total=float(sum(new) / 60), T=T, dt=[float(x) for x in new], N=P.N.copy(), keep=[used[t] | (used[t - 1] if t else set()) | (used[t + 1] if t + 1 < P.n else set()) for t in range(P.n)], kind=self.kind(P, T, new)); dt = new; N = P.N.copy(); trust *= 1.1
            else: trust *= .4
        return best
    def kind(self, P, T, dt):
        """What sort of plan it is: how far into the run blue science is known (fifths of 30 to 80 %), and how many modules and beacons stand at the end."""
        a = sum(dt[:T['chemical-science-pack']]) / sum(dt); m = sum(P.N[-1][i] for i, k in enumerate(P.K) if 'module' in k); return int(min(5, max(0, (a - .3) // .08))), 0 if m < 8 else int(min(5, 1 + math.log(m / 8, 4)))
    def go(self, start, how, secs):
        t0 = time.time(); e = self.judge(*start, more=4, trust=.25); assert e, 'the start does not hold'; arch = {e['kind']: e}; best = e; curve = [(time.time() - t0, e['total'])]; self.log(f'{how}: start {e["total"]:.2f} min, kind {e["kind"]}'); seen = set(); fail = 0
        while time.time() - t0 < secs:
            pool = list(arch.values())
            if how == 'plain': p = best
            else: p = best if self.rng.random() < .25 else self.rng.choice(pool)
            try: m = self.move(p)
            except (KeyError, ValueError): m = None
            key = None if m is None else (tuple(sorted(m[0].items())), len(m[1]))
            if m is None or key in seen: continue
            seen.add(key); self.tried += 1
            bar = (lambda k: best['total']) if how == 'plain' else (lambda k: arch[k]['total'] if k in arch else 1e9)
            try: c = self.judge(*m, bar=bar)
            except RuntimeError as x: fail += 1; continue
            if c is None: continue
            old = arch.get(c['kind']); near = c['total'] < best['total'] * 1.01 if how == 'plain' else old is None or c['total'] < old['total'] * 1.01
            if near: c = self.judge(c['T'], c['dt'], c['N'], c['keep'], more=2, trust=.15) or c; c = c if c['total'] < 1e8 else None; old = arch.get(c['kind'])
            if old is None or c['total'] < old['total'] - .005: arch[c['kind']] = c
            if c['total'] < best['total'] - .005: self.good += 1; best = c; curve.append((time.time() - t0, c['total'])); self.log(f'  {time.time() - t0:5.0f} s, {self.tried} tried: {c["total"]:.2f} min, kind {c["kind"]}, {len(c["dt"])} steps, extra {sorted(k.replace("module", "m").replace("research-speed", "rs").replace("mining-productivity", "mp") for k in c["T"] if k not in self.must)}')
        self.log(f'{how}: best {best["total"]:.2f} after {self.tried} tried, {self.cut} cut short, {self.good} better, {fail} failed solves, kinds ' + ', '.join(f'{k}: {v["total"]:.1f}' for k, v in sorted(arch.items()))); return best, arch, curve
def pack(e, mode, act, **kw): return dict(mode=mode, act=act, n=len(e['dt']), T=e['T'], dt=e['dt'], total=e['total'], N=[list(map(float, x)) for x in e['N']], keep=[sorted(k) for k in e['keep']], kind=e['kind'], **kw)
def begin(w, g, S):
    """A start for this world out of a saved plan, leaving out what this world does not have."""
    T = {k: v for k, v in g['T'].items() if k in w.techs and v}; n = len(g['dt']); T = straight(w, T, 10 ** 6); n2 = max(n, max(T.values()) + 3); dt = list(g['dt']) + [g['dt'][-1]] * (n2 - n); P = Plan(w, n2, S.act, **S.kw); P.keep = [set() for _ in range(n2)]
    if g['act'] < S.act: dt = [x * 1.7 for x in dt]
    for f in (1.0, 1.1, 1.25, 1.5, 2., 3.):
        P.solve(T, np.array(dt) * f); P.price(.02); P.solve(T, np.array(dt) * f)
        if P.ok(): break
    else: raise SystemExit(f'no start: {P.done} {[k for k, v in P.late.items() if v > 1e-4]}')
    return T, np.array(dt) * f, P.N.copy(), P.keep
if __name__ == '__main__':
    mode, act, how, secs, seed, start, out = sys.argv[1], float(sys.argv[2]), sys.argv[3], float(sys.argv[4]), int(sys.argv[5]), sys.argv[6], sys.argv[7]; w = World({'rocket-part': 100}, modules='m' in mode, beacons='b' in mode, am3='3' in mode); S = Search(w, act, seed, log=lambda s: print(s, flush=True)); g = json.load(open(start)); best, arch, curve = S.go(begin(w, g, S), how, secs); json.dump(pack(best, mode, act, curve=curve, how=how, seed=seed, tried=S.tried, arch={str(k): pack(v, mode, act) for k, v in arch.items()}), open(out, 'w'))
