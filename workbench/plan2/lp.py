"""The factory over time as a linear program with ways as columns. Technologies open at definite steps (T: {tech: first step in which it is known; n: never}).
fixed(): step lengths held, an ordinary linear program, so what it says holds. moved(): lengths free, products taken as straight lines near a point.
price(): the ways with the best margin at the prices the last solution gives, for column generation."""
import json, math, os, sys, time
import numpy as np, highspy
from scipy import sparse as sp
from world import *
INF = highspy.kHighsInf; DONE, LATE = 1000., 500.                       # minutes a whole missing goal, or a whole missing technology, would cost
class Plan:
    def __init__(self, w, n, act=0.5, start=None, carry=False, threads=1):
        self.w = w; self.n = n; self.act = act; self.threads = threads; self.carry = carry; self.dist = np.zeros(n); self.start = start or {'iron-plate': 8, 'wood': 1}; self.start_n = {'hand-fed drill': 1, 'hand-fed furnace': 1}
        self.keep = [set() for _ in range(n)]; self.m = len(w.row); self.ni = len(w.items); self.K = w.K; self.kr = np.array([w.row['N', k] for k in w.K]); self.solves = 0; self.secs = 0.; self.memo = {}
        # what a step can do beside running machines: craft by hand, dig, burn, put down
        C = []; self.pn = []; r = w.row
        def col(name, d): C.append([(r[x], z) for x, z in d.items() if z]); self.pn.append(name)
        for q, v in w.R.items():
            if v['hand']: d = {'craft': -1.}; [d.__setitem__(i, d.get(i, 0) - a / v['sec']) for i, a in v['i'].items()]; [d.__setitem__(i, d.get(i, 0) + a / v['sec']) for i, a in v['o'].items()]; col(('h', q), d)
        for o in ('iron-ore', 'copper-ore', 'coal', 'stone', 'wood'): col(('dig', o), {o: .5 if o != 'wood' else 4., 'player': -1.})
        for f, mj in FUEL.items():
            if f in r: col(('burn', f), {f: -1., 'heat': mj})
        for k in w.K: b = w.kinds[k]['put']; d = {i: -float(a) for i, a in b.items()}; i = ITEM.get(k, k); d[i] = d.get(i, 0) - 1.; d['player'] = -act * (1 + sum(b.values())); col(('put', k), d)
        self.P = self.csc(C); self.pi = {x: i for i, x in enumerate(self.pn)}; self.tend = r['player']
    def csc(self, C): z = [len(c) for c in C]; return sp.csc_matrix((np.array([x for c in C for _, x in c]), np.array([i for c in C for i, _ in c], int), np.concatenate([[0], np.cumsum(z)]).astype(int)), shape=(self.m, len(C)))
    def times(self, T):
        """When each recipe may run, and the research bonuses in each step."""
        w = self.w; n = self.n; g = lambda k: T.get(k, n); R = {r: max(min([g(k) for k in v['tech'] or ()] or [0]), min([g(k) for k in v.get('also') or ()] or [0])) for r, v in w.R.items() if r[:2] != 'T:'}; end = {}
        for k in w.techs: R['T:' + k] = max([g(p) for p in w.pre[k]] or [0]); end['T:' + k] = g(k) if g(k) < n else -1
        b = {e: [sum(v.get(e, 0) for k, v in w.bonus.items() if g(k) <= t) for t in range(n)] for e in ('laboratory-speed', 'mining-drill-productivity-bonus', 'character-mining-speed')}
        return R, end, b
    def sane(self, T): return [k for k in self.w.techs if T.get(k, self.n) < self.n and any(T.get(p, self.n) >= T[k] for p in self.w.pre[k])]
    def bon(self, k, b, t): c = self.w.kinds[k]['cats']; return b['laboratory-speed'][t] if 'lab' in c else b['mining-drill-productivity-bonus'][t] if c & {'mine', 'oil'} else 0.
    def build(self, T, dt, N0=None, trust=0.):
        w = self.w; n = self.n; m = self.m; R, end, b = self.times(T); dt = np.asarray(dt, float); ids = []; self.T = T; self.dt0 = dt
        for t in range(n):
            a = {w.way(r, k, f, self.bon(k, b, t)) for r, k in w.pairs if R[r] <= t < end.get(r, n) for f in (0,)}; a |= {w.way(r, k, f, self.bon(k, b, t)) for r, k, f in self.keep[t] if R[r] <= t < end.get(r, n)}; ids.append(np.array(sorted(a)))
        self.ids = ids; M = self.csc(w.cols).tocsc(); fixed = N0 is None; self.xo = np.concatenate([[0], np.cumsum([len(a) for a in ids])]); nx = self.xo[-1]; np_ = self.P.shape[1]; ro = lambda t: t * m; nk = len(self.K); ni = self.ni
        self.oP = nx; self.oS = nx + n * np_; self.oN = self.oS + ni * (n + 1); self.oD = self.oN + nk * n; self.oL = self.oD + n; tk = [k for k in w.techs if T.get(k, n) < n]; self.tk = tk; self.od = self.oL + len(tk); nc = self.od + 1; I, J, V = [], [], []
        def add(i, j, v): I.append(np.asarray(i)); J.append(np.asarray(j)); V.append(np.asarray(v, float))
        carry = w.row['carry']; pl = w.row['player']
        for t in range(n):
            A = M[:, ids[t]].tocoo(); v = A.data.copy(); q = (A.row == carry) & (v < 0); v[q] *= self.dist[t] if self.carry else 0.; q = A.row == pl; v[q] *= self.act; add(A.row + ro(t), A.col + self.xo[t], v)
            A = self.P.tocoo(); v = A.data.copy(); dg = np.array([x[0] == 'dig' for x in self.pn])[A.col] & (v > 0); v[dg] *= 1 + b['character-mining-speed'][t]; add(A.row + ro(t), A.col + self.oP + t * np_, v)
            i = np.arange(ni); add(i + ro(t), self.oS + t * ni + i, np.ones(ni)); add(i + ro(t), self.oS + (t + 1) * ni + i, -np.ones(ni)); add(self.kr + ro(t), self.oN + t * nk + np.arange(nk), np.full(nk, dt[t]))
            add([ro(t) + pl, ro(t) + w.row['craft']], [self.oD + t] * 2, [1., 1.])
            if not fixed: add(self.kr + ro(t), np.full(nk, self.oD + t), N0[t])
            if self.carry: own = np.array([w.kinds[k]['put'].get('transport-belt', 0) * 15. for k in self.K]); add(np.full(nk, ro(t) + carry), self.oN + t * nk + np.arange(nk), own * dt[t])
        e = n * m; putc = np.array([self.pi['put', k] for k in self.K])
        for t in range(n - 1): i = e + t * nk + np.arange(nk); add(i, self.oN + (t + 1) * nk + np.arange(nk), np.ones(nk)); add(i, self.oN + t * nk + np.arange(nk), -np.ones(nk)); add(i, self.oP + t * np_ + putc, -np.ones(nk))
        e2 = e + (n - 1) * nk; tr = {k: i for i, k in enumerate(tk)}; self.e2 = e2
        for t in range(n):
            for j, a in enumerate(ids[t]):
                c = w.tcol[a]
                if c: add([e2 + tr[c[0]]], [self.xo[t] + j], [c[1] / w.need[c[0]]])
        for k in tk:
            if k in w.trig:                                                  # opened by making something
                i, a = w.trig[k]
                for t in range(T[k]):
                    row = M[w.row[i], :].toarray().ravel()[ids[t]]; j = np.nonzero(row > 0)[0]; add(np.full(len(j), e2 + tr[k]), self.xo[t] + j, row[j] / a); row = self.P[w.row[i], :].toarray().ravel(); j = np.array([x for x in np.nonzero(row > 0)[0] if self.pn[x][0] == 'h'], int); add(np.full(len(j), e2 + tr[k]), self.oP + t * np_ + j, row[j] / a)
            add([e2 + tr[k]], [self.oL + tr[k]], [1.])
        g = e2 + len(tk); 
        for z, (i, a) in enumerate(w.goal.items()): add([g + z] * 2, [self.oS + n * ni + w.row[i], self.od], [1. / a, -1.])
        late = [(a, b, m) for a, b, m in getattr(w, 'delay', ()) if T.get(b, n) < n]; dz = g + len(w.goal)       # b is known only so many minutes after a
        for z, (a, b, _) in enumerate(late): ts = np.arange(T[a], T[b]); add(np.full(len(ts), dz + z), self.oD + ts, np.ones(len(ts)))
        nr = dz + len(late); A = sp.csc_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(nr, nc)); lo = np.zeros(nr); hi = np.full(nr, INF)
        for t in range(n): hi[ro(t):ro(t) + ni] = 0
        if not fixed:
            for t in range(n): lo[ro(t) + self.kr] = N0[t] * dt[t]
        lo[[ro(t) + carry for t in range(n)]] = -450. * dt if self.carry else -INF              # the player walks 8.9 tiles a second with a stack of 50
        hi[e:e2] = 0; lo[e2:g] = 1.; lo[dz:] = [m * 60 - (30 if fixed else 0) for _, _, m in late]; cl = np.zeros(nc); cu = np.full(nc, INF); c = np.zeros(nc)
        for t in range(n):
            for j, x in enumerate(self.pn):
                if x[0] == 'h' and R[x[1]] > t: cu[self.oP + t * np_ + j] = 0
        cl[self.oS:self.oS + ni] = cu[self.oS:self.oS + ni] = [self.start.get(i, 0) for i in w.items]; cl[self.oN:self.oN + nk] = cu[self.oN:self.oN + nk] = [self.start_n.get(k, 0) for k in self.K]
        cl[self.oD:self.oL] = np.maximum(1., dt * (1 - trust)) if not fixed else dt; cu[self.oD:self.oL] = dt * (1 + trust) if not fixed else dt; c[self.oD:self.oL] = 1 / 60; c[self.oL:self.od] = LATE; c[self.od] = -DONE; cu[self.od] = 1.; cu[self.oL:self.od] = 1.; return A, lo, hi, cl, cu, c
    def solve(self, T, dt, N0=None, trust=0., limit=300, exact=False):
        A, lo, hi, cl, cu, c = self.build(T, dt, N0, trust); h = highspy.Highs(); [h.setOptionValue(a, b) for a, b in (('output_flag', False), ('threads', self.threads), ('time_limit', float(limit)), ('solver', 'ipm'), ('run_crossover', 'on' if exact else 'off'))]; q = highspy.HighsLp(); q.num_row_, q.num_col_ = A.shape; q.col_cost_ = c; q.col_lower_, q.col_upper_, q.row_lower_, q.row_upper_ = cl, cu, lo, hi
        q.a_matrix_.format_ = highspy.MatrixFormat.kColwise; q.a_matrix_.start_, q.a_matrix_.index_, q.a_matrix_.value_ = A.indptr, A.indices, A.data; t0 = time.time(); h.passModel(q); h.run(); st = h.modelStatusToString(h.getModelStatus()); self.solves += 1; self.last = time.time() - t0; self.secs += self.last
        if st != 'Optimal': raise RuntimeError(st)
        s = h.getSolution(); v = self.v = np.array(s.col_value); self.y = np.array(s.row_dual); n, nk, ni = self.n, len(self.K), self.ni
        self.S = v[self.oS:self.oN].reshape(n + 1, ni); self.N = v[self.oN:self.oD].reshape(n, nk); self.dt = v[self.oD:self.oL]; self.late = dict(zip(self.tk, v[self.oL:self.od])); self.done = v[self.od]; self.obj = h.getInfo().objective_function_value; self.Pv = v[self.oP:self.oS].reshape(n, -1); return self
    def ok(self): return self.done > 0.9999 and sum(self.late.values()) < 1e-4
    def price(self, margin=0.01, top=1, per=100000):
        """Add the ways whose gain at the present prices is more than `margin` of what they make. Returns how many, and the best margin."""
        w = self.w; n = self.n; Y = self.y[:n * self.m].reshape(n, self.m); R, end, b = self.times(self.T); ni = self.ni; out = []; f = w.row; open_m = [min(R.get(m, n), n) for m in w.modules]; ob = R.get('beacon', n); ye2 = self.y[self.e2:self.e2 + len(self.tk)]; yt = dict(zip(self.tk, ye2)); worst = 0.
        kn = np.array([f['N', m] for m in w.modules], int); first = min(open_m or [n])
        if first >= n: return 0, 0.
        for r, k in w.pairs:
            q = w.kinds[k]
            if not q['slots']: continue
            v = w.R[r]; a, z = max(R[r], first), min(end.get(r, n), n)
            if a >= z: continue
            ts = np.arange(a, z); bs = np.array([self.bon(k, b, t) for t in ts])
            for bv in np.unique(bs):
                tt = ts[bs == bv]; tb, rate, p, el, bu, ex, mv = w.rates(r, k, float(bv)); y = Y[tt]; val = lambda d: sum((y[:, f[i]] * x for i, x in d.items() if i in f), np.zeros(len(tt)))
                I = val(v['i']) - val(v['o0']); O = val(v['o'])
                if r[:2] == 'T:': O = np.full(len(tt), yt[r[2:]] / w.need[r[2:]])
                X = None
                if v.get('roll') is not None and v['roll'] < 2 and q['slots']: X = sum(((y[:, f[i[0]]] * i[1] + y[:, f[i[2]]] * i[3] - y[:, f[i[4]]]) * a for i, a in w.up(v)), np.zeros(len(tt)))
                gain = np.outer(rate * p, O) + (np.outer(rate * p * np.clip(tb['qu'], 0, 1), X) if X is not None else 0) - np.outer(rate, I) - np.outer(el, y[:, f['elec']]) / 1e6 - np.outer(bu, y[:, f['heat']]) / 1e6 - np.outer(ex, y[:, f['hand']]) - y[:, f['N', k]][None, :] - tb['cnt'] @ y[:, kn].T - (np.outer(tb['share'], y[:, f['N', 'beacon']]) if w.beacons else 0)
                bad = np.zeros((len(rate), len(tt)), bool)
                for j, om in enumerate(open_m): bad |= np.outer(tb['cnt'][:, j] > 0, tt < om + 1)
                bad |= np.outer(tb['share'] > 0, tt < ob + 1); gain = np.where(bad, -1e30, gain); made = np.abs(np.outer(rate * p, O)) + 1e-12; rel = gain / np.maximum(made, 1e-9 * np.abs(O).max() + 1e-12); i = gain.argmax(0)
                for j, t in enumerate(tt):
                    if O[j] > 1e-9 and rel[i[j], j] > margin and (r, k, int(i[j])) not in self.keep[t]: out.append((float(gain[i[j], j] * self.dt[t]), int(t), (r, k, int(i[j])))); worst = max(worst, float(rel[i[j], j]))
        out.sort(reverse=True)
        for _, t, x in out[:per]: self.keep[t].add(x)
        return min(per, len(out)), worst
    def run(self, T, dt, rounds=6, margin=0.01, log=None):
        """Fixed lengths with column generation."""
        for i in range(rounds + 1):
            self.solve(T, dt); a = self.obj; z = self.price(margin) if i < rounds else (0, 0)
            if log: log(f'    round {i}: {self.last:.1f} s, goal {self.done:.4f}, late {sum(self.late.values()):.4f}, value {a:.3f}, {z[0]} new ways, best margin {z[1]:.3f}')
            if not z[0]: break
        return self
    def shorten(self, T, dt, secs, log=print, trust=.25, margin=.02, stop=0.01, best=None):
        """Free lengths: small moves, each checked with the lengths held. Returns the shortest lengths that hold, or None."""
        t0 = time.time(); self.solve(T, dt); self.price(margin); self.solve(T, dt); good = np.array(dt) if self.ok() else None; tot = sum(dt) / 60 if good is not None else 1e9; dt = np.array(dt, float); N = self.N.copy(); log(f'  start {sum(dt) / 60:.1f} min, goal {self.done:.4f}, late {sum(self.late.values()):.4f} ({time.time() - t0:.0f} s)')
        while time.time() - t0 < secs and trust > stop:
            try: self.solve(T, dt, N, trust); c = self.price(margin); self.solve(T, self.dt.copy(), self.N.copy(), .04)
            except RuntimeError as x: log(f'  the solver gave up ({x}); a smaller move'); trust *= .5; continue
            say = sum(self.dt) / 60; new = self.dt * 1.0005; self.solve(T, new); k = 0
            while not self.ok() and k < 6: k += 1; new = new * (1.002, 1.004, 1.008, 1.015, 1.03, 1.05)[k - 1]; self.solve(T, new)
            yes = self.ok() and sum(new) / 60 < tot - .02; log(f'  {time.time() - t0:4.0f} s: hoped {say:.2f}, holds at {sum(new) / 60:.2f} ({self.done:.4f}, late {sum(self.late.values()):.4f}), trust {trust:.2f}, {c[0]} new ways {"" if yes else "no"}')
            if yes or good is None: 
                if self.ok(): good = new.copy(); tot = sum(new) / 60
                dt = new; N = self.N.copy(); trust = min(.4, trust * 1.2); self.price(margin)
            else: trust *= .4
        return good
def straight(w, T, n):
    """Lift opening steps until every technology comes after what it needs."""
    T = dict(T); ch = True
    while ch:
        ch = False
        for k in w.techs:
            if T.get(k, n) >= n: continue
            for p in w.pre[k]:
                if T.get(p, n) >= n: T[p] = max(1, T[k] - 1); ch = True
                gap = 2 if k in w.trig and p in w.after.get(k, ()) else 1            # a machine put down in one step works from the next
                if T[p] + gap > T[k]: T[k] = T[p] + gap; ch = True
    return T
