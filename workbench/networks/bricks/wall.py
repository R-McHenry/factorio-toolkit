"""Bricks: highways (two one-way tracks, never broken) and verticals (one track, both ways) that carry the stations.

  joint(sides, turns)          where a vertical meets a highway. sides: some of 'WENS'; turns: some of
                               WS SE (near turns of a vertical below), ES SW (far: over the eastbound track),
                               EN NW (near, vertical above), WN NE (far), WE EW (the highway), NS SN (straight over)
  wall(H, V, ...)              a network from numbers: H the y of each highway, V the verticals
A vertical is a dict: x, top, end (the highways it runs between, by number), at (what stands on it, from the top down).
"""
import functools, collections, itertools
from kit import *
import junctions
W0, E0, N0, S0 = -12, 14, -14, 16                    # where a joint's ports lie; its middle is (1, 1)
NEAR, FAR, ALONG, OVER = ('WS', 'SE', 'EN', 'NW'), ('ES', 'SW', 'WN', 'NE'), ('WE', 'EW'), ('NS', 'SN')
ALL = NEAR + FAR + ALONG + OVER
def over(d):
    """Steps straight over the highway, from the side road below up to one above that stands `d` further east; None if there is no way."""
    a, b = 'RL' if d > 0 else 'LR'; n = abs(d)
    for mid in ([''] if n == 0 else [a + 'S' * k + b for k in range(6)] + [a * 2 + 'S' * k + b * 2 for k in range(8)]):
        m = Module('', False); x, y, h = m.run((1, S0, 0), mid)
        if x == 1 + d and y >= N0 and (y - N0) % 2 == 0: r = int(y - N0) // 2; return 'S' * (r // 2) + mid + 'S' * (r - r // 2)
