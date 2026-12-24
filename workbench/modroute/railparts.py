"""Double-track parts, found rather than designed: lay every short pair of single tracks from a double port, and keep the pairs that end in a
double port again, keep clear of each other, and are not two smaller parts in a row."""
import collections, heapq, itertools, math, sys
sys.path.insert(0, 'railsrc')
from fk.rail.track import Joint, SPOT, cells, overlap, run, turn
from fk.rail import route as RR
from parts import *
class Kind(collections.namedtuple('Kind', 'h off')): pass        # a double port: heading, and where the left track stands from the right one
def quarter(k): return Kind((k.h + 4) % 16, q(*k.off))
def author(kinds, steps, bend=RR.BEND, limit=None):
    """`kinds`: {heading 0..3: the spacings allowed}; `steps`: the most pieces a track of a part may have."""
    ok = lambda h, off: any(turn(*o, h // 4) == off for o in kinds.get(h % 4, ())); P = []
    for h0, offs in kinds.items():
        a = Joint(*SPOT[h0], h0); A = {}
        for n in range(1, steps + 1):
            for s in itertools.product('SLR', repeat=n):
                s = ''.join(s); ps, js = run(a, s)
                if len({(j.x, j.y) for j in js}) == len(js): A[s] = ps, js
        for off in offs:
            b = Joint(a.x + off[0], a.y + off[1], h0); shift = lambda j: Joint(j.x + off[0], j.y + off[1], j.h)
            if (b.x % 2, b.y % 2) != SPOT[h0]: continue
            E = collections.defaultdict(list)
            for s, (ps, js) in A.items(): E[js[-1].h].append((s, shift(js[-1])))
            for s, (pa, ja) in A.items():
                e = ja[-1]
                for u, f in E[e.h]:
                    o = f.x - e.x, f.y - e.y
                    if not ok(e.h, o): continue
                    jb = [shift(j) for j in A[u][1]]; pb = [p._replace(x=p.x + off[0], y=p.y + off[1]) for p in A[u][0]]
                    if any(x.h == y.h and ok(x.h, (y.x - x.x, y.y - x.y)) for x in ja[:-1] for y in jb[:-1] if (x, y) != (ja[0], jb[0])): continue   # made of smaller ones
                    if any(overlap(x, y) for x in pa for y in pb): continue
                    cs = frozenset(c for p in (*pa, *pb) for c in cells(p)); cost = sum(p.length for p in (*pa, *pb)) / 2 + bend * (sum(c != 'S' for c in s) + sum(c != 'S' for c in u)) / 2
                    P.append(Part(f'{s}|{u}', cs, cost, (a.x, a.y, Kind(h0, off)), (e.x, e.y, Kind(e.h, o))))
    best = {}                                                      # of the parts that join the same two ports over the same ground, the cheapest
    for p in sorted(P, key=lambda p: (p.cost, len(p.cells))):
        g = best.setdefault((p.a, p.b), [])
        if not any(p.cells >= o.cells for o in g): g.append(p)
    return [p for g in best.values() for p in g]
def tracks(ch, start):
    """The rails a chain lays: for each track its joints."""
    k = start[2]; at = [Joint(start[0], start[1], k.h), Joint(start[0] + k.off[0], start[1] + k.off[1], k.h)]; T = [[at[0]], [at[1]]]
    for p, _, _ in ch:
        for i, s in enumerate(p.name.split('|')): T[i] += run(T[i][-1], s)[1][1:]
    return tuple(map(tuple, T))
def special():
    """The parts the double-track router was given by hand, as a library."""
    P = []
    for h in (0, 2):
        for o, off in enumerate(RR._offsets(h)):
            x, y = SPOT[h]
            for m in RR._moves(h, o, True): P.append(Part('|'.join(m.steps), frozenset((x + i, y + j) for i, j in m.cells), m.cost, (x, y, Kind(h, off)), (x + m.dx, y + m.dy, Kind(m.h, RR._offsets(m.h)[m.o]))))
    return P
def lean(P, turn_=quarter):
    """Drop every part that a chain of the others replaces on its own ground at no more cost."""
    lib = Library(P, turn_); gone = set()
    for p in sorted(P, key=lambda p: (p.cost, len(p.cells)), reverse=True):
        goal = p.b; seen = {p.a: 0.0}; heap = [(0.0, 0, p.a)]; n = 0; hit = False
        while heap and not hit:
            d, _, s = heapq.heappop(heap)
            if d > seen[s]: continue
            for o, r, dx, dy, k, cs, c, _ in lib.out.get(s[2], ()):
                if o is p or id(o) in gone or d + c > p.cost + 1e-9: continue
                v = s[0] + dx, s[1] + dy, k
                if d + c >= seen.get(v, 1e18) or not all((s[0] + x, s[1] + y) in p.cells for x, y in cs): continue
                if v == goal: hit = True; break
                seen[v] = d + c; n += 1; heapq.heappush(heap, (d + c, n, v))
        if hit: gone.add(id(p))
    return [p for p in P if id(p) not in gone]
def faults(T):
    """Where the two tracks of a route touch, or one runs into itself."""
    laid = []
    for t in T:
        ps = []
        for a, b in zip(t, t[1:]): ps.append(next(p for s in 'SLR' for ps_, js in [run(a, s)] for p in ps_ if js[-1] == b))
        laid.append(ps)
    m = [(k, i, p) for k, ps in enumerate(laid) for i, p in enumerate(ps)]
    return [(p, r) for (a, i, p), (b, j, r) in itertools.combinations(m, 2) if (a != b or abs(i - j) > 1) and abs(p.x - r.x) < 12 and abs(p.y - r.y) < 12 and (overlap(p, r) or (a != b and p == r))], laid
def worth(T): return sum(LEN(p) for t in faults(T)[1] for p in t) / 2 + 3 * sum(a.h != b.h for t in T for a, b in zip(t, t[1:])) / 2
def LEN(p): return p.length
