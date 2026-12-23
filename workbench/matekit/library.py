"""The interfaces, and one library of connector modules that serves every bus, plus the sushi road."""
from mate import *
BUS4 = Interface('bus4', tuple(belt(i, 'out', it) for i, it in enumerate(('iron-plate', 'copper-plate', 'steel-plate', 'electronic-circuit'))))
SCIENCE = Interface('science', (belt(0, 'out', 'automation-science-pack', 'logistic-science-pack'), belt(1, 'out', 'chemical-science-pack', 'military-science-pack')))
MIX = ('iron-plate', 'copper-plate', 'iron-gear-wheel')
SUSHI = Interface('sushi', (belt(0, 'in', MIX), belt(1, 'out', MIX)))      # right-hand running, like the railway
def straight(F, length=6):
    n = len(F.lanes); m = Module(f'{F.name}_straight{length}')
    for i in range(n): m.path([(x, i) for x in range(length)], E)
    m.edge('i', F, 'socket', (0, n - 1), W); m.edge('o', F, 'plug', (length - 1, 0), E); return m.check()
def right(F):
    n = len(F.lanes); m = Module(f'{F.name}_right')
    for i in range(n): c = n - 1 - i; m.path([(x, i) for x in range(c + 1)] + [(c, y) for y in range(i + 1, n)], S)
    m.edge('i', F, 'socket', (0, n - 1), W); m.edge('o', F, 'plug', (n - 1, n - 1), S); return m.check()
def left(F):
    n = len(F.lanes); m = Module(f'{F.name}_left')
    for i in range(n): m.path([(x, i) for x in range(i + 1)] + [(i, y) for y in range(i - 1, -1, -1)], N)
    m.edge('i', F, 'socket', (0, n - 1), W); m.edge('o', F, 'plug', (0, 0), N); return m.check()
def _split(F):
    """Each belt halved by a splitter: one half goes on east, one leaves south, both in the interface's order."""
    n = len(F.lanes); m = Module(f'{F.name}_split'); X = [1 + 4 * (n - 1 - i) for i in range(n)]; wide = X[0] + 3; b0 = X[-1] + 1
    for i in range(n): m.splitter((X[i], i), (X[i], i + 1), E)
    for i in range(n):
        m.path([(x, i) for x in range(wide)], E, hide=[((X[j] - 1, i), (X[j] + 2, i)) for j in range(i)][::-1])
        b, t, r = X[i] + 1, b0 + n - 1 - i, n + n - 1 - i
        m.path([(b, y) for y in range(i + 1, r + 1)] + [(x, r) for x in range(b - 1, t - 1, -1)] + [(t, y) for y in range(r + 1, 2 * n + 1)], S)
    return m, wide, b0
def split(F):
    n = len(F.lanes); m, wide, b0 = _split(F)
    m.edge('i', F, 'socket', (0, n - 1), W); m.edge('o', F, 'plug', (wide - 1, 0), E); m.edge('side', F, 'plug', (b0 + n - 1, 2 * n), S); return m.check()
def merge(F):
    """The split run backwards and mirrored: a bus from the east and one from the north leave west as one."""
    n = len(F.lanes); s, wide, b0 = _split(F); into = s.links(); back = {}
    for c, (k, h) in s.cells.items():
        a = [p for p, _ in into.get(c, [])]
        back[c] = h if k != 'belt' or not a else next(d for d in range(4) if ahead(a[0], d) == c)
    m = Module(f'{F.name}_merge'); f = lambda c: (c[0], -c[1]); sw = {'in': 'out', 'out': 'in'}
    for c, (k, _) in s.cells.items():
        h = (back[c] + 2) % 4; m.cells[f(c)] = (sw.get(k, k), {N: S, S: N}.get(h, h))
    m.pair = {f(a): f(b) for a, b in s.pair.items()}
    m.edge('i', F, 'socket', (wide - 1, -(n - 1)), E); m.edge('o', F, 'plug', (0, 0), W); m.edge('side', F, 'socket', (b0, -2 * n), N); return m.check()
def road(length=6):
    m = Module(f'sushi_road{length}'); m.path([(x, 1) for x in range(length)], E); m.path([(x, 0) for x in range(length - 1, -1, -1)], W)
    m.edge('a', SUSHI, '', (0, 1), W); m.edge('b', SUSHI, '', (length - 1, 0), E); return m.check()
def road_turn():
    m = Module('sushi_turn')
    m.path([(0, 1)], S); m.path([(1, 1), (1, 0), (0, 0)], W); m.edge('a', SUSHI, '', (0, 1), W); m.edge('b', SUSHI, '', (1, 1), S); return m.check()
def road_end():
    """A dead end: what comes in goes back out."""
    m = Module('sushi_end'); m.path([(0, 1), (0, 0)], W); m.edge('a', SUSHI, '', (0, 1), W); return m.check()
def junction(sides='NESW'):
    """A roundabout of belts: a ring run anticlockwise; at each side a splitter lets half off, then a splitter lets
    the road on. Off comes before on, so nothing turns straight back."""
    m = Module('sushi_junction' + ('' if len(sides) == 4 else '_' + sides)); at = 'SENW'
    for q, s in enumerate(at):                                 # built for the south side, turned a quarter each time
        k = -q % 4; T = lambda c: (lambda p: (p[0] // 2, p[1] // 2))((rot(k, (2 * c[0] - 5, 2 * c[1] - 5))[0] + 5, rot(k, (2 * c[0] - 5, 2 * c[1] - 5))[1] + 5))
        H = lambda h: (h + k) % 4; on = s in sides
        m.put(T((0, 5)), 'belt', H(E)); m.put(T((2, 5)), 'belt', H(E)); m.put(T((3, 5)), 'belt', H(E))
        if on:
            m.splitter(T((1, 5)), T((1, 6)), H(E)); m.splitter(T((4, 5)), T((4, 6)), H(E))
            m.put(T((2, 6)), 'belt', H(S)); m.put(T((2, 7)), 'belt', H(S)); m.put(T((3, 7)), 'belt', H(N)); m.put(T((3, 6)), 'belt', H(E))
            m.edge(s.lower(), SUSHI, '', T((3, 7)), H(S))
        else: m.put(T((1, 5)), 'belt', H(E)); m.put(T((4, 5)), 'belt', H(E))
    return m.check()