def joint_raw(places=((0, 'S'),), ends='WE', turns=ALL):
    """Side roads that meet one highway close together, as one module. places: (x from the first, N above or S below).
    ends: whether the highway goes on to the W and to the E. Ports: W, E, and N0, S1, ... by number in `places`."""
    m = Module('joint', False); xs = [d for d, _ in places]; lo, hi = min(xs), max(xs)
    left = lo + (W0 if 'W' in ends else E0); right = hi + (E0 if 'E' in ends else W0)
    if right > left: m.run((left, 3, 4), 'S' * ((right - left) // 2)); m.run((right, -1, 12), 'S' * ((right - left) // 2))
    P = m.ports
    if 'W' in ends: P['W'] = Port('double', 12, (left, -1), (left, 3))
    if 'E' in ends: P['E'] = Port('double', 4, (right, 3), (right, -1))
    for i, (d, s) in enumerate(places):
        w, e = d + W0 >= left and (d > lo or 'W' in ends), d + E0 <= right and (d < hi or 'E' in ends); t = set(turns); x = d + 1
        if s == 'S':
            if w and 'WS' in t: m.run((d + W0, 3, 4), 'RRRR')
            if e and 'SE' in t: m.run((x, S0, 0), 'RRRR')
            if e and 'ES' in t: m.run((d + E0, -1, 12), 'LLLLSS')
            if w and 'SW' in t: m.run((x, S0, 0), 'SSLLLL')
            m.single(f'S{i}', x, S0, 8)
        else:
            if e and 'EN' in t: m.run((d + E0, -1, 12), 'RRRR')
            if w and 'NW' in t: m.run((x, N0, 8), 'RRRR')
            if w and 'WN' in t: m.run((d + W0, 3, 4), 'LLLLSS')
            if e and 'NE' in t: m.run((x, N0, 8), 'SSLLLL')
            m.single(f'N{i}', x, N0, 0)
        for d2, s2 in places:
            if s == 'S' and s2 == 'N' and 'NS' in t and over(d2 - d): m.run((x, S0, 0), over(d2 - d))
    return m
@functools.lru_cache(maxsize=None)
def joint(places, ends='WE', turns=ALL, inside=True):
    m = joint_raw(places, ends, turns); return junctions.signalled(m) if inside else m
# ---- what stands on a vertical: each module runs from (1, 0) down to (1, length) ---------------------------
def straight(n, wait=False):
    m = Module('straight1', wait); m.run((1, 0, 8), 'S' * n); m.single('N', 1, 0, 0); m.single('S', 1, 2 * n, 8); return m
def halts(x, y0, y1, name, lo=-1e9, hi=1e9):
    """Two stops of one name on a track from y0 (top) to y1, one for each way in: as soon as the whole train is clear of the
    end it came in by, but with the stop itself between lo and hi. None if that cannot be."""
    down = [y for y in range(y0 + 24, y1 - 1, 2) if lo <= y - 1 <= hi]; up = [y for y in range(y1 - 24, y0 + 1, -2) if lo <= y + 1 <= hi]
    if not down or not up: return None
    return [Stop((x, down[0], 8), (x - 2, down[0] - 1), 8, name), Stop((x, up[0], 0), (x + 2, up[0] + 1), 0, name)]
def inline(n, name, lo=-1e9, hi=1e9):
    """The station on the vertical itself."""
    m = straight(n, True); m.kind = 'inline'; m.stops = halts(1, 0, 2 * n, name, lo, hi)
    if not m.stops: raise KitError(f'{name}: no place for the stops')
    return m
def tee(side):
    """A bay to the side (E or W) of the vertical, joined both ways."""
    return tee1().moved(*((1, 2, 12) if side == 'W' else (3, 0, 14)))
FORK = {4: ('S', 14), 6: ('SS', 18)}                  # how far apart its two tracks end: the slant between the bends, and its length
def fork(down=True, gap=4):
    """One track into two side by side: A goes straight on, B lies `gap` to the west. down: the one track at the top."""
    d, n = FORK[gap]; m = Module('fork', False)
    if down: m.run((1, 0, 8), 'S' * (n // 2)); m.run((1, 0, 8), 'R' + d + 'L'); m.single('N', 1, 0, 0); m.single('A', 1, n, 8); m.single('B', 1 - gap, n, 8)
    else: m.run((1, n, 0), 'S' * (n // 2)); m.run((1, n, 0), 'L' + d + 'R'); m.single('S', 1, n, 8); m.single('A', 1, 0, 0); m.single('B', 1 - gap, 0, 0)
    return m
def fork3(down=True):
    """One track into three, 4 apart: A straight on, B to the west, C to the east."""
    m = Module('fork3', False); y, h, a, b = (0, 8, 'RSL', 'LSR') if down else (14, 0, 'LSR', 'RSL')
    for st in ('S' * 7, a, b): m.run((1, y, h), st)
    m.single(*(('N', 1, 0, 0) if down else ('S', 1, 14, 8)))
    for n, x in (('A', 1), ('B', -3), ('C', 5)): m.single(n, x, 14 - y, h)
    return m
def fork4(down=True):
    """One track into four, 4 apart, from the west: B a station, A down, C up, D a station."""
    m = Module('fork4', False); y, h, a, b = (0, 8, 'R', 'L') if down else (22, 0, 'L', 'R')
    for st in ('S' * 11, a + 'S' + b + 'S' * 4, b + 'S' + a + 'S' * 4, b + 'SSS' + a): m.run((1, y, h), st)
    m.single(*(('N', 1, 0, 0) if down else ('S', 1, 22, 8)))
    for n, x in (('A', 1), ('B', -3), ('C', 5), ('D', 9)): m.single(n, x, 22 - y, h)
    return m
def oneway(n, up):
    """A length of one-way track to wait on, between the forks: trains go down it, or up."""
    m = Module('oneway', True); m.run((1, 0, 8), 'S' * n); m.single('N', 1, 0, 0); m.single('S', 1, 2 * n, 8); m.way = 0 if up else 8; return m
def bend(d):
    """One track that shifts `d` to the east on its way down."""
    a, b = ('L', 'R') if d > 0 else ('R', 'L'); m = Module('bend', False); x, y, _ = m.run((1, 0, 8), a + 'S' * (abs(d) // 2 - 1) + b); assert x == 1 + d, (x, d)
    m.single('N', 1, 0, 0); m.single('S', x, y, 8); m.long = int(y); return m
# ---- the whole wall ----------------------------------------------------------------------------------------
@dataclass
class Vert:
    x: int; top: int; end: int                       # its place (even) and the highways it runs between
    at: list = field(default_factory=list)           # per course from the top: a list of items, see `course`
    turns: dict = field(default_factory=dict)        # highway number -> turns there, if not the wall's own
    jog: dict = field(default_factory=dict)          # highway number -> how far east of x it meets that highway (+-4, 6, 8)
    dead: str = ''                                   # 'S' or 'N': a dead end below or above highway `top`, with one station `at` = its id; for a site no through road can reach
    def meets(self, i): return self.x + self.jog.get(i, 0)
HOLD = 64                                            # the longest a station on the road itself may be: a leaving train never stands 45 tiles from its stop, where the bench would call it gone
DEAD = 26                                            # how long a dead end is
WAIT = 24                                            # the shortest road a train may wait on: it is 21 long
def stretch(g, seg):
    """Highway `g` tiles long between two joints. On each track the first signal after a joint stands WAIT tiles on, so that a train
    that stops there is clear of the joint; after that one every `seg` tiles, however short, only lets trains follow closer."""
    m = straight2(g // 2, wait=g >= WAIT); m.kind = 'road'
    for d in range(WAIT, g - 5, seg): m.go += [(d, 5, 4), (g - d, 1, 12)]
    return m
def road(net, name, x0, x1, Y, seg):
    if x1 < x0: raise KitError(f'{name}: joints {x0 - x1} tiles too near')
    if x1 > x0: net.add(name, stretch(x1 - x0, seg), 0, x0, Y - 2)
def course(net, name, x, y0, y1, items):
    """Fill a vertical between two joints, from y0 down to y1. Items: ('in', id) a station on the vertical, which takes all
    the room; ('bay', id, y, side) a dead-end bay with its mouth at y; ('twin', west, east, y, length, gap) two stations side by side"""
    if not items:
        if y1 > y0: net.add(f'{name}', straight((y1 - y0) // 2), 0, x, y0)
        return
    if items[0][0] == 'in': net.add(items[0][1], inline((y1 - y0) // 2, items[0][1], *(q - y0 for q in items[0][2:])), 0, x, y0); return
    y, k = y0, 0
    if items[0][0] == 'stand':                       # a station on the road itself, no longer than need be: a train that waits to leave stands within 45 tiles of its stop
        _, sid, lo, hi = items[0]; L = min(HOLD, y1 - y0); ok = [at for at in range(y0, y1 - L + 1, 2) if halts(1, at, at + L, sid, lo, hi)]
        if not ok: raise KitError(f'{sid}: no place for the stops')
        at = min(ok, key=lambda at: abs(at + L / 2 - (y0 + y1) / 2))
        for q, (a, b) in enumerate(((y0, at), (at + L, y1))):
            if b > a: net.add(f'{name}.{q}', straight((b - a) // 2), 0, x, a)
        net.add(sid, inline(L // 2, sid, lo - at, hi - at), 0, x, at); return
    def fill(to):
        nonlocal y, k
        if to < y: raise KitError(f'{name}: {y - to} tiles short at {to}')
        if to > y: net.add(f'{name}.{k}', straight((to - y) // 2), 0, x, y); k += 1
        y = to
    for it in items:
        if it[0] == 'bay':
            _, sid, at, side, *more = it; n = more[0] if more else 12
            fill(at - 14); t = f'{sid}.t'; net.add(t, tee(side), 0, x, at - 14)
            net.mate(f'{t}.S', sid, stub(sid, n), 'P'); y = at + 12
        if it[0] == 'twin':
            # two tracks side by side; each holds a station or, for None, is kept free for trains passing through
            _, west, east, at, L, gap, *lim = it; (lw, hw), (le, he) = lim or ((-1e9, 1e9),) * 2; t = f'{name}.{at}'; fill(at); n = FORK[gap][1]; q = at + n
            net.add(f'{t}a', fork(True, gap), 0, x, at).add(f'{t}z', fork(False, gap), 0, x, q + L)
            for sid, xs, lo, hi, w in ((west, x - gap, lw, hw, 'w'), (east, x, le, he, 'e')):
                if sid: net.add(sid, inline(L // 2, sid, lo - q, hi - q), 0, xs, q)
                else: net.add(t + w, straight(L // 2, sid == ''), 0, xs, q)          # None: only to pass; '': a train may also wait there
            y = q + L + n
        if it[0] in ('three', 'wait3'):              # wait3: a train may stand on the free track, whichever way it goes
            # a station on either side and a free track between them for trains that pass through
            _, west, east, at, L, *lim = it; t = f'{name}.{at}'; fill(at); q = at + 14
            net.add(f'{t}a', fork3(True), 0, x, at).add(f'{t}z', fork3(False), 0, x, q + L).add(t + 'p', straight(L // 2, it[0] == 'wait3'), 0, x, q)
            for sid, xs, (lo, hi) in ((west, x - 4, lim[0]), (east, x + 4, lim[1])): net.add(sid, inline(L // 2, sid, lo - q, hi - q), 0, xs, q)
            y = q + L + 14
        if it[0] == 'four':
            # a station on either side and between them two tracks for trains that pass through, one down and one up, where they may wait
            _, west, east, at, L, *lim = it; t = f'{name}.{at}'; fill(at); q = at + 22
            net.add(f'{t}a', fork4(True), 0, x, at).add(f'{t}z', fork4(False), 0, x, q + L).add(t + 'd', oneway(L // 2, False), 0, x, q).add(t + 'u', oneway(L // 2, True), 0, x + 4, q)
            for sid, xs, (lo, hi) in ((west, x - 4, lim[0]), (east, x + 8, lim[1])): net.add(sid, inline(L // 2, sid, lo - q, hi - q), 0, xs, q)
            y = q + L + 22
    fill(y1)
def wall(H, V, turns=ALL, seg=12, inside=True, lift=False):
    """H: the y of each highway (even), top first. V: `Vert`s. lift: raise the near track over the far turns (lifted.py) at every joint with room for it. -> Net"""
    lifts = {}; N = Net(); on = [collections.defaultdict(set) for _ in H]
    for v in V:
        if v.dead: on[v.top][v.x, v.dead] |= set(v.turns.get(v.top, turns)); N.add(v.at, stub(v.at, DEAD // 2), 1 if v.dead == 'S' else 3, v.x + 2 * (v.dead == 'S'), H[v.top] + (S0 if v.dead == 'S' else N0)); continue
        for i in range(v.top, v.end + 1):
            if i > v.top: on[i][v.meets(i), 'N'] |= set(v.turns.get(i, turns))
            if i < v.end: on[i][v.meets(i), 'S'] |= set(v.turns.get(i, turns))
    for i, Y in enumerate(H):
        row = []
        for x, s in sorted(on[i]):                           # side roads nearer than a joint is wide share one
            if row and x - row[-1][-1][0] < E0 - W0: row[-1].append((x, s))
            else: row.append([(x, s)])
        for k, g in enumerate(row):
            for (x, s), (x2, s2) in itertools.combinations(g, 2):
                if s == s2 and x2 - x < E0 - W0: raise KitError(f'h{i}: two side roads on one side {x2 - x} tiles apart')
            t = tuple(sorted(set().union(*(on[i][q] for q in g)))); g0 = g[0][0]
            if len(row) > 1 and k in (0, len(row) - 1): t = tuple(sorted({*t, *NEAR, *FAR}))      # where a highway ends both its tracks turn off
            if lift and len(g) == 1 and 0 < k < len(row) - 1 and g0 - row[k - 1][-1][0] >= 14 + 40 + WAIT + 28 * ((i, row[k - 1][-1][0]) in lifts) and row[k + 1][0][0] - g0 >= 42 + 12 + WAIT:
                import lifted; lifts[i, g0] = g[0][1]; N.add(f'j{i}_{g0}', lifted.joint(g[0][1]), 0, g0, Y); continue
            N.add(f'j{i}_{g0}', joint(tuple((x - g0, s) for x, s in g), ('W' if k else '') + ('E' if k < len(row) - 1 else ''), t, inside), 0, g0, Y)
        for k, (a, b) in enumerate(zip(row, row[1:])): road(N, f'h{i}_{k}', a[-1][0] + (42 if (i, a[-1][0]) in lifts else E0), b[0][0] + (-40 if (i, b[0][0]) in lifts else W0), Y, seg)
    for n, v in enumerate(V):
        for c, i in enumerate(range(v.top, v.end if not v.dead else v.top)):
            y0, y1 = H[i] + S0, H[i + 1] + N0; a, b = v.jog.get(i, 0), v.jog.get(i + 1, 0); y0 += 4 * ((i, v.meets(i)) in lifts); y1 -= 4 * ((i + 1, v.meets(i + 1)) in lifts)
            if a: m = bend(-a); N.add(f'v{n}_{c}a', m, 0, v.x + a, y0); y0 += m.long
            if b: m = bend(b); y1 -= m.long; N.add(f'v{n}_{c}b', m, 0, v.x, y1)
            course(N, f'v{n}_{c}', v.x, y0, y1, v.at[c] if c < len(v.at) else [])
    return N
