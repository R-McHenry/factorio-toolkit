"""Draw tracks as SVG: each module's rails, signals (green rail, blue chain) and stops."""
import sys, geometry
HOLD, PASS = '#c98a1b', '#5b6470'
def svg(T, title, s=3.2, pad=22):
    P = {k: geometry.line(p) for k, p in T.pieces.items()}; xs = [x for l in P.values() for x, _ in l]; ys = [y for l in P.values() for _, y in l]
    x0, y0 = min(xs) - pad, min(ys) - pad; w, h = max((max(xs) + pad - x0) * s, 11 * len(title)), (max(ys) + pad - y0) * s + 34
    f = lambda x, y: f'{(x-x0)*s:.1f},{(y-y0)*s+34:.1f}'; o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" style="background:#fff;display:block"><text x="14" y="24" font-family="sans-serif" font-size="17" font-weight="600" fill="#1b1f24">{title}</text>']
    for k, l in P.items(): o.append(f'<polyline points="{" ".join(f(*p) for p in l)}" fill="none" stroke="{HOLD if T.net.mods[T.owner[k]].wait else PASS}" stroke-width="4"/>')
    for a, _ in T.net.kisses:
        q = T.net.port(a); (x, y), (u, v) = q.out, q.inn; d = 3.2; n = (d, 0) if q.h % 8 == 0 else (0, d); lo, hi = sorted([(x, y), (u, v)])
        o.append(f'<line x1="{f(lo[0]-n[0],lo[1]-n[1]).split(",")[0]}" y1="{f(lo[0]-n[0],lo[1]-n[1]).split(",")[1]}" x2="{f(hi[0]+n[0],hi[1]+n[1]).split(",")[0]}" y2="{f(hi[0]+n[0],hi[1]+n[1]).split(",")[1]}" stroke="#b9bfc7" stroke-width="1.2" stroke-dasharray="3 2"/>')
    for j, k in T.signals.items(): x, y, _ = T.stand(j); c = f(x, y).split(','); o.append(f'<circle cx="{c[0]}" cy="{c[1]}" r="3.4" fill="{"#17924f" if k=="rail" else "#1f6fe0"}"/>')
    for n, st in T.stops: c = f(*st.pos).split(','); o.append(f'<rect x="{float(c[0])-5}" y="{float(c[1])-5}" width="10" height="10" fill="#c0392b"/><text x="{float(c[0])+9}" y="{float(c[1])+5}" font-family="sans-serif" font-size="14" fill="#1b1f24">{n}</text>')
    return ''.join(o) + '</svg>'
if __name__ == '__main__':
    import nets; from t_blocks import grid, loop
    key = f'<p style="font:15px sans-serif;margin:14px;color:#1b1f24"><b style="color:{HOLD}">Gold track</b>: a train may wait here. <b style="color:{PASS}">Grey track</b>: it may not. Dashes: where two modules kiss. Green dot: rail signal. Blue dot: chain signal. Red: train stop.</p>'
    open('networks.html', 'w').write('<body style="margin:0;background:#fff">' + key + svg(nets.hybrid(3).finish(), 'Hybrid: two one-track trees joined by a two-track link') + svg(loop().finish(), 'Ring: four junctions on two-track road, a station off each', 2.6) + '</body>')

