"""parts.png: the joints and the side roads the walls are made of."""
import re, junctions, lifted, geometry
from wall import *
from draw import HUES
NO = NEAR + FAR + ALONG
def cell(m, title, text, s=3.8, w=None, stops=(), colour=True):
    """One module or a small net's track, blocks in colours of their own, signals as they stand."""
    P = {k: geometry.line(p) for k, p in m.pieces.items()}; xs = [x for l in P.values() for x, _ in l]; ys = [y for l in P.values() for _, y in l]; x0, y0 = min(xs) - 4, min(ys) - 4; W, H = max(xs) + 4 - x0, max(ys) + 4 - y0
    f = lambda x, y: f'{(x-x0)*s:.1f},{(y-y0)*s:.1f}'; o = [f'<div class="c"><h2>{title}</h2><p style="width:{max(W*s, 172):.0f}px">{text}</p><svg xmlns="http://www.w3.org/2000/svg" width="{W*s:.0f}" height="{H*s:.0f}">']
    if colour:
        Y = junctions.yard(m); B = Y.blocks(m.inner); n = {}
        for b in B.values(): n[b] = n.get(b, 0) + 1
        hue = {b: HUES[i % len(HUES)] for i, b in enumerate(sorted(n, key=lambda b: (-n[b], b)))}
    for x, y, h, *_ in m.supports: c = f(x, y).split(','); o.append(f'<rect x="{float(c[0])-1.4*s:.1f}" y="{float(c[1])-1.4*s:.1f}" width="{2.8*s:.1f}" height="{2.8*s:.1f}" fill="#d5dae0" stroke="#9aa3ad"/>')
    up = lambda k: k[0].startswith('elevated-') or k[0] == 'rail-ramp'
    for k in sorted(P, key=up):
        c = hue[B[k]] if colour else (wall_colour(m, k))
        if up(k): o.append(f'<polyline points="{" ".join(f(*q) for q in P[k])}" fill="none" stroke="#1b1f24" stroke-width="{2.6*s if k[0] == "rail-ramp" else 1.9*s:.1f}"/>')
        o.append(f'<polyline points="{" ".join(f(*q) for q in P[k])}" fill="none" stroke="{c}" stroke-width="{.95*s:.1f}"/>')
    if colour:
        ends = {}; [ends.update({js[0]: 'chain', js[-1]: 'rail'}) for js in Y.routes.values()]
        at = [(signal_at(j, ends)[:2], k) for j, k in ends.items()] + [(p[:2], 'inner') for p in m.inner.values()]
    else: at = [(m.stand(j)[:2], k) for j, k in m.signals.items()]
    for (x, y), k in at: c = f(x, y).split(','); o.append(f'<circle cx="{c[0]}" cy="{c[1]}" r="{.75*s:.1f}" fill="{dict(rail="#17924f", chain="#1f6fe0", inner="#1b1f24")[k]}" stroke="#fff" stroke-width=".8"/>')
    for x, y in stops: c = f(x, y).split(','); o.append(f'<rect x="{float(c[0])-1.1*s:.1f}" y="{float(c[1])-1.1*s:.1f}" width="{2.2*s:.1f}" height="{2.2*s:.1f}" fill="#c0392b"/>')
    return ''.join(o) + '</svg></div>'
def wall_colour(T, k): return '#c98a1b' if T.net.mods[T.owner[k]].wait else '#6b7480'
def road_of(items, turns=NO, high=108):
    """A side road between two bits of highway, as the wall lays it."""
    N = wall([0, high], [Vert(0, 0, 1, [items]), Vert(-90, 0, 1), Vert(90, 0, 1)], turns=turns); T = N.finish()
    keep = {k: p for k, p in T.pieces.items() if -40 < p.x < 44 and T.owner[k][:3] not in ('v1_', 'v2_')}; T.pieces = keep; js = {q[:2] for p in keep.values() for q in (p.a, p.b)}
    T.signals = {j: k for j, k in T.signals.items() if j[:2] in js}; T.supports = []; return T, [s.pos for _, s in T.stops]
if __name__ == '__main__':
    J = lambda pl, t=NO, e='WE': junctions.signalled(joint_raw(pl, e, t)); S1, X = ((0, 'S'),), lambda d: ((0, 'S'), (d, 'N'))
    n = lambda m: (lambda Y: f'{len(Y.together(m.inner))} of {len(Y.pairs)} pairs of routes at once, {len(m.inner)} signals inside')(junctions.yard(m))
    a = J(S1); b = J(S1, NEAR + ALONG); c = J(X(0)); d = J(X(8)); e = junctions.signalled(lifted.lifted_raw())
    row1 = [cell(a, 'T, every turn', n(a)), cell(b, 'T, near turns only', n(b)), cell(c, 'Two side roads in line', n(c) + '. The two highway tracks block each other'), cell(d, 'The same two, 8 tiles apart', n(d) + '. They do not')]
    row2 = [cell(e, 'T with the near track lifted over the far turns', n(e) + '. 82 tiles wide, 2 ramps, 2 supports')]
    R = []
    for t, x, it in (('One station', 'The train may leave either way', [('in', 'A')]), ('Twin', 'Two stations of one kind', [('twin', 'A', 'B', 32, 26, 4)]), ('One station, open', 'A free track beside it, on which a train passing through may wait', [('twin', 'A', '', 32, 26, 4)]),
                     ('Twin, open', 'The free track lies between the two', [('wait3', 'A', 'B', 32, 26, (-1e9, 1e9), (-1e9, 1e9))]), ('Twin, open both ways', 'One free track down, one up', [('four', 'A', 'B', 20, 26, (-1e9, 1e9), (-1e9, 1e9))]),
                     ('Two bays', 'Dead ends across a road that stays free', [('bay', 'A', 38, 'W'), ('bay', 'B', 66, 'E')])):
        T, st = road_of(it); R.append(cell(T, t, x, 2.05, stops=st, colour=False))
    css = 'body{margin:0;padding:18px;background:#fff;color:#1b1f24;font:14px/1.4 sans-serif;width:1164px}.r{display:flex;gap:12px;align-items:flex-end;margin-bottom:20px}h1{font-size:21px;margin:0 0 4px}h2{font-size:16px;margin:0}p{margin:2px 0 6px}b.d{display:inline-block;width:10px;height:10px;border-radius:9px;margin:0 5px 0 12px}'
    key = '<p>Joints: each colour is one block. <b class="d" style="background:#1b1f24"></b>chain signal inside<b class="d" style="background:#1f6fe0"></b>chain signal at a way in<b class="d" style="background:#17924f"></b>rail signal at a way out</p>'
    key2 = '<p>Side roads between two highways. <b style="color:#c98a1b">Gold</b>: a train may wait here. <b style="color:#6b7480">Grey</b>: it may not. Green: rail signal. Blue: chain signal. Red: train stop.</p>'
    open('parts.html', 'w').write(f'<meta charset="utf-8"><style>{css}</style><h1>Where a side road meets a highway</h1>{key}<div class="r">{"".join(row1 + row2)}</div><h1>What stands on a side road</h1>{key2}<div class="r">{"".join(R)}</div>')
