"""Every state the trains of a network can reach while several are on the move at once.

`model.Sim` moves a train from one waiting place to the next in one step, so it never has two trains in a junction and
cannot say anything about signals inside one. Here a train is where its head and its tail are. It holds every block it
stands in and every block it has been let into. It is let past a rail signal if the block behind it is free, past a chain
signal only if every block up to and with the first one behind a rail signal is free, and all of those are then its own
(that the game does this is checked in t_reserve.py). A block is given back when the tail has left it.
Steps: set out for a stop; be let past the next signal; the head passes a signal; the tail leaves a block. A train with a
signal ahead of it can be let past at any time after it is next in line, early or late. `ways`: a train may take any way
to its stop that uses no track twice, and change its mind while it stands before a signal its ways have in common.
`pick`: only ways that pass this test, given the modules driven through; the shortest of them.
"""
import subprocess, os, collections, itertools
import model
HERE = os.path.dirname(os.path.abspath(__file__)); EXE = os.path.join(HERE, '.flight')
back = model.back
def make():
    """Build the search if its source is newer; put in place in one step, as several may run at once."""
    if not os.path.exists(EXE) or os.path.getmtime(EXE) < os.path.getmtime(HERE + '/flight.cpp'):
        new = f'{EXE}.{os.getpid()}'; subprocess.run(['g++', '-O2', '-std=c++17', '-w', '-o', new, HERE + '/flight.cpp'], check=True); os.replace(new, EXE)
