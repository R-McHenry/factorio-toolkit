"""railkit.kit: rail modules whose ports kiss.

A joint is a point where two rail pieces meet: (x, y) and the heading a train crosses it with (0..15,
sixteenths, 0 north, 4 east). A module is rail pieces plus ports. A port is one track (`single`, used both
ways) or a pair (`double`, one track each way, right-hand running). Two ports kiss when they face each other
on the same joints: nothing is laid between them.

A module says one thing about itself: `wait`, whether a train may come to rest inside it. The signal at a
kiss follows from the module being ENTERED: a rail signal into a module that may be waited in, a chain signal
into one that may not. No signal is ever written by hand.
"""
import os, collections
from dataclasses import dataclass, field
HERE = os.path.dirname(os.path.abspath(__file__))
STEP, SIGNAL, OPPOSITE = {}, {}, {}                    # measured in the game (extract.lua -> geom.txt)
for L in open(os.path.join(HERE, 'geom.txt')):
    w = L.split()
    if w and w[0] == 'EXT':
        p, g = [list(map(float, v.split(','))) for v in (w[4], w[5])]
        STEP[int(w[1]), {0: 'S', 1: 'R', 15: 'L'}[int(w[2])]] = (w[3], p[0], p[1], int(p[2]), g[0], g[1], int(g[2]))
    elif w and w[0] == 'END':
        o = list(map(float, w[4].split(','))); SIGNAL[int(w[1])] = (o[0], o[1], int(o[2]))
        o = list(map(float, w[6].split(','))); OPPOSITE[int(w[1])] = (o[0], o[1], int(o[2]))
LEN = {'straight-rail': 2.0, 'curved-rail-a': 5.13, 'curved-rail-b': 4.5, 'half-diagonal-rail': 4.47}
SPACING = 4                              # between the two tracks of a double port
SYMMETRIC = ('straight-rail', 'half-diagonal-rail')

def signal_at(j, signals):
    """Where the signal for joint `j` stands: right of the track. On two-way track the pair must stand exactly
    opposite each other, or the game reads each as one-way: the second takes the place facing the first."""
    x, y, h = j; b = (h + 8) % 16
    o = OPPOSITE[b] if h >= 8 and (x, y, b) in signals else SIGNAL[h]
    return x + o[0], y + o[1], o[2]

class KitError(Exception): pass

def turn(k, x, y):
    for _ in range(k % 4): x, y = -y, x
    return x, y

@dataclass(frozen=True)
class Piece:
    name: str; x: float; y: float; d: int
    a: tuple                             # its two ends: (x, y, heading OUT of the piece)
    b: tuple
    @property
    def key(self): return self.name, self.x, self.y, self.d
    @property
    def length(self): return LEN[self.name] * (1.414 if self.name == 'straight-rail' and self.a[2] % 4 else 1)
    def moved(self, k, dx, dy):
        x, y = turn(k, self.x, self.y); d = (self.d + 4 * k) % 16
        e = [(*(lambda q: (q[0] + dx, q[1] + dy))(turn(k, j[0], j[1])), (j[2] + 4 * k) % 16) for j in (self.a, self.b)]
        return Piece(self.name, x + dx, y + dy, d % 8 if self.name in SYMMETRIC else d, *e)

@dataclass(frozen=True)
class Port:
    kind: str                            # 'single' or 'double'
    h: int                               # the heading out of the module
    out: tuple                           # (x, y) of the track trains leave by
    inn: tuple                           # (x, y) of the track they come in by (the same for single)
    def moved(self, k, dx, dy):
        f = lambda p: (turn(k, *p)[0] + dx, turn(k, *p)[1] + dy)
        return Port(self.kind, (self.h + 4 * k) % 16, f(self.out), f(self.inn))

@dataclass
class Stop:
    at: tuple                            # the joint a stopped train's front stands by, heading into the stop
    pos: tuple; d: int; name: str = ''; limit: int = 1

