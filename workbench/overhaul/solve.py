"""One search over roads and factories. It walks backwards from what is wanted. A road piece moves the end of the walk; a
factory module moves it and changes the item: past it, the walk carries what the module takes. Its other inputs become new
walks. A walk ends at the west edge with a raw item. Everything it needs to know of a module is its box and its ports."""
import heapq, json, math, random, sys, time
from author import recipe, inputs, count, name
RAW = ('iron-plate', 'copper-plate'); DIR = ((0, -1), (1, 0), (0, 1), (-1, 0)); LET = 'NESW'
def rot(k, x, y):
    for _ in range(k % 4): x, y = -y, x
    return x, y
class Closed(Exception):
    at = (0, 0)
class Solver:
    def __init__(self, lib, W, H, reserve=2, seed=0, gap=0, heat=None):
        self.gap = gap; self.heat = heat if heat is not None else {}
        self.lib, self.W, self.H, self.reserve = lib, W, H, reserve
        self.rng = random.Random(seed); self.taken = set(); self.kept = {}; self.under = {}; self.roads = []; self.makers = []; self.looked = 0; self.est = {}
        self.by = {}
        for k, m in lib.items(): self.by.setdefault(m['product'], []).append((k, m))
        self.shape = {}
        for k, m in lib.items():
            (w, h) = m['size']; n = len(m['inputs']); P = {q: tuple(v) for q, v in m['ports'].items()} if m.get('ports') else {**{f'i{i}': (0, i, 3) for i in range(n)}, 'o': (w - 1, h - 1, 1)}
            for r in range(4):
                c = [rot(r, x, y) for x, y in ((0, 0), (w - 1, h - 1))]; f = lambda p: (*rot(r, p[0], p[1]), (p[2] + r) % 4)
                self.shape[k, r] = (min(a[0] for a in c), min(a[1] for a in c), max(a[0] for a in c), max(a[1] for a in c)), {q: f(p) for q, p in P.items()}
    def pick(self, p, rate):
        """The modules that make enough of ``p``, with the rates each asks of its inputs."""
        for k, m in self.by.get(p, ()):
            if m.get('rate', 0) >= rate - 1e-9 if 'rate' in m else m['n'] >= count(p, rate):
                yield k, m, ([r * rate for r in m['per']] if 'per' in m else [inputs(p, rate)[q] for q in m['inputs']])
    def guess(self, p, x):
        """About what it costs to have item ``p`` at column ``x``."""
        k = p, x // 4
        if k not in self.est:
            if p in RAW: v = x
            else:
                v = 1e9
                for _, m in self.by.get(p, ()): v = min(v, m['size'][0] * m['size'][1] / 4 + sum(self.guess(q, max(0, x - m['size'][0])) for q in m['inputs']))
            self.est[k] = v
        return self.est[k]
    def box_free(self, b, key):
        if b[0] < 1 or b[1] < 0 or b[2] >= self.W or b[3] >= self.H: return False
        t, kp = self.taken, self.kept; g = self.gap
        if g and any((x, y) in t for x in range(b[0] - g, b[2] + 1 + g) for y in (*range(b[1] - g, b[1]), *range(b[3] + 1, b[3] + 1 + g))): return False
        if g and any((x, y) in t for x in (*range(b[0] - g, b[0]), *range(b[2] + 1, b[2] + 1 + g)) for y in range(b[1], b[3] + 1)): return False
        return not any((x, y) in t or kp.get((x, y), key) != key for x in range(b[0], b[2] + 1) for y in range(b[1], b[3] + 1))
    limit = 250000
    def walk(self, start, item, rate, key):
        """From a socket outward to raw items. ``start``: (x, y, heading) of the first free cell."""
        s0 = (*start, item); seen = {s0: 0}; prev = {}; rates = {s0: rate}; heap = [(self.guess(item, start[0]), 0, 0, s0)]; tick = 0; looked = 0
        free = lambda c: 0 <= c[0] < self.W and 0 <= c[1] < self.H and c not in self.taken and self.kept.get(c, key) == key
        def own(s, cells):
            while s != s0:
                s, _, cs = prev[s]
                if not cells.isdisjoint(cs): return True
            return False
        while heap:
            _, _, d, s = heapq.heappop(heap)
            if d > seen[s]: continue
            x, y, h, it = s
            if x == -1 and h == 3 and it in RAW:
                out = []
                while s != s0: q, m, cs = prev[s]; out.append((q, m, cs)); s = q
                self.looked += looked; return out[::-1], rates
            looked += 1
            if looked > self.limit: raise Closed(f'{item}: nothing in {self.limit} places')
            if x < 0: continue
            opts = []
            if free((x, y)):
                for t, c in ((0, 1), (1, 2.5), (3, 2.5)):
                    nh = (h + t) % 4; opts.append(((x + DIR[nh][0], y + DIR[nh][1], nh, it), ('belt', nh), frozenset([(x, y)]), c))
                dx, dy = DIR[h]
                for n in range(2, 6):
                    e = x + dx * n, y + dy * n; mid = [(x + dx * i, y + dy * i) for i in range(n + 1)]
                    if free(e) and not any(self.under.get(c) == h % 2 for c in mid): opts.append(((e[0] + dx, e[1] + dy, h, it), ('under', n), frozenset([(x, y), e]), n + 5))
            if it not in RAW:
                for k, m, ins in self.pick(it, rates[s]):
                    r = (h + 2 - 1) % 4; b, P = self.shape[k, r]; ox, oy = x - P['o'][0], y - P['o'][1]; B = b[0] + ox, b[1] + oy, b[2] + ox, b[3] + oy   # its plug faces the way the walk came from
                    if not self.box_free(B, key): continue
                    outs = {}
                    for q, p in P.items():
                        if q != 'o': dx, dy = DIR[p[2]]; outs[q] = p[0] + ox + dx, p[1] + oy + dy, p[2]
                    if not all(free((o[0], o[1])) and free((o[0] + DIR[o[2]][0], o[1] + DIR[o[2]][1])) for o in outs.values() if o[0] >= 0): continue
                    cells = frozenset((i, j) for i in range(B[0], B[2] + 1) for j in range(B[1], B[3] + 1)) | {(o[0], o[1]) for o in outs.values() if o[0] >= 0}
                    names = m['inputs']; area = m['size'][0] * m['size'][1] / 4
                    for i, main in enumerate(names):
                        o = outs[f'i{i}']; side = sum(self.guess(q, outs[f'i{j}'][0]) for j, q in enumerate(names) if j != i)
                        opts.append(((*o, main), ('make', k, r, ox, oy, i, ins, outs), cells - {(o[0], o[1])}, area + side, ins[i]))
            for t, m, cells, c, *rt in opts:
                nd = d + c + (sum(self.heat.get(q, 0) for q in cells) if self.heat else 0)
                if nd >= seen.get(t, 1e18) or own(s, cells): continue
                seen[t] = nd; prev[t] = s, m, cells; rates[t] = rt[0] if rt else rates[s]; tick += 1
                heapq.heappush(heap, (nd + self.guess(t[3], max(0, t[0])), tick, nd, t))
        raise Closed(f'{item} at {start[:2]}: closed in, {looked} places')
    def solve(self, goals):
        """``goals``: [(place outside the consumer, item, rate, name of the port)]"""
        todo = list(goals)
        for g in todo: self.keep(g)
        while todo:
            todo.sort(key=lambda g: self.guess(g[1], max(0, g[0][0])), reverse=True); (at, item, rate, who) = todo.pop(0)
            if at[0] < 0: self.roads.append(dict(to=who, item=item, src=('edge', at[1]), steps=[], rate=rate)); continue
            try: path, rates = self.walk(at, item, rate, who)
            except Closed as e: e.at = at[:2]; raise
            steps = []; to = who; it = item
            for s, m, cells in path:
                if m[0] == 'make':
                    _, k, r, ox, oy, i, ins, outs = m; mid = f'm{len(self.makers)}'; self.makers.append((mid, k, ox, oy, r)); self.roads.append(dict(to=to, item=it, src=(mid, 'o'), steps=steps, rate=rates[s])); steps = []
                    names = self.lib[k]['inputs']; self.taken |= cells - {(o[0], o[1]) for o in outs.values()}
                    for j, q in enumerate(names):
                        if j != i: g = (outs[f'i{j}'], q, ins[j], (mid, f'i{j}')); todo.append(g); self.keep(g)
                    to = mid, f'i{i}'; it = names[i]
                else:
                    steps.append((s[:3], m)); self.taken |= cells
                    if m[0] == 'under':
                        for n in range(m[1] + 1): self.under[s[0] + DIR[s[2]][0] * n, s[1] + DIR[s[2]][1] * n] = s[2] % 2
            self.roads.append(dict(to=to, item=it, src=('edge', (steps[-1][0] if steps else None)), steps=steps, rate=rates[path[-1][0]]))
        return self
    def keep(self, g):
        x, y, h = g[0]
        for i in range(self.reserve): self.kept.setdefault((x + DIR[h][0] * i, y + DIR[h][1] * i), g[3])
