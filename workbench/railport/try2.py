"""The T as separate wrapped modules that touch: the junction, and a road turned to each side."""
from try1 import *
def mod(name, m, sig=()):
    L = export.pieces(m) + export.inner(m) + list(sig); b = cells(L); open(name + '.ent', 'w').write('\n'.join(L) + '\n')
    return f'module {name.capitalize()} box ({b[0]}, {b[1]}) ({b[2]}, {b[3]}) {{\n  l = Literal<file="{name}.ent"> @(0, 0)\n}}\n', b
if __name__ == '__main__':
    T = signalled(cross2('NES')); R = straight2(8); t, bt = mod('jct', T); r, br = mod('road', R)
    N = Net().add('c', T)
    for a in 'NES': N.mate(f'c.{a}', f'r{a}', R, 'W')
    rows = []
    for a in 'NES':                                                    # what turn and shift does the kit use?
        for k in range(4):
            q = R.moved(k, 0, 0); w = N.mods[f'r{a}'].ports['W']
            if q.ports['W'].h == w.h:
                dx, dy = w.out[0] - q.ports['W'].out[0], w.out[1] - q.ports['W'].out[1]
                sx, sy = ((0, 0), (-1, 0), (-1, -1), (0, -1))[k]        # the point (0, 0) is a corner of cell (0, 0): which one turns
                rows.append((a, k, int(dx) + sx, int(dy) + sy))
    print('box of the road', br, 'of the junction', bt); print('kit: side, quarter turns, shift of its point (0, 0):', rows)
    ks = '\n'.join(f'r{a.lower()} = Road @({dx + (-1 if k in (1, 2) else 0)}, {dy + (-1 if k in (2, 3) else 0)}, rot {k})' if False else f'r{a.lower()} = Road @({dx}, {dy}, rot {k})' for a, k, dx, dy in rows)
    open('parts.fk', 'w').write(t + r + 'box (-60, -60) (60, 60)\nc = Jct @(0, 0)\n' + ks + '\n')
    want = {f'{n} {int(x)},{int(y)} {export.D16[d]}' for M in N.mods.values() for (n, x, y, d) in M.pieces}
    want = {f'{n} {int(x)},{int(y)} {d % 8 if n in SYMMETRIC else d}' for M in N.mods.values() for (n, x, y, d) in M.pieces}
    open('want.txt', 'w').write('\n'.join(sorted(want)))
