"""Which pieces cross each other between their ends (the game puts crossing rails in one block)."""
import math, collections
def line(p, n=6):
    (x0, y0, h0), (x1, y1, h1) = p.a[:3], p.b[:3]
    d = math.hypot(x1 - x0, y1 - y0); v = lambda h: (math.sin(h * math.pi / 8), -math.cos(h * math.pi / 8))
    (ax, ay), (bx, by) = v((h0 + 8) % 16), v(h1); out = []
    for i in range(n + 1):
        t = i / n; a, b, c, e = 2*t**3 - 3*t*t + 1, t**3 - 2*t*t + t, -2*t**3 + 3*t*t, t**3 - t*t
        out.append((a*x0 + b*d*ax + c*x1 + e*d*bx, a*y0 + b*d*ay + c*y1 + e*d*by))
    return out
def _cut(p, q, r, s, touch=False):
    """Whether two segments cross; `touch`: meeting at an end of either counts too."""
    c = lambda a, b, d: (b[0]-a[0])*(d[1]-a[1]) - (b[1]-a[1])*(d[0]-a[0])
    a, b, e, f = c(p, q, r), c(p, q, s), c(r, s, p), c(r, s, q)
    if touch and max(map(abs, (a, b, e, f))) > 1e-9: return a * b <= 1e-9 and e * f <= 1e-9
    return a * b < -1e-9 and e * f < -1e-9
def crossings(pieces):
    cell = collections.defaultdict(set); L = {k: line(p) for k, p in pieces.items()}
    for k, pts in L.items():
        for x, y in pts:
            for i in (-1, 0, 1):
                for j in (-1, 0, 1): cell[int(x // 4) + i, int(y // 4) + j].add(k)
    seen = set()
    for ks in cell.values():
        ks = sorted(ks)
        for i, a in enumerate(ks):
            for b in ks[i+1:]:
                if (a, b) in seen: continue
                seen.add((a, b)); A, B = L[a], L[b]; pa, pb = pieces[a], pieces[b]
                far = not {pa.a[:2], pa.b[:2]} & {pb.a[:2], pb.b[:2]}
                if any(_cut(A[m], A[m+1], B[n], B[n+1], far) for m in range(len(A)-1) for n in range(len(B)-1)): yield a, b
