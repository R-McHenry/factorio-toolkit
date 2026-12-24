"""Every state the trains of a network can reach while several are on the move at once.

`model.Sim` moves a train from one waiting place to the next in one step, so it never has two trains in a junction and
cannot say anything about signals inside one. Here a train is where its head and its tail are. It holds every block it
stands in and every block it has been let into. It is let past a rail signal if the block behind it is free, past a chain
signal only if every block up to and with the first one behind a rail signal is free, and all of those are then its own
(that the game does this is checked in t_reserve.py). A block is given back when the tail has left it.
Steps: set out for a stop; be let past the next signal; the head passes a signal; the tail leaves a block. A train may be
let past a signal at any time after it is next in line, early or late.
A train is known by where it goes and what it holds, not by where it came from. Each time it is let on it may take any
way that is no more than `slack` tiles longer than the shortest from there (0: the shortest; 1e9: any), so it can change
its mind at every signal it waits at. `bar`: joints that are never driven over.
"""
import subprocess, os, collections, heapq, sys
import model
HERE = os.path.dirname(os.path.abspath(__file__)); EXE = os.path.join(HERE, '.flight')
back = model.back
def make():
    """Build the search if its source is newer; put in place in one step, as several may run at once."""
    if not os.path.exists(EXE) or os.path.getmtime(EXE) < os.path.getmtime(HERE + '/flight.cpp'):
        new = f'{EXE}.{os.getpid()}'; subprocess.run(['g++', '-O2', '-std=c++17', '-w', '-o', new, HERE + '/flight.cpp'], check=True); os.replace(new, EXE)
