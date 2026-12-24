"""Factory blocks packed along the arms of a tree, and the rails between them.

The trunk is one or more level *lines*, joined by an upright trunk in the middle. Blocks stand on both sides of a line, each with a
bay along its left or right edge. `plan` looks for the packing by annealing: it moves blocks between and within the rows, and weighs the
ground taken, the way an average trip has to go (busy blocks count more), the length of trunk, and trunk stretches too short to wait in.
  P = plan(B, lines=1, seed=1); m, where = rails(P); T = autosignal.compile(m); blocks.fits(B, where, T)
"""
import random, math, sys, collections, json, os, subprocess
import blocks, autosignal, bench, tree, parts, draw
from tree import Tree, junction, mouth, left
from kit import cross2, back
from junctions import four, LAYOUTS
NORTH, SOUTH, LANE, NEAR = 10, 12, 6, 26   # trunk to block on either side (its middle lies at 1); a bay's corridor; two branches stand on one spot or this far apart
BAY = blocks.Block('', '', LANE, 34, 0)     # the ground of a bay
ZONE = NEAR + 24                            # ... or this far, and a train can wait between them
def clash(p, q, last):
    """How far branch place q must move out to get on with p, the one before it, and whether p may move out instead (else 0). Two on one side stand NEAR
    apart. Opposite each other, stations of one kind need no way between them: 4 to 8 tiles apart, or 16 or more, their signals part the two directions of
    the trunk (t_taps.py). An A opposite a B needs its way over the trunk, NEAR tiles of it; or, at the very end, both on one spot."""
    d = q[0] - p[0]
    if p[1] == q[1]: return max(0, NEAR - d), 0
    if last and d == 0: return 0, 0
    if p[3].kind == q[3].kind: return (0, 0) if 4 <= d <= 8 or d >= 16 else (4 - d, d + 4) if d < 4 else (16 - d, d - 8)
    return (max(0, NEAR - d), d if last else 0) if d < NEAR else (0, 0)
def arm(rows, first, both=False):
    """rows: two lists (north, south) of [block, bay is on the near side]. -> (taps [(u, side, block)], places {id: u of the near edge}, length);
    u counts from the middle outwards; `first` (north, south): where the ground is free from, and `first[2]` the first branch; `both`: the trunk ends on the near side too."""
    pad = [[0] * len(r) for r in rows]
    for _ in range(300):
        taps, at = [], {}
        for s, r in enumerate(rows):
            u = first[s]
            for i, (b, near) in enumerate(r):
                u += pad[s][i]
                if near: taps.append((u + 3, s, i, b)); at[b.id] = u + LANE; u += LANE + b.w
                else: at[b.id] = u; taps.append((u + b.w + 3, s, i, b)); u += b.w + LANE
        taps.sort(key=lambda t: t[:3]); hit = None
        if taps and taps[0][0] < first[2]: t = taps[0]; pad[t[1]][t[2]] += first[2] - t[0]; continue
        n = len(taps)
        for i in range(n - 1):
            for m in range(i + 1, min(n, i + 3)):                     # the next two: one on each side at most
                on, back_ = clash(taps[i], taps[m], m == i + 1 and (m == n - 1 or both and i == 0))
                if on: hit = taps[i], taps[m], on, back_; break
            if hit: break
        if not hit: break
        p, q, on, back_ = hit
        if back_ and back_ < on: pad[p[1]][p[2]] += back_
        else: pad[q[1]][q[2]] += on
    end = max([at[b.id] + b.w for r in rows for b, _ in r] + [t[0] + 3 for t in taps] + [0])
    return taps, at, end
