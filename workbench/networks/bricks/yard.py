"""Factory blocks of different sizes in courses between highways (blocks.py).

  plan(B, courses, seed) -> (net, where)
Blocks go in pairs of one kind, with a side road between the two that carries both their stations on two tracks. Pairs are sorted
into courses by height, so that little ground is lost, then moved about until trips are short and no two joints on a highway are at a bad distance."""
import random, math, collections, itertools
from wall import *
from blocks import blocks, fits
GAP = 10                                             # between the two blocks of a pair: two tracks 4 apart, 3 tiles of room on each side
TOP, LOW = 14, 12                                    # from a highway's middle (Y + 1) to the blocks under and over it
@dataclass
class Unit:
    a: object; b: object = None                      # the block west of the side road and the one east of it; no block: a passing road
    free: int = 0                                    # tracks between the two stations for trains that pass through: 1, 3 (one, where a train may wait) or 2 (one each way, to wait on)
    @property
    def more(self): return {0: 0, 1: 4, 2: 8, 3: 4}[int(self.free)]
    @property
    def w(self): return 6 if not self.a else self.a.w + (GAP + self.more + self.b.w if self.b else 7)
    @property
    def h(self): return 0 if not self.a else max(self.a.h, self.b.h if self.b else 0)
    @property
    def road(self): return 2 if not self.a else self.a.w + (6 if self.b else 2)      # x of the side road (its Vert.x) from the unit's left edge
    def flip(self): return Unit(self.b, self.a, self.free) if self.b else self
def pairs(B):
    """Pairs of one kind with the nearest heights; the odd one of a kind stays alone."""
    out = []
    for k in 'AB':
        l = sorted((b for b in B.blocks if b.kind == k), key=lambda b: b.h); out += [Unit(*l[i:i + 2]) for i in range(0, len(l), 2)]
    return out
OK = {4, 6, 8, 16, 18, 20, 22, 24}                   # offsets at which a joint above and one below may share a stretch of highway (near.py)
def bad(d, same):
    """What a distance d between two joints of one highway costs; same: whether both side roads carry one kind."""
    d = abs(d)
    if d >= 50: return 0
    if d >= 26: return 6 - (d - 26) * .1
    return (3 if d in OK else 12 if d == 0 else 25) + (0 if same else 120)      # joined to the highway so near each other, neither can be reached from the other