class Table:
    def __init__(self, G, ways=False, reserve=True, pick=None):
        self.G, self.L, self.reserve, self.pick = G, G.T.net.train, reserve, pick; self.id, self.states, self.names = {}, [], sorted({s.name for s in G.stops})
        nx = lambda a: self.names[(self.names.index(G.stops[a].name) + 1) % len(self.names)]
        self.ways = {(a, b): self._ways(a, b, ways) for a in range(len(G.stops)) for b in range(len(G.stops)) if a != b and G.stops[b].name == nx(a)}
        self.kin = collections.defaultdict(list)
        for ab, W in self.ways.items():
            for i in range(len(W)): self.kin[ab] += [(i, j) for j in range(len(W)) if j != i]
        todo = [self.key(('s', a)) for a in range(len(G.stops))]; i = 0
        self.rows = []
        while i < len(self.states): self.rows.append(self.row(self.states[i])); i += 1
    def key(self, s):
        """The number of a state. One whose only step is a head passing a signal already granted holds just what the
        next one holds, and is taken as that one."""
        while s[0] != 's':
            a, b, i, p, r = s; ev = self.ways[a, b][i][1]
            if p + 1 < len(ev) and ev[p][1] == 0 and ev[p][2] < r: s = (a, b, i, p + 1, r)
            else: break
        if s not in self.id: self.id[s] = len(self.states); self.states.append(s)
        return self.id[s]
    def _ways(self, a, b, every):
        """[(hops, events, whole length)]: hops (distance, kind, block after, joint), events (front at, head or tail, hop)."""
        G = self.G; s, g = back(G.stops[a].at), G.stops[b].at; found = []
        def go(j, d, js, used):
            if j == g: found.append((d, tuple(js))); return
            if not G.ok(j): return
            for k, e, L in G.at.get(j, ()):
                if k not in used: go(e, d + L, js + [(j, k, d)], used | {k})
        import sys; sys.setrecursionlimit(10000); go(s, 0., [], frozenset()); found.sort(); out = []
        if self.pick: found = [f for f in found if self.pick([m for m, _ in itertools.groupby(G.T.owner[k] for _, k, _ in f[1])])]
        for d, js in found if every and not self.pick else found[:1]:
            hops = tuple((at, G.sig[j], G.block[k], j) for j, k, at in js if j in G.sig); blocks = [G.home[a]] + [h[2] for h in hops]; n = 0
            for j, k, at in js:
                n += j in G.sig; assert G.block[k] == blocks[n]
            ev = [(h[0], 0, i) for i, h in enumerate(hops)] + [(h[0] + self.L, 1, i) for i, h in enumerate(hops)]
            assert max(ev)[0] <= d, 'a train does not fit behind the last signal'; out.append((hops, tuple(sorted(ev)), d))
        return out
    def _where(self, w, p):
        ev = w[1][:p]; return sum(1 for e in ev if e[1] == 0), sum(1 for e in ev if e[1] == 1)
    def row(self, s):
        """(on its way, stop owed to it, blocks held, [(state after, stop set out for or -1, blocks that must be free)])"""
        G = self.G
        if s[0] == 's': return False, s[1], {G.home[s[1]]}, [(self.key((a, b, i, 0, 0)), b, set()) for (a, b), W in self.ways.items() if a == s[1] for i in range(len(W))]
        a, b, i, p, r = s; w = self.ways[a, b][i]; hops, ev, _ = w; B = [G.home[a]] + [h[2] for h in hops]; h, t = self._where(w, p); tr = []
        f, what, k = ev[p]
        if what == 1 or k < r: tr.append((self.key(('s', b) if p + 1 == len(ev) else (a, b, i, p + 1, r)), -1, set()))
        if h == r and r < len(hops):
            e = r
            while hops[e][1] == model.CHAIN and e + 1 < len(hops): e += 1
            tr.append((self.key((a, b, i, p, e + 1 if self.reserve else r + 1)), -1, {B[x + 1] for x in range(r, e + 1)}))
            for x, y in self.kin[a, b]:                            # change of way, before anything beyond is granted
                if x == i:
                    v = self.ways[a, b][y]
                    if len(v[0]) > r and v[0][:r] == hops[:r] and v[0][r][0] == hops[r][0] and v[0][r][3] == hops[r][3] and v[1][:p] == ev[:p]: tr.append((self.key((a, b, y, p, r)), -2, set()))
        return True, b, {B[x] for x in range(t, r + 1)}, tr
    def standing(self, s):
        """Where a train that is not let on would stand: (from, to, way, the joint of the signal before it)."""
        if s[0] == 's': return s
        a, b, i, p, r = s; return a, b, i, self.ways[a, b][i][0][r][3]
    def explore(self, start, cap=30_000_000):
        W = self.G.nblocks // 64 + 1; assert W <= 3
        def mask(bs): m = sum(1 << b for b in bs); return ' '.join(str(m >> 64 * w & (1 << 64) - 1) for w in range(W))
        o = [f'{len(start)} {W} {len(self.rows)}', ' '.join(str(self.id["s", a]) for a in start)]
        for mv, g, held, tr in self.rows: o.append(f'{int(mv)} {g} {mask(held)} {len(tr)} ' + ' '.join(f'{n} {t} {mask(q)}' for n, t, q in tr))
        o.append(f'{len(self.G.stops)} ' + ' '.join(str(s.limit) for s in self.G.stops)); o.append(str(cap))
        make()
        r = subprocess.run([EXE], input='\n'.join(o), capture_output=True, text=True, check=True).stdout.split('\n')
        if r[0] == 'TOOBIG': return dict(states=0, full=False)
        f = r[0].split(); out = dict(states=int(f[1]), full=f[3] == '1', moving=int(f[5]), used=[self.states[int(x)] for x in r[1].split()[1:]])
        if out['full']: d = r[2].split(); out |= dict(dead=int(d[1]), still=[tuple(self.states[int(x)] for x in l.split()) for l in r[3:] if l.strip()])
        return out
def inside(tab, used):
    """States of one train in which it may have to stop inside a module that says no train may wait in it."""
    T = tab.G.T; bad = []
    for s in used:
        if s[0] == 's' or s[4] == 0: continue
        a, b, i, p, r = s; w = tab.ways[a, b][i]; hops = w[0]
        if r < len(hops) and tab._where(w, p)[0] == r and not T.net.mods[T.owner[tab.G.at[hops[r - 1][3]][0][0]]].wait: bad.append(s)
    return bad