HERE = os.path.dirname(os.path.abspath(__file__))
class Plan:
    """rows[line][arm][side]: arm 0 to the left, 1 to the right (a line by itself is one arm, from its left end); side 0 north, 1 south."""
    def __init__(self, B, rows, fat=False): self.B, self.rows, self.fat = B, rows, int(fat) if len(rows) == 2 else 0
    def solve(self):
        L = len(self.rows); one = L == 1; self.arms = []; self.rects = []; self.lanes = []; X0 = X1 = 0
        for l, arms in enumerate(self.rows):
            up, dn = l > 0, l < L - 1; F = (18, 18, 41) if up and dn else (8 if up else 0, 8 if dn else 0, 3 if one else 29); A = []
            if self.fat: F = (10 if up else 0, 10 if dn else 0, 33)
            for a, r in enumerate(arms): t, at, end = arm(r, F, one); A.append((t, at, end)); X0, X1 = (min(X0, -end), X1) if a == 0 and not one else (X0, max(X1, end))
            self.arms.append(A); self.rects.append([(s, b, (at[b.id] if a or one else -at[b.id] - b.w)) for a, r in enumerate(arms) for t, at, end in (A[a],) for s in (0, 1) for b, _ in r[s]])
            self.lanes.append([(s, BAY, (u - 3 if a or one else -u - 3)) for a, (t, _, _) in enumerate(A) for u, s, _, _ in t])
        self.y = [0]
        for p, q in zip([r + e for r, e in zip(self.rects, self.lanes)], [r + e for r, e in zip(self.rects[1:], self.lanes[1:])]):
            gap = max([NORTH + SOUTH + b.h + c.h for s, b, x in p if s == 1 for t, c, z in q if t == 0 and x < z + c.w and z < x + b.w] + [SOUTH + b.h + 20 for s, b, x in p if s == 1] + [NORTH + c.h + 20 for t, c, z in q if t == 0] + [70]); self.y.append(self.y[-1] + gap + gap % 2)
        ys = [v for l, r in enumerate(self.rects) for s, b, x in r for v in ((self.y[l] + SOUTH, self.y[l] + SOUTH + b.h) if s else (self.y[l] - NORTH - b.h, self.y[l] - NORTH))]
        self.box = (X0, min(ys), X1, max(ys)); self.area = (X1 - X0) * (self.box[3] - self.box[1]); return self
    def load(self):
        """Share of all trips on every stretch of trunk (exact in a tree) -> [(length, share)], mean way of a trip."""
        W = {k: sum(b.weight for b in self.B.blocks if b.kind == k) for k in 'AB'}; out = []; way = 2 * 40.
        def cut(q): return (q['A'] * (W['B'] - q['B']) + q['B'] * (W['A'] - q['A'])) / (W['A'] * W['B'])
        tot = []
        for A in self.arms:
            t_ = collections.Counter()
            for taps, at, end in A:
                q = collections.Counter()
                for i in range(len(taps) - 1, -1, -1):
                    u, s, _, b = taps[i]; q[b.kind] += b.weight; out.append((u - (taps[i - 1][0] if i else 0), cut(q)))
                t_ += q
            tot.append(t_)
        for l in range(len(tot) - 1): out.append((self.y[l + 1] - self.y[l], cut(sum(tot[:l + 1], collections.Counter()))))
        return out, way + sum(d * s for d, s in out)
    def score(self, w=None):
        """Less is better. w: ground, time of an average trip, length of trunk, and stretches too short to wait in, by the share of trips that pass."""
        w = w or WEIGHTS; self.solve(); g = sum(b.w * b.h for b in self.B.blocks); out, way = self.load(); trunk = sum(d for d, _ in out); n = len(self.B.blocks); short = 0.
        W = {k: sum(b.weight for b in self.B.blocks if b.kind == k) for k in 'AB'}
        for A in self.arms:
            for taps, _, _ in A:
                q = {'A': 0, 'B': 0}; u1 = None; cut = 0.
                far = len(taps) - 1
                for i in range(far, -1, -1):                          # from the far end inwards: q is what lies beyond
                    u, s, _, b = taps[i]
                    if u1 is not None and NEAR - 10 <= u1 - u < ZONE: short += cut
                    u1 = u; q[b.kind] += b.weight; cut = (q['A'] * (W['B'] - q['B']) + q['B'] * (W['A'] - q['A'])) / (W['A'] * W['B'])
                if len(self.arms) > 1 and u1 is not None and u1 < 52 + 4 * bool(self.fat): short += cut
        return w[0] * math.log(self.area / g) + w[1] * math.log(10 + ride(way)) + w[2] * trunk / n / 100 + w[3] * short
