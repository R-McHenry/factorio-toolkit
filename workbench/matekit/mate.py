"""matekit: named interfaces for module edges, so two modules mate because each one conforms.

An Interface is a row of lanes across an edge, left to right looking OUT of the module that is its plug. The
socket is the same row seen from the other side: mirrored, every flow turned round. An interface that is its own
mirror (a two-way road) needs no plug and socket: any two of its edges mate.

A module is checked against its interfaces once, when it is built (`Module.check`). After that a mate only
compares names: same interface, opposite roles.
"""
import collections
from dataclasses import dataclass, field
N, E, S, W = range(4)                                          # headings, clockwise
STEP = ((0, -1), (1, 0), (0, 1), (-1, 0)); SIDE = 'nesw'
class MateError(Exception): pass

@dataclass(frozen=True)
class Lane:
    at: int                                                    # tiles from the first lane
    way: str                                                   # 'out' or 'in', as the plug sees it
    items: tuple                                               # a set of items for the left lane, one for the right
def belt(at, way, left, right=None):
    s = lambda v: frozenset([v] if isinstance(v, str) else v); return Lane(at, way, (s(left), s(right if right is not None else left)))
@dataclass(frozen=True)
class Interface:
    name: str; lanes: tuple
    @property
    def width(self): return max(l.at for l in self.lanes)
    def seen(self, role):
        """The lanes as a module with this role has them: [(offset, way, items)], left to right looking out."""
        if role != 'socket': return [(l.at, l.way, l.items) for l in self.lanes]
        return sorted(((self.width - l.at, 'in' if l.way == 'out' else 'out', l.items) for l in self.lanes), key=lambda q: q[0])
    @property
    def own_mate(self): return sorted(self.seen('plug'), key=lambda q: q[0]) == self.seen('socket')
    def mates(self, a, b): return self.own_mate or {a, b} == {'plug', 'socket'}

@dataclass(frozen=True)
class Edge:
    face: Interface; role: str; at: tuple; side: int           # `at`: the cell of the leftmost lane, looking out
    def cells(self):
        """[(cell, way, items)], left to right looking out."""
        dx, dy = STEP[(self.side + 1) % 4]; return [((self.at[0] + o * dx, self.at[1] + o * dy), w, i) for o, w, i in self.face.seen(self.role)]
    def moved(self, k, dx, dy): x, y = rot(k, self.at); return Edge(self.face, self.role, (x + dx, y + dy), (self.side + k) % 4)
def rot(k, c):
    x, y = c
    for _ in range(k % 4): x, y = -y, x
    return x, y
def ahead(c, h): return c[0] + STEP[h][0], c[1] + STEP[h][1]

