"""Trees built from parts: clusters of stations on one track, joined by a trunk of two (or four) tracks with waiting zones.

A `Tree` collects rails. Everything that branches off is an *open* joint, where a station bay may go on; `serve` picks which site gets which
bay (the shortest bays in all that bring each stop within reach) and lays them. Rails that no trip needs are dropped by
`autosignal.compile`, so parts may lay every way there is.
A road's end is the joint of the track that leaves it, heading out; with two tracks the other one stands 4 tiles to the left.
"""
import math, sys
import parts, autosignal, bench
from parts import Rails
from kit import turn, back, KitError
sys.path.insert(0, '/home/user/work/railport/fk-rail')
def left(j, n=4): x, y = turn(j[2] // 4, -n, 0); return (j[0] + x, j[1] + y, j[2])      # the track n tiles to the left, same heading
class Tree(Rails):
    def __init__(self): super().__init__(); self.open = []; self.walls = set()
    def add(self, m, k=0, dx=0, dy=0):
        """Lay another tree here; its open joints come along."""
        f = self.lay(m, k, dx, dy); self.open += [f(j) for j in getattr(m, 'open', ())]; return f
    def grow(self, g, n, w=2):
        """n straight rails on from road end g. -> the new end"""
        if w == 1: return self.run(g, 'S' * n, True)
        e = self.run(g, 'S' * n); self.run(back(left(e)), 'S' * n); return e
    def hang(self, sub, e, g, w=2):
        """Lay `sub` so that its road end e meets road end g."""
        t = left(g) if w == 2 else g; k = (g[2] + 8 - e[2]) // 4 % 4; x, y = turn(k, *e[:2]); return self.add(sub, k, t[0] - x, t[1] - y)
    def join(self, a, b, w=2):
        """Track between two road ends that look at each other (joints heading out of each). Straight if they are in line, else the router finds it."""
        gx, gy = b[0] - a[0], b[1] - a[1]; ux, uy = turn(a[2] // 4, 0, -1); far = gx * ux + gy * uy; end = left(b) if w == 2 else b
        if (a[2] + 8) % 16 == b[2] and a[2] % 4 == 0 and (end[0] - a[0], end[1] - a[1]) == (ux * far, uy * far) and far >= 0:
            self.run(a, 'S' * int(far // 2), w == 1)
            if w == 2: self.run(b, 'S' * int(far // 2))
            return far
        from fk.rail import route as rt
        A, B = ((a, left(a)), (back(left(b)), back(b))) if w == 2 else (a, back(b)); r = rt.route(A, B, self.walls, again=4)
        for i, js in enumerate(r.tracks):
            js = [tuple(j) for j in js]; js = js if i == 0 else [back(j) for j in js[::-1]]
            for p, q in zip(js, js[1:]): self.run(p, step(p, q), w == 1)
        return sum(p.length for p in r.pieces[0])
def step(p, q):
    from kit import piece
    return next(s for s in 'SLR' if piece(p, s).b == q)
def comb(xs, w=1, off=0):
    """A cluster: a trunk of w tracks along x with its mouth at x = 0 looking west, a branch north and south at every x, the last one the end.
    `off`: the south branches stand that much further east (not at the end); then no way is laid straight across: only for stations of one kind.
    -> (Tree, mouth joint)"""
    m = Tree(); y = 1; m.pairs = []; end = xs[-1]
    for c in xs[:-1]:
        m.open += [parts.tap(m, c, 'N', w, y), parts.tap(m, c + off, 'S', w, y)]
        if not off: parts.across(m, c, w, y)
    m.open += parts.fork(m, end, y, True, w); parts.across(m, end, w, y); n = (end - 13) // 2
    if w == 1: m.run((0, y, 4), 'S' * n, True)
    else: m.run((0, y + 4, 4), 'S' * n); m.run((2 * n, y, 12), 'S' * n)
    return m, (0, y, 12)
def comb2(xs):
    """`comb` with two tracks up to and into its first place. -> (Tree, the road end of its two tracks)"""
    m = Tree(); m.open += parts.mixed(m, xs[0]); parts.across(m, xs[0], 2); q, e = comb([x - xs[0] - 13 for x in xs[1:]]); m.add(q, 0, xs[0] + 13, 4)
    if xs[0] > 13: parts.road(m, 0, xs[0] - 13, 2, 2, 2)
    return m, (0, 1, 12)
def mouth(m, at):
    """Two tracks into one: put before a cluster's mouth `at` (one track). -> the road end of the two tracks."""
    q = Tree(); q.run((0, 5, 4), 'LSR'); q.run((14, 1, 12), 'S' * 7)                      # two tracks at x = 0, looking west; one at x = 14
    k = (at[2] - 12) // 4 % 4; x, y = turn(k, 14, 1); f = m.lay(q, k, at[0] - x, at[1] - y); return f((0, 1, 12))
def junction(m, mod, x, y, k=0):
    """A junction of the kit with its middle at (x, y), both odd. -> {side: road end}, the sides named after the turn."""
    dx, dy = (x - 1, y - 1) if k % 4 == 0 else (x + 1, y - 1) if k % 4 == 1 else (x + 1, y + 1) if k % 4 == 2 else (x - 1, y + 1)
    q = m.put(mod, k, dx, dy); return {'NESW'[p.h // 4]: (*p.out, p.h) for p in q.ports.values()}
def bay_place(j, n):
    """Where the stop of a bay of n rails stands."""
    ux, uy = turn(j[2] // 4, 0, -1); x, y = turn(j[2] // 4, 2, 1); return j[0] + ux * 2 * n + x, j[1] + uy * 2 * n + y
def shortest(cost):
    """The cheapest way to give every row a column of its own (rows <= columns): a plain Hungarian method."""
    n, m = len(cost), len(cost[0]); u, v, p, way = [0.] * (n + 1), [0.] * (m + 1), [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i; j0 = 0; low = [math.inf] * (m + 1); used = [False] * (m + 1)
        while True:
            used[j0] = True; i0 = p[j0]; d = math.inf; j1 = 0
            for j in range(1, m + 1):
                if not used[j]:
                    c = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if c < low[j]: low[j] = c; way[j] = j0
                    if low[j] < d: d = low[j]; j1 = j
            for j in range(m + 1):
                if used[j]: u[p[j]] += d; v[j] -= d
                else: low[j] -= d
            j0 = j1
            if p[j0] == 0: break
        while j0: j1 = way[j0]; p[j0] = p[j1]; j0 = j1
    return {p[j] - 1: j - 1 for j in range(1, m + 1) if p[j]}
def need(j, s, least=12, most=60):
    """The fewest rails that bring a bay from open joint j within reach of site s, or None."""
    for n in range(least, most):
        x, y = bay_place(j, n)
        if abs(x - s.x) <= bench.REACH and abs(y - s.y) <= bench.REACH: return n
def serve(m, S, least=12, most=60, twin=20., tries=4000, strict=()):
    """Give every site a bay: the shortest bays in all, and stations of one kind opposite each other where that costs less than `twin` rails,
    for then the way straight across the trunk is not needed (m.open holds the two sides of a place one after the other). `strict`: places where the two must be of one kind."""
    import random
    need_ = [[need(j, s, least, most) or 10 ** 6 for j in m.open] for s in S.sites]; got = shortest(need_); lost = [S.sites[i].id for i, k in got.items() if need_[i][k] >= 10 ** 6]
    if lost: raise ValueError(f'out of reach: {lost}')
    at = {k: i for i, k in got.items()}; R = random.Random(1); n = len(m.open)
    def bill(ks):
        c = 0.
        for p in {k // 2 for k in ks}:
            two = [at.get(2 * p), at.get(2 * p + 1)]; c += sum(need_[i][k] for i, k in zip(two, (2 * p, 2 * p + 1)) if i is not None)
            if None not in two and S.sites[two[0]].kind != S.sites[two[1]].kind: c += twin if p not in strict else 1000.
        return c
    def swap(ks): got = [at.pop(k, None) for k in ks]; [at.__setitem__(k, v) for k, v in zip(ks, got[1:] + got[:1]) if v is not None]
    near = [[k for k, j in enumerate(m.open) if k != i and abs(j[0] - a[0]) + abs(j[1] - a[1]) < 150] for i, a in enumerate(m.open)]
    N = tries * max(1, n // 12); now = bill(range(n)); best = now, dict(at)
    for t in range(N):
        a = R.randrange(n); ks = [a] + R.sample(near[a], 1 if R.random() < .4 else 2) if len(near[a]) > 1 else R.sample(range(n), 2); was = bill(ks); swap(ks); d = bill(ks) - was
        if d <= 0 or R.random() < math.exp(-d / (6 * (1 - t / N) ** 2 + .01)):
            now += d
            if now < best[0] - 1e-6: best = now, dict(at)
        else: [swap(ks) for _ in range(len(ks) - 1)]
    at = best[1]
    if any(at.get(2 * p) is not None and at.get(2 * p + 1) is not None and S.sites[at[2 * p]].kind != S.sites[at[2 * p + 1]].kind for p in strict): raise ValueError('no way to put one kind on both sides')
    for k, i in at.items(): m.bay(m.open[k], need_[i][k], S.sites[i].id)
    return m
