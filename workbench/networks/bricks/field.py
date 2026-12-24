"""Rough scenes (sites anywhere, lakes): highways stay straight, side roads stand where the sites need them.

  plan(S, H, seed) -> (roads, cost)     annealing over side roads: x, course, the one or two sites each carries
  build(S, H, roads) -> Net
H: the y of the highways, on rows no lake touches in the stretch used; `rows(S)` gives choices."""
import random, math, collections
from wall import *
from yard import bad
R = 47                                               # a stop may stand 48 from its site
@dataclass
class Road:
    c: int; x: int; ids: list; free: int = 0; dead: str = ''       # dead: a dead end 'S' below highway c, or 'N' above highway c + 1, for one site
    def copy(self): return Road(self.c, self.x, list(self.ids), self.free, self.dead)
class Field:
    def __init__(self, S, H, tracks=3, passes=1, apart=0, near=0):
        self.near = near                              # what it costs, over and above, when no train can wait between two joints
        self.S, self.H, self.tracks, self.passes, self.apart = S, H, tracks, passes, apart; self.site = {s.id: s for s in S.sites}; self.C = len(H) - 1; self.memo = {}
    def place(self, r):
        """(top of the platforms, how long) for a side road, or None if some stop would stand too far from its site or a lake is in the way."""
        k = (r.c, r.x, tuple(r.ids), r.free, r.dead, self.H[r.c], self.H[r.c + 1])
        if k not in self.memo: self.memo[k] = self._place(r)
        return self.memo[k]
    def _place(self, r):
        H, S = self.H, self.S; y0, y1 = H[r.c] + S0, H[r.c + 1] + N0; n = len(r.ids); L = 26
        cols = {(1, 0): (0,), (2, 0): (-4, 0), (2, 1): (-4, 4), (2, 2): (-4, 8), (1, 1): (-4, 0), (1, 2): (-4, 0)}[n, 0 if not r.free else 2 if r.free == 2 else 1]
        if r.dead:                                    # one stop, at the far end: 24 tiles from the joint
            s = self.site[r.ids[0]]; Y = H[r.c] if r.dead == 'S' else H[r.c + 1]; a0, a1 = (Y - 2, Y + S0 + DEAD) if r.dead == 'S' else (Y + N0 - DEAD, Y + 4); y = a1 - 1 if r.dead == 'S' else a0 + 1
            if y1 - y0 < DEAD + 4 or abs(s.x - r.x - (-1 if r.dead == 'S' else 3)) > R or abs(s.y - y) > R: return None
            near = (Y - 2, Y + 17) if r.dead == 'S' else (Y - 15, Y + 4)
            if any(r.x - 2 < c and a < r.x + 4 and a0 - 1 < d and b < a1 + 1 or r.x - 13 < c and a < r.x + 15 and near[0] < d and b < near[1] for a, b, c, d in S.lakes): return None
            return y - 13, DEAD
        wide = (r.x - 1 + min(cols), r.x + 3 + max(cols))
        for a, b, c, d in S.lakes:
            if wide[0] - 1 < c and a < wide[1] + 1 and y0 - 1 < d and b < y1 + 1: return None
            for Y, up in ((H[r.c], 1), (H[r.c + 1], -1)):       # the turns, on either side
                if r.x - 13 < c and a < r.x + 15 and (Y - 2 if up == 1 else Y - 15) < d and b < (Y + 17 if up == 1 else Y + 4): return None
        f = (0 if n == 1 and not r.free else 22 if r.free == 2 and n == 2 else 14); lo, hi = y0 + f, y1 - f - L
        for i, dx in zip(r.ids, cols):
            s = self.site[i]
            if not (s.x - R <= r.x - 1 + dx and r.x + 3 + dx <= s.x + R): return None
            lo, hi = max(lo, s.y - R - 3 + 0), min(hi, s.y + R - 23)
        lo += lo % 2; hi -= hi % 2
        if n == 1 and not r.free:                     # it takes all the room; only the stops must be right
            if y1 - y0 < L or lo > hi: return None
            return y0, y1 - y0
        if lo > hi: return None
        want = (y0 + y1 - L) / 2; return max(lo, min(hi, round(want / 2) * 2)), L
    def cost(self, roads):
        H = self.H; big = 0; bend = 0.; on = [[] for _ in H]; at = []; via = collections.defaultdict(list); xs = [[] for _ in H]
        for r in roads:
            p = self.place(r)
            if not p: big += 1
            kinds = {self.site[i].kind for i in r.ids}; k = kinds.pop() if len(kinds) == 1 else '?'
            if k == '?': bend += 150                  # its two stations could not reach each other but round about, through a third
            for j in (r.c, r.c + 1) if not r.dead else (r.c,) if r.dead == 'S' else (r.c + 1,): on[j].append((r.x, k, j == r.c)); xs[j].append(r.x)
            if r.free: via[r.c].append(r.x)
            y = p[0] + 13 if p else 0
            if r.dead and (r.c, r.dead) in ((0, 'S'), (self.C - 1, 'N')): bend += 30; big += not any(q.c == r.c and q.free for q in roads)
            for i in r.ids: s = self.site[i]; at.append((s.kind, s.weight, r.x, r.c, y))
            bend += (6 + self.near / 2) * (2 - len(r.ids)) + 25 * bool(r.dead)
        for l in on:
            l.sort()
            for i, p in enumerate(l):
                for q in l[i + 1:i + 3]:
                    d = q[0] - p[0]
                    if p[2] == q[2] and d < 26: big += 1
                    bend += bad(d, p[1] == q[1] != '?') + self.near * (26 <= d < 50 or 8 < d < 26) + (120 if d < 26 and not p[1] == q[1] != '?' else 0)     # nor could these two
        big += sum(not via.get(c) for c in range(1, self.C - 1))         # an inner course nobody can pass
        for l in via.values(): l.sort(); bend += sum(max(0, self.apart - (b - a)) * .5 for a, b in zip(l, l[1:]))
        for j, l in enumerate(xs):
            if not l: big += 1; continue
            for a, b, c, d in self.S.lakes:
                if min(l) < c and a < max(l) + 2 and H[j] - 2 < d and b < H[j] + 4: big += 1
        way = w = 0.
        for i, (k, v, x, c, y) in enumerate(at):
            for k2, v2, x2, c2, y2 in at[:i]:
                if k == k2: continue
                w += v * v2
                if c == c2: d = min(abs(y - H[c]) + abs(y2 - H[c]), abs(y - H[c + 1]) + abs(y2 - H[c + 1])) + abs(x - x2)
                else:
                    a, b = min(c, c2), max(c, c2); d = abs(y - y2) + self.across(x, x2, [via.get(q) or [] for q in range(a + 1, b)])
                way += v * v2 * d
        return way / max(w, 1) + bend + 300 * big + .1 * (H[-1] - H[0]) + 5 * (max(0, -24 - H[0]) + max(0, H[-1] - self.S.h - 24)), big
    def across(self, x, x2, via):
        d = {x: 0}
        for l in via: d = {p: min(v + abs(p - q) for q, v in d.items()) for p in l} if l else {q: v + 150 for q, v in d.items()}
        return min(v + abs(x2 - q) for q, v in d.items())
    def mend(self, roads, rnd):
        for c in range(self.C):
            l = [r for r in roads if r.c == c and not r.dead]; outer = any(r.dead and (r.c, r.dead) in ((0, 'S'), (self.C - 1, 'N')) and r.c == c for r in roads); want = 0 if c in (0, self.C - 1) and not outer else min(self.passes, len(l));
            got = [r for r in l if r.free]
            for r in roads:
                if r.dead: r.free = 0
            for r in got[want:]: r.free = 0
            for r in rnd.sample([r for r in l if not r.free], max(0, want - len(got))): r.free = self.tracks
        return roads
    def move(self, roads, rnd):
        q = [r.copy() for r in roads]; k = rnd.random(); sick = [r for r in q if not self.place(r)]; r = rnd.choice(sick) if sick and rnd.random() < .5 else rnd.choice(q)
        if k < .45: r.x += rnd.choice((-40, -20, -8, -4, -2, 2, 4, 8, 20, 40))
        elif k < .55: r.c = max(0, min(self.C - 1, r.c + rnd.choice((-1, 1))))
        elif k < .58 and len(r.ids) == 1: r.dead = rnd.choice(('', 'S', 'N')); r.free = 0 if r.dead else r.free
        elif k < .6 and len(r.ids) == 2: r.ids.reverse()
        elif k < .7 and len(r.ids) == 2: i = r.ids.pop(rnd.randrange(2)); q.append(Road(rnd.choice((r.c, max(0, r.c - 1), min(self.C - 1, r.c + 1))), int(self.site[i].x // 2 * 2 + rnd.randrange(-20, 22, 2)), [i]))
        elif k < .9:                                  # a site goes to another side road that has room, or two sites change places
            i = rnd.choice(r.ids); s = self.site[i]; near = [o for o in q if o is not r and abs(o.x - s.x) < 100]
            if near:
                o = rnd.choice(near)
                if len(o.ids) == 1 and not o.dead: r.ids.remove(i); o.ids.insert(rnd.randrange(2), i); q = [r for r in q if r.ids]
                else: j = rnd.randrange(len(o.ids)); r.ids[r.ids.index(i)], o.ids[j] = o.ids[j], i
        else:
            f = [o for o in q if o.free]; o = [o for o in q if not o.dead and not o.free and any(p.c == o.c for p in f)]
            if f and o: rnd.choice(f).free = 0; rnd.choice(o).free = self.tracks
        return self.mend(q, rnd)
def rows(S, rnd, C):
    """A random choice of C + 1 rows for the highways: far enough apart for a station, and near enough to the edges to reach every site."""
    top = min(s.y for s in S.sites); low = max(s.y for s in S.sites); clear = lambda y: not any(y - 2 < d and b < y + 4 for a, b, c, d in S.lakes)
    while True:
        H = [rnd.randrange(-20, max(-18, top + 10), 2)] + sorted(rnd.randrange(60, S.h - 50, 2) for _ in range(C - 1)) + [rnd.randrange(low - 6, S.h + 22, 2)]
        if sum(not clear(y) for y in H) > (rnd.random() < .2): continue
        if all(b - a >= 84 for a, b in zip(H, H[1:])) and max(b - a for a, b in zip(H, H[1:])) < 1.8 * (H[-1] - H[0]) / C: return H
def plan(S, C, seed=1, steps=8000, tries=12, **kw):
    R0 = random.Random(seed); pool = []
    def anneal(F, roads, n, hot):
        c = F.cost(roads); best = (c, roads, F.H)
        for i in range(n):
            T = hot * (1 - i / n) + .1; q, H = roads, F.H
            if R0.random() < .12:                     # a highway moves
                j = R0.randrange(len(H)); G = list(H); G[j] += R0.choice((-20, -8, -4, -2, 2, 4, 8, 20))
                if any(b - a < 84 for a, b in zip(G, G[1:])): continue
                F.H = G
            else: q = F.move(roads, R0)
            d = F.cost(q)
            if d[0] < c[0] or R0.random() < math.exp((c[0] - d[0]) / T):
                roads, c = q, d
                if c[0] < best[0][0]: best = (c, roads, F.H)
            else: F.H = H
        F.H = best[2]; return best[:2]
    for t in range(tries):
        F = Field(S, rows(S, R0, C), **kw); roads = []
        for s in S.sites: c = min(range(C), key=lambda c: abs(s.y - (F.H[c] + F.H[c + 1]) / 2)); roads.append(Road(c, s.x // 2 * 2, [s.id]))
        pool.append((*anneal(F, F.mend(roads, R0), steps // 6, 60), F))
    pool.sort(key=lambda p: p[0][0]); out = []
    for c, roads, F in pool[:3]: b = anneal(F, roads, steps, 40); out.append((*b, F))
    return min(out, key=lambda p: p[0][0])
def build(S, F, roads, **kw):
    kw.setdefault('turns', NEAR + FAR + ALONG); V = []
    for r in roads:
        if r.dead: V.append(Vert(r.x, r.c + (r.dead == 'N'), r.c + (r.dead == 'N'), r.ids[0], dead=r.dead)); continue
        at, L = F.place(r); lim = [(F.site[i].y - 48, F.site[i].y + 48) for i in r.ids]
        if len(r.ids) == 1 and not r.free: it = ('stand', r.ids[0], *lim[0])
        elif not r.free: it = ('twin', *r.ids, at - 14, L, 4, *lim)
        elif len(r.ids) == 1: it = ('twin', r.ids[0], '', at - 14, L, 4, lim[0], lim[0])
        else: it = ({1: 'three', 2: 'four', 3: 'wait3'}[r.free], *r.ids, at - (22 if r.free == 2 else 14), L, *lim)
        V.append(Vert(r.x, r.c, r.c + 1, [[it]]))
    return wall(F.H, V, **kw)
if __name__ == '__main__':
    import bench, sys, time; from ways import ways
    for n, s, C in ((12, 1, 2), (12, 2, 2), (24, 1, 2), (24, 1, 3), (24, 2, 2), (24, 2, 3), (48, 1, 3), (48, 2, 3)):
        S = bench.scene(n, True, s); t = time.time(); c, roads, F = plan(S, C, steps=6000 if n < 48 else 4000)
        try: T = build(S, F, roads).finish(); bench.check(S, T); print(S.name, C, 'cost %.0f, %d broken' % c, F.H, len(roads), 'side roads', ways(S, T), bench.cost(T)['track'], f'{time.time()-t:.0f}s', flush=True)
        except Exception as e: print(S.name, C, 'cost %.0f, %d broken' % c, F.H, len(roads), repr(e)[:200], f'{time.time()-t:.0f}s', flush=True)
