"""Can trains wait for each other in a circle? No game needed.

A train may stand only in a block behind a rail signal (a `place`): a piece of highway, or a station. While it stands in one place it waits for
the next one on its way. Draw an arrow from place to place for every step that some trip between two stations makes. Trains can only
lock up if there is a circle of places, all full, each front train wanting the next: so no circle, no lock-up, with any number of trains. If there are circles, the one that takes the fewest trains to
fill says how many trains are needed. Every way up to `slack` tiles longer than the shortest counts, since a train held up may choose another. A
train's own goal is never waited for: it is booked for one train, and only when the last one has gone.

  rings(S, T, slack) -> dict(arrows, circle=[places], trains)
"""
import heapq, collections
from kit import back
PEN = 2000                                           # what the game adds for a foreign stop on the way
def rings(S, T, slack=0, room=24):
    at = collections.defaultdict(list); into = collections.defaultdict(list)
    for p in T.pieces.values(): at[back(p.a)].append((p.b, p.length)); at[back(p.b)].append((p.a, p.length))
    sig = T.signals; ok = lambda j: j in sig or back(j) not in sig; own = {}; stop, stand = collections.defaultdict(list), collections.defaultdict(list); kind = {s.id: s.kind for s in S.sites}
    for _, s in T.stops:
        own[s.at] = s.name.removeprefix('blind '); stand[own[s.at]].append(s.at)
        if own[s.at] == s.name: stop[s.name].append(s.at)
    for j, es in at.items():
        if ok(j):
            for e, L in es: into[e].append((j, L))
    def far(starts, G):
        D = {j: 0. for j in starts}; q = [(0., j) for j in starts]; heapq.heapify(q)
        while q:
            d, j = heapq.heappop(q)
            if d > D[j] or G is at and not ok(j): continue
            for e, L in G.get(j, ()):
                c = d + L + (PEN if own.get(e) else 0)
                if c < D.get(e, 1e18): D[e] = c; heapq.heappush(q, (c, e))
        return D
    arrows = collections.defaultdict(set); length = {}
    goto = {b: far(stop[b], into) for b in stop}; out = {a: [x for j in stand[a] for x in (j, back(j))] for a in stop}; frm = {a: far(out[a], at) for a in stop}
    def name(j):                                     # the place a train is in once past rail signal j: the signal itself, or the station
        x = j; seen = 0
        while True:
            if x in own: return own[x]
            if back(x) in own: return own[back(x)]
            es = at.get(x, ())
            if len(es) != 1 or (x != j and (x in sig)): return min(j, back(x)) if sig.get(back(x)) == 'rail' else j      # a track used both ways is one place
            seen += es[0][1]; length[j] = seen; x = es[0][0]
    names = {j: name(j) for j, k in sig.items() if k == 'rail'}
    for b in stop:
        Db = goto[b]
        A = [a for a in stop if kind[a] != kind[b]]; off = lambda j: Db.get(j, 1e18) - (PEN if j in own else 0); best = {a: min(off(j) for j in out[a]) for a in A}      # a train is not charged for the stop it leaves
        used = [j for j in Db if any(frm[a].get(j, 1e18) + Db[j] <= best[a] + slack + 1e-6 for a in A)]
        U = set(used)
        def steps(s, d0, nm):                        # from a place on to the next ones
            q = [(s, 0.)]; seen = set()
            while q:
                j, d = q.pop()
                if j in seen: continue
                seen.add(j)
                if j in stop[b]: continue
                if j != s and sig.get(j) == 'rail':
                    if names[j] != b and names[j] != nm: arrows[nm].add(names[j])
                    if names[j] != nm: continue
                if not ok(j): continue
                for e, L in at.get(j, ()):
                    pen = PEN if e in own and own[e] != nm else 0
                    if e in Db and d + L + pen + Db[e] <= d0 + slack + 1e-6 and (e in U): q.append((e, d + L + pen))
        for a in A:
            m = best[a]
            for j in out[a]:
                if off(j) <= m + slack + 1e-6: steps(j, off(j), a)
        for j in U:
            if sig.get(j) == 'rail' and names[j] != b: steps(j, Db[j], names[j])
    # the circle that takes the fewest trains to fill: a station holds one, 24 tiles of highway one: a train stops short of a signal and is 21 long
    w = lambda p: 1. if isinstance(p, str) else min(1., length.get(p, room) / room); best = None
    for s in list(arrows):
        D = {s: 0.}; P = {}; q = [(0., 0, s)]; n = 0
        while q:
            d, _, u = heapq.heappop(q)
            if d > D[u] or best and d >= best[0]: continue
            for v in arrows.get(u, ()):
                c = d + w(v)
                if v == s:
                    if not best or c < best[0] - 1e-9:
                        l = [u]
                        while l[-1] != s: l.append(P[l[-1]])
                        best = (c, l[::-1])
                elif c < D.get(v, 1e18): D[v] = c; P[v] = u; n += 1; heapq.heappush(q, (c, n, v))
    import math
    return dict(arrows=sum(map(len, arrows.values())), circle=None if not best else [p if isinstance(p, str) else p[:3] for p in best[1]], trains=None if not best else math.ceil(best[0] - 1e-6))
if __name__ == '__main__':
    import designs, sys
    for n in sys.argv[1:]:
        S, T, _ = designs.get(n)
        for sl in (0, 50, 200, 1000):
            r = rings(S, T, sl); print(n, 'ways up to', sl, 'tiles longer:', 'no circle' if not r['circle'] else f"{r['trains']} trains can lock, {len(r['circle'])} places", f"({r['arrows']} arrows)", '' if not r['circle'] else [p for p in r['circle'] if isinstance(p, str)][:6], flush=True)
