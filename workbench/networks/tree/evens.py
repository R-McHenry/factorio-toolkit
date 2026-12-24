"""Even scenes as trees: clusters of six on one track (three places, a bay each way), a trunk of two tracks between."""
import bench, autosignal, parts, tree, draw, sys, arms
from tree import Tree, comb, comb2, mouth, serve, left, junction
from junctions import signalled, four, fourfour, LAYOUTS, LAYOUTS4
from kit import cross2, back
def cluster(xs, w=1):
    if w == 'mix': return comb2(xs)
    if w == 'off': return comb(xs, 2, 6)                             # two tracks, opposite branches 6 tiles apart
    m, e = comb(xs, w); return (m, mouth(m, e)) if w == 1 else (m, e)
def arms12(m, g, n, xs, w=1):
    """A road of n rails from road end g, a cluster at its end."""
    c, e = cluster(xs, w); m.hang(c, e, m.grow(g, n))
def h6(gaps=(1, 1), w=1, xs=(93, 143, 195), y=96):
    m = Tree(); e = parts.spine(m, [(x, 'open', 'open') for x in xs], [w] * 3, list(gaps), y=y + (1 if w == 1 else -1)); m.open = list(e.values()); return m
def h12(w=1, xs=(13, 39, 65), road=44):
    """Two clusters, a road between: lying along y = 144, its middle at x = 192."""
    m = Tree(); g = (192, 147, 4); arms12(m, g, road // 2, xs, w); arms12(m, (192, 143, 12), road // 2, xs, w); return m
def h24(w=1, xs=(13, 39, 65), arm=13, T=lambda: cross2('NES')):
    """An H: two such pairs upright, a T in the middle of each, a road between."""
    m = Tree(); L = junction(m, T(), 143, 193); R = junction(m, T(), 431, 193, 2)
    for e in (L['N'], L['S'], R['N'], R['S']): arms12(m, e, arm + (e[2] == 0), xs, w)
    m.join(L['E'], R['W']); return m
def h48(w=1, xs=(13, 39, 65), T=lambda: cross2('NES')):
    """Four lying pairs of clusters with a T in the middle of each, two and two on an H with its bar along the middle."""
    m = Tree(); far = {}
    for x, k in ((193, 0), (577, 2)):
        J = junction(m, T(), x, 289, k)
        for y, q, side in ((145, 1, 'S'), (433, 3, 'N')):
            U = junction(m, T(), x, y, q); arms12(m, U['E'], 14, xs, w); arms12(m, U['W'], 15, xs, w); m.join(U[side], J['N' if side == 'S' else 'S'])
        far[x] = J['E' if k == 0 else 'W']
    m.join(far[193], far[577]); return m
def star24(w=1, xs=(13, 39, 65), arm=13):
    """The clusters of h24, each on a road of its own from one crossing in the middle (roads found by the router)."""
    m = Tree(); H = h24(w, xs, arm); C = junction(m, four(*LAYOUTS['46 wide']), 289, 193); m.walls = set()
    for x, y, up, a in ((143, 193, 1, 'N'), (431, 193, 1, 'E'), (143, 193, 0, 'W'), (431, 193, 0, 'S')):
        q = Tree(); J = junction(q, cross2('NES'), x, y, 0 if x == 143 else 2); g = J['N' if up else 'S']; c, e = cluster(xs, w); t = left(g); k = (g[2] + 8 - e[2]) // 4 % 4
        n = arm + (g[2] == 0); g = tuple(v for v in Tree().grow(g, n)); f = m.hang(c, e, g); m.join(C[a], f(e))
    return m
def h48fat(w=1, xs=(13, 39, 65), lanes=1, arms=(14, 15), plait=False):
    """h48 with four tracks in the bar of the big H, and `lanes` places on it where trains may change between the two on their side."""
    m = Tree(); far = {}
    for x, k in ((193, 0), (577, 2)):
        q = Tree(); e = (parts.plait_tee if plait else parts.fat_tee)(q); dx, dy = (x - 1, 288) if k == 0 else (x + 1, 290); f = m.add(q, k, dx, dy); J = {a if k == 0 else {'N': 'S', 'S': 'N', 'E': 'W'}[a]: f(j) for a, j in e.items()}
        for y, q, side in ((145, 1, 'S'), (433, 3, 'N')):
            U = junction(m, cross2('NES'), x, y, q); arms12(m, U['E'], arms[0], xs, w); arms12(m, U['W'], arms[1], xs, w); m.join(U[side], J['N' if side == 'S' else 'S'])
        far[x] = J['E' if k == 0 else 'W']
    a, b = far[193], far[577]; n = (b[0] - a[0]) // 2 - 15 * lanes
    if plait: n = (b[0] - a[0]) // 2 - 48; parts.plait(m, parts.swap(m, parts.plait(m, a, n // 2), True), n - n // 2); return m
    if lanes == 1: a = parts.change(m, parts.road4(m, a, n // 2)); parts.road4(m, a, n - n // 2)
    else: a = parts.road4(m, a, 16); a = parts.change(m, a); a = parts.road4(m, a, n - 32); a = parts.change(m, a); parts.road4(m, a, 16)
    return m
def h48wide(w=1, xs=(13, 39, 65), arms=(14, 15)):
    """h48 with four tracks in the whole big H: the bar and its four legs."""
    m = Tree(); far = {}
    def quad(a, b, two=False):                                       # four tracks from road end a to b, with one or two places to change
        n = int(abs(b[0] - a[0]) + abs(b[1] - a[1])) // 2 - 15 * (1 + two)
        if two: a = parts.change(m, parts.road4(m, a, 16)); a = parts.change(m, parts.road4(m, a, n - 32)); parts.road4(m, a, 16)
        else: parts.road4(m, parts.change(m, parts.road4(m, a, n // 2)), n - n // 2)
    for x, k in ((193, 0), (577, 2)):
        J = junction(m, fourfour(*LAYOUTS4['2xT 38 wide']), x, 289, k)
        for y, r, side in ((145, 1, 'S'), (433, 3, 'N')):
            q = Tree(); e = parts.fat_tee(q); f = m.add(q, r, x + 1 if r == 1 else x - 1, y - 1 if r == 1 else y + 1); E = {'ESWN'[('ESWN'.index(a) + r) % 4]: f(j) for a, j in e.items()}
            arms12(m, E['E'], arms[0], xs, w); arms12(m, E['W'], arms[1], xs, w); quad(E[side], J['N' if side == 'S' else 'S'])
        far[x] = J['E' if k == 0 else 'W']
    quad(far[193], far[577], True); return m
def h96(w=1, xs=(13, 39, 65), arm=13, plait=False):
    """Four of h24, a T in the bar of each, on a bigger H with four tracks in its bar."""
    m = Tree(); far = {}
    for x, k in ((289, 0), (865, 2)):
        q = Tree(); e = (parts.plait_tee if plait else parts.fat_tee)(q); dx, dy = (x - 1, 384) if k == 0 else (x + 1, 386); f = m.add(q, k, dx, dy); J = {a if k == 0 else {'N': 'S', 'S': 'N', 'E': 'W'}[a]: f(j) for a, j in e.items()}
        for y, r, side in ((193, 1, 'S'), (577, 3, 'N')):
            M = junction(m, cross2('NES'), x, y, r); L = junction(m, cross2('NES'), x - 146, y); R = junction(m, cross2('NES'), x + 142, y, 2)
            for e in (L['N'], L['S'], R['N'], R['S']): arms12(m, e, arm + (e[2] == 0), xs, w)
            m.join(L['E'], M['W']); m.join(R['W'], M['E']); m.join(M[side], J['N' if side == 'S' else 'S'])
        far[x] = J['E' if k == 0 else 'W']
    a, b = far[289], far[865]
    if plait: n = (b[0] - a[0]) // 2 - 48; parts.plait(m, parts.swap(m, parts.plait(m, a, n // 2), True), n - n // 2); return m
    n = (b[0] - a[0]) // 2 - 30; a = parts.road4(m, a, 16); a = parts.change(m, a); a = parts.road4(m, a, n - 32); a = parts.change(m, a); parts.road4(m, a, 16); return m
def line(ups, downs, places, y, ends=(), T=lambda: cross2('NES'), X=None, w=1):
    """A long trunk of two tracks along y with a cluster upright at each x of `ups` (north) and `downs` (south). places: how far the places of a cluster lie
    from the mouth of its one track. An x in both lists is a four-way junction, else a T; the outermost ones end the trunk."""
    X = X or (lambda: four(*LAYOUTS['46 wide'])); m = Tree(); xs = sorted({*ups, *downs}); last = None
    for i, x in enumerate(xs):
        two = x in ups and x in downs; end = i in (0, len(xs) - 1)
        if two and not end: J = junction(m, X(), x, y)
        elif two: J = junction(m, T(), x, y, 0 if i == 0 else 2)
        else: J = junction(m, T(), x, y, 3 if x in ups else 1)
        if last: m.join(last, J['W'])
        last = J.get('E')
        for side, on in (('N', ups), ('S', downs)):
            if x not in on: continue
            c, e = cluster(places, w); g = J[side]; n = arm_of(g, side, y, w); m.hang(c, e, m.grow(g, n))
    return m
def arm_of(g, side, y, w): return 13
STRICT = {'h48 wide off': tuple(p for p in range(24) if p % 3 != 2), 'h48 plait off': tuple(p for p in range(24) if p % 3 != 2), 'h48 fat off': tuple(p for p in range(24) if p % 3 != 2), 'h12 off': (0, 1, 3, 4), 'h24 off': (0, 1, 3, 4, 6, 7, 9, 10)}
SHAPES = {'h48 wide off': (48, lambda: h48wide('off', (13, 45, 77), (14, 15))), 'h48 wide': (48, lambda: h48wide(arms=(12, 13))), 'h48 plait': (48, lambda: h48fat(plait=True)), 'h48 plait off': (48, lambda: h48fat('off', (13, 45, 77), 2, (16, 17), True)), 'h96 plait': (96, lambda: h96(plait=True)), 'h96': (96, h96), 'star24': (24, star24), 'h48 fat off': (48, lambda: h48fat('off', (13, 45, 77), 2, (16, 17))), 'h12 off': (12, lambda: h12('off', (13, 45, 77), 48)), 'h24 off': (24, lambda: h24('off', (13, 45, 77), 16)), 'h48 fat': (48, h48fat), 'h48 fat, two lane changes': (48, lambda: h48fat(lanes=2)), 'line24': (24, lambda: line((97, 289, 481), (97, 289, 481), (13, 45), 193)), 'h12 mix': (12, lambda: h12('mix', road=58)), 'h24 mix': (24, lambda: h24('mix', arm=20)), 'h6': (6, h6), 'h6 zones': (6, lambda: h6((2, 2), xs=(65, 143, 221))), 'h6 two tracks': (6, lambda: h6((2, 2), 2)), 'h12': (12, h12), 'h12 two tracks': (12, lambda: h12(2, road=58)), 'h24': (24, h24), 'h24 two tracks': (24, lambda: h24(2, arm=20)), 'h48': (48, h48)}
def make(name, **kw): n, f = SHAPES[name]; S = bench.scene(n); return S, autosignal.compile(serve(f(), S, strict=STRICT.get(name, ())), **kw)
if __name__ == '__main__':
    H = []
    for n in sys.argv[1:] or SHAPES:
        S, T = make(n); print(n, autosignal.verify(T), bench.cost(T), [z[1:] for z in T.net.zones]); bench.check(S, T); H.append(draw.svg(T, n, 2))
    open('look.html', 'w').write('<body style="margin:0;background:#fff">' + ''.join(H) + '</body>')
