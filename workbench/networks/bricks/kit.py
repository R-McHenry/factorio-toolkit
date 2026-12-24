"""railkit.kit: rail modules whose ports kiss.

A joint is a point where two rail pieces meet: (x, y) and the heading a train crosses it with (0..15,
sixteenths, 0 north, 4 east). A module is rail pieces plus ports. A port is one track (`single`, used both
ways) or a pair (`double`, one track each way, right-hand running). Two ports kiss when they face each other
on the same joints: nothing is laid between them.

A module says one thing about itself: `wait`, whether a train may come to rest inside it. The signal at a
kiss follows from the module being ENTERED: a rail signal into a module that may be waited in, a chain signal
into one that may not. No signal is ever written by hand.

Raised track: a joint on it has a fourth number, (x, y, heading, 1). The step `U` is a ramp, up from the ground or down to
it. Raised rails have the shapes of those on the ground, with `elevated-` before the name (measured: extract.lua holds
for both). `supports` are the joints that stand on a pillar.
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
UP = 'elevated-'; LEN |= {UP + n: L for n, L in LEN.items()} | {'rail-ramp': 16.0}
back = lambda j: (j[0], j[1], (j[2] + 8) % 16, *j[3:])               # a joint driven the other way
SPACING = 4                              # between the two tracks of a double port
SYMMETRIC = ('straight-rail', 'half-diagonal-rail', UP + 'straight-rail', UP + 'half-diagonal-rail')

def signal_at(j, signals):
    """Where the signal for joint `j` stands: right of the track. On two-way track the pair must stand exactly
    opposite each other, or the game reads each as one-way: the second takes the place facing the first."""
    x, y, h = j[:3]; b = (h + 8) % 16
    o = OPPOSITE[b] if h >= 8 and back(j) in signals else SIGNAL[h]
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
    def length(self): return LEN[self.name] * (1.414 if self.name.endswith('straight-rail') and self.a[2] % 4 else 1)
    def moved(self, k, dx, dy):
        x, y = turn(k, self.x, self.y); d = (self.d + 4 * k) % 16
        e = [(*(lambda q: (q[0] + dx, q[1] + dy))(turn(k, j[0], j[1])), (j[2] + 4 * k) % 16, *j[3:]) for j in (self.a, self.b)]
        return Piece(self.name, x + dx, y + dy, d % 8 if self.name in SYMMETRIC else d, *e)

def piece(joint, s):
    """The rail that step `s` lays from a joint, or a KeyError: ramps only stand in the four main directions."""
    x, y, h = joint[:3]; up = joint[3:]
    if s == 'U':
        if h % 4: raise KeyError((h, s))
        gx, gy = turn(h // 4, 0, -16); return Piece('rail-ramp', x + gx / 2, y + gy / 2, (h + 8 * len(up)) % 16, back(joint), (x + gx, y + gy, h, *(() if up else (1,))))
    n, px, py, d, gx, gy, gh = STEP[h, s]; return Piece((UP if up else '') + n, x + px, y + py, d, back(joint), (x + gx, y + gy, gh, *up))

@dataclass(frozen=True)
class Port:
    kind: str                            # 'single', 'double' or 'quad' (two tracks each way)
    h: int                               # the heading out of the module
    out: tuple                           # (x, y) of the track trains leave by
    inn: tuple                           # (x, y) of the track they come in by (the same for single)
    outs2: tuple = ()                    # further tracks out and in, from the middle outwards (`quad`: one more each)
    inns2: tuple = ()
    @property
    def outs(self): return (self.out,) + self.outs2
    @property
    def inns(self): return (self.inn,) + self.inns2
    def moved(self, k, dx, dy):
        f = lambda p: (turn(k, *p)[0] + dx, turn(k, *p)[1] + dy)
        return Port(self.kind, (self.h + 4 * k) % 16, f(self.out), f(self.inn), tuple(map(f, self.outs2)), tuple(map(f, self.inns2)))

@dataclass
class Stop:
    at: tuple                            # the joint a stopped train's front stands by, heading into the stop
    pos: tuple; d: int; name: str = ''; limit: int = 1

@dataclass
class Module:
    kind: str; wait: bool
    pieces: dict = field(default_factory=dict); ports: dict = field(default_factory=dict); stops: list = field(default_factory=list)
    inner: dict = field(default_factory=dict)      # chain signals inside: joint as driven -> (x, y, direction) of the signal
    supports: list = field(default_factory=list)   # raised joints that stand on a pillar
    way: int = None                                # bricks: a single track driven one way only: its heading. No signal is put for the other way, so the game keeps trains out
    go: list = field(default_factory=list)         # rail signals inside (bricks): joints as driven, on one-way track a train may wait on
    def run(self, joint, steps):
        """Lay pieces from a joint (x, y, heading): S straight, L / R an eighth of a quarter-turn each way, U a ramp."""
        for s in steps: p = piece(joint, s); self.pieces.setdefault(p.key, p); joint = p.b
        return joint
    def moved(self, k, dx, dy):
        m = Module(self.kind, self.wait); m.way = None if self.way is None else (self.way + 4 * k) % 16
        for p in self.pieces.values(): q = p.moved(k, dx, dy); m.pieces[q.key] = q
        m.ports = {n: p.moved(k, dx, dy) for n, p in self.ports.items()}
        f = lambda p: (turn(k, *p)[0] + dx, turn(k, *p)[1] + dy)
        m.stops = [Stop((*f(s.at[:2]), (s.at[2] + 4 * k) % 16), f(s.pos), (s.d + 4 * k) % 16, s.name, s.limit) for s in self.stops]
        m.inner = {(*f(j[:2]), (j[2] + 4 * k) % 16, *j[3:]): (*f(s[:2]), (s[2] + 4 * k) % 16) for j, s in self.inner.items()}
        m.go = [(*f(j[:2]), (j[2] + 4 * k) % 16, *j[3:]) for j in self.go]
        m.supports = [(*f(j[:2]), (j[2] + 4 * k) % 16, 1) for j in self.supports]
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

# ---- two tracks each way: `quad` ports, the tracks 4 apart, counted from the middle outwards ---------------
def quad(h, x, lanes_out, lanes_in): return Port('quad', h, (x, lanes_out[0]), (x, lanes_in[0]), ((x, lanes_out[1]),), ((x, lanes_in[1]),))
def straight4(n=14, wait=True):
    m = Module('straight4', wait)
    for y in (5, 9): m.run((0, y, 4), 'S' * n)
    for y in (1, -3): m.run((2 * n, y, 12), 'S' * n)
    m.ports = {'W': quad(12, 0, (1, -3), (5, 9)), 'E': quad(4, 2 * n, (5, 9), (1, -3))}; return m
def bend4(wait=False):
    """A quarter turn; the tracks stay side by side."""
    m = Module('bend4', wait); e = [m.run((0, y, 4), 'S' * i + 'RRRR' + 'S' * i) for y, i in ((9, 0), (5, 2), (1, 4), (-3, 6))]
    m.ports = {'W': quad(12, 0, (1, -3), (5, 9)), 'S': Port('quad', 8, e[1][:2], e[2][:2], (e[0][:2],), (e[3][:2],))}; return m
def split4(n=7):
    """One track each way (W) into two each way (E)."""
    m = Module('split4', False); pad = 'S' * (n - 7); m.run((0, 5, 4), 'S' * n); m.run((0, 5, 4), 'RSL' + pad); m.run((2 * n, 1, 12), 'S' * n); m.run((2 * n, -3, 12), pad + 'LSR')
    m.ports = {'W': Port('double', 12, (0, 1), (0, 5)), 'E': quad(4, 2 * n, (5, 9), (1, -3))}; return m
def lanes4(gap=1, lead=0):
    """Two tracks each way in which a train on its way from W to E may change to the other track: from the outer to the
    inner first, then from the inner to the outer. Same port on both ends, so it goes in anywhere on the road."""
    n = 14 + gap + 2 * lead; m = Module('lanes4', False)
    for y in (5, 9): m.run((0, y, 4), 'S' * n)
    for y in (1, -3): m.run((2 * n, y, 12), 'S' * n)
    m.run((2 * lead, 9, 4), 'LSR'); m.run((2 * (lead + 7 + gap), 5, 4), 'RSL')
    m.ports = {'W': quad(12, 0, (1, -3), (5, 9)), 'E': quad(4, 2 * n, (5, 9), (1, -3))}; return m

# ---- mating ----------------------------------------------------------------------------------------------
def faces(a, b): return (a.h + 8) % 16 == b.h and a.outs == b.inns and a.inns == b.outs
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
            for j in {*q.outs, *q.inns}: by[j].append((r, q))
        joined = set(); self.kisses = []
        for r, q in P:
            for r2, q2 in dict.fromkeys(x for j in (*q.outs, *q.inns) for x in by[j]):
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
            for j in a.outs:                                                         # leaving A: entering B
                if a.h not in {(M.way + 8) % 16 for M in (A, B) if M.way is not None}: signals[(*j, a.h)] = 'rail' if B.wait else 'chain'
            for j in b.outs:
                if b.h not in {(M.way + 8) % 16 for M in (A, B) if M.way is not None}: signals[(*j, b.h)] = 'rail' if A.wait else 'chain'
        place = {}
        for M in self.mods.values():
            for j, at in M.inner.items(): signals[j] = 'chain'; place[j] = at
            for j in M.go: signals[j] = 'rail'
        stops = [(f'{m}', s) for m, M in self.mods.items() for s in M.stops]
        return Track(pieces, owner, signals, stops, self, place, [j for M in self.mods.values() for j in M.supports])

@dataclass
class Track:
    pieces: dict; owner: dict; signals: dict; stops: list; net: Net
    place: dict = field(default_factory=dict)            # where the signals inside modules stand
    supports: list = field(default_factory=list)
    def stand(self, j): return self.place.get(j) or signal_at(j, self.signals)