WEIGHTS = (1., 1., .25, .12)
def ride(d):
    """Seconds from a stand over d tiles to a stop, nobody in the way (fitted to results/speed.json)."""
    top, up, dn = 1.38, .0042, .0050; m = top * top / 2 * (1 / up + 1 / dn)
    return (d / top + top / 2 * (1 / up + 1 / dn)) / 60 if d > m else math.sqrt(2 * d * (1 / up + 1 / dn)) / 60
def plan(B, lines=1, seed=1, steps=1_500_000, w=None, hot=.03, fat=False):
    """The packing with the least score that the annealing finds (pack.cpp: moves of single blocks, swaps, a bay to the other edge of its block, whole rows swapped)."""
    exe = os.path.join(HERE, '.pack'); src = os.path.join(HERE, 'pack.cpp')
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src): subprocess.run(['g++', '-O2', '-std=c++17', '-w', '-o', exe, src], check=True)
    w = w or WEIGHTS; q = [f'{len(B.blocks)} {lines} {int(bool(fat))} {seed} {steps} {hot} ' + ' '.join(map(str, w[:4]))] + [f"{'AB'.index(b.kind)} {b.w} {b.h} {b.weight}" for b in B.blocks]
    r = subprocess.run([exe], input='\n'.join(q), capture_output=True, text=True, check=True).stdout.split('\n'); arms = 1 if lines == 1 else 2
    R = [[int(x) for x in l.split()[1:]] for l in r[1:] if l.strip()]; R = [[[B.blocks[b], bool(k)] for b, k in zip(l[::2], l[1::2])] for l in R]
    P = Plan(B, [[[R[(l * arms + a) * 2], R[(l * arms + a) * 2 + 1]] for a in range(arms)] for l in range(lines)], fat); P.best = P.score(w); assert abs(P.best - float(r[0])) < 1e-6, (P.best, r[0]); return P
def limb(taps, tail):
    """One arm in its own frame, the trunk coming from the west: taps [(x, 'N' or 'S', name, rails in the bay)]. Past the last `tail` branches the trunk is one
    track, if there is room for the split before them. -> Tree with its road end at (first x - 13, 1)"""
    m = Tree(); taps = [(*t, 12)[:4] for t in taps]; n = len(taps); k = n - tail; x0 = taps[0][0] - 13; end = taps[-1][0]; last = [t for t in taps if t[0] == end]
    while 0 < k < n and taps[k][0] - taps[k - 1][0] < NEAR + 14: k += 1
    if k <= 0: k = 1 if n > 1 and taps[1][0] - taps[0][0] >= NEAR + 14 else n
    cut = n if k >= n - len(last) + 1 else k; w = lambda i: 2 if i < cut else 1
    for i, (x, side, b, r) in enumerate(taps):
        if x < end: m.bay(parts.tap(m, x, side, w(i)), r, b)
    js = parts.fork(m, end, 1, True, w(n - 1), ''.join(t[1] for t in last)); [m.bay(js['NS'.index(t[1])], t[3], t[2]) for t in last]
    if len({t[2][0] for t in last}) > 1: parts.across(m, end, w(n - 1))
    if cut == n: parts.road(m, x0, end - 13, 2, 2, 2)
    else: x1 = taps[cut - 1][0] + 13; parts.road(m, x0, x1, 2, 2, 2); m.lay(_joint(), 0, x1, 0); parts.road(m, x1 + 14, end - 13, 1, 1, 1)
    return m
def search(B, lines, w=None, fat=False, seeds=range(1, 5), steps=2_000_000):
    """The best of several annealings; kept in results/plans.json, so that a network can be made again at once."""
    f = os.path.join(HERE, 'results', 'plans.json'); D = json.load(open(f)) if os.path.exists(f) else {}; w = tuple(w or WEIGHTS)[:4]
    key = f"{B.scene.name} {lines}{'f' if fat else ''} {','.join(f'{x:g}' for x in w)} {steps // 1000}k*{len(seeds)}"
    if key not in D:
        P = min((plan(B, lines, s, steps, w, fat=fat) for s in seeds), key=lambda P: P.best); D = json.load(open(f)) if os.path.exists(f) else {}
        D[key] = [[[[[b.id, int(k)] for b, k in s] for s in a] for a in l] for l in P.rows]; json.dump(D, open(f, 'w')); return P
    on = {b.id: b for b in B.blocks}; P = Plan(B, [[[[[on[i], bool(k)] for i, k in s] for s in a] for a in l] for l in D[key]], fat); P.best = P.score(w); return P
