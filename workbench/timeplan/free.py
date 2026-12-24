"""The same self-building factory with free step lengths. The order in which technologies open is fixed; how long each step lasts is not.
Machines times step length is a product of two unknowns, so it is solved as a run of linear programs, each a small move from the last."""
from sched import *
from run import spread
INF = highspy.kHighsInf
#: technologies the silo does not ask for, but that pay for themselves: {tech: the step to open it in, for a file that has none}
EXTRA = {'electric-mining-drill': 5}
FAST = __import__('os').environ.get('FAST', '1') == '1'
class Free(Sched):
    def __init__(self, goal, techs, n, **kw): super().__init__(goal, techs, [1.0] * n, **kw)
    def ready(self, T, dt0, N0=None):
        self.D = [self.var(('dt', t), 1.0, math.inf) for t in range(self.n)]; name = {x: i for i, x in enumerate(self.rname) if x}; self.prod = []
        self.build(); name = {x: i for i, x in enumerate(self.rname) if x}; rows = {}
        for i, j, c in self.A: rows.setdefault(i, []).append((j, c))
        Nc = {self.col['N', k, t]: (k, t) for k in self.kinds for t in range(self.n)}; h = self.h
        for x, i in name.items():
            t = x[-1]
            if x[0] in ('hand craft', 'player'): h.changeRowBounds(i, -INF, 0.0); h.changeCoeff(i, self.D[t], -1.0)
            else: self.prod.append((i, t, [(j, c) for j, c in rows[i] if j in Nc]))
        [self.put(k, v) for k, v in T.items() if v and k in self.T]       # 0: nothing asks for it
        for t in range(self.n): h.changeColCost(self.D[t], 1.0)
        for k in self.op: h.changeColCost(self.col['late', k], 2e4)
        if FAST: h.setOptionValue('solver', 'ipm'); h.setOptionValue('run_crossover', 'off')
        h.changeColCost(self.done, -2e5); self.dt = np.array(dt0, float); return self
    def around(self, dt, N, trust):
        """The products as they are near this point; ``trust``: how far a step may stretch or shrink."""
        h = self.h
        for i, t, cs in self.prod:
            s = 0.0
            for j, c in cs: h.changeCoeff(i, j, c * dt[t]); s += c * N[j]
            h.changeCoeff(i, self.D[t], s); h.changeRowBounds(i, -INF, s * dt[t])
        for t in range(self.n): h.changeColBounds(self.D[t], max(1.0, dt[t] * (1 - trust)), dt[t] * (1 + trust))
    def step(self):
        self.h.run(); st = self.h.modelStatusToString(self.h.getModelStatus())
        if st != 'Optimal': raise RuntimeError(st)
        s = self.h.getSolution(); self.v = np.array(s.col_value); return self.h.modelStatusToString(self.h.getModelStatus())
    def fixed(self, dt):
        """With the lengths held: an ordinary linear program, so an honest answer. How much of the goal is reached?"""
        self.around(dt, np.zeros(len(self.lo)), 0.0); st = self.step(); return self.v[self.done], sum(self.v[self.col['late', k]] for k in self.op), st
if __name__ == '__main__':
    G = {'rocket-silo': 1, 'rocket-part': 100}; TC = closure('rocket-silo') | {k for x in EXTRA for k in closure(x)}; f, n, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); out = sys.argv[4]; t0 = time.time(); g = json.load(open(f)); T = {k: min(n - 1, max(1, round(v * n / g['n']))) for k, v in (EXTRA | g['T']).items() if v}; total = g['total'] * 60 * 1.05
    S = Free(G, TC, n).ready(T, [x * 1.001 for x in g['dt']] if 'dt' in g else grid(total, n)); d = S.fixed(S.dt); print(f'start {sum(S.dt) / 60:.0f} min: {d}', f'{time.time() - t0:.1f} s', flush=True); dt, N, trust, best = S.dt.copy(), S.v.copy(), 0.25, sum(S.dt) if d[0] > 0.999 and d[1] < 1e-4 else 1e9; bd = dt.copy()
    while time.time() - t0 < secs and trust > 0.01:
        S.around(dt, N, trust); st = S.step(); new = np.array([S.v[c] for c in S.D]); say = sum(new); v0 = S.v.copy(); d = S.fixed(new); k = 0
        while (d[0] < 0.9995 or d[1] > 1e-3) and k < 3: new = new * 1.02; k += 1; d = S.fixed(new)
        ok = d[0] >= 0.9995 and d[1] <= 1e-3 and sum(new) < best - 1
        print(f'{time.time() - t0:4.0f} s: hoped {say / 60:.1f} min, holds at {sum(new) / 60:.1f} ({d[0]:.3f}, late {d[1]:.3f}) trust {trust:.2f} {"" if ok else "no"}', flush=True)
        if ok: best = sum(new); dt, N, bd = new, S.v.copy(), new.copy(); trust = min(0.4, trust * 1.2); json.dump(dict(total=best / 60, n=n, dt=list(bd), T=S.T), open(out, 'w'))
        else: trust *= 0.5
    d = S.fixed(bd); print('best', round(sum(bd) / 60, 1), 'min', d)
