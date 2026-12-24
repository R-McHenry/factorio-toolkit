"""railkit.model: the network as blocks and signals, and trains as tokens on it.

A block is track with no signal inside. A train at rest stands in one block, at a stop or before a signal.
A move is atomic: past a rail signal into its block if that is free; past a chain signal only if the way is
free through to a block behind a rail signal, or to the train's own stop. Two events: `go` (a train at a stop
is given its next stop, which must be under its limit) and `move`.
"""
import collections, heapq, random
import signals
RAIL, CHAIN = 'rail', 'chain'
from kit import back
class Graph:
    def __init__(self, T):
        self.T = T; up = {k: k for k in T.pieces}
        def find(k):
            while up[k] != k: up[k] = up[up[k]]; k = up[k]
            return k
        self.sig = T.signals; at = collections.defaultdict(list)          # joint a piece starts from, as driven in
        for k, p in T.pieces.items(): at[back(p.a)].append((k, p.b, p.length)); at[back(p.b)].append((k, p.a, p.length))
        self.at = at
        for j, ps in at.items():
            for q in ps[1:]: up[find(q[0])] = find(ps[0][0])               # side by side from one joint: one block
            if j not in self.sig and back(j) not in self.sig:
                for q in at.get(back(j), ()): up[find(q[0])] = find(ps[0][0])
        for a, b in signals.overlaps(T.pieces): up[find(a)] = find(b)
        ids = {}; self.block = {k: ids.setdefault(find(k), len(ids)) for k in sorted(T.pieces)}
        self.nblocks = len(ids); self.stops = [s for _, s in T.stops]; self.names = [n for n, _ in T.stops]
        self.home = [self.block[self.at[back(s.at)][0][0]] for s in self.stops]
        self.way = {}; self.path = {}                                   # one search a stop, not one a pair
        for a in range(len(self.stops)): self._from(a)
        self.short = self._short()
    def ok(self, j): return j in self.sig or back(j) not in self.sig       # a signal on one side only: one-way
    def _from(self, a):
        s = back(self.stops[a].at); D = {s: 0.}; P = {}; q = [(0., s)]
        while q:
            d, j = heapq.heappop(q)
            if d > D[j] or not self.ok(j): continue
            for k, e, L in self.at.get(j, ()):
                if d + L < D.get(e, 1e18): D[e] = d + L; P[e] = (j, k); heapq.heappush(q, (d + L, e))
        for b, t in enumerate(self.stops):
            if b == a or t.at not in P: continue
            js, ks = [t.at], []
            while js[-1] != s: i, k = P[js[-1]]; js.append(i); ks.append(k)
            js.reverse(); ks.reverse(); self.way[a, b] = js; self.path[a, b] = D[t.at], tuple((self.sig[j], self.block[k]) for j, k in zip(js, ks) if j in self.sig)
    def _path(self, a, b):
        """Shortest drive from stop a to stop b -> (length, [(signal kind, block entered), ...])."""
        s, g = back(self.stops[a].at), self.stops[b].at; D = {s: 0.}; P = {}; q = [(0., s)]
        while q:
            d, j = heapq.heappop(q)
            if j == g: break
            if d > D[j] or not self.ok(j): continue
            for k, e, L in self.at.get(j, ()):
                if d + L < D.get(e, 1e18): D[e] = d + L; P[e] = (j, k); heapq.heappush(q, (d + L, e))
        if g not in P: return None
        hops, j = [], g
        while j != s:
            i, k = P[j]
            if i in self.sig: hops.append((self.sig[i], self.block[k]))
            j = i
        return D[g], tuple(reversed(hops))
    def joints(self, a, b):
        """The joints a train crosses from stop a to stop b, in order."""
        if (a, b) in self.way: return self.way[a, b]
        s, g = back(self.stops[a].at), self.stops[b].at; D = {s: 0.}; P = {}; q = [(0., s)]
        while q:
            d, j = heapq.heappop(q)
            if j == g: break
            if d > D[j] or not self.ok(j): continue
            for k, e, L in self.at.get(j, ()):
                if d + L < D.get(e, 1e18): D[e] = d + L; P[e] = j; heapq.heappush(q, (d + L, e))
        out = [g]
        while out[-1] != s: out.append(P[out[-1]])
        return out[::-1]
    def _short(self):
        """Blocks a train may wait in (behind a rail signal) that are shorter than a train."""
        L = collections.Counter(); out = []
        for k, p in self.T.pieces.items(): L[self.block[k]] += p.length
        for j, kind in self.sig.items():
            if kind == RAIL:
                b = self.block[self.at[j][0][0]]
                if L[b] < self.T.net.train + 2: out.append((j, L[b]))
        return out