class Plan:
    """rows: per course a list of units from the west, each with the free ground before it."""
    def __init__(self, B, courses, rnd, passing=0, three=0, tracks=1):
        U = sorted(pairs(B), key=lambda u: -u.h); self.B, self.rnd = B, rnd; tot = sum(u.w + 2 for u in U); rows = [[] for _ in range(courses)]
        want = tot / courses; k = 0; acc = 0
        for i, u in enumerate(U):                     # tallest pairs together, each course filled to the same width
            if rows[k] and k < courses - 1 and (acc + u.w / 2 > want or len(U) - i <= courses - 1 - k): k += 1; acc = 0
            rows[k].append([2, u]); acc += u.w + 2
        self.rows = rows; rnd.shuffle(self.rows); self.passing, self.three, self.tracks = passing, three, tracks; self.mend()
    def mend(self):
        """As many passing roads as asked for in every course but the first and the last, none in those."""
        for c, r in enumerate(self.rows):
            have = [e for e in r if not e[1].a]; n = 0 if c in (0, len(self.rows) - 1) else self.passing
            for e in have[n:]: r.remove(e)
            twins = [e[1] for e in r if e[1].b]; k = 0 if c in (0, len(self.rows) - 1) else min(self.three, len(twins)); got = [u for u in twins if u.free]
            for u in got[k:]: u.free = 0
            for u in self.rnd.sample([u for u in twins if not u.free], max(0, k - len(got))): u.free = self.tracks
            for i in range(n - len(have)): r.insert(len(r) * (i + 1) // (n + 1), [2, Unit(None)])
    def spots(self):
        self.width = max(sum(g + u.w for g, u in r) for r in self.rows); y = 0; out = []; self.H = [0]
        for r in self.rows:
            h = max([58] + [max(u.h, 76 if u.free == 2 else 0) for _, u in r]); x = 0; c = []
            for g, u in r: x += g; c.append((x, u)); x += u.w
            out.append((self.H[-1] + 1 + TOP, h, c)); self.H.append(self.H[-1] + TOP + LOW + h + (h + TOP + LOW) % 2)
        return out
    def cost(self):
        P = self.spots(); at = []; way_by = collections.defaultdict(list); roads = [[] for _ in self.H]; bend = 0.
        for c, (y, h, l) in enumerate(P):
            for x, u in l:
                r = x + u.road; k = u.a.kind if u.a else ''; roads[c].append((r, k)); roads[c + 1].append((r, k)); (not k or u.free) and way_by[c].append(r)
                for b in (u.a, u.b):
                    if b: at.append((b.kind, b.weight, r, c))
        for l in way_by.values():                     # two passing roads close together make a circle that few trains fill (rings.py); not asked for where every side road is open
            l.sort(); bend += sum(max(0, (10 * len(self.B.blocks) if self.three + self.passing < 4 else 0) - (q - p)) * .5 for p, q in zip(l, l[1:]))
        for l in roads:
            l.sort(); bend += sum(bad(q[0] - p[0], p[1] == q[1]) for i, p in enumerate(l) for q in l[i + 1:i + 3])
        way = w = 0
        for i, (k, v, x, c) in enumerate(at):
            for k2, v2, x2, c2 in at[:i]:
                if k != k2: lo, hi = min(c, c2), max(c, c2); w += v * v2; way += v * v2 * (self.across(x, x2, [way_by[q] for q in range(lo + 1, hi)]) + 40 + sum(P[q][1] + 26 for q in range(lo + 1, hi)) + (self.P2(P[lo][1]) + self.P2(P[hi][1])))
        return way / w + bend + .15 * self.width + .1 * self.H[-1]
    def across(self, x, x2, via):
        """Tiles along the highways from x to x2, changing course by course at a passing road where there is one."""
        d = {x: 0}
        for l in via: d = {p: min(v + abs(p - q) for q, v in d.items()) for p in l} if l else d
        return min(v + abs(x2 - q) for q, v in d.items())
    def P2(self, h): return h / 2 + 13
    def copy(self): q = Plan.__new__(Plan); q.B, q.rnd, q.passing, q.three, q.tracks = self.B, self.rnd, self.passing, self.three, self.tracks; q.rows = [[[g, Unit(u.a, u.b, u.free)] for g, u in r] for r in self.rows]; return q
    def move(self):
        q = self.copy(); R = self.rnd; k = R.random(); r = R.choice([r for r in q.rows if r])
        if k < .25 and len(r) > 1: i, j = R.sample(range(len(r)), 2); r[i], r[j] = r[j], r[i]
        elif k < .4: e = R.choice(r); e[1] = e[1].flip()
        elif k < .75: e = R.choice(r); e[0] = max(2, e[0] + R.choice((-20, -8, -4, -2, 2, 4, 8, 20)))
        elif k < .8: R.shuffle(q.rows)
        elif k < .85:                                 # another side road of the course gets the free track
            f = [u for _, u in r if u.b and u.free]; o = [u for _, u in r if u.b and not u.free]
            if f and o: R.choice(f).free = 0; R.choice(o).free = self.tracks
        else:                                         # two units change places between courses
            s = R.choice([r for r in q.rows if r]); i, j = R.randrange(len(r)), R.randrange(len(s))
            if r[i][1].a and s[j][1].a: r[i][1], s[j][1] = s[j][1], r[i][1]
        q.mend(); return q
def anneal(B, courses, seed=1, steps=6000, **kw):
    R = random.Random(seed); p = Plan(B, courses, R, **kw); c = p.cost(); best, bc = p, c
    for i in range(steps):
        T = 12 * (1 - i / steps) + .05; q = p.move(); d = q.cost()
        if d < c or R.random() < math.exp((c - d) / T):
            p, c = q, d
            if c < bc: best, bc = p, c
    return best, bc
def build(p, passing=(), long=26, **kw):
    """The plan as a wall. passing: (x, first highway, last highway) of side roads without a station."""
    where, V, ids = {}, [], {}; P = p.spots(); kw.setdefault('turns', NEAR + FAR + ALONG)
    for c, (y, h, l) in enumerate(P):
        y0, y1 = p.H[c] + S0, p.H[c + 1] + N0; mid = y + h // 2; mid += mid % 2
        for x, u in l:
            if not u.a: V.append(Vert(x + u.road, c, c + 1)); continue
            for b, dx in ((u.a, 0), (u.b, u.a.w + GAP + u.more)):
                if b: where[b.id] = (x + dx, min(max(y, mid - b.h // 2 // 2 * 2), y + h - b.h) // 2 * 2)
            lim = lambda b: (where[b.id][1] - 6, where[b.id][1] + b.h + 6)
            if u.b: L = min(long, y1 - y0 - (44 if u.free == 2 else 28)); at = min(max(y0, mid - 14 - L // 2 - (mid - L // 2) % 2), y1 - 28 - L); it = [('twin', u.a.id, u.b.id, at, L, 4, lim(u.a), lim(u.b))]
            if u.b and u.free: it = [({1: 'three', 2: 'four', 3: 'wait3'}[u.free], *it[0][1:3], at if u.free != 2 else max(y0, min(at - 8, y1 - 44 - L)), L, *it[0][6:])]
            if not u.b: it = [('in', u.a.id, *lim(u.a))]
            V.append(Vert(x + u.road, c, c + 1, [it]))
    V += [Vert(x, a, b) for x, a, b in passing]
    return wall(p.H, V, **kw), where
