"""Every state a few trains can reach on a small wall (flight.py), for stations with two ends: a train may leave its stop either way,
and the two stops of a station are one place with one booking. python3.12 states.py"""
import sys, copy, collections, heapq
import flight, model, bench
from kit import back, Stop
class Ends(flight.Table):
    def __init__(self, G, own, **kw): self.own = own; super().__init__(G, **kw)
    def starts(self, e): return [x for j in self.own[e[1]] for x in (j, back(j))] if e[0] == 'h' else [e]
    def _dist(self, b):
        """As in flight.Table, to the nearer of the two stops of b; a foreign stop on the way counts 2000."""
        if self.__dict__.get('into') is None:
            into = self.into = collections.defaultdict(list)
            for j, ps in self.G.at.items():
                if self.G.ok(j) and j not in self.bar: [into[e].append((j, L)) for _, e, L in ps]
            self.whose = {j: a for a, js in enumerate(self.own) for j in js}; self.stop_at = self.whose
        D = {j: 0. for j in self.own[b]}; q = [(0., j) for j in D]
        while q:
            d, j = heapq.heappop(q)
            if d > D[j]: continue
            for i, L in self.into[j]:
                c = d + L + (2000 if i in self.whose else 0)
                if c < D.get(i, 1e18): D[i] = c; heapq.heappush(q, (c, i))
        return D
    def left(self, e, b): return 0. if e[0] == 'g' else min(self.dist[b].get(j, 1e18) - (2000 if e[0] == 'h' and j in self.whose else 0) for j in self.starts(e))
    def ahead(self, e, b):
        if (e, b) in self.memo: return self.memo[e, b]
        out = {}; q = [(j, 0.) for j in self.starts(e)]; seen = set(); mine = set(self.own[e[1]]) if e[0] == 'h' else set()
        while q:
            j, d = q.pop()
            if j in seen: continue
            seen.add(j)
            if d and self.whose.get(j) == b: out['g', b] = min(d, out.get(('g', b), 1e9)); continue
            if d and j in self.G.sig:
                if j in self.dist[b] and j not in self.bar: out[j] = min(d, out.get(j, 1e9))
                continue
            if not self.G.ok(j): continue
            q += [(f, d + L) for _, f, L in self.G.at.get(j, ()) if f in self.dist[b]]
        self.gap.update({(e, f): d for f, d in out.items()}); self.memo[e, b] = sorted(out.items(), key=str); return self.memo[e, b]
def table(T, **kw):
    """The track with one stop a station, all of a kind under one name: a train may go to any free one of the other kind."""
    by = collections.defaultdict(list); [by[s.name].append(s) for _, s in T.stops]; ids = sorted(by); T = copy.copy(T)
    T.stops = [(i, Stop(by[i][0].at, by[i][0].pos, by[i][0].d, i[0], 1)) for i in ids]; G = model.Graph.__new__(model.Graph)
    path, short = model.Graph._path, model.Graph._short
    try: model.Graph._path = lambda self, a, b: None; model.Graph._short = lambda self: []; G.__init__(T)       # its own paths know stops with one end only
    finally: model.Graph._path, model.Graph._short = path, short
    return Ends(G, [[s.at for s in by[i]] for i in ids], **kw), ids
def look(name, T, trains, slack=0, cap=40_000_000):
    tab, ids = table(T, slack=slack); r = tab.explore(list(range(trains)), cap)
    print(f"{name}: {trains} trains, ways up to {slack:g} longer: {r['states']} states{'' if r['full'] else ', not all seen'}" + (f", {r['dead']} with a train that can never move again" if r['full'] else ''), flush=True); return r
if __name__ == '__main__':
    import evens
    S = bench.scene(6); NEAR = evens.NEAR + evens.ALONG + evens.OVER
    for nm, f in (('one course, twins', lambda: evens.brick(S, seg=1000)), ('one course, every turn, one kind a side road', lambda: evens.diag(S, [36, 154], turns=evens.NO, seg=1000)), ('one course, near turns only', lambda: evens.diag(S, [36, 154], turns=NEAR, seg=1000))):
        T = f().finish()
        for n in (2, 3, 4, 5): look(nm, T, n)
    for nm, f in (('two courses, each side road open', lambda: evens.single(S, passing=2, seg=1000)), ('one course, dead-end bays', lambda: evens.bays(S, seg=1000))):
        T = f().finish()
        for n in (2, 3, 4): look(nm, T, n)
