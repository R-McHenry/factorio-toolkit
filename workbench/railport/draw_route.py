import random
from t_route_game import field
from fk.rail.route import *; from fk.rail.track import *
def case(seed):
    r = random.Random(seed); pair = seed % 2 == 1; B, keep = field(r, 45)
    h = r.choice((0, 4, 8, 12)); gx, gy = 2 * r.randint(25, 50), -2 * r.randint(20, 55); sx, sy = SPOT[h % 8]; b = Joint(gx + sx, gy + sy, h)
    B = {c for c in B if not keep(*c) and not (abs(c[0] - b.x) <= 12 and abs(c[1] - b.y) <= 12)}
    a = Joint(1, 0, 0); of = lambda j: turn(-4, 0, j.h // 4); two = lambda j: (j, Joint(j.x + of(j)[0], j.y + of(j)[1], j.h))
    return B, route(two(a) if pair else a, two(b) if pair else b, frozenset(B))
def svg(seed, title, s=4.6):
    B, R = case(seed); xs = [j.x for t in R.tracks for j in t]; ys = [j.y for t in R.tracks for j in t]; x0, x1, y0, y1 = min(xs) - 14, max(xs) + 14, min(ys) - 12, max(ys) + 8
    o = [f'<rect x="{(x-x0)*s:.1f}" y="{(y-y0)*s+40:.1f}" width="{s+.3}" height="{s+.3}" fill="#c9ced6"/>' for x, y in B if x0 <= x < x1 and y0 <= y < y1]
    for t, c in zip(R.tracks, ('#2f6fb0', '#d0743a')):
        for j, k in zip(t, t[1:]):
            import math
            A = lambda h: (math.sin(h * math.pi / 8), -math.cos(h * math.pi / 8)); d = math.hypot(k.x - j.x, k.y - j.y) / 2.2; u, v = A(j.h), A(k.h)
            P = [((x - x0) * s, (y - y0) * s + 40) for x, y in ((j.x, j.y), (j.x + u[0]*d*.6, j.y + u[1]*d*.6), (k.x - v[0]*d*.6, k.y - v[1]*d*.6), (k.x, k.y))]
            o.append('<path d="M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f" fill="none" stroke="%s" stroke-width="5"/>' % (*P[0], *P[1], *P[2], *P[3], c))
        for e, f in ((t[0], '#1b1f24'), (t[-1], '#1b1f24')): o.append(f'<circle cx="{(e.x-x0)*s:.1f}" cy="{(e.y-y0)*s+40:.1f}" r="6" fill="{f}"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{(x1-x0)*s:.0f}" height="{(y1-y0)*s+44:.0f}" style="vertical-align:top;margin-right:28px" font-family="sans-serif" fill="#1b1f24"><text x="4" y="22" font-size="18" font-weight="600">{title}</text>' + ''.join(o) + '</svg>'
open('/home/user/work/routes.html', 'w').write('<body style="margin:16px;background:#fff;width:max-content">' + svg(2, 'One track, routed round walls (grey)') + svg(3, 'A pair, routed together') + '</body>')
