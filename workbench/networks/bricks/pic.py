"""Pictures of whole networks: blocks, lakes, tracks, signals, stations."""
import geometry
A, B, HOLD, PASS = '#2f6fb5', '#c1622d', '#c98a1b', '#6b7480'
def picture(T, S=None, where=None, field=None, s=1.6, pad=8, left=0, title='', sub='', signals=True, dots=None):
    P = {k: geometry.line(p) for k, p in T.pieces.items()}; xs = [x for l in P.values() for x, _ in l]; ys = [y for l in P.values() for _, y in l]
    size = {b.id: b for b in field.blocks} if field else {}
    for i, (x, y) in (where or {}).items(): xs += [x, x + size[i].w]; ys += [y, y + size[i].h]
    if S and S.lakes: xs += [0, S.w]; ys += [0, S.h]
    x0, y0 = min(xs) - pad - left, min(ys) - pad; top = (26 if title else 0) + (20 if sub else 0); w, h = (max(xs) + pad - x0) * s, (max(ys) + pad - y0) * s + top
    X = lambda x: (x - x0) * s; Y = lambda y: (y - y0) * s + top; o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" style="background:#fff;display:block" font-family="sans-serif">']
    if title: o.append(f'<text x="{pad*s:.0f}" y="20" font-size="18" font-weight="600" fill="#1b1f24">{title}</text>')
    if sub: o.append(f'<text x="{pad*s:.0f}" y="40" font-size="14" fill="#4a525c">{sub}</text>')
    if S:
        for a, b, c, d in S.lakes: o.append(f'<rect x="{X(a):.1f}" y="{Y(b):.1f}" width="{(c-a)*s:.1f}" height="{(d-b)*s:.1f}" rx="6" fill="#d5e6f3"/>')
    for i, (x, y) in (where or {}).items():
        b = size[i]; c = A if b.kind == 'A' else B
        o.append(f'<rect x="{X(x):.1f}" y="{Y(y):.1f}" width="{b.w*s:.1f}" height="{b.h*s:.1f}" fill="{c}" fill-opacity="{.30 if b.weight > 1 else .13}" stroke="{c}"/><text x="{X(x+b.w/2):.1f}" y="{Y(y+b.h/2)+5:.1f}" font-size="14" text-anchor="middle" fill="{c}">{i}</text>')
    high = [k for k in P if k[0].startswith('elevated-') or k[0] == 'rail-ramp']
    for k, l in P.items():
        if k not in high: o.append(f'<polyline points="{" ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in l)}" fill="none" stroke="{HOLD if T.net.mods[T.owner[k]].wait else PASS}" stroke-width="{max(1.6, 1.3*s):.1f}"/>')
    for wd, col in ((max(3.6, 2.6 * s), '#1b1f24'), (max(1.6, 1.2 * s), '#e4e7ea')):
        for k in high: o.append(f'<polyline points="{" ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in P[k])}" fill="none" stroke="{col}" stroke-width="{wd:.1f}"{" stroke-dasharray=%s3 2%s" % (chr(34), chr(34)) if k[0] == "rail-ramp" and col != "#1b1f24" else ""}/>')
    if signals:
        for j, k in T.signals.items(): x, y, _ = T.stand(j); o.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{max(1.1, .8*s):.1f}" fill="{"#17924f" if k=="rail" else "#1f6fe0"}"/>')
    seen = {}
    for _, st in T.stops: seen.setdefault(st.name, []).append(st.pos)
    for n, ps in seen.items():
        c = A if n[0] == 'A' else B
        for x, y in ps: o.append(f'<rect x="{X(x)-1.1*s:.1f}" y="{Y(y)-1.1*s:.1f}" width="{2.2*s:.1f}" height="{2.2*s:.1f}" fill="{c}"/>')
        if not where:                                 # beside the stop, on the side where no other station stands
            west = any(m != n and 0 < min(p[0] for p in ps) - min(p[0] for p in q) < 14 and abs(q[0][1] - ps[0][1]) < 30 for m, q in seen.items()); x, y = (max if west else min)(ps)
            o.append(f'<text x="{X(x) + (3 if west else -3)*s:.1f}" y="{Y(y)+4:.1f}" font-size="12" text-anchor="{"start" if west else "end"}" fill="{c}">{n}</text>')
    return ''.join(o) + '</svg>'
def fit(T, wide, **kw):
    """The scale at which a network is `wide` pixels wide."""
    import re; w = float(re.search(r'width="(\d+)"', picture(T, s=1.0, **kw)).group(1)); return wide / w
KEY = f'<p style="font:14px/1.5 sans-serif;margin:10px 12px;color:#1b1f24"><b style="color:{HOLD}">Gold track</b>: a train may wait here. <b style="color:{PASS}">Grey track</b>: it may not. Green dot: rail signal. Blue dot: chain signal. Small squares: stops, <b style="color:{A}">A</b> and <b style="color:{B}">B</b>.</p>'
def save(name, *svgs, key=True): open(name + '.html', 'w').write('<meta charset="utf-8"><body style="margin:0;background:#fff;width:max-content">' + (KEY if key else '') + ''.join(svgs) + '</body>')