def ents(steps):
    """The belts of a road, as entity lines; they run against the walk."""
    o = []
    for (x, y, h), m in steps:
        if m[0] == 'belt': o.append(f'transport-belt {x},{y} {LET[(h + 2) % 4]}')
        else: dx, dy = DIR[h]; o += [f'underground-belt {x},{y} {LET[(h + 2) % 4]} ug=out', f'underground-belt {x + dx * m[1]},{y + dy * m[1]} {LET[(h + 2) % 4]} ug=in']
    return o
def run(lib, goals, W, H, tries=12, show=True, limit=250000):
    heat = {}
    for s in range(tries):
        S = Solver(lib, W, H, reserve=2 + s % 3, seed=s, gap=s % 3, heat=heat); G = goals if s % 2 == 0 else goals[::-1]
        S.limit = limit
        try: return S.solve(G), s
        except Closed as e:
            x, y = e.at                                                          # where it got shut in costs more next time
            for i in range(-4, 5):
                for j in range(-4, 5): heat[x + i, y + j] = heat.get((x + i, y + j), 0) + 0.4
            if show: print('  try', s, e)
    raise Closed('no try worked')
if __name__ == '__main__':
    lib = json.load(open('lib.json')); W, H = 70, 40
    for title, goals in (('red', [((W - 1, 10, 3), 'automation-science-pack', 0.2, ('edge', 'red'))]), ('green', [((W - 1, 20, 3), 'logistic-science-pack', 0.25, ('edge', 'green'))])):
        t = time.time(); S, n = run(lib, goals, W, H); print(title, f'try {n}: {len(S.makers)} factories, {len(S.roads)} roads, {sum(len(r["steps"]) for r in S.roads)} road pieces, looked at {S.looked}, {time.time() - t:.1f} s'); print('  ', [(m[1], m[2], m[3], m[4]) for m in S.makers])