class Table:
    """One train's states: ('s', stop), or (goal, held, q): `held` the signals behind which it holds the block, tail
    first ('h', stop for the bay it left; ('g', stop) at the end once it is let into its goal), q the one its head is behind."""
    def __init__(self, G, slack=0, reserve=True, bar=()):
        self.G, self.L, self.reserve, self.slack, self.bar = G, G.T.net.train, reserve, slack, frozenset(bar)
        self.stop_at = {s.at: i for i, s in enumerate(G.stops)}; self.names = sorted({s.name for s in G.stops}); nx = lambda a: self.names[(self.names.index(G.stops[a].name) + 1) % len(self.names)]
        self.next = {a: [b for b in range(len(G.stops)) if b != a and G.stops[b].name == nx(a)] for a in range(len(G.stops))}
        self.memo, self.gap = {}, {}; self.dist = {b: self._dist(b) for b in range(len(G.stops))}
        self.id, self.states, self.rows = {}, [], []; [self.key(('s', a)) for a in range(len(G.stops))]; i = 0
        while i < len(self.states): self.rows.append(self.row(self.states[i])); i += 1
    # -- the track as signals and what lies between them
    def start(self, e): return back(self.G.stops[e[1]].at) if e[0] == 'h' else e
    def block(self, e): return self.G.home[e[1]] if e[0] in ('h', 'g') else self.G.block[self.G.at[e][0][0]]
    def _dist(self, b):
        """Tiles from every joint, as driven, to stop b."""
        D = {self.G.stops[b].at: 0.}; q = [(0., self.G.stops[b].at)]; into = self.__dict__.setdefault('into', None)
        if into is None:
            into = self.into = collections.defaultdict(list)
            for j, ps in self.G.at.items():
                if self.G.ok(j) and j not in self.bar: [into[e].append((j, L)) for _, e, L in ps]
        while q:
            d, j = heapq.heappop(q)
            if d > D[j]: continue
            for i, L in into[j]:
                if d + L < D.get(i, 1e18): D[i] = d + L; heapq.heappush(q, (d + L, i))
        return D
    def ahead(self, e, b):
        """What comes next after passing e on the way to stop b: [(signal or goal, tiles to it)]."""
        if (e, b) in self.memo: return self.memo[e, b]
        out = {}; q = [(self.start(e), 0.)]; seen = set()
        while q:
            j, d = q.pop()
            if j in seen: continue
            seen.add(j)
            if d and self.stop_at.get(j) == b: out['g', b] = d; continue
            if d and j in self.G.sig:
                if j in self.dist[b] and j not in self.bar: out[j] = d
                continue
            if not self.G.ok(j): continue
            q += [(f, d + L) for _, f, L in self.G.at.get(j, ()) if f in self.dist[b]]
        self.gap.update({(e, f): d for f, d in out.items()}); self.memo[e, b] = sorted(out.items(), key=str); return self.memo[e, b]
    def left(self, e, b): return 0. if e[0] == 'g' else self.dist[b].get(self.start(e), 1e18)
    def moves(self, e, b):
        """The ways on from a block entered at e: chains of signals up to and with the first rail signal, or the goal."""
        out = []
        def go(chain, d, last):
            for f, L in self.ahead(last, b):
                if f in chain: continue
                if f[0] == 'g': out.append((chain + (f,), d + L))
                elif self.G.sig[f] == model.RAIL:                      # it may wait there, unless that is its bay
                    bay = [g for g, _ in self.ahead(f, b) if g[0] == 'g']; out.append((chain + (f, *bay), d + L + self.left(f, b)))
                else: go(chain + (f,), d + L, f)
        go((), 0., e); short = min((x for _, x in out), default=0); return [c for c, x in out if x <= short + self.slack + 1e-6]
    # -- one train
    def where(self, held):
        at = [0.]
        for e, f in zip(held, held[1:]): at.append(at[-1] + self.gap[e, f])
        return at
    def step(self, b, held, q):
        """What happens next to a train as long as no signal stops it: the state after, or None at a signal."""
        at = self.where(held); m = len(held) - 1
        front = at[q + 1] if q < m else at[m] + min(d for _, d in self.ahead(held[m], b))      # the next signal, or the stop
        if q >= 1 and at[1] + self.L < front + (1e-9 if q == m else -1e-9): return b, held[1:], q - 1      # the tail first
        if q == m: return None
        if held[q + 1][0] == 'g': assert q == 0, 'a train does not fit in its bay'; return 's', b
        return b, held, q + 1
    def key(self, s):
        """The number of a state. One whose only step is a head passing a signal already granted holds just what the next
        one holds, and is taken as that one."""
        while s[0] != 's':
            b, held, q = s; n = self.step(*s)
            if n is not None and q < len(held) - 1 and n[1] == held: s = n
            else: break
        if s not in self.id: self.id[s] = len(self.states); self.states.append(s)
        return self.id[s]
    def row(self, s):
        """(on its way, stop owed to it, blocks held, [(state after, stop set out for or -1, blocks that must be free)])"""
        if s[0] == 's': return False, s[1], {self.G.home[s[1]]}, [(self.key((b, (('h', s[1]),), 0)), b, set()) for b in self.next[s[1]] if self.moves(('h', s[1]), b)]
        b, held, q = s; m = len(held) - 1; tr = []; n = self.step(b, held, q)
        if n is not None: tr.append((self.key(n), -1, set()))
        if q == m:
            for c in self.moves(held[m], b):
                got = c if self.reserve or c[0] == c[-1] or len(c) == 2 and c[1][0] == 'g' else c[:1]; tr.append((self.key((b, held + got, q)), -1, {self.block(e) for e in c}))
        return True, b, {self.block(e) for e in held}, tr
    def standing(self, s):
        """Where a train that is not let on stands: the stop, or (goal, signals ahead of it)."""
        return s if s[0] == 's' else (s[0], tuple(sorted(f[:3] for f, _ in self.ahead(s[1][-1], s[0]))))
    def explore(self, start, cap=30_000_000):
        W = self.G.nblocks // 64 + 1; assert W <= 4
        def mask(bs): m = sum(1 << b for b in bs); return ' '.join(str(m >> 64 * w & (1 << 64) - 1) for w in range(W))
        o = [f'{len(start)} {W} {len(self.rows)}', ' '.join(str(self.id["s", a]) for a in start)]
        for mv, g, held, tr in self.rows: o.append(f'{int(mv)} {g} {mask(held)} {len(tr)} ' + ' '.join(f'{n} {t} {mask(q)}' for n, t, q in tr))
        o.append(f'{len(self.G.stops)} ' + ' '.join(str(s.limit) for s in self.G.stops)); o.append(str(cap)); make()
        r = subprocess.run([EXE], input='\n'.join(o), capture_output=True, text=True, check=True).stdout.split('\n')
        if r[0] == 'TOOBIG': return dict(states=0, full=False)
        f = r[0].split(); out = dict(states=int(f[1]), full=f[3] == '1', moving=int(f[5]), used=[self.states[int(x)] for x in r[1].split()[1:]])
        if out['full']: d = r[2].split(); out |= dict(dead=int(d[1]), still=[tuple(self.states[int(x)] for x in l.split()) for l in r[3:] if l.strip()])
        return out
def inside(tab, used):
    """States of one train in which it may have to stop inside a module that says no train may wait in it."""
    T = tab.G.T; bad = []
    for s in used:
        if s[0] == 's' or s[2] != len(s[1]) - 1 or s[1][-1][0] == 'h': continue
        if not T.net.mods[T.owner[tab.G.at[s[1][-1]][0][0]]].wait: bad.append(s)
    return bad