class Sim:
    """State: a sorted tuple with one entry per train: ('s', stop) at a stop, or (from, to, hops done)."""
    def __init__(self, G, start, greedy=True):
        self.G, self.start, self.greedy = G, tuple(sorted((('s', s) for s in start), key=str)), greedy
        self.n = len(start); self.next = {}
        names = sorted({s.name for s in G.stops})
        for i, s in enumerate(G.stops):
            to = names[(names.index(s.name) + 1) % len(names)]
            self.next[i] = sorted((j for j, r in enumerate(G.stops) if r.name == to and (i, j) in G.path), key=lambda j: G.path[i, j][0])
    def held(self, t): return self.G.home[t[1]] if t[0] == 's' else self.G.home[t[0]] if t[2] == 0 else self.G.path[t[0], t[1]][1][t[2] - 1][1]
    def events(self, st):
        """[(train, 'go' or 'move', the state after), ...]"""
        G = self.G; owe = collections.Counter(t[1] for t in st); full = collections.Counter(map(self.held, st)); out = []
        for i, t in enumerate(st):
            if t[0] == 's':
                free = [j for j in self.next[t[1]] if owe[j] < G.stops[j].limit]
                for j in free[:1] if self.greedy else free: out.append((i, 'go', st[:i] + ((t[1], j, 0),) + st[i+1:]))
            else:
                hops = G.path[t[0], t[1]][1]; k = t[2]; mine = self.held(t)
                while k < len(hops):
                    kind, b = hops[k]; k += 1
                    if full[b] - (b == mine): break
                    if k == len(hops): out.append((i, 'move', st[:i] + (('s', t[1]),) + st[i+1:])); break
                    # may it stop here? behind a rail signal yes; behind a chain signal only by going on
                    if kind == RAIL: out.append((i, 'move', st[:i] + ((t[0], t[1], k),) + st[i+1:])); break
        return [(t, k, tuple(sorted(n, key=str))) for t, k, n in ((st[i], k, n) for i, k, n in out)]
    def explore(self, cap=300000):
        """Every state the trains can reach, whatever the order of events -> {state: [(train, kind, next)]}."""
        seen = {self.start: None}; q = collections.deque([self.start])
        while q:
            s = q.popleft(); ev = seen[s] = self.events(s)
            for _, _, n in ev:
                if n not in seen:
                    if len(seen) >= cap: return seen, False
                    seen[n] = None; q.append(n)
        return seen, True
    def judge(self, S):
        """Trains on one schedule are alike, so a state is a set of places. dead: some train on its way can never
        move again. doomed: every way on leads to a dead state. stuck: nothing at all can move."""
        pred = collections.defaultdict(set)
        for s, ev in S.items():
            for _, _, n in ev: pred[n].add(s)
        can = {(s, e[0]) for s, ev in S.items() for e in ev if e[0][0] != 's'}; q = list(can)
        while q:
            s, t = q.pop()
            for p in pred[s]:
                if t in p and (p, t) not in can: can.add((p, t)); q.append((p, t))
        dead = {s for s in S if any(t[0] != 's' and (s, t) not in can for t in s)}
        doomed = set(dead); left = {s: len({n for _, _, n in ev}) for s, ev in S.items()}; q = list(dead)
        while q:
            for p in pred[q.pop()]:
                if p in doomed: continue
                left[p] -= 1
                if left[p] == 0: doomed.add(p); q.append(p)
        return dead, doomed, {s for s, ev in S.items() if not ev}
    def roll(self, rnd, steps, dwell=4.0, dead=(), veto=None):
        """Play at random; a `go` comes 1/dwell as often as a `move`. -> (trips, step it died at or None)."""
        s, trips, self.vetoed = self.start, 0, 0
        for t in range(steps):
            ev = self.events(s)
            if not ev or s in dead: return trips, t
            if veto is not None:                          # the guard: never step into a state known to be dead
                ok = [e for e in ev if e[2] not in veto]; self.vetoed += len(ok) < len(ev); ev = ok
            i, k, n = rnd.choices(ev, [1 / dwell if e[1] == 'go' else 1 for e in ev])[0]
            trips += k == 'move' and sum(x[0] == 's' for x in n) > sum(x[0] == 's' for x in s); s = n
        return trips, None
    def show(self, st):
        G = self.G; o = []
        for i, t in enumerate(st):
            if t[0] == 's': o.append(f'train {i+1} at {G.names[t[1]]}')
            else: o.append(f"train {i+1} {G.names[t[0]]}->{G.names[t[1]]}, " + ('still in its bay' if t[2] == 0 else 'waiting in ' + G.T.owner[next(k for k, b in G.block.items() if b == self.held(t))]))
        return '; '.join(o)
