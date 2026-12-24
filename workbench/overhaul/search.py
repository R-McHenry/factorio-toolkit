"""The factory search, for recipe books with rivals, by-products and fluids. It walks backwards from what is wanted. A road
piece moves the end of the walk, a module moves it and changes the item, its other inputs become new walks. A walk ends
 - at the west edge, with a raw thing,
 - or at a road that carries the thing already and can spare enough (what the modules behind it must make goes up with it).
Then each by-product walks forwards to the east edge, or to a road of the same thing that goes there. A later walk may take
up to half of a by-product from its road; the rest keeps leaving, so the machine does not stop."""
import heapq, itertools, math, time
from book import BOOK, FLUID
DIR = ((0, -1), (1, 0), (0, 1), (-1, 0)); CAP = 14.0                             # a yellow belt carries 15 a second
def rot(k, x, y):
    for _ in range(k % 4): x, y = -y, x
    return x, y
class Closed(Exception): at = (0, 0)
def full(m):
    """What a module takes and makes when it runs all the time: {port: a second}."""
    if 'full' in m: return m['full']
    r = BOOK[m['recipe']]; k = m['n'] * r.speed / r.t; m['full'] = {f'i{j}': k * r.i[q] for j, q in enumerate(m['inputs'])} | {f'o{j}': k * r.o[q] for j, q in enumerate(m['outputs'])}; return m['full']
