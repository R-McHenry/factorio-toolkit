"""Rail families, on railkit's modules: the same `Family`, the same solver. Rails stand on a grid of two tiles."""
import os, sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'railkit'))
import kit
from param import *
def pose(m, n):
    p = m.ports[n]; q = p.out[0] + p.inn[0], p.out[1] + p.inn[1]; assert all(v == int(v) for v in q) and p.h % 4 == 0
    return (int(q[0]), int(q[1])), p.h // 4
def _bend(double, before, after, wait):
    m = kit.Module('bend', wait); b, a = 'S' * (before // 2), 'S' * (after // 2)
    if not double:
        x, y, h = m.run((0, 1, 4), b + 'RRRR' + a); m.single('W', 0, 1, 12); m.single('S', x, y, h); return m
    x, y, h = m.run((0, 5, 4), b + 'RRRR' + a); assert m.run((0, 1, 4), b + 'SSRRRRSS' + a) == (x + 4, y, h)
    m.ports = {'W': kit.Port('double', 12, (0, 1), (0, 5)), 'S': kit.Port('double', 8, (x, y), (x + 4, y))}; return m
def straight(double, wait):
    f = kit.straight2 if double else kit.straight1
    return Family('two-track straight' if double else 'one-track straight', {'length': Span(2, 2000, 2)}, lambda length: f(length // 2, wait), 'W', 'E', pose)
def bend(double, way, wait=False):
    e = ('W', 'S') if way == 'right' else ('S', 'W'); s = Span(0, 1000, 2)
    n = {'before': s, 'after': s} if way == 'right' else {'after': s, 'before': s}
    return Family(f'{"two" if double else "one"}-track {way} bend', n, lambda before, after: _bend(double, before, after, wait), *e, pose)
def families(double, wait=False): return [straight(double, wait), bend(double, 'right', wait), bend(double, 'left', wait)]
def join(net, a, b, wait=False, name=None):
    """Close the gap between two open rail ports with one module, sized to fit."""
    A, B = net.port(a), net.port(b)
    if A.kind != B.kind: raise ParamError(f'{a} is a {A.kind} port and {b} a {B.kind} one')
    m1, n1 = a.rsplit('.', 1); m2, n2 = b.rsplit('.', 1); f, z = bridge(families(A.kind == 'double', wait), pose(net.mods[m1], n1), pose(net.mods[m2], n2))
    net.mate(a, name or f'{m1}_{m2}', f(**z), f.near); return f.name, z
