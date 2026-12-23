"""Belt families: any interface, any length. Used by the belt tests and by `join`."""
from library import *
from param import *
def pose(m, n):
    """A belt edge as a pose: the middle of its lanes, on the module's border, in half tiles."""
    e = m.edges[n]; o = STEP[e.side]; p = STEP[(e.side + 1) % 4]; w = e.face.width
    return (2 * e.at[0] + 1 + o[0] + w * p[0], 2 * e.at[1] + 1 + o[1] + w * p[1]), e.side
def _rows(F):
    """[(row, eastward?)] of a module entered from the west, in the interface's own order."""
    probe = Edge(F, '' if F.own_mate else 'socket', (0, F.width), W); return [(c[1], w == 'in') for c, w, _ in probe.cells()]
def _lay(F, name, line, end):
    """Every lane of F along a bent centre line. `line(row)`: the cells of the lane that enters on `row`."""
    m = Module(name); w = F.width; duo = F.own_mate
    for r, east in _rows(F):
        c = line(r)
        if east: m.path(c, end[1])
        else: m.path(c[::-1], W)
    m.edge('i', F, '' if duo else 'socket', (0, w), W); m.edge('o', F, '' if duo else 'plug', *end); return m.check()
def cells(*pts):
    """The cells of a line through corner points."""
    out = [pts[0]]
    for q in pts[1:]:
        while out[-1] != q: x, y = out[-1]; out.append((x + (q[0] > x) - (q[0] < x), y + (q[1] > y) - (q[1] < y)))
    return out
def straight_of(F):
    return Family(f'{F.name} straight', {'length': Span(1, 1000)}, lambda length: _lay(F, f'{F.name}_straight{length}', lambda r: cells((0, r), (length - 1, r)), ((length - 1, 0), E)), 'i', 'o', pose)
def bend_of(F, way):
    """A quarter turn with a leg before it and a leg after it."""
    w = F.width
    def build(before, after):
        if way == 'right': return _lay(F, f'{F.name}_right{before}_{after}', lambda r: cells((0, r), (before + w - r, r), (before + w - r, w + after)), ((before + w, w + after), S))
        return _lay(F, f'{F.name}_left{before}_{after}', lambda r: cells((0, r), (before + r, r), (before + r, -after)), ((before, -after), N))
    return Family(f'{F.name} {way} bend', {'before': Span(0, 500), 'after': Span(0, 500)}, build, 'i', 'o', pose)
def shift_of(F, way):
    """A sidestep: over by `by` tiles, and on the way again. The order of the lanes is kept."""
    w = F.width; s = 1 if way == 'right' else -1
    def build(by, after, before):
        def line(r): t = before + (w - r if way == 'right' else r); return cells((0, r), (t, r), (t, r + s * by), (before + w + after, r + s * by))
        return _lay(F, f'{F.name}_shift_{way}{by}_{before}_{after}', line, ((before + w + after, s * by), E))
    return Family(f'{F.name} {way} shift', {'by': Span(w + 1, 500), 'after': Span(1, 500), 'before': Span(0, 500)}, build, 'i', 'o', pose)
FAMILIES = {F.name: [straight_of(F)] + [g(F, w) for g in (bend_of, shift_of) for w in ('right', 'left')] for F in (BUS4, SCIENCE, SUSHI)}
def join(net, a, b, name=None):
    """Close the gap between two open edges with one module, sized to fit. `a` is where the flow comes from."""
    A, B = net.edge(a), net.edge(b)
    if A.face != B.face: raise MateError(f'{a} is a {A.face.name} edge, {b} a {B.face.name} edge')
    if not A.face.own_mate and (A.role, B.role) == ('socket', 'plug'): a, b, A, B = b, a, B, A
    if not A.face.mates(A.role, B.role): raise MateError(f'{a} and {b} are both a {A.face.name} {A.role}')
    m1, n1 = a.split('.'); m2, n2 = b.split('.')
    f, z = bridge(FAMILIES[A.face.name], pose(net.mods[m1], n1), pose(net.mods[m2], n2))
    name = name or f'{m1}_{m2}'; net.mate(a, name, f(**z), 'i')
    assert any({f'{name}.o', b} == set(k) for k in net.kisses()[0]), (f.name, z); return f.name, z
