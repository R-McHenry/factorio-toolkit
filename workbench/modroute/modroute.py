"""A router whose steps are modules. It knows nothing of belts: a piece is a box with faces, read from the toolkit's own
elaboration of the source, and a route is a chain of pieces that stand face to face. The answer is ordinary `.fk` source.

    pieces = Pieces([('bus.fk', 'Straight', {'length': 1}, 'length'), ('bus.fk', 'Right', {}, None), ...])
    chain = route(pieces, start, goal, blocked)          two faces
    net = Net(pieces, ends, blocked).grow()              any number of ends, with junction pieces where roads meet
"""
import collections, heapq, itertools, math, os, re
from fk.api import elaborate
WAY = {'n': (0, -1), 'e': (1, 0), 's': (0, 1), 'w': (-1, 0)}; SIDES = 'nesw'
def turn(k, x, y):
    for _ in range(k % 4): x, y = -y, x
    return x, y
class At(collections.namedtuple('At', 'x y k')):
    """A place and a heading (0 north, 1 east ...): where a route stands between two pieces: its left-most lane's next cell."""
    def then(self, m): dx, dy = turn(self.k, m[0], m[1]); return At(self.x + dx, self.y + dy, (self.k + m[2]) % 4)
def faces_of(design, inst, node=None):
    """{face: (place a route stands on after leaving by it, place it stands on before coming in by it, lanes left to right)}"""
    F = collections.defaultdict(list)
    for p in design.ports.values():
        if p.instance == inst and '.' in p.name and p.edge is not None: F[p.name.split('.')[0]].append(p)
    out = {}
    for f, ps in F.items():
        E = [(p.edge.in_(node) if node else p.edge)._key() for p in ps]; s = E[0][2]; k = SIDES.index(s); cells = {}
        for e, p in zip(E, ps): cells.setdefault(e[:2], []).append(p)
        left = lambda c, h: turn(-h, *c)[0]                                  # how far right of the heading a cell is
        L = sorted(cells, key=lambda c: left(c, k)); sig = lambda c: tuple(sorted((p.lane or '', p.way, tuple(p.items)) for p in cells[c]))
        dx, dy = WAY[s]; i = L[-1]
        out[f] = At(L[0][0] + dx, L[0][1] + dy, k), At(i[0], i[1], (k + 2) % 4), tuple(sig(c) for c in L)
    return out
FLIP = {'in': 'out', 'out': 'in'}
def meets(a, b):
    """Whether what crosses going out by lanes `a` is what comes in by lanes `b` (both left to right as seen from inside)."""
    return a == tuple(tuple(sorted((l, FLIP[w], i) for l, w, i in lane)) for lane in reversed(b))
Piece = collections.namedtuple('Piece', 'file module params stretch box faces')
Move = collections.namedtuple('Move', 'piece fin fout dx dy dk cells cost')
class Pieces:
    def __init__(self, specs, folder='.', turn_cost=6, extra=None):
        self.folder = folder; self.list = []; src = ''.join(f'import {", ".join(sorted({s[1] for s in g}))} from "{f}"\n' for f, g in itertools.groupby(sorted(specs, key=lambda s: s[0]), key=lambda s: s[0]))
        src += f'box (-300, -300) ({600 * len(specs)}, 300)\n' + ''.join(f'p{i} = {m}{args(q)} @({600 * i}, 0)\n' for i, (f, m, q, s) in enumerate(specs))
        p = os.path.join(folder, '.pieces.fk'); open(p, 'w').write(src); d = elaborate(p)
        for i, (f, m, q, s) in enumerate(specs):
            b = d.instances[f'p{i}'].area._key()[0]
            self.list.append(Piece(f, m, dict(q), s, b, faces_of(d, f'p{i}')))
        self.moves = []
        for P in self.list:
            cells = [(x, y) for x in range(P.box[0], P.box[2] + 1) for y in range(P.box[1], P.box[3] + 1)]
            for a, b in itertools.permutations(P.faces, 2):
                i, o = P.faces[a][1], P.faces[b][0]; k = -i.k; rel = lambda x, y: turn(k, x - i.x, y - i.y)
                cost = len(cells) / len(P.faces[a][2]) + (turn_cost if (o.k - i.k) % 4 else 0) + (extra or {}).get(P.module, 0)
                self.moves.append(Move(P, a, b, *rel(o.x, o.y), (o.k - i.k) % 4, tuple(rel(*c) for c in cells), cost))
def args(q): return '<' + ', '.join(f'{k}={v}' for k, v in q.items()) + '>' if q else ''
class NoWay(Exception): pass
Step = collections.namedtuple('Step', 'piece params fin fout at cells')              # `at`: where the route stood before it
def search(pieces, at, lanes, goals, blocked, limit=300000, through=True):
    """The cheapest chain from a place (with the lanes that come out there) to one of `goals` {place: (key, lanes in)}."""
    moves = [m for m in pieces.moves if len(m.piece.faces) == 2]; near = list(goals)
    left = lambda s: min(abs(g.x - s.x) + abs(g.y - s.y) for g in near) if len(near) < 40 else 0
    seen = {at: 0}; prev = {}; heap = [(left(at), 0, at, lanes)]; looked = 0
    while heap:
        _, d, s, L = heapq.heappop(heap)
        if d > seen[s]: continue
        if s in goals and meets(L, goals[s][1]):
            chain = []; end = s
            while s != at: s, m, cs = prev[s]; chain.append(Step(m.piece, dict(m.piece.params), m.fin, m.fout, s, cs))
            return merge(chain[::-1]), goals[end][0], looked
        looked += 1
        if looked > limit: raise NoWay(f'nothing found in {limit} places')
        for m in moves:
            if not meets(L, m.piece.faces[m.fin][2]): continue
            t = s.then((m.dx, m.dy, m.dk)); c = d + m.cost
            if c >= seen.get(t, 1e18) or any((s.x + a, s.y + b) in blocked for a, b in (turn(s.k, *q) for q in m.cells)): continue
            mine = frozenset((s.x + a, s.y + b) for a, b in (turn(s.k, *q) for q in m.cells)); u = s; own = False
            while u != at:                                                       # a road does not run over itself
                u, v, cs = prev[u]
                if not mine.isdisjoint(cs): own = True; break
            if own: continue
            seen[t] = c; prev[t] = s, m, mine; heapq.heappush(heap, (c + left(t), c, t, m.piece.faces[m.fout][2]))
    raise NoWay(f'closed: {looked} places can be reached')
def merge(chain):
    """Runs of one stretchable piece become one piece."""
    out = []
    for s in chain:
        p = out[-1] if out else None
        if p and p.piece is s.piece and s.piece.stretch and p.fin == s.fin:
            q = dict(p.params); q[s.piece.stretch] += s.params[s.piece.stretch]; out[-1] = p._replace(params=q, cells=p.cells | s.cells)
        else: out.append(s)
    return out
def source(chain, start, goal, name='r'):
    """The chain as `.fk` lines, from a face written `inst.face` to another."""
    o = []; at = start
    for i, s in enumerate(chain): o.append(f'{name}{i} = {s.piece.module}{args(s.params)} @{at} by {s.fin}' + (f' to {goal} by {s.fout}' if i == len(chain) - 1 else '')); at = f'{name}{i}.{s.fout}'
    return '\n'.join(o) + '\n'
def open_face(design, inst, face): return faces_of(design, inst, design.root)[face]
