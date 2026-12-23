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
if __name__ == '__main__':
    import nets; from t_blocks import grid, loop
    key = f'<p style="font:15px sans-serif;margin:14px;color:#1b1f24"><b style="color:{HOLD}">Gold track</b>: a train may wait here. <b style="color:{PASS}">Grey track</b>: it may not. Dashes: where two modules kiss. Green dot: rail signal. Blue dot: chain signal. Red: train stop.</p>'
    open('networks.html', 'w').write('<body style="margin:0;background:#fff">' + key + svg(nets.hybrid(3).finish(), 'Hybrid: two one-track trees joined by a two-track link') + svg(loop().finish(), 'Ring: four junctions on two-track road, a station off each', 2.6) + '</body>')
