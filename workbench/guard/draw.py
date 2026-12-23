"""Draw tracks as SVG: each module's rails, signals (green rail, blue chain) and stops."""
import sys, geometry
from kit import signal_at
HOLD, PASS = '#c98a1b', '#5b6470'
def svg(T, title, s=3.2, pad=22):
    P = {k: geometry.line(p) for k, p in T.pieces.items()}; xs = [x for l in P.values() for x, _ in l]; ys = [y for l in P.values() for _, y in l]
    x0, y0 = min(xs) - pad, min(ys) - pad; w, h = max((max(xs) + pad - x0) * s, 11 * len(title)), (max(ys) + pad - y0) * s + 34
    f = lambda x, y: f'{(x-x0)*s:.1f},{(y-y0)*s+34:.1f}'; o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" style="background:#fff;display:block"><text x="14" y="24" font-family="sans-serif" font-size="17" font-weight="600" fill="#1b1f24">{title}</text>']
    for k, l in P.items(): o.append(f'<polyline points="{" ".join(f(*p) for p in l)}" fill="none" stroke="{HOLD if T.net.mods[T.owner[k]].wait else PASS}" stroke-width="4"/>')
    for a, _ in T.net.kisses:
        q = T.net.port(a); (x, y), (u, v) = q.out, q.inn; d = 3.2; n = (d, 0) if q.h % 8 == 0 else (0, d); lo, hi = sorted([(x, y), (u, v)])
        o.append(f'<line x1="{f(lo[0]-n[0],lo[1]-n[1]).split(",")[0]}" y1="{f(lo[0]-n[0],lo[1]-n[1]).split(",")[1]}" x2="{f(hi[0]+n[0],hi[1]+n[1]).split(",")[0]}" y2="{f(hi[0]+n[0],hi[1]+n[1]).split(",")[1]}" stroke="#b9bfc7" stroke-width="1.2" stroke-dasharray="3 2"/>')
    for j, k in T.signals.items(): x, y, _ = signal_at(j, T.signals); c = f(x, y).split(','); o.append(f'<circle cx="{c[0]}" cy="{c[1]}" r="3.4" fill="{"#17924f" if k=="rail" else "#1f6fe0"}"/>')
    for n, st in T.stops: c = f(*st.pos).split(','); o.append(f'<rect x="{float(c[0])-5}" y="{float(c[1])-5}" width="10" height="10" fill="#c0392b"/><text x="{float(c[0])+9}" y="{float(c[1])+5}" font-family="sans-serif" font-size="14" fill="#1b1f24">{n}</text>')
    return ''.join(o) + '</svg>'
WIRE = '#d62f2f'
def poles(a, b):
    """The medium poles that carry the wire from the signal at the mouth of a bay to its stop (as wire.py lays them)."""
    import math; n = math.ceil(math.dist(a, b) / 7.5); return [(a[0] + (b[0]-a[0])*i/n, a[1] + (b[1]-a[1])*i/n) for i in range(1, n)]