@dataclass
class Module:
    """Belts on cells: {cell: (kind, heading)}, kind 'belt', 'in' / 'out' (an underground's ends) or 'split' (one
    half of a splitter; `pair` gives the other half)."""
    name: str; cells: dict = field(default_factory=dict); pair: dict = field(default_factory=dict); edges: dict = field(default_factory=dict)
    def put(self, c, kind, h):
        if c in self.cells: raise MateError(f'{self.name}: two pieces on {c}')
        self.cells[c] = (kind, h)
    def path(self, cells, end, hide=()):
        """Belts along `cells`, the last heading `end`. `hide`: (first, last) cells an underground goes between."""
        ends = dict([(a, 'in') for a, _ in hide] + [(b, 'out') for _, b in hide]); skip = False
        for i, c in enumerate(cells):
            h = end if i + 1 == len(cells) else next(d for d in range(4) if ahead(c, d) == cells[i + 1])
            k = ends.get(c); skip = skip and k != 'out'
            if not skip and c not in self.pair: self.put(c, k or 'belt', h)
            if k == 'in': skip = True
    def splitter(self, a, b, h):
        self.put(a, 'split', h); self.put(b, 'split', h); self.pair[a], self.pair[b] = b, a
    def edge(self, name, face, role, at, side): self.edges[name] = Edge(face, role, at, side)
    def _map(self, f, hf, name, kinds={}):
        m = Module(name); m.cells = {f(c): (kinds.get(k, k), hf(h)) for c, (k, h) in self.cells.items()}; m.pair = {f(a): f(b) for a, b in self.pair.items()}; return m
    def moved(self, k, dx, dy):
        m = self._map(lambda c: (rot(k, c)[0] + dx, rot(k, c)[1] + dy), lambda h: (h + k) % 4, self.name)
        m.edges = {n: e.moved(k, dx, dy) for n, e in self.edges.items()}; return m
    @property
    def box(self): xs, ys = zip(*self.cells); return min(xs), min(ys), max(xs), max(ys)
    # ---- what flows where
    def links(self):
        """{cell: [(cell it feeds, 'ahead' or 'side')]}: how the game joins these pieces."""
        feeds = collections.defaultdict(list); into = collections.defaultdict(list)
        for c, (k, h) in self.cells.items():
            if k == 'in':
                d = c
                for _ in range(5):
                    d = ahead(d, h); q = self.cells.get(d)
                    if q and q[0] in ('in', 'out') and q[1] == h: break
                else: raise MateError(f'{self.name}: the underground at {c} has no exit within reach')
                if q[0] != 'out': raise MateError(f'{self.name}: the underground at {c} meets another entrance at {d}')
                into[d].append((c, 'back')); continue
            d = ahead(c, h); q = self.cells.get(d)
            if not q or q[1] == (h + 2) % 4: continue
            if q[1] == h:
                if q[0] != 'out': into[d].append((c, 'back'))
            elif q[0] in ('belt',): into[d].append((c, 'left' if (h - q[1]) % 4 == 1 else 'right'))
            elif q[0] in ('in', 'out'): raise MateError(f'{self.name}: {c} runs into the side of an underground at {d}')
        return into
    def flow(self, given):
        """Items by lane on every cell, from {cell fed across an edge: (heading, (left, right))}."""
        into = self.links(); on = {c: [set(), set()] for c in self.cells}
        for c, (h, lanes) in given.items():
            q = self.cells[c][1]; into[c].append((None, 'back' if q == h else 'left' if (h - q) % 4 == 1 else 'right'))
        moved = True
        while moved:
            moved = False
            for c in self.cells:
                src = into.get(c, []); alone = len(src) == 1
                for a, how in src:
                    l = given[c][1] if a is None else on[a]
                    if how != 'back' and not alone: l = (l[0] | l[1], set()) if how == 'left' else (set(), l[0] | l[1])
                    for i in (0, 1):
                        for d in (c, self.pair[c]) if c in self.pair else (c,):
                            if not l[i] <= on[d][i]: on[d][i] |= l[i]; moved = True
        return on
    def check(self):
        """Hold the module to every interface it declares. Raises, naming the edge, the lane and what is wrong."""
        given = {}; outs = []; x0, y0, x1, y1 = self.box
        for n, e in self.edges.items():
            cs = e.cells(); o = STEP[e.side]
            for i, (c, way, items) in enumerate(cs):
                who = f'{self.name}.{n} is no {e.face.name} {"" if e.face.own_mate else e.role}: lane {i + 1} from the left at {c}'
                if c not in self.cells: raise MateError(f'{who} has no belt')
                if (c[0] + o[0], c[1] + o[1]) in self.cells: raise MateError(f'{who} is not on the module\'s edge')
                k, h = self.cells[c]
                if way == 'out' and h != e.side: raise MateError(f'{who} should flow out')
                if way == 'in' and h == e.side: raise MateError(f'{who} should flow in')
                if way == 'in': given[c] = ((e.side + 2) % 4, items)
                else: outs.append((c, items, who))
            mine = {c for c, *_ in cs}; dx, dy = STEP[(e.side + 1) % 4]
            for q in range(-1, e.face.width + 2):
                c = (e.at[0] + q * dx, e.at[1] + q * dy)
                if c in self.cells and c not in mine and self.cells[c][1] == e.side and (c[0] + o[0], c[1] + o[1]) not in self.cells: raise MateError(f'{self.name}.{n}: a belt at {c} leaves beside the {e.face.name} edge and is no part of it')
        on = self.flow(given)
        for c, items, who in outs:
            if tuple(map(frozenset, on[c])) != items: raise MateError(f'{who} carries {" | ".join("+".join(sorted(x)) or "nothing" for x in on[c])}, the interface says {" | ".join("+".join(sorted(x)) for x in items)}')
        return self

class Net:
    """Modules placed edge to edge. Edges that end up facing each other join; the rest stay open, and are listed."""
    def __init__(self): self.mods = {}; self.made = {}; self.used = {}
    def add(self, name, mod, k=0, dx=0, dy=0):
        m = mod.moved(k, dx, dy)
        for o, q in self.mods.items():
            c = next(iter(m.cells.keys() & q.cells.keys()), None)
            if c: raise MateError(f'{name} and {o} both stand on {c}')
        self.mods[name] = m; self.made[name] = (mod, k, dx, dy); return self
    def edge(self, ref): m, e = ref.split('.'); return self.mods[m].edges[e]
    def mate(self, at, name, mod, edge):
        A, b = self.edge(at), mod.edges[edge]
        if A.face != b.face: raise MateError(f'{at} is a {A.face.name} edge, {name}.{edge} a {b.face.name} edge')
        if not A.face.mates(A.role, b.role): raise MateError(f'{at} and {name}.{edge} are both a {A.face.name} {A.role}')
        k = (A.side + 2 - b.side) % 4; r = b.moved(k, 0, 0); dx, dy = STEP[(A.side + 1) % 4]; o = STEP[A.side]; w = A.face.width
        t = (A.at[0] + w * dx + o[0], A.at[1] + w * dy + o[1])    # their leftmost lane faces our rightmost
        return self.add(name, mod, k, t[0] - r.at[0], t[1] - r.at[1])
    def kisses(self):
        by = {}; K = []; open_ = []
        for m, M in self.mods.items():
            for n, e in M.edges.items(): by[(e.at, e.side)] = f'{m}.{n}'
        done = set()
        for (at, side), r in by.items():
            e = self.edge(r); dx, dy = STEP[(side + 1) % 4]; o = STEP[side]; w = e.face.width
            q = by.get(((at[0] + w * dx + o[0], at[1] + w * dy + o[1]), (side + 2) % 4))
            if q and self.edge(q).face == e.face and e.face.mates(e.role, self.edge(q).role):
                if q not in done: K.append((r, q))
                done.add(r)
            else: open_.append(r)
        return K, open_
