"""Junctions with signals inside: `cross2` as it is, and four-way track made from numbers.

  signalled(module)                       the module with the fewest chain signals that reach its best score
  four(half, w, right, left, outer)       track for a junction of 3 or 4 sides, every way but U-turns
    half    from the middle to a port, in tiles (cross2: 15; the junction is 2 x half on a side)
    w       from the middle to each lane where the ways cross: 2 (as at the ports) or 4 (the lanes are spread by a
            10-tile bend at each end, `half` includes it)
    right, left   straight diagonal pieces in the middle of the turn; what is left over goes to its two legs
    outer   the right turn leaves before the lanes spread (w = 4 only)
"""
import heapq, collections, functools
from kit import *
from kit import quad
from signals import Yard, reach, back
LAYOUTS = {'38 wide': (19, 2, 2, 0), '46 wide': (23, 4, 4, 2, True), '54 wide': (27, 4, 6, 4, True)}    # found by search.py
LAYOUTS4 = {'2x38 wide': (19, 0, 0, 0, 0, False), '2x42 wide': (21, 0, 0, 0, 5, False), '2x62 wide': (31, 4, 4, 3, 5, True), '2xT 38 wide': (19, 0, 0, 0, 1, False, 'NES')}      # two tracks each way, by search4.py
def four(half=19, w=2, right=0, left=0, outer=False, sides='NESW'):
    m = Module('four', False); order = 'NESW'; ext = {2: 0, 4: 10}[w]; P = half - ext
    pre, post = ('', '') if w == 2 else ('RL', 'LR'); a = half - 2 - 13 if outer else P - w - 13; b = P + w - 13
    r, l = a / 2 - right, b / 2 - left
    if min(r, l, right, left) < 0 or a % 2 or b % 2: raise ValueError((half, w, right, left, outer))
    r, l = int(r), int(l); R = 'S' * r + 'RR' + 'S' * right + 'RR' + 'S' * r
    for i, frm in enumerate(order):
        if frm not in sides: continue
        for t, st in ((2, pre + 'S' * P + post), (3, R if outer else pre + R + post), (1, pre + 'S' * l + 'LL' + 'S' * left + 'LL' + 'S' * l + post)):
            to = order[(i + t) % 4]
            if to not in sides: continue
            q = Module('', False); x, y, _ = q.run((3, 1 + half, 0), st); k = (i - 2) % 4
            assert (x, y) == {2: (3, 1 - half), 3: (1 + half, 3), 1: (1 - half, -1)}[t], (x, y, t)
            for p in q.pieces.values(): z = p.moved(0, -1, -1).moved(k, 0, 0).moved(0, 1, 1); m.pieces[z.key] = z
        m.ports[frm] = Port('double', 8, (-1, 1 + half), (3, 1 + half)).moved(0, -1, -1).moved((i - 2) % 4, 0, 0).moved(0, 1, 1)
    return m