@dataclass
class Module:
    kind: str; wait: bool
    pieces: dict = field(default_factory=dict); ports: dict = field(default_factory=dict); stops: list = field(default_factory=list)
    inner: dict = field(default_factory=dict)      # chain signals inside: joint as driven -> (x, y, direction) of the signal
    def run(self, joint, steps):
        """Lay pieces from a joint (x, y, heading): S straight, L / R an eighth of a quarter-turn each way."""
        x, y, h = joint
        for s in steps:
            n, px, py, d, gx, gy, gh = STEP[h, s]
            p = Piece(n, x + px, y + py, d, (x, y, (h + 8) % 16), (x + gx, y + gy, gh))
            self.pieces.setdefault(p.key, p); x, y, h = x + gx, y + gy, gh
        return x, y, h
    def moved(self, k, dx, dy):
        m = Module(self.kind, self.wait)
        for p in self.pieces.values(): q = p.moved(k, dx, dy); m.pieces[q.key] = q
        m.ports = {n: p.moved(k, dx, dy) for n, p in self.ports.items()}
        f = lambda p: (turn(k, *p)[0] + dx, turn(k, *p)[1] + dy)
        m.stops = [Stop((*f(s.at[:2]), (s.at[2] + 4 * k) % 16), f(s.pos), (s.d + 4 * k) % 16, s.name, s.limit) for s in self.stops]
        m.inner = {(*f(j[:2]), (j[2] + 4 * k) % 16): (*f(s[:2]), (s[2] + 4 * k) % 16) for j, s in self.inner.items()}
        return m
    def single(self, name, x, y, h): self.ports[name] = Port('single', h, (x, y), (x, y))

# ---- the library -----------------------------------------------------------------------------------------
def straight1(n=8, wait=False):
    """One track, both ways. A train must not wait on it, or it meets the next one head on."""
    m = Module('straight1', wait); m.run((0, 1, 4), 'S' * n); m.single('W', 0, 1, 12); m.single('E', 2 * n, 1, 4); return m
def straight2(n=14, wait=True):
    """Two tracks, one each way: the place a train may wait."""
    m = Module('straight2', wait); m.run((0, 5, 4), 'S' * n); m.run((2 * n, 1, 12), 'S' * n)
    m.ports = {'W': Port('double', 12, (0, 1), (0, 5)), 'E': Port('double', 4, (2 * n, 5), (2 * n, 1))}; return m
def bend1():
    m = Module('bend1', False); x, y, h = m.run((0, 1, 4), 'RRRR'); m.single('W', 0, 1, 12); m.single('S', x, y, h); return m
def bend2(wait=False):
    m = Module('bend2', wait); x, y, h = m.run((0, 5, 4), 'RRRR'); a = m.run((0, 1, 4), 'SSRRRRSS')
    assert a == (x + 4, y, h), (a, x, y)
    m.ports = {'W': Port('double', 12, (0, 1), (0, 5)), 'S': Port('double', 8, (x, y), (x + 4, y))}; return m
def tee1():
    """One-track junction: W and E in line, S to the side; every way joined."""
    m = Module('tee1', False); m.run((-12, 1, 4), 'S' * 13); m.run((1, 14, 0), 'LLLL'); m.run((1, 14, 0), 'RRRR')
    m.single('W', -12, 1, 12); m.single('E', 14, 1, 4); m.single('S', 1, 14, 8); return m
def split():
    """One track (W) into a pair (E)."""
    m = Module('split', False); m.run((0, 1, 4), 'S' * 7); assert m.run((0, 1, 4), 'RSL') == (14, 5, 4)
    m.single('W', 0, 1, 12); m.ports['E'] = Port('double', 4, (14, 5), (14, 1)); return m
def cross2(sides='NESW', turns=None):
    """Two-track junction of 3 or 4 sides. `turns`: the (from, to) pairs laid; default every one but U-turns.
    Leaving a turn out of the rails is how a turn is forbidden: the game picks its own paths."""
    m = Module('cross2', False); order = 'NESW'
    for i, frm in enumerate(order):
        if frm not in sides: continue
        for t, steps in ((2, 'S' * 15), (3, 'RRRR'), (1, 'SSLLLLSS')):   # across, right, left as driven
            to = order[(i + t) % 4]
            if to not in sides or (turns is not None and (frm, to) not in turns): continue
            q = Module('', False); q.run((3, 16, 0), steps)              # as driven in from the south
            k = (i - 2) % 4                                              # turned about the middle (1, 1)
            for p in q.pieces.values():
                r = p.moved(0, -1, -1).moved(k, 0, 0).moved(0, 1, 1); m.pieces[r.key] = r
        P = Port('double', 8, (-1, 16), (3, 16)).moved(0, -1, -1).moved((i - 2) % 4, 0, 0).moved(0, 1, 1); m.ports[frm] = P
    return m
