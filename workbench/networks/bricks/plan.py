"""From a scene to a wall: which site gets which place on which vertical."""
import collections
from wall import *
import bench
R = bench.REACH
def assign(C, m):
    """C: per row {column: cost}. Cheapest way to give every row a column of its own (shortest augmenting paths)."""
    row, u, v = {}, [0.] * len(C), [0.] * m; col = {}
    for r in range(len(C)):
        D, prev, done = {}, {}, set(); i, base = r, 0.
        while True:
            for j, c in C[i].items():
                d = base + c - u[i] - v[j]
                if j not in done and d < D.get(j, 1e18) - 1e-12: D[j] = d; prev[j] = i
            left = [j for j in D if j not in done]
            if not left: raise KitError(f'no place left for row {r}')
            j = min(left, key=lambda j: (D[j], j)); done.add(j); base = D[j]
            if j not in row: break
            i = row[j]
        for k in done:
            if k != j: v[k] -= base - D[k]; u[row[k]] += base - D[k]
        u[r] += base; end = j
        while True:
            i = prev[end]; nxt = col.get(i); row[end] = i; col[i] = end
            if i == r: break
            end = nxt
    return col
def seats(H, xs, S):
    """In-line stations, one a course of a vertical. xs: per course the x of its verticals. -> {(course, x): site}"""
    slots = [(c, x) for c in range(len(H) - 1) for x in xs[c]]; C = [{} for _ in S.sites]
    for i, s in enumerate(S.sites):
        for j, (c, x) in enumerate(slots):
            y0, y1 = H[c] + S0, H[c + 1] + N0
            if abs(x - 1 - s.x) <= R and abs(x + 3 - s.x) <= R and halts(1, y0, y1, '', s.y - R, s.y + R): C[i][j] = 1 + 1e-3 * abs(x - s.x)
    M = assign(C, len(slots))
    return {slots[j]: S.sites[i] for i, j in M.items()}
def rows_inline(S, H, xs, keep=(), **kw):
    """Every vertical runs over one course. keep: (course, x) of verticals without a station, for trains that change highway."""
    P = seats(H, xs, S); V = [Vert(x, c, c + 1, [[('in', s.id, s.y - R, s.y + R)]]) for (c, x), s in sorted(P.items())]
    return wall(H, V + [Vert(x, c, c + 1) for c, x in keep], **kw)
