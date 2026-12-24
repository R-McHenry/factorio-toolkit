from search import *
from qworld import *
def layer(w, extra=()):
    S = set(); st = [k for i in w.goal for k in (w.R[i]['tech'] or [])] + list(extra)
    while st:
        k = st.pop()
        if k not in S: S.add(k); st += w.pre[k]
    T = {}; 
    for _ in range(60): T = {k: max([T.get(p, 0) + (2 if p in w.after.get(k, ()) else 1) for p in w.pre[k]] or [1]) for k in S}
    return T
if __name__ == '__main__':
    w = QWorld({'processing-unit': 50000}); T = layer(w, ['fulgora back', 'electric-mining-drill', 'quality-module', 'effect-transmission', 'automation-3']); n = max(T.values()) + 6; print(n, len(T)); P = Plan(w, n, .5); dt = np.array([90.] * 4 + [360.] * (n - 4)); dt[T['fulgora trip']:T['fulgora back']] = 41 * 60
    for i in range(6): P.solve(T, dt); a = P.last; c = P.price(.02); print(P.v.size, round(a, 1), 's goal', round(P.done, 4), 'late', {k: round(v, 3) for k, v in P.late.items() if v > 1e-4}, c, flush=True)
    end = P.N[-1]; print(round(sum(dt) / 60), {k: round(x) for k, x in zip(P.K, end) if x > .5})
