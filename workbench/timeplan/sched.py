"""Technologies open at definite moments. For a set of opening steps the rest is a linear program; the search moves the
moments. The program's own prices say which move is worth trying first."""
import json, random, sys, time
from model import *
class Sched(Plan):
    """`T`: {tech: the step in which its recipes first run}. A closed recipe is held at nothing, no switches needed."""
    def build(self):
        self.op = sorted({v[4] for v in self.R.values() if v[4]}); keep = []; dead = {self.col['z', k, t] for k in self.techs for t in range(self.n)}
        bad = {i for i, j, c in self.A if j in dead}; rows = [i for i in range(len(self.rlo)) if i not in bad]; new = {i: a for a, i in enumerate(rows)}
        self.A = [(new[i], j, c) for i, j, c in self.A if i in new]; self.rlo = [self.rlo[i] for i in rows]; self.rhi = [self.rhi[i] for i in rows]; self.rname = [self.rname[i] for i in rows]; self.bal = {k: new[v] for k, v in self.bal.items()}
        TT = D['technology']; self.late = {}; self.cum = {}
        def row(terms, lo, hi, name=None): i = len(self.rlo); self.rlo.append(lo); self.rhi.append(hi); self.rname.append(name); self.A.extend((i, self.col[k], c) for k, c in terms); return i
        for k in self.techs:
            for t in range(self.n): self.fix(('z', k, t), 0)
            for p in L(TT[k].get('prerequisites')):
                for t in range(self.n): row([(('f', k, s), 1) for s in range(t + 1)] + [(('f', p, s), -1) for s in range(t + 1)], -math.inf, 0)
            if k in self.op:
                self.var(('late', k)); 
                for t in range(self.n): self.cum[k, t] = row([(('f', k, s), 1) for s in range(t)] + [(('late', k), 1)], -math.inf, math.inf)
        self.gate = {k: [[] for _ in range(self.n)] for k in self.op}
        for r, v in self.R.items():
            if v[4]:
                for t in range(self.n): self.gate[v[4]][t] += [self.col['x', q, m, t] for q, m in self.run if q == r] + ([self.col['h', r, t]] if r in self.hands else [])
        h = self.h = highspy.Highs(); [h.setOptionValue(a, b) for a, b in (('output_flag', False), ('threads', 1), ('time_limit', 1e6))]; n, m = len(self.lo), len(self.rlo); a = np.array(self.A)
        M = csc_matrix((a[:, 2], (a[:, 0].astype(int), a[:, 1].astype(int))), shape=(m, n)); f = lambda v: np.clip(np.array(v, float), -highspy.kHighsInf, highspy.kHighsInf); lp = highspy.HighsLp(); lp.num_col_, lp.num_row_ = n, m; c = np.zeros(n); c[self.done] = -1
        for k in self.op: c[self.col['late', k]] = 3.0
        lp.col_cost_ = c; lp.col_lower_, lp.col_upper_, lp.row_lower_, lp.row_upper_ = f(self.lo), f(self.hi), f(self.rlo), f(self.rhi); lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise; lp.a_matrix_.start_, lp.a_matrix_.index_, lp.a_matrix_.value_ = M.indptr, M.indices, M.data
        h.passModel(lp); self.T = {k: 0 for k in self.op}; return self
    def put(self, k, T):
        """Tech ``k`` opens in step ``T`` (the step after the last: never)."""
        a, self.T[k] = self.T[k], T; inf = highspy.kHighsInf
        for t in range(self.n):
            for c in self.gate[k][t]: self.h.changeColBounds(c, 0.0, 0.0 if t < T else inf)
            self.h.changeRowBounds(self.cum[k, t], 1.0 if t == T else -inf, inf)
    def go(self):
        t = time.time(); self.h.run(); assert self.h.modelStatusToString(self.h.getModelStatus()) == 'Optimal', self.h.modelStatusToString(self.h.getModelStatus()); s = self.h.getSolution(); self.v = np.array(s.col_value); self.rd = np.array(s.row_dual); self.cd = np.array(s.col_dual); self.secs = time.time() - t; return -self.h.getInfo().objective_function_value
def first(P, need):
    """Opening moments from a run with gradual technologies: when each was as good as finished."""
    out = {}
    for k in {v[4] for v in P.R.values() if v[4]}:
        c = 0
        for t in range(P.n):
            c += P.g('f', k, t)
            if c >= need: break
        out[k] = min(P.n, t + 1)
    return out
def improve(S, secs, log=print, rng=random.Random(1), stop=0.9995):
    best = S.go(); t0 = time.time(); tried = 0; got = 0; tabu = {}
    while time.time() - t0 < secs and best < stop:
        T = S.T; W = []
        for k in S.op:
            if T[k] > 1:                                                       # what the closed recipe one step earlier would earn, less what the hurry costs
                e = sum(-S.cd[c] for c in S.gate[k][T[k] - 1] if S.cd[c] < 0) if T[k] <= S.n else 0; W.append((e, k, T[k] - 1))
            if T[k] < S.n: W.append((abs(S.rd[S.cum[k, T[k]]]) if T[k] < S.n else 0, k, T[k] + 1))
        W = [(w * (0.5 + rng.random()), k, t) for w, k, t in W if tabu.get((k, t), -1) < got and w > 1e-9]
        if not W: break
        W.sort(reverse=True); _, k, t = W[0]; was = T[k]; S.put(k, t); v = S.go(); tried += 1
        if v > best + 1e-6: best = v; got += 1
        else: S.put(k, was); tabu[k, t] = got
        if v <= best - 1e-9 or tabu.get((k, t)) == got: S.go()
    return best, tried, got, time.time() - t0
if __name__ == '__main__':
    G = {'rocket-silo': 1, 'rocket-part': 100}; TC = closure('rocket-silo'); n = int(sys.argv[2]); total = float(sys.argv[1]); t0 = time.time()
    R = Plan(G, TC, grid(total * 60, n)); d = R.solve(limit=60); print(f'{total:.0f} min gradual: {d:.3f} {R.secs:.1f} s', flush=True)
    S = Sched(G, TC, grid(total * 60, n)).build()
    for k, t in first(R, 0.97).items(): S.put(k, t)
    v = S.go(); print(f'first moments: {v:.3f}, {S.secs:.1f} s', flush=True); print(improve(S, float(sys.argv[3])), f'{time.time() - t0:.0f} s in all'); json.dump(S.T, open(f'T_{total:.0f}_{n}.json', 'w')); print(sorted(S.T.items(), key=lambda q: q[1]))
