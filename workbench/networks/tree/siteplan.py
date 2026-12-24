"""A tree for given station sites, found by itself: `make(scene)`.

The trunk is one to four level lines joined by an upright one, as in blockplan.py, laid over the field (or over the field turned a quarter). `plan` anneals
where the lines and the upright lie, which line and side each site hangs on, and where along the line its branch leaves: within reach of the site,
clear of lakes and of each other, and by the same rules for neighbours (blockplan.clash). It weighs track, the way of an average trip and
stretches too short to wait in.
"""
import math, sys, collections, os, subprocess
import bench, autosignal, tree, parts, draw, blockplan as bp
from blockplan import NEAR, ZONE, clash, ride, web
from kit import turn
Site = bench.Site
class Plan:
    def __init__(self, S, lines, k, fat=False):
        self.S, self.k, self.fat, self.L = S, k, fat, lines; self.sites = [s._replace(x=turn(k, s.x, s.y)[0], y=turn(k, s.x, s.y)[1]) for s in S.sites]
        self.lakes = []
        for x0, y0, x1, y1 in S.lakes: (a, b), (c, d) = turn(k, x0, y0), turn(k, x1, y1); self.lakes.append((min(a, c), min(b, d), max(a, c), max(b, d)))
        xs = [s.x for s in self.sites]; ys = [s.y for s in self.sites]; self.x = (min(xs), max(xs)); lo, hi = min(ys), max(ys)
        self.ys = [2 * round((lo + (hi - lo) * (i + .5) / lines) / 2) for i in range(lines)]; self.X0 = 2 * round(sum(xs) / len(xs) / 2)
        self.at = []                                                  # for each site [line, side, x of the branch]
        for s in self.sites: l = min(range(lines), key=lambda l: abs(self.ys[l] - s.y)); self.at.append([l, 'N' if s.y < self.ys[l] else 'S', 2 * int(s.x // 2) + 1])
        self.W = {c: sum(s.weight for s in self.sites if s.kind == c) for c in 'AB'}
    def need(self, i):
        """Rails in the bay of site i, or None if its branch cannot get within reach."""
        s = self.sites[i]; l, side, x = self.at[i]; yc = self.ys[l] + 1; n = 12
        if side == 'N':
            if abs(x + 2 - s.x) > 48: return None
            n = max(12, math.ceil((yc - 14 - s.y - 48) / 2)); return n if abs(yc - 14 - 2 * n - s.y) <= 48 else None
        if abs(x - 2 - s.x) > 48: return None
        n = max(12, math.ceil((s.y - 48 - yc - 14) / 2)); return n if abs(yc + 14 + 2 * n - s.y) <= 48 else None
    def wet(self, x0, y0, x1, y1): return sum(max(0, min(x1, c) - max(x0, a)) + max(0, min(y1, d) - max(y0, b)) for a, b, c, d in self.lakes if x0 < c and a < x1 and y0 < d and b < y1)
    def score(self):
        """(what is wrong, cost)"""
        bad = 0.; short = 0.; track = 0.; way = 80.; rows = [[] for _ in range(self.L)]; bays = []
        for i, (l, side, x) in enumerate(self.at):
            n = self.need(i); s = self.sites[i]
            if n is None: bad += 20 + max(0, abs(x - s.x) - 46) + max(0, abs(self.ys[l] - s.y) - 40) / 4; n = 12
            yc = self.ys[l] + 1; y0, y1 = (yc - 18 - 2 * n, yc) if side == 'N' else (yc, yc + 18 + 2 * n); rows[l].append((x, 'NS'.index(side), i, s, n)); bays.append((x, y0, y1, l)); track += 2 * n + 77
            if self.lakes: w = self.wet(x - 5, y0, x + 5, y1) + self.wet(x - 10, yc - 14, x + 10, yc + 14); bad += w and 10 + w
        reach = [(min((b[0] for b in bays if b[3] == l), default=self.X0) - 14, max((b[0] for b in bays if b[3] == l), default=self.X0) + 14) for l in range(self.L)]
        for x, y0, y1, l in bays:                                     # no bay may run over another line
            for l2, y in enumerate(self.ys):
                if l2 != l and y0 < y + 9 and y1 > y - 7 and min(reach[l2][0], self.X0 - 14) < x < max(reach[l2][1], self.X0 + 14): bad += 20 + min(y1 - y, y - y0)
        bays.sort()
        for i, (x, y0, y1, l) in enumerate(bays):
            for m in range(i + 1, len(bays)):
                if bays[m][0] - x >= 6: break
                if bays[m][3] != l and bays[m][1] < y1 + 2 and y0 < bays[m][2] + 2: bad += 10 + 6 - bays[m][0] + x
        tot = []; mid = self.X0 + 1; first = 0 if self.L == 1 else 33 if self.fat else 29; span = []
        for l, r in enumerate(rows):
            r.sort(key=lambda t: t[:3]); f = first if self.L < 3 or l in (0, self.L - 1) else 37; q_ = collections.Counter(); ends = [mid, mid]
            for a, part in enumerate(([(mid - t[0], *t[1:]) for t in r[::-1] if t[0] < mid], [(t[0] - mid, *t[1:]) for t in r if t[0] >= mid]) if self.L > 1 else (r,)):
                n = len(part)
                for i in range(n):
                    for m in range(i + 1, min(n, i + 4)):
                        on, back_ = clash(part[i], part[m], m == i + 1 and (m == n - 1 or self.L == 1 and i == 0)); bad += on and 2 + min(on, back_ or on)
                if not part: continue
                if self.L > 1 and part[0][0] < f: bad += 5 + f - part[0][0]
                q = collections.Counter(); cut = lambda: (q['A'] * (self.W['B'] - q['B']) + q['B'] * (self.W['A'] - q['A'])) / (self.W['A'] * self.W['B'])
                for i in range(n - 1, -1, -1):
                    u, _, _, s, _ = part[i]; q[s.kind] += s.weight; d = u - (part[i - 1][0] if i else 0 if self.L > 1 else u); c = cut(); way += d * c; room = d - (0 if i else f - 13 - 13)
                    if NEAR - 10 <= d < ZONE and i or not i and self.L > 1 and room < ZONE: short += c
                q_ += q; far = part[-1][0]; track += 2 * (far - (part[0][0] if self.L == 1 else 0))
                if self.L == 1: ends = [part[0][0], far]
                else: ends[a] = mid + (far if a else -far)
            tot.append(q_); yc = self.ys[l] + 1
            if self.lakes: w = self.wet(ends[0] - 4, yc - 4, ends[1] + 4, yc + 4); bad += w and 10 + w
            if not r: bad += 200
        for l in range(self.L - 1):
            d = self.ys[l + 1] - self.ys[l]; q = sum(tot[:l + 1], collections.Counter()); c = (q['A'] * (self.W['B'] - q['B']) + q['B'] * (self.W['A'] - q['A'])) / (self.W['A'] * self.W['B']); way += d * c; track += (4 if self.fat else 2) * d
            if d < 90: bad += 90 - d
            if self.lakes: w = self.wet(mid - 9, self.ys[l], mid + 9, self.ys[l + 1]); bad += w and 10 + w
        n = len(self.at); self.track, self.way = track, way; return bad, WEIGHTS[0] * math.log(10 + ride(way)) + WEIGHTS[1] * track / n / 100 + WEIGHTS[2] * short
    def rails(self, tail=0, more={}):
        lines = [[] for _ in range(self.L)]
        for i, (l, side, x) in enumerate(self.at): lines[l].append((x, side, self.sites[i].id, self.need(i) + more.get(self.sites[i].id, 0)))
        m = web(self.ys, self.X0, lines, {s.id: s for s in self.sites}, tail, self.fat); out = tree.Tree(); out.add(m, -self.k % 4); return out
WEIGHTS = (1., .15, .12)
def plan(S, lines, k=0, seed=1, steps=1_500_000, fat=False, hot=.03):
    """The plan without faults of least cost that the annealing finds (site.cpp: a branch moves, changes side or line, goes to stand by another; a line,
    the upright or a stretch of a line moves)."""
    exe = os.path.join(bp.HERE, '.site'); src = os.path.join(bp.HERE, 'site.cpp')
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src): subprocess.run(['g++', '-O2', '-std=c++17', '-w', '-o', exe, src], check=True)
    P = Plan(S, lines, k, fat); q = [f'{len(P.at)} {lines} {int(bool(fat))} {seed} {steps} {hot} {WEIGHTS[0]} {WEIGHTS[1]} {WEIGHTS[2]} {P.X0} {P.x[0]} {P.x[1]}', ' '.join(map(str, P.ys))]
    q += [f"{s.x} {s.y} {'AB'.index(s.kind)} {s.weight} {a[0]} {'NS'.index(a[1])} {a[2]}" for s, a in zip(P.sites, P.at)] + [str(len(P.lakes))] + [' '.join(map(str, l)) for l in P.lakes]
    r = subprocess.run([exe], input='\n'.join(q), capture_output=True, text=True, check=True).stdout.split('\n')
    if r[0] == 'none': raise ValueError(f'no plan without faults ({lines} lines, turned {k})')
    h = r[0].split(); P.X0, P.ys = int(h[1]), [int(y) for y in h[2:]]; P.at = [[int(l), 'NS'[int(s)], int(x)] for l, s, x in (z.split() for z in r[1:] if z.strip())]
    b, P.best = P.score(); assert b == 0 and abs(P.best - float(h[0])) < 1e-6, (b, P.best, h[0]); return P
def make(S, options=None, tail=0, seeds=(1,), fat=False, tell=False, **kw):
    """The best plan over numbers of lines and both ways to lay them. -> Track"""
    best = None; n = len(S.sites)
    for lines in options or ((1,) if n <= 6 else (1, 2) if n <= 24 else (2, 3)):
        for k in (0, 1):
            for s in seeds:
                try: P = plan(S, lines, k, s, fat=fat, **kw)
                except ValueError as e:
                    if tell: print('  ', e); 
                    continue
                if tell: print(f'   {lines} lines, turned {k}, seed {s}: {P.best:.3f}, track {P.track:.0f}, way {P.way:.0f}', flush=True)
                if best is None or P.best < best.best: best = P
    if best is None: raise ValueError('no plan')
    T = autosignal.fitted(lambda more: best.rails(tail, more)); T.plan = best; return T
def show(S, T, title, s=1.6):
    """The network with its sites (rings, busy ones filled) and lakes."""
    import geometry
    pad = 24; pts = [q for p in T.pieces.values() for q in geometry.line(p)] + [(x, y) for a, b, c, d in S.lakes for x, y in ((a, b), (c, d))] + [(q.x, q.y) for q in S.sites]; x0 = min(x for x, _ in pts) - pad; y0 = min(y for _, y in pts) - pad; x1 = max(x for x, _ in pts) + pad + 50 / s; y1 = max(y for _, y in pts) + pad
    f = lambda x, y: ((x - x0) * s, (y - y0) * s + 30); o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{max((x1 - x0) * s, 10.5 * len(title) + 30):.0f}" height="{(y1 - y0) * s + 30:.0f}" style="background:#fff;display:block"><text x="12" y="22" font-family="sans-serif" font-size="17" font-weight="600" fill="#1b1f24">{title}</text>']
    for a, b, c, d in S.lakes: u, v = f(a, b); o.append(f'<rect x="{u:.1f}" y="{v:.1f}" width="{(c - a) * s:.1f}" height="{(d - b) * s:.1f}" rx="6" fill="#cfe6ee" stroke="#8fb9c9"/>')
    at = {n: st.pos for n, st in T.stops}
    for q in S.sites: u, v = f(q.x, q.y); p, r = f(*at[q.id]); c = '#2f6fc4' if q.kind == 'A' else '#c0503c'; o.append(f'<line x1="{u:.1f}" y1="{v:.1f}" x2="{p:.1f}" y2="{r:.1f}" stroke="{c}" stroke-width="1" stroke-dasharray="3 3"/><circle cx="{u:.1f}" cy="{v:.1f}" r="{7 if q.weight > 1 else 5}" fill="{c if q.weight > 1 else "#fff"}" stroke="{c}" stroke-width="2"/><text x="{u + 9:.1f}" y="{v + 5:.1f}" font-family="sans-serif" font-size="13" fill="#1b1f24">{q.id}</text>')
    for k, p in T.pieces.items(): o.append(f'<polyline points="{" ".join("%.1f,%.1f" % f(*q) for q in geometry.line(p))}" fill="none" stroke="{draw.HOLD if T.owner[k] == "zone" else draw.PASS}" stroke-width="{max(1.6, 1.2 * s):.1f}"/>')
    for j, k in T.signals.items(): x, y, _ = T.stand(j); u, v = f(x, y); o.append(f'<circle cx="{u:.1f}" cy="{v:.1f}" r="{max(1.5, .9 * s):.1f}" fill="{"#17924f" if k == "rail" else "#1f6fe0"}"/>')
    for n, st in T.stops: u, v = f(*st.pos); o.append(f'<rect x="{u - s:.1f}" y="{v - s:.1f}" width="{2 * s:.1f}" height="{2 * s:.1f}" fill="#c0392b"/>')
    return ''.join(o) + '</svg>'
if __name__ == '__main__':
    H = []
    for a in sys.argv[1:]:
        n, sd = map(int, a.split(',')); S = bench.scene(n, sd > 0, max(sd, 1)); T = make(S, tell=True); print(S.name, autosignal.verify(T), bench.cost(T), sorted(round(z[1]) for z in T.net.zones)); bench.check(S, T)
        H.append(show(S, T, S.name))
    open('look.html', 'w').write('<body style="margin:0;background:#fff">' + ''.join(H) + '</body>')