SPREAD = {0: '', 2: 'RL', 4: 'RSL', 6: 'RSSL', 8: 'RSSSL'}              # a bend that moves a track sideways by this much
def fourfour(half=27, a=0, b=0, right=0, left=0, outer=True, sides='NESW'):
    """A junction of 3 or 4 sides with two tracks each way on every side. Straight on from either track, right only from
    the outer one, left only from the inner one: no two trains side by side then cross before they are apart.
      a, b    how far the inner and the outer track are moved out from the middle where the ways cross
      right, left, outer   as for `four`"""
    m = Module('fourfour', False); order = 'NESW'; ln = lambda s: 2 + 4 * len(s) if s else 0
    A, B = SPREAD[a], SPREAD[b]; ext = max(ln(A), ln(B)); P = half - ext
    def lane(s): pad = 'S' * ((ext - ln(s)) // 2); return pad + s, s[::-1] + pad     # out from the middle, and back
    (pa, qa), (pb, qb) = lane(A), lane(B); u = half - 6 - 13 if outer else P - 6 - b - 13; v = P + 2 + a - 13; r, l = u / 2 - right, v / 2 - left
    if min(r, l, right, left) < 0 or u % 2 or v % 2 or b < a: raise ValueError((half, a, b, right, left, outer))
    r, l = int(r), int(l); R = 'S' * r + 'RR' + 'S' * right + 'RR' + 'S' * r; H = 1 + half
    ways = ((2, 3, pa + 'S' * P + qa, (3, 1 - half)), (2, 7, pb + 'S' * P + qb, (7, 1 - half)), (3, 7, R if outer else pb + R + qb, (H, 7)), (1, 3, pa + 'S' * l + 'LL' + 'S' * left + 'LL' + 'S' * l + qa, (1 - half, -1)))
    for i, frm in enumerate(order):
        if frm not in sides: continue
        for t, x0, st, end in ways:
            if order[(i + t) % 4] not in sides: continue
            q = Module('', False); x, y, _ = q.run((x0, H, 0), st); k = (i - 2) % 4; assert (x, y) == end, (x, y, end, st)
            for p in q.pieces.values(): z = p.moved(0, -1, -1).moved(k, 0, 0).moved(0, 1, 1); m.pieces[z.key] = z
        m.ports[frm] = Port('quad', 8, (-1, H), (3, H), ((-5, H),), ((7, H),)).moved(0, -1, -1).moved((i - 2) % 4, 0, 0).moved(0, 1, 1)
    return m
# two levels, no two routes cross: found by weave.py. Steps of half the routes (S, L, R, U a ramp, P a support here); the other half is these turned about
RAISED = {'106 raised': (53, {'SN': 'SSSSSSSSSLSRUSSSSSPSSSSSPRSLUSSSS', 'EW': 'SSSSUSSSSUSSSSSSSSSSSSSSSSSSSSSSSSSSSSS', 'SW': 'SSSSSSSSSLLSSSSSSSSSSSSLLSSSSSSSSS', 'ES': 'SSSSULLSSPSSSSSSPSLLUSSSS', 'SE': 'RRSSSSSSSSSSSSSSSSSSSRR', 'EN': 'RRSSSSSSSSSSSSSSSSSSSRR'}),
          '90 raised': (45, {'SN': 'RRRRRLSLLLLUSSSSSULLLLLRSRRRR', 'EW': 'SSSSSUSSSSUSRLSSSSSSSSLRS', 'SW': 'RLSSLSSSLSSSSLSLSSSLRS', 'ES': 'SSSSSULLSSPSSLLSUSSSS', 'SE': 'RRSSSSSSSSSSSSSSSRR', 'EN': 'RRSSSSSSSSSSSSSSSRR'})}
def entry(a, H): return {'S': (3, 1 + H, 0), 'E': (1 + H, -1, 12), 'N': (-1, 1 - H, 8), 'W': (1 - H, 3, 4)}[a]
def leave(a, H): return {'S': (-1, 1 + H, 8), 'E': (1 + H, 3, 4), 'N': (3, 1 - H, 0), 'W': (1 - H, -1, 12)}[a]
def laid(H, R):
    """A junction from the steps of its routes, {'SW': steps, ...}; a route left out is the one opposite, turned about."""
    turned = str.maketrans('NESW', 'SWNE'); R = {**{r.translate(turned): st for r, st in R.items()}, **R}
    m = Module('raised', False)
    for r, st in R.items():
        e = entry(r[0], H)
        for i, part in enumerate(st.split('P')):                      # P: a support stands under the joint reached
            if i and (*e[:2], e[2] % 8, 1) not in m.supports: m.supports.append((*e[:2], e[2] % 8, 1))
            e = m.run(e, part)
        assert e == leave(r[1], H), (r, e)
    for a in 'NESW': i, o = entry(a, H), leave(a, H); m.ports[a] = Port('double', o[2], o[:2], i[:2])
    return m
def routes(m):
    """{'NE': joints from port N's way in to port E's way out, ...}, the shortest way, over every pair of ports. With more
    tracks than one each way the track is named too, counted from the middle: 'S2E2'."""
    at = collections.defaultdict(list); R = {}
    for p in m.pieces.values(): at[back(p.a)].append((p.b, p.length)); at[back(p.b)].append((p.a, p.length))
    inns = [(a, i, (*x, (P.h + 8) % 16)) for a, P in m.ports.items() for i, x in enumerate(P.inns, 1)]
    outs = [(a, i, (*x, P.h)) for a, P in m.ports.items() for i, x in enumerate(P.outs, 1)]
    many = any(len(P.inns) > 1 for P in m.ports.values()); name = lambda a, i: f'{a}{i}' if many else a
    for a, i, s in inns:
        D = {s: 0.}; prev = {}; q = [(0., s)]
        while q:
            d, j = heapq.heappop(q)
            if d > D[j]: continue
            for e, L in at.get(j, ()):
                if d + L < D.get(e, 1e9): D[e] = d + L; prev[e] = j; heapq.heappush(q, (d + L, e))
        for b, i2, g in outs:
            js = [g]
            if b == a or g not in prev: continue
            while js[-1] != s: js.append(prev[js[-1]])
            R[name(a, i) + name(b, i2)] = js[::-1]
    return R
def yard(m):
    """The junction as `signals` sees it: the port joints carry the signals of the kisses."""
    R = routes(m); ends = {j for js in R.values() for j in (js[0], js[-1])}
    return Yard(m.pieces, R, {j: signal_at(j, {}) for j in ends}, m.supports)
def signalled(m, how='few'):
    """The module with chain signals inside. `few`: the fewest that reach the best score; `all`: as many more as fit."""
    Y = yard(m)
    cuts = set(reach(Y)[0])
    if how == 'all':
        for i in sorted(set(Y.places) - cuts, key=lambda i: (len(Y.rivals[i]), i)):
            if not Y.rivals[i] & cuts and Y.stand(cuts | {i}): cuts.add(i)
    m.inner = Y.stand(cuts); return m

# ---- networks to try a junction in -----------------------------------------------------------------------
def road_end(name, n=14):
    """Two-track road with a stop at the far end of the track that leaves the junction."""
    m = straight2(n); m.stops = [Stop((2 * n, 5, 4), (2 * n - 1, 7), 4, name, 999)]; return m
def field(m, n=14):
    """The junction (as `c`, not moved) with two lengths of road on every side, a stop named after the side at each end."""
    N = Net().add('c', m)
    for a in m.ports: N.mate(f'c.{a}', f'r{a}', straight2(n), 'W').mate(f'r{a}.E', f'e{a}', road_end(a, n), 'W')
    return N
def layouts():
    """{name: (sides, module maker)}: the junctions the tests go through."""
    L = {'T one block': lambda: cross2('NES'), 'T signalled': lambda: signalled(cross2('NES')),
         '4-way one block': lambda: cross2(), '4-way all that fit': lambda: signalled(cross2(), 'all')}
    for n, a in LAYOUTS4.items(): L[f'{n} one block'] = lambda a=a: fourfour(*a); L[f'{n} signalled'] = lambda a=a: signalled(fourfour(*a))
    for n, a in RAISED.items(): L[f'{n} one block'] = lambda a=a: laid(*a); L[f'{n} signalled'] = lambda a=a: signalled(laid(*a))
    for n, a in LAYOUTS.items(): L[f'{n} one block'] = lambda a=a: four(*a); L[f'{n} signalled'] = lambda a=a: signalled(four(*a))
    return L
def balloon():
    """The end of a road: a loop that turns a train round, so it comes back by the other track."""
    m = Module('balloon', True); half = 'RRSSLLLLLL'; assert m.run((0, 5, 4), half + 'S' + half[::-1]) == (0, 1, 12)
    m.ports['W'] = Port('double', 12, (0, 1), (0, 5)); return m
def circuit(m, k=4, n=14):
    """The junction with `k` lengths of road and a loop on every side. A train that leaves by one side comes back to the
    junction by that side; the stop, named after the side, is passed on the way out."""
    N = Net().add('c', m)
    for a in m.ports:
        for i in range(1, k + 1): N.mate(f'c.{a}' if i == 1 else f'{a}{i-1}.E', f'{a}{i}', straight2(n) if i < k else road_end(a, n), 'W')
        N.mate(f'{a}{k}.E', f'{a}0', balloon(), 'W')
    return N
# ---- two tracks each way ---------------------------------------------------------------------------------
def balloon4():
    """The end of a road with two tracks each way: two loops, one round the other."""
    m = Module('balloon4', True)
    for y, back_, half in ((5, 1, 'RRSSLLLLLL'), (9, -3, 'SRRSLLLLSLL')): assert m.run((0, y, 4), half + 'S' + half[::-1]) == (0, back_, 12)
    m.ports['W'] = quad(12, 0, (1, -3), (5, 9)); return m
def road_end4(names, n=14):
    """Two tracks each way, a stop at the far end of each track that leaves the junction (`names`: inner, outer)."""
    m = straight4(n); m.stops = [Stop((2 * n, y, 4), (2 * n - 1, y + 2), 4, nm, 999) for y, nm in zip((5, 9), names)]; return m
@functools.lru_cache
def change(): return signalled(lanes4())
def field4(m, n=14):
    """`field` for two tracks each way; the stops are named after side and track, as in `routes`."""
    N = Net().add('c', m)
    for a in m.ports: N.mate(f'c.{a}', f'r{a}', straight4(n), 'W').mate(f'r{a}.E', f'e{a}', road_end4((a + '1', a + '2'), n), 'W')
    return N
def circuit4(m, k=4, n=14, near=2, lanes=True):
    """`circuit` with two tracks each way: `near` lengths of road, the lane change, `k` lengths, a loop. A junction with one
    track each way gets the same roads, brought down to one track each way at its ports."""
    N = Net().add('c', m); one = all(P.kind == 'double' for P in m.ports.values())
    for a in m.ports:
        at = f'c.{a}'
        if one: N.mate(at, f'{a}s', signalled(split4()), 'W'); at = f'{a}s.E'
        elif lanes:
            for i in range(1, near + 1): N.mate(at, f'{a}q{i}', straight4(n), 'W'); at = f'{a}q{i}.E'
            N.mate(at, f'{a}l', lanes4() if lanes == 'block' else change(), 'E'); at = f'{a}l.W'
        for i in range(1, k + 1): N.mate(at, f'{a}{i}', straight4(n) if i < k else road_end4((a, a), n), 'W'); at = f'{a}{i}.E'
        N.mate(at, f'{a}0', balloon4(), 'W')
    return N