def _joint(): m = Tree(); parts.split(m, 14, 1, False); return m
def rails(P, tail=0, more={}, **kw):
    """The rails for a plan of blocks. -> (Tree, where the blocks stand)"""
    where = {b.id: (x, y + SOUTH if s else y - NORTH - b.h) for l, y in enumerate(P.y) for s, b, x in P.rects[l]}; one = len(P.rows) == 1
    lines = [[(u if a or one else -u, 'NS'[s], b.id, 12 + more.get(b.id, 0)) for a, (taps, _, _) in enumerate(A) for u, s, _, b in taps] for A in P.arms]
    return web(P.y, 0, lines, {b.id: b for b in P.B.blocks}, tail, P.fat, **kw), where
def web(ys, X0, lines, on, tail=0, fat=False, T=lambda: cross2('NES'), X=lambda: four(*LAYOUTS['46 wide'])):
    """The rails of a tree of level lines: ys: their places; X0: the upright trunk between them; lines: for each its branches (x, 'N' or 'S', name, rails in the bay).
    `on`: name -> something with kind and weight. `tail`: how many of the outermost branches of each arm hang on one track. `fat`: four tracks upright."""
    m = Tree(); L = len(ys); J = []; tails = tail if isinstance(tail, dict) else collections.defaultdict(lambda: tail)
    for l, (y, c) in enumerate(zip(ys, lines)):
        yc = y + 1; c = sorted(c); x0 = X0; ends = []                  # the middle of the trunk lies on an odd line
        if L == 1: i = middle(c, on); x0 = (c[i][0] + c[i + 1][0]) // 4 * 2      # a line by itself: two arms from where most trips pass, with room to wait between
        for a, arm_ in enumerate(([(x0 - x, 'SN'['NS'.index(s)], *q) for x, s, *q in c[::-1] if x < x0], [(x - x0, s, *q) for x, s, *q in c if x > x0])):
            if not arm_: ends.append(None); continue
            q = limb(arm_, tails[l, a]); f = m.lay(q, 0, x0, yc - 3) if a else m.lay(q, 2, x0, yc + 3); ends.append(f((arm_[0][0] - 13, 1, 12)))
        if L == 1: m.join(*ends); continue
        if fat:
            q = Tree(); e = (parts.plait_tee if fat == 2 else parts.fat_tee)(q); f = m.add(q, *((1, x0 + 2, yc - 1) if l == 0 else (3, x0, yc + 1))); j = {'ESWN'[(k + (1 if l == 0 else 3)) % 4]: f(e['ESWN'[k]]) for k in range(4) if 'ESWN'[k] in e}
        else: j = junction(m, T(), x0 + 1, yc, 1) if l == 0 else junction(m, T(), x0 + 1, yc, 3) if l == L - 1 else junction(m, X(), x0 + 1, yc)
        for p, side in zip(ends, 'WE'):
            if p: m.join(p, j[side])
        J.append(j)
    for p, q in zip(J, J[1:]):
        if fat == 2: a, b = p['S'], q['N']; n = int(b[1] - a[1]) // 2 - 24; a = parts.swap(m, parts.plait(m, a, n // 2)); parts.plait(m, a, n - n // 2)
        elif fat: a, b = p['S'], q['N']; n = int(b[1] - a[1]) // 2 - 15; a = parts.change(m, parts.road4(m, a, n // 2)); parts.road4(m, a, n - n // 2)
        else: m.join(p['S'], q['N'])
    return m
