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
from kit import Module, Port, Net, Stop, signal_at, cross2, straight2, split, stub
from signals import Yard, reach, back
LAYOUTS = {'38 wide': (19, 2, 2, 0), '46 wide': (23, 4, 4, 2, True), '54 wide': (27, 4, 6, 4, True)}    # found by search.py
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
def routes(m):
    """{'NE': joints from port N's way in to port E's way out, ...}, the shortest way, over every pair of ports."""
    at = collections.defaultdict(list); R = {}
    for p in m.pieces.values(): at[back(p.a)].append((p.b, p.length)); at[back(p.b)].append((p.a, p.length))
    for a, P in m.ports.items():
        s = (*P.inn, (P.h + 8) % 16); D = {s: 0.}; prev = {}; q = [(0., s)]
        while q:
            d, j = heapq.heappop(q)
            if d > D[j]: continue
            for e, L in at.get(j, ()):
                if d + L < D.get(e, 1e9): D[e] = d + L; prev[e] = j; heapq.heappush(q, (d + L, e))
        for b, Q in m.ports.items():
            js = [(*Q.out, Q.h)]
            if b == a or js[0] not in prev: continue
            while js[-1] != s: js.append(prev[js[-1]])
            R[a + b if len(a + b) == 2 else (a, b)] = js[::-1]
    return R
def yard(m):
    """The junction as `signals` sees it: the port joints carry the signals of the kisses."""
    R = routes(m); ends = {j for js in R.values() for j in (js[0], js[-1])}
    return Yard(m.pieces, R, {j: signal_at(j, {}) for j in ends})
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