# ---- junctions with each block in a colour of its own ----------------------------------------------------
HUES = ['#d1495b', '#1f7a8c', '#e39b2d', '#5b8e3e', '#7d4fa8', '#2f5fd0', '#c65fa6', '#8a5a34', '#1fa08a', '#8c97a3', '#b3a019', '#e2703a']
def panel(m, title, lines, box, s=7.2):
    """One junction, `box` tiles on a side, with every block coloured; signals as the game has them stand."""
    from junctions import yard
    from kit import signal_at
    import collections
    Y = yard(m); B = Y.blocks(m.inner); P = {k: geometry.line(p) for k, p in m.pieces.items()}; size = collections.Counter(B.values()); w = box * s
    hue = {b: HUES[i % len(HUES)] for i, b in enumerate(sorted(size, key=lambda b: (-size[b], b)))} if len(size) > 1 else {b: '#5b6470' for b in size}
    f = lambda x, y: f'{(x - 1 + box / 2) * s:.1f},{(y - 1 + box / 2) * s:.1f}'
    o = [f'<div class="p"><h2>{title}</h2><p>{lines}</p><svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{w:.0f}">']
    low = [k for k in P if not k[0].startswith('elevated-') and k[0] != 'rail-ramp']; ramps = [k for k in P if k[0] == 'rail-ramp']; high = [k for k in P if k[0].startswith('elevated-')]
    for x, y, h, _ in m.supports: c = f(x, y).split(','); o.append(f'<rect x="{float(c[0])-1.4*s:.1f}" y="{float(c[1])-1.4*s:.1f}" width="{2.8*s:.1f}" height="{2.8*s:.1f}" transform="rotate({h*22.5:g} {c[0]} {c[1]})" fill="#d5dae0" stroke="#9aa3ad"/>')
    for ks, casing in ((low, 0), (ramps, 0), (high, 10)):             # ground, ramps as wedges, then raised track with a dark edge
        if casing: o += [f'<polyline points="{" ".join(f(*q) for q in P[k])}" fill="none" stroke="#1b1f24" stroke-width="{casing}"/>' for k in ks]
        for k in sorted(ks, key=lambda k: size[B[k]], reverse=True):
            if k[0] == 'rail-ramp':
                p = m.pieces[k]; lo, hi = (p.b, p.a) if len(p.a) == 4 else (p.a, p.b); d = ((hi[1] - lo[1]) / 16, (hi[0] - lo[0]) / 16); q = lambda e, r: f(e[0] + r * abs(d[0]), e[1] + r * abs(d[1]))
                o.append(f'<polygon points="{q(lo, .5)} {q(hi, 1.5)} {q(hi, -1.5)} {q(lo, -.5)}" fill="{hue[B[k]]}" stroke="#1b1f24" stroke-width="1.2"/>')
            else: o.append(f'<polyline points="{" ".join(f(*p) for p in P[k])}" fill="none" stroke="{hue[B[k]]}" stroke-width="5" stroke-linecap="butt"/>')
    ends = {js[0]: 'chain' for js in Y.routes.values()} | {js[-1]: 'rail' for js in Y.routes.values()}
    at = [(signal_at(j, {}), k, 0) for j, k in ends.items()] + [(p, 'chain', 1) for p in m.inner.values()]
    for (x, y, _), k, inn in at:
        c = f(x, y).split(','); o.append(f'<circle cx="{c[0]}" cy="{c[1]}" r="{4.6 if inn else 3.6}" fill="{"#17924f" if k == "rail" else "#1b1f24" if inn else "#7fa8ea"}" stroke="#fff" stroke-width="1.2"/>')
    return ''.join(o) + '</svg></div>'
def page(rows, out, title='Junctions cut into blocks: each colour is one block', more=''):
    css = 'body{margin:0;padding:22px;background:#fff;color:#1b1f24;font:15px/1.4 sans-serif;width:max-content}.r{display:flex;gap:34px;align-items:flex-start;margin-bottom:26px}h1{font-size:23px;margin:0 0 4px}h2{font-size:18px;margin:0}p{margin:2px 0 8px;white-space:pre-line}b.d{display:inline-block;width:11px;height:11px;border-radius:9px;margin:0 5px 0 14px}'
    key = '<b class="d" style="background:#1b1f24;margin-left:0"></b>chain signal inside<b class="d" style="background:#7fa8ea"></b>chain signal at the way in<b class="d" style="background:#17924f"></b>rail signal at the way out'
    open(out, 'w').write(f'<meta charset="utf-8"><style>{css}</style><h1>{title}</h1><p>{key}{more or "   (a grey junction is one block)"}</p>' + ''.join('<div class="r">' + ''.join(r) + '</div>' for r in rows))