class Search:
    def __init__(self, lib, raw, W, H, gap=1, reserve=2, heat=None, share=True, limit=120000, room=9, greed=1.7):
        self.room, self.greed = room, greed
        self.lib, self.raw, self.W, self.H, self.gap, self.reserve, self.heat, self.share, self.limit = lib, raw, W, H, gap, reserve, dict(heat or {}), share, limit
        self.T = [0] * H; self.kept = {}; self.under = {}; self.nets = []; self.own = {}; self.mods = {}; self.looked = 0; self.todo = []; self.waste = []; self.by = {}; self.shape = {}
        for k, m in lib.items():
            for j, p in enumerate(m['outputs']): self.by.setdefault(p, []).append((k, m, j))
            w, h = m['size']
            for r in range(4):
                c = [rot(r, x, y) for x, y in ((0, 0), (w - 1, h - 1))]; self.shape[k, r] = (min(a[0] for a in c), min(a[1] for a in c), max(a[0] for a in c), max(a[1] for a in c)), {q: (*rot(r, p[0], p[1]), (p[2] + r) % 4) for q, p in m['ports'].items()}
        dp = self.deep = {p: 0 for p in raw}                                    # how many modules stand behind a thing: it wants that much room to its west
        g = self.g = {p: 2.0 for p in raw}                                      # about what a thing costs, by the modules there are
        for _ in range(60):
            ch = False
            for m in lib.values():
                if all(q in g for q in m['inputs']):
                    v = m['size'][0] * m['size'][1] / 4 + 8 * (len(m['outputs']) - 1) + sum(g[q] + 3 for q in m['inputs'])
                    for p in m['outputs']:
                        if p not in raw and v < g.get(p, 1e9) - 1e-9: g[p] = v; dp[p] = 1 + max([dp[q] for q in m['inputs']] or [0]); ch = True
            if not ch: break
    # -- what stands
    def take(self, cells):
        for x, y in cells:
            if 0 <= y < self.H and 0 <= x < self.W: self.T[y] |= 1 << x
    def is_free(self, x, y): return 0 <= x < self.W and 0 <= y < self.H and not self.T[y] >> x & 1
    # -- how much more a road can bring
    def spare(self, n, extra, do=False):
        n = self.nets[n]
        if n['src'][0][0] == 'edge':
            if n['item'] not in FLUID and n['flow'] + extra > CAP: return False
            if do: n['flow'] += extra
            return True
        if n['waste']:
            made = sum(self.mods[a]['f'] * full(self.mods[a]['m'])[b] for a, b in n['src'])
            if n['flow'] + extra > 0.5 * made: return False
            if do: n['flow'] += extra
            return True
        a, b = n['src'][0]
        if n['item'] not in FLUID and n['flow'] + extra > CAP: return False
        if not self.more(a, (n['flow'] + extra) / full(self.mods[a]['m'])[b], do): return False
        if do: n['flow'] += extra
        return True
    def more(self, mid, f, do):
        M = self.mods[mid]
        if f > 1 + 1e-9: return False
        if f <= M['f']: return True
        for q, r in full(M['m']).items():
            if q[0] != 'i': continue
            w = M['in'][q]; e = (f - M['f']) * r
            if isinstance(w, dict):
                if do: w['rate'] += e
            elif not self.spare(w, e, do): return False
        if do: M['f'] = f
        return True
    # -- one walk
    def walk(self, need):
        """``need``: at (x, y, heading), item, rate, forward (a by-product on its way out). -> what the walk went through, and how it ended."""
        fwd = need.get('forward'); key = need['id']; it0 = need['item']; s0 = (*need['at'], it0); W, H = self.W, self.H
        K = [0] * H                                                             # the cells kept for others
        for (x, y), k in self.kept.items():
            if k != key and 0 <= y < H and 0 <= x < W: K[y] |= 1 << x
        B = [a | b for a, b in zip(self.T, K)]; free = lambda x, y: 0 <= x < W and 0 <= y < H and not B[y] >> x & 1; big = (1 << W) - 1
        def box_free(b, g):
            if b[0] < 1 or b[1] < 0 or b[2] > W - 2 or b[3] >= H: return False
            m = ((1 << (b[2] - b[0] + 1)) - 1) << b[0]; mg = (m | m << g | m >> g) & big
            return not any(B[y] & m for y in range(b[1], b[3] + 1)) and (not g or not any(self.T[y] & mg for y in range(max(0, b[1] - g), min(H, b[3] + 1 + g))))
        joins = {}
        for i, n in enumerate(self.nets):
            if len(n['cells']) >= 5 and len(n['dst']) < 5 and (n['waste'] or not fwd) and (self.share or n['waste']): joins.setdefault(n['item'], []).append((i, min(c[0] for c in n['cells']), min(c[1] for c in n['cells']), max(c[0] for c in n['cells']), max(c[1] for c in n['cells'])))
        def h(x, y, it):
            if fwd: v = max(0, W - x)
            elif it in self.raw: v = 2.0 + x
            else: a = self.room * self.deep.get(it, 0) - x; v = self.g.get(it, 1e9) + (2.5 * a if a > 0 else -0.6 * a)
            for i, a, b, c, d in joins.get(it, ()): v = min(v, max(a - x, 0, x - c) + max(b - y, 0, y - d) + 3)
            return v
        seen = {s0: 0.0}; prev = {}; rate = {s0: need['rate']}; ran = {s0: 0}; heap = [(h(*s0[:2], it0), 0, 0.0, s0)]; tick = looked = 0
        def own(s, cells):
            while s != s0:
                s, _, cs = prev[s]
                if not cells.isdisjoint(cs): return True
            return False
        def path(s):
            out = []
            while s != s0: q, m, cs = prev[s]; out.append((q, m, cs)); s = q
            return out[::-1]
        while heap:
            _, _, d, s = heapq.heappop(heap)
            if d > seen[s]: continue
            x, y, hd, it = s
            if fwd and x == W and hd == 1: self.looked += looked; return path(s), ('edge', y), rate
            if not fwd and x == -1 and hd == 3 and it in self.raw: self.looked += looked; return path(s), ('edge', y), rate
            o = self.own.get((x, y))
            if o is not None and self.nets[o]['item'] == it and (it, o) in {(it, j[0]) for j in joins.get(it, ())} and (s != s0 or True):
                if fwd or self.spare(o, rate[s]): self.looked += looked; return path(s), ('join', o), rate
            looked += 1
            if looked > self.limit: break
            if not 0 <= x < W: continue
            opts = []
            if free(x, y):
                for t, c in ((0, 1.0), (1, 2.5), (3, 2.5)):
                    nh = (hd + t) % 4; opts.append(((x + DIR[nh][0], y + DIR[nh][1], nh, it), ('road', nh), frozenset([(x, y)]), c, None))
                dx, dy = DIR[hd]
                for n in range(2, 11 if it in FLUID else 6):
                    e = x + dx * n, y + dy * n
                    if free(*e) and not any(self.under.get((x + dx * i, y + dy * i)) == hd % 2 for i in range(n + 1)): opts.append(((e[0] + dx, e[1] + dy, hd, it), ('under', n), frozenset([(x, y), e]), n + 5.0, None))
            if not fwd and it not in self.raw:
                for k, m, j in self.by.get(it, ()):
                    fl = full(m); f = rate[s] / fl[f'o{j}']
                    if f > 1 + 1e-9: continue
                    r = (hd + 1) % 4; b, P = self.shape[k, r]; pl = P[f'o{j}']; r = r if pl[2] == (hd + 2) % 4 else next(q for q in range(4) if self.shape[k, q][1][f'o{j}'][2] == (hd + 2) % 4)
                    b, P = self.shape[k, r]; pl = P[f'o{j}']; ox, oy = x - pl[0], y - pl[1]; bb = b[0] + ox, b[1] + oy, b[2] + ox, b[3] + oy
                    if not box_free(bb, self.gap): continue
                    outs = {q: (p[0] + ox + DIR[p[2]][0], p[1] + oy + DIR[p[2]][1], p[2]) for q, p in P.items() if q != f'o{j}'}
                    if any(c[0] >= 0 and not (free(c[0] + DIR[c[2]][0] * i, c[1] + DIR[c[2]][1] * i) or c[0] + DIR[c[2]][0] * i < 0 or c[0] + DIR[c[2]][0] * i >= W) for c in outs.values() for i in range(2)): continue
                    cells = frozenset((a, c) for a in range(bb[0], bb[2] + 1) for c in range(bb[1], bb[3] + 1)); area = (3.0 * max(0, 5 - ran[s]) if self.share else 0) + m['size'][0] * m['size'][1] / 4 + 8 * (len(m['outputs']) - 1); I = m['inputs']
                    for i, main in enumerate(I):
                        o2 = outs[f'i{i}']; guard = cells | {(c[0] + DIR[c[2]][0] * z, c[1] + DIR[c[2]][1] * z) for q, c in outs.items() if q != f'i{i}' for z in range(2)}
                        opts.append(((*o2, main), ('make', k, r, ox, oy, i, j, f, outs, cells), guard, area + sum(h(*outs[f'i{q}'][:2], w) + 3 for q, w in enumerate(I) if q != i), f * fl[f'i{i}']))
            for t, m, cells, c, rt in opts:
                nd = d + c + (sum(self.heat.get(q, 0) for q in cells) if self.heat else 0)
                if nd >= seen.get(t, 1e18) or own(s, cells): continue
                seen[t] = nd; prev[t] = s, m, cells; rate[t] = rate[s] if rt is None else rt; ran[t] = ran[s] + len(cells) if m[0] != 'make' else 0; tick += 1
                heapq.heappush(heap, (nd + self.greed * h(t[0], t[1], t[3]), tick, nd, t))
        self.looked += looked; e = Closed(f'{it0} at {need["at"][:2]}: ' + (f'nothing in {looked} places' if looked > self.limit else f'closed in, {looked} places')); e.at = need['at'][:2]; raise e
    def shut(self, path, N):
        """A place something still waiting would be shut in at, were this walk built; or None."""
        T = list(self.T); W, H = self.W, self.H; ends = [n for n in self.todo + self.waste if n is not N]
        for s, m, cells in path:
            for x, y in (m[9] if m[0] == 'make' else cells):
                if 0 <= x < W and 0 <= y < H: T[y] |= 1 << x
        P = [(n['at'], n['id'], bool(n.get('forward')), n['item']) for n in ends]
        for a, (s, m, _) in enumerate(path):
            if m[0] == 'make': P += [(c, None, q[0] == 'o', self.lib[m[1]]['inputs' if q[0] == 'i' else 'outputs'][int(q[1:])]) for q, c in m[8].items() if q != f'i{m[5]}']
        K = {}
        for at, i, f, it in P:
            for z in range(2): K.setdefault((at[0] + DIR[at[2]][0] * z, at[1] + DIR[at[2]][1] * z), at)
        for at, i, f, it in P:
            if (not f and at[0] < 0) or (f and at[0] >= W): continue
            mine = {q for q, k in self.kept.items() if k != i and i is not None}; free = lambda x, y: 0 <= x < W and 0 <= y < H and not T[y] >> x & 1 and K.get((x, y), at) == at and (x, y) not in mine
            if not free(*at[:2]): return at
            seen = {at}; todo = [at]; far = 10 if it in FLUID else 5; got = set(); k = 0
            while k < len(todo) and len(got) < 260:                             # the same moves the walk has
                x, y, h = todo[k]; k += 1
                if x < 0 or x >= W: got |= {(x, y, z) for z in range(260)}; break
                if not free(x, y): continue
                got.add((x, y)); nx = []
                for z in (0, 1, 3): a = (h + z) % 4; nx.append((x + DIR[a][0], y + DIR[a][1], a))
                for z in range(2, far + 1):
                    c = x + DIR[h][0] * z, y + DIR[h][1] * z
                    if free(*c): nx.append((c[0] + DIR[h][0], c[1] + DIR[h][1], h))
                for c in nx:
                    if c not in seen: seen.add(c); todo.append(c)
            if len(got) < 260: return at
        return None
    def sure_walk(self, N):
        """A walk that leaves everything else a way out; where it does not, those cells cost more and it is walked again."""
        for k in range(7):
            got = self.walk(N); at = self.shut(got[0], N)
            if at is None: return got
            for i in range(-6, 7):
                for j in range(-6, 7): c = at[0] + i, at[1] + j; self.heat[c] = self.heat.get(c, 0) + 1.5
        e = Closed(f'{N["item"]}: every way shuts something else in, last at {at[:2]}'); e.at = at[:2]; raise e
    # -- the whole
    def need(self, at, item, rate, dst, **kw):
        n = dict(id=len(self.todo) + len(self.waste) + 1000 * len(self.nets) + 1e6 * len(self.mods), at=at, item=item, rate=rate, dst=dst, **kw); (self.waste if kw.get('forward') else self.todo).append(n)
        for i in range(self.reserve): self.kept.setdefault((at[0] + DIR[at[2]][0] * i, at[1] + DIR[at[2]][1] * i), n['id'])
        return n
    def road(self, item, steps, src, dst, flow, waste=False):
        i = len(self.nets); self.nets.append(dict(item=item, src=[src] if src else [], dst=[dst] if dst else [], flow=flow, cells=set(), waste=waste)); self.add_cells(i, steps); return i
    def add_cells(self, i, steps):
        for s, m, cells in steps:
            self.nets[i]['cells'] |= cells; self.take(cells)
            for c in cells: self.own[c] = i
            if m[0] == 'under':
                for n in range(m[1] + 1): self.under[s[0] + DIR[s[2]][0] * n, s[1] + DIR[s[2]][1] * n] = s[2] % 2
    def set_in(self, dst, net):
        if dst[0] != 'edge': self.mods[dst[0]]['in'][dst[1]] = net
    def solve(self, goals):
        for at, item, rate, nm in goals: self.need(at, item, rate, ('edge', nm))
        while self.todo or self.waste:
            if not self.todo: self.out(self.waste.pop(0)); continue
            self.todo.sort(key=lambda n: -self.g.get(n['item'], 1e9)); N = self.todo.pop(0); path, end, rate = self.sure_walk(N); self.kept = {c: k for c, k in self.kept.items() if k != N['id']}; dst = N['dst']; steps = []; item = N['item']; r = N['rate']; new = []
            for s, m, cells in path:
                if m[0] != 'make': steps.append((s, m, cells)); continue
                _, k, q, ox, oy, i, j, f, outs, cells = m; mid = f'm{len(self.mods)}'; M = self.mods[mid] = dict(m=self.lib[k], k=k, x=ox, y=oy, r=q, f=f, main=j, **{'in': {}}); self.take(cells); fl = full(M['m'])
                n = self.road(item, steps, (mid, f'o{j}'), dst, r); self.set_in(dst, n); steps = []
                for a, w in enumerate(M['m']['inputs']):
                    if a != i: M['in'][f'i{a}'] = self.need(outs[f'i{a}'], w, f * fl[f'i{a}'], (mid, f'i{a}'))
                for b, w in enumerate(M['m']['outputs']):
                    if b != j: self.need(outs[f'o{b}'], w, 0, None, forward=True, src=(mid, f'o{b}'))
                item = M['m']['inputs'][i]; r = f * fl[f'i{i}']; dst = mid, f'i{i}'; M['in'][f'i{i}'] = -1
            if end[0] == 'join':
                n = end[1]; self.spare(n, r, True); self.nets[n]['dst'].append(dst); self.add_cells(n, steps)
            else: n = self.road(item, steps, ('edge', end[1]), dst, r)
            self.set_in(dst, n)
        return self
    def out(self, N):
        path, end, _ = self.sure_walk(N); self.kept = {c: k for c, k in self.kept.items() if k != N['id']}
        if end[0] == 'join': n = end[1]; self.nets[n]['src'].append(N['src']); self.add_cells(n, path)
        else: self.road(N['item'], path, N['src'], ('edge', end[1]), 0, waste=True)
    def stats(self): return dict(modules=len(self.mods), machines=sum(M['m'].get('machines', M['m']['n']) for M in self.mods.values()), nets=len(self.nets), looked=self.looked, shared=sum(max(0, len(n['dst']) - 1) for n in self.nets))
def runs(lib, raw, goals, W, H, tries=10, show=True, **kw):
    """Factories the search finds, one try after another; what shut a try in costs more on the next."""
    heat = {}; looked = 0
    for t in range(tries):
        S = Search(lib, raw, W, H, gap=(1, 2, 1, 0, 2, 3)[t % 6], reserve=(2, 3, 4)[t % 3], heat=heat, **kw)
        try: S.solve(goals); S.tried = t + 1; S.all = looked + S.looked; yield S
        except Closed as e:
            if show: print('   try', t, e, flush=True)
            for i in range(-4, 5):
                for j in range(-4, 5): heat[e.at[0] + i, e.at[1] + j] = heat.get((e.at[0] + i, e.at[1] + j), 0) + 0.4
        looked += S.looked