def stub(name, n=14, limit=1):
    """A dead-end bay with a stop: a double-headed train comes in, and leaves the way it came."""
    m = Module('stub', True); m.run((0, 1, 4), 'S' * n); m.single('P', 0, 1, 12)
    m.stops = [Stop((2 * n, 1, 4), (2 * n - 1, 3), 4, name, limit)]; return m

# ---- mating ----------------------------------------------------------------------------------------------
def faces(a, b): return (a.h + 8) % 16 == b.h and a.out == b.inn and a.inn == b.out
class Net:
    """Modules placed by their ports. The first stands at the origin; `mate` puts the next against a port."""
    def __init__(self, train=21): self.mods, self.train, self.kisses, self.open = {}, train, [], []
    def add(self, name, mod, k=0, dx=0, dy=0): self.mods[name] = mod.moved(k, dx, dy); return self
    def mate(self, at, name, mod, port):
        """Put `mod` so that its `port` kisses port `at` ("module.port")."""
        A, b = self.port(at), mod.ports.get(port)
        if name in self.mods: raise KitError(f'{name} is placed already')
        if b is None: raise KitError(f'{mod.kind} has no port {port} (it has {", ".join(mod.ports)})')
        if A.kind != b.kind: raise KitError(f'{at} is a {A.kind} port and {name}.{port} a {b.kind} one: put a split between')
        k = ((A.h + 8 - b.h) % 16) // 4; r = b.moved(k, 0, 0)
        q = mod.moved(k, A.out[0] - r.inn[0], A.out[1] - r.inn[1])
        assert faces(A, q.ports[port]), (A, q.ports[port])
        self.mods[name] = q; return self
    def port(self, ref):
        m, p = ref.rsplit('.', 1); return self.mods[m].ports[p]
    def finish(self):
        """Join every pair of ports that face each other, named or not; refuse what overlaps; give the track."""
        P = [(f'{m}.{p}', q) for m, M in self.mods.items() for p, q in M.ports.items()]
        by = collections.defaultdict(list)
        for r, q in P:
            for j in {q.out, q.inn}: by[j].append((r, q))
        joined = set(); self.kisses = []
        for r, q in P:
            for r2, q2 in by[q.out]:
                if r2 <= r: continue
                if not faces(q, q2): raise KitError(f'{r} and {r2} touch but do not match: {q} against {q2}')
                self.kisses.append((r, r2)); joined |= {r, r2}
        self.open = [r for r, _ in P if r not in joined]
        owner, pieces = {}, {}
        for m, M in self.mods.items():
            for key, p in M.pieces.items():
                if key in owner: raise KitError(f'{m} and {owner[key]} lay the same rail at {key[1]:g},{key[2]:g}')
                owner[key] = m; pieces[key] = p
        import signals as measured
        for a, b in measured.overlaps(pieces):
            if owner[a] != owner[b]: raise KitError(f'{owner[a]} and {owner[b]} overlap near {a[1]:g},{a[2]:g}')
        signals = {}                                     # (x, y, heading crossed) -> 'rail' or 'chain'
        for r, r2 in self.kisses:
            a, b = self.port(r), self.port(r2); A, B = self.mods[r.rsplit('.', 1)[0]], self.mods[r2.rsplit('.', 1)[0]]
            signals[(*a.out, a.h)] = 'rail' if B.wait else 'chain'      # leaving A: entering B
            signals[(*b.out, b.h)] = 'rail' if A.wait else 'chain'
        place = {}
        for M in self.mods.values():
            for j, at in M.inner.items(): signals[j] = 'chain'; place[j] = at
        stops = [(f'{m}', s) for m, M in self.mods.items() for s in M.stops]
        return Track(pieces, owner, signals, stops, self, place)

@dataclass
class Track:
    pieces: dict; owner: dict; signals: dict; stops: list; net: Net
    place: dict = field(default_factory=dict)            # where the signals inside modules stand
    def stand(self, j): return self.place.get(j) or signal_at(j, self.signals)
