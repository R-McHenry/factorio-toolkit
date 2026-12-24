"""The general router: a chain of parts. It knows no belts and no rails. A part has cells it takes and ports; a port is a place and a *kind*
(any value that says what meets it). Two parts join where a port of one is at the same place, with the same kind, as a port of the other.

    Part(name, cells, cost, a, b)     a, b: (x, y, kind): where a route comes in and where it goes on
    Library(parts, turn)              turn(kind) -> the kind after a quarter turn, or None for parts that do not turn"""
import collections, heapq, math
Part = collections.namedtuple('Part', 'name cells cost a b')
def q(x, y): return -y, x                                         # a point, a quarter turn about (0, 0)
def qc(x, y): return -y - 1, x                                     # a cell: the point is its corner, so the corner changes
M = 1 << 14
class NoWay(Exception): pass
class Library:
    def __init__(self, parts, turn=None):
        self.parts = list(parts); self.out = collections.defaultdict(list); seen = set()
        for p in self.parts:
            c, a, b = p.cells, p.a, p.b
            for r in range(4 if turn else 1):
                k = p.name, a[2], b[2], b[0] - a[0], b[1] - a[1], frozenset((x - a[0], y - a[1]) for x, y in c)
                if k not in seen: seen.add(k); self.out[a[2]].append((p, r, b[0] - a[0], b[1] - a[1], b[2], k[5], p.cost, tuple(sorted((x * M + y for x, y in k[5]), key=lambda v: -abs(v)))))
                if turn: c = [qc(*v) for v in c]; a = (*q(*a[:2]), turn(a[2])); b = (*q(*b[:2]), turn(b[2]))
        # what a tile of distance costs at the least, over the parts: the search's only idea of direction
        self.rate = min((c / math.hypot(dx, dy) for v in self.out.values() for _, _, dx, dy, _, _, c, _ in v if dx or dy), default=0)
def chain(lib, start, goal, blocked, limit=400000):
    """The cheapest chain of parts from port to port: [(part, quarter turns, the port it starts at)], its cost, places looked at."""
    left = lambda s: math.hypot(goal[0] - s[0], goal[1] - s[1]) * lib.rate; seen = {start: 0.0}; prev = {}; heap = [(left(start), 0.0, 0, start)]; n = looked = 0; wall = {x * M + y for x, y in blocked}
    while heap:
        _, d, _, s = heapq.heappop(heap)
        if d > seen[s]: continue
        if s == goal:
            out = []
            while s != start: s, p, r = prev[s]; out.append((p, r, s))
            return out[::-1], d, looked
        looked += 1
        if looked > limit: raise NoWay(f'nothing in {limit} places')
        o = s[0] * M + s[1]
        for p, r, dx, dy, k, _, c, cells in lib.out.get(s[2], ()):
            t = s[0] + dx, s[1] + dy, k; e = d + c
            if e >= seen.get(t, 1e18): continue
            for v in cells:
                if o + v in wall: break
            else:
                seen[t] = e; prev[t] = s, p, r; n += 1; heapq.heappush(heap, (e + left(t), e, n, t))
    raise NoWay(f'closed: {looked} places')
