"""Question 1 on twelve stations: the same places, and different track in the trunk and different places to wait."""
import bench, autosignal, parts, draw, sys
def items(S, xs=(69, 95, 121, 263, 289, 315), y0=142, w=2):
    """Six places on the trunk, a station north and south of each; for `w` = 1 the south branch starts 4 tiles nearer."""
    g = lambda r, c: next(s for s in S.sites if s.id[1:] == f'{r}_{c}').id; up, dn = y0 - 12, y0 + (18 if w == 2 else 14)
    N = lambda r, c: (g(r, c), (up - (94 if r == 0 else 96)) // 2); Z = lambda r, c: (g(r, c), ((194 if r == 2 else 192) - dn) // 2)
    P = [(N(0, 0), Z(1, 0)), (N(0, 1), Z(2, 0)), (N(1, 1), Z(2, 1)), (N(0, 2), Z(1, 2)), (N(0, 3), Z(2, 2)), (N(1, 3), Z(2, 3))]
    return [(x, a, b) for x, (a, b) in zip(xs, P)]
def make(S, widths=(2,) * 6, gaps=(2,) * 5, xs=(69, 95, 121, 263, 289, 315), **kw):
    m = parts.Rails(); parts.spine(m, items(S, xs, w=min(widths)), list(widths), list(gaps), y=143); return autosignal.compile(m, **kw)
one = lambda g: dict(widths=(1,) * 6, gaps=g)
wide = (43, 95, 147, 237, 289, 341)
ARMS = {'two tracks, zone in the middle': {}, 'two tracks, no zone': dict(nozone=lambda x, y, h: True), 'one track, no zone': one((1,) * 5),
        'one track, a zone in the middle': one((1, 1, 2, 1, 1)), 'two tracks, spread out': dict(xs=wide), 'two tracks, spread out, zone in the middle': dict(xs=wide, nozone=lambda x, y, h: not 160 < x < 224),
        'two tracks, spread out, no zone': dict(xs=wide, nozone=lambda x, y, h: True),
        'one track, spread out, zone in the middle': dict(xs=wide, **one((1, 1, 2, 1, 1))), 'one track, spread out, a zone in every gap': dict(xs=(17, 95, 173, 251, 329, 407), **one((2,) * 5))}
if __name__ == '__main__':
    S = bench.scene(12); pick = sys.argv[1:]; H = []
    for n, kw in ARMS.items():
        T = make(S, **kw); f = autosignal.verify(T); print(n, f, bench.cost(T), [(z[0], z[1], z[2]) for z in T.net.zones], flush=True)
        try: bench.check(S, T)
        except ValueError as e: print('   ', e)
        H.append(draw.svg(T, n, 2.4))
    open('look.html', 'w').write('<body style="margin:0;background:#fff">' + ''.join(H) + '</body>')