def guard(T, zoom='A0', s=4.6, z=15):
    """The network with the guard's wires on it, and one bay drawn large."""
    import wire; S = wire.bay_signals(T); L = {k: geometry.line(p) for k, p in T.pieces.items()}; xs = [x for l in L.values() for x, _ in l]; ys = [y for l in L.values() for _, y in l]
    x0, y0 = min(xs) - 12, min(ys) - 6; w = (max(xs) - x0 + 18) * s; top = 118; h1 = (max(ys) - y0 + 6) * s
    st = dict(T.stops); t = st[zoom]; bx, by = S[zoom][0] - 14, S[zoom][1] - 6.5; H = top + h1 + 60 + 40 * z
    txt = lambda x, y, v, size=17, c='#1b1f24', b=400, a='start': f'<text x="{x:.0f}" y="{y:.0f}" font-family="sans-serif" font-size="{size}" font-weight="{b}" fill="{c}" text-anchor="{a}">{v}</text>'
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{H:.0f}" style="background:#fff;display:block">',
         txt(28, 42, 'The guard: a station takes a booking only while its bay is empty', 26, b=700),
         txt(28, 72, 'One wire at each station (red), from the signal at the mouth of the bay to the train stop. No combinator, no power.', 18),
         txt(28, 98, 'Gold track: a train may wait here. Grey: it may not. Green dot: rail signal. Blue dot: chain signal. Red square: train stop.', 15, '#5b6470')]
    def draw(f, k, keep=lambda x, y: True, names=True):
        for q, l in L.items():
            if all(keep(*p) for p in l): o.append('<polyline points="' + ' '.join('%.1f,%.1f' % f(*p) for p in l) + f'" fill="none" stroke="{HOLD if T.net.mods[T.owner[q]].wait else PASS}" stroke-width="{k*1.05:.1f}"/>')
        for n, m in T.stops:
            if not keep(*m.pos): continue
            line = [S[n], *poles(S[n], m.pos), m.pos]
            o.append('<polyline points="' + ' '.join('%.1f,%.1f' % f(*p) for p in line) + f'" fill="none" stroke="{WIRE}" stroke-width="{max(2.6, k*.22):.1f}"/>')
            for p in line[1:-1]: u = f(*p); o.append(f'<circle cx="{u[0]:.1f}" cy="{u[1]:.1f}" r="{max(3, k*.3):.1f}" fill="#fff" stroke="{WIRE}" stroke-width="2"/>')
        for j, kind in T.signals.items():
            x, y, _ = signal_at(j, T.signals)
            if keep(x, y): u = f(x, y); o.append(f'<circle cx="{u[0]:.1f}" cy="{u[1]:.1f}" r="{max(4, k*.42):.1f}" fill="{"#17924f" if kind == "rail" else "#1f6fe0"}"/>')
        for n, m in T.stops:
            if keep(*m.pos):
                u = f(*m.pos); r = max(6.5, k * .9); o.append(f'<rect x="{u[0]-r:.1f}" y="{u[1]-r:.1f}" width="{2*r:.1f}" height="{2*r:.1f}" fill="#c0392b"/>')
                if names: right = m.pos[0] > m.at[0]; o.append(txt(u[0] + (14 if right else -14), u[1] + 6, n, 18, b=600, a='start' if right else 'end'))
    draw(lambda x, y: ((x - x0) * s, (y - y0) * s + top), s)
    y1 = top + h1 + 26; o.append(f'<line x1="28" y1="{y1:.0f}" x2="{w-28:.0f}" y2="{y1:.0f}" stroke="#d5d9de" stroke-width="1.5"/>')
    o.append(txt(28, y1 + 34, f'Station {zoom}, drawn larger', 20, b=700)); g = lambda x, y: ((x - bx) * z + 60, (y - by) * z + y1 + 30)
    draw(g, z, lambda x, y: bx + 6 < x < bx + 24 and by - 1 < y < by + 36, False)
    def note(p, lines, dy=0):
        u = g(*p); X = 60 + 24 * z; o.append(f'<line x1="{u[0]+10:.0f}" y1="{u[1]:.0f}" x2="{X-10:.0f}" y2="{u[1]+dy:.0f}" stroke="#8a929c" stroke-width="1.3"/>')
        for i, l in enumerate(lines): o.append(txt(X, u[1] + dy + 6 + 24 * i, l, 18, b=700 if i == 0 else 400))
    a, c = S[zoom], t.pos; ps = poles(a, c)
    note(a, ['Rail signal at the mouth of the bay', 'Set to read its state. It sends green = 1 only while the bay is empty,', 'and red = 1 or yellow = 1 while a train stands in it or is rolling in.'], -46)
    note(ps[1], ['One red circuit wire, on medium poles', 'The poles only hold the wire up; they need no electricity.'])
    note(c, ['Train stop', 'Set to take its train limit from the green signal:', 'limit 1 while the bay is empty, limit 0 while it is not.'], -10)
    return ''.join(o) + '</svg>'
if __name__ == '__main__':
    import nets
    if 'guard' in sys.argv: open('guard.html', 'w').write('<body style="margin:0;background:#fff">' + guard(nets.hybrid(3).finish()) + '</body>'); sys.exit()
    from t_blocks import grid, loop
    key = f'<p style="font:15px sans-serif;margin:14px;color:#1b1f24"><b style="color:{HOLD}">Gold track</b>: a train may wait here. <b style="color:{PASS}">Grey track</b>: it may not. Dashes: where two modules kiss. Green dot: rail signal. Blue dot: chain signal. Red: train stop.</p>'
    open('networks.html', 'w').write('<body style="margin:0;background:#fff">' + key + svg(nets.hybrid(3).finish(), 'Hybrid: two one-track trees joined by a two-track link') + svg(loop().finish(), 'Ring: four junctions on two-track road, a station off each', 2.6) + '</body>')