def middle(taps, on):
    """The stretch of a single line that carries most, among those long enough to wait in: the index of the branch before it."""
    W = {k: sum(on[t[2]].weight for t in taps if on[t[2]].kind == k) for k in 'AB'}; best = None
    for i in range(len(taps) - 1):
        q = {k: sum(on[t[2]].weight for t in taps[:i + 1] if on[t[2]].kind == k) for k in 'AB'}; v = q['A'] * (W['B'] - q['B']) + q['B'] * (W['A'] - q['A'])
        if taps[i + 1][0] - taps[i][0] >= ZONE and (best is None or v > best[0]): best = v, i
    if not best: raise ValueError('no room to wait in the middle')
    return best[1]
def show(T, B, where, title, s=1.6):
    """The network with its blocks: A light blue, B light red, busy ones darker."""
    import geometry
    P = [q for p in T.pieces.values() for q in geometry.line(p)]; R = [(*where[b.id], b) for b in B.blocks]; pad = 22
    x0 = min([x for x, _ in P] + [x for x, _, _ in R]) - pad; y0 = min([y for _, y in P] + [y for _, y, _ in R]) - pad; x1 = max([x for x, _ in P] + [x + b.w for x, _, b in R]) + pad; y1 = max([y for _, y in P] + [y + b.h for _, y, b in R]) + pad
    f = lambda x, y: f'{(x - x0) * s:.1f},{(y - y0) * s + 30:.1f}'; o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{max((x1 - x0) * s, 10.5 * len(title) + 30):.0f}" height="{(y1 - y0) * s + 30:.0f}" style="background:#fff;display:block"><text x="12" y="22" font-family="sans-serif" font-size="17" font-weight="600" fill="#1b1f24">{title}</text>']
    for x, y, b in R:
        c = {'A': ('#dbe7f7', '#a9c6ec'), 'B': ('#f7e0dc', '#eeb3a8')}[b.kind][b.weight > 1]; a, d = f(x, y).split(','); o.append(f'<rect x="{a}" y="{d}" width="{b.w * s:.1f}" height="{b.h * s:.1f}" fill="{c}" stroke="#8a939e" stroke-width="0.8"/><text x="{float(a) + b.w * s / 2:.1f}" y="{float(d) + b.h * s / 2 + 5:.1f}" text-anchor="middle" font-family="sans-serif" font-size="14" fill="#1b1f24">{b.id}</text>')
    for k, p in T.pieces.items(): o.append(f'<polyline points="{" ".join(f(*q) for q in geometry.line(p))}" fill="none" stroke="{draw.HOLD if T.owner[k] == "zone" else draw.PASS}" stroke-width="{max(1.6, 1.2 * s):.1f}"/>')
    for j, k in T.signals.items(): x, y, _ = T.stand(j); a, d = f(x, y).split(','); o.append(f'<circle cx="{a}" cy="{d}" r="{max(1.5, .9 * s):.1f}" fill="{"#17924f" if k == "rail" else "#1f6fe0"}"/>')
    for n, st in T.stops: a, d = f(*st.pos).split(','); o.append(f'<rect x="{float(a) - s:.1f}" y="{float(d) - s:.1f}" width="{2 * s:.1f}" height="{2 * s:.1f}" fill="#c0392b"/>')
    return ''.join(o) + '</svg>'
def build(B, lines=1, tail=0, w=None, fat=False, **kw):
    P = search(B, lines, w, fat, **kw); T = autosignal.fitted(lambda more: rails(P, tail, more)[0]); return P, T, rails(P, tail)[1]
if __name__ == '__main__':
    H = []
    for a in sys.argv[1:]:
        n, sd, lines, tail, *f = map(int, a.split(',')); B = blocks.blocks(n, sd); P, T, where = build(B, lines, tail, fat=bool(f)); t = f'{B.scene.name}, {lines} line(s), tail {tail}'
        print(t, autosignal.verify(T), bench.cost(T), blocks.fits(B, where, T), 'way', round(P.load()[1]), 'score', round(P.best, 3), sorted(round(z[1]) for z in T.net.zones), flush=True); H.append(show(T, B, where, t))
    open('look.html', 'w').write('<body style="margin:0;background:#fff">' + ''.join(H) + '</body>')
