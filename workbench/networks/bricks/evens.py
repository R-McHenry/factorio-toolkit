"""Even scenes: walls of twins. Rows go in pairs into courses, so that each twin holds the stations above and below a line
between two rows; a row left over makes twins of neighbours in the row."""
import sys, bench, draw, json
from ways import ways
from plan import *
def show(T, name, s=2.0): open(name + '.html', 'w').write('<body style="margin:0">' + draw.svg(T, name, s) + '</body>')
def twins(S, H, xs, passing=(), last=None, **kw):
    """xs: x of the twin of each column. passing: per course the x of verticals without a station."""
    by = {(int(s.y // 96), int(s.x // 96)): s for s in S.sites}; rows = 1 + max(r for r, _ in by); cols = 1 + max(c for _, c in by); V = []; lim = lambda s: (s.y - R, s.y + R)
    for c in range(rows // 2):
        y0, y1 = H[c] + S0, H[c + 1] + N0; mid = 96 * (2 * c + 1)
        for k in range(cols):
            a, b = by[2 * c, k], by[2 * c + 1, k]; at = max(y0, min(mid - 14 - 24, y1 - 28 - 48)); L = min(48, y1 - at - 28)
            V.append(Vert(xs[k] if not isinstance(xs[0], (list, tuple)) else xs[c][k], c, c + 1, [[('twin', a.id, b.id, at, L, 4, lim(a), lim(b))]]))
    if rows % 2:
        c = rows // 2; y0, y1 = H[c] + S0, H[c + 1] + N0; at = max(y0, 96 * (rows - 1) - 20); L = min(26, y1 - at - 36)
        for k in range(0, cols, 2): a, b = by[rows - 1, k], by[rows - 1, k + 1]; V.append(Vert(last[k // 2], c, c + 1, [[('twin', a.id, b.id, at, L, 6)]]))
    V += [Vert(x, c, c + 1) for c, l in enumerate(passing) for x in l]
    return wall(H, V, **kw)
def diag(S, H=None, jog=0, ends=50, passing=(), open_=(), outer=None, fill=0, **kw):
    """Rows go in pairs into courses. A twin stands on every corner where four sites meet and takes two that lie corner to corner: they
    are of one kind, so no train ever goes from one to the other. What is left over at either end stands alone on its vertical."""
    by = {(int(s.y // 96), int(s.x // 96)): s for s in S.sites}; rows = 1 + max(r for r, _ in by); cols = 1 + max(c for _, c in by); V = []; lim = lambda s: (s.y - R, s.y + R)
    C = (rows + 1) // 2; H = H or [36] + [192 * c for c in range(1, C)] + [192 * (C - 1) + 156]
    if rows % 2: H = H[:-2] + [192 * (C - 1) - 38, 192 * (C - 1) + 44]
    for c in range(C):
        y0, y1 = H[c] + S0, H[c + 1] + N0; mid = 96 * (2 * c + 1); J = {c: jog} if c and jog else {}; g = 14 if J else 0; alone = []
        if 2 * c + 1 < rows:
            at = max(y0 + g, min(mid - 24 - 18, y1 - 36 - 48)); L = min(48, y1 - at - 36)
            if fill: at = y0 + g; L = y1 - at - 36
            for k in range(cols - 1): a, b = by[2 * c, k], by[2 * c + 1, k + 1]; V.append(Vert(96 * k + 98, c, c + 1, [[('twin', a.id, b.id, at, L, 6, lim(a), lim(b))]], jog=J) if not (0 < c < C - 1 and k in open_) else
                                                           Vert(96 * k + 96, c, c + 1, [[('four', a.id, b.id, at - 4, L, lim(a), lim(b))]], jog={c: jog + 2} if J else {}, turns={c: ALL, c + 1: ALL}))      # straight over too, or those opposite could not get in
            alone = [(98 - ends, by[2 * c + 1, 0]), (96 * cols - 94 + ends, by[2 * c, cols - 1])]
        else: alone = [(96 * k + 48 + round((cols / 2 - .5 - k) * 20 / 2) * 2, by[2 * c, k]) for k in range(cols)]
        V += [Vert(x, c, c + 1, [[('stand', s.id, *lim(s))]], jog=J) for x, s in alone]
    if outer:                                         # other turns on the first and the last highway
        for v in V: v.turns = {**({0: outer} if v.top == 0 else {}), **({C: outer} if v.end == C else {}), **v.turns}
    V += [Vert(x, a, b, turns={i: ALL for i in range(a, b + 1)} if t is None else {i: t for i in range(a, b + 1)}) for x, a, b, t in passing]
    return wall(H, V, **kw)
def turned(S):
    """The scene a quarter turn round, so that its rows become columns; `back_` puts a network for it where the scene is."""
    return S._replace(w=S.h, h=S.w, sites=[s._replace(x=S.h - s.y, y=s.x) for s in S.sites])
def back_(N, S):
    M = Net()
    for n, m in N.mods.items(): M.add(n, m, 3, 0, S.h)
    return M
def brick(S, turn=False, squeeze=0, off=4, free=None, room='three', fill=0, **kw):
    """Rows in pairs, a course each. In every column one side road carries the upper and the lower site on two tracks, stops at the line between them.
    From course to course the side roads shift by `off`. free: the courses whose side roads get a third track, free for trains passing (default: all but the first
    and the last). squeeze: how far the outer columns are drawn to the middle."""
    S1 = turned(S) if turn else S; by = {(int(s.y // 96), int(s.x // 96)): s for s in S1.sites}; rows = 1 + max(r for r, _ in by); cols = 1 + max(c for _, c in by); C = (rows + 1) // 2; V = []; lim = lambda s: (s.y - R, s.y + R)
    free = set(range(1, C - 1)) if free is None else free
    H = [42] + [192 * c for c in range(1, C)] + [192 * (C - 1) + 148]              # as near together as the stops allow
    if rows % 2: H[-2:] = [192 * (C - 1) - 44, 192 * (C - 1) + 38]
    for c in range(C):
        y0, y1 = H[c] + S0, H[c + 1] + N0; mid = 96 + 192 * c; odd = 2 * c + 1 >= rows
        for k in range(cols):
            lo, hi = 96 * k + (10 if c in free else 6), 96 * k + ((84 if room == 'four' else 88) if c in free else 92); x = 96 * k + 48 + round(squeeze * ((cols - 1) / 2 - k) / max(1, (cols - 1) / 2) / 2) * 2 + (off if c % 2 else 0); x = max(lo, min(hi, x)); x += x % 2
            a, b = by.get((2 * c, k)), by.get((2 * c + 1, k))
            if odd: it = ('in', a.id, *lim(a))
            else:
                n, at = (48, mid - 38) if not fill else (y1 - y0 - 28 - 16 * (c in free and room == 'four'), y0 + 8 * (c in free and room == 'four')); it = (room if c in free else 'twin', a.id, b.id, at - 8 * (c in free and room == 'four'), n, *(() if c in free else (4,)), lim(a), lim(b))
            V.append(Vert(x, c, c + 1, [[it]]))
    N = wall(H, V, **{'turns': NO, **kw}); return back_(N, S) if turn else N
def bays(S, turn=False, squeeze=0, off=4, long=12, **kw):
    """As `brick`, but the side road itself stays free: each station is a dead-end bay across it, the upper site's to the west, the lower one's to the east."""
    S1 = turned(S) if turn else S; by = {(int(s.y // 96), int(s.x // 96)): s for s in S1.sites}; rows = 1 + max(r for r, _ in by); cols = 1 + max(c for _, c in by); C = (rows + 1) // 2; V = []
    H = [52] + [192 * c for c in range(1, C)] + [192 * (C - 1) + 138]
    if rows % 2: H[-2:] = [192 * (C - 1) - 44, 192 * (C - 1) + 30]
    for c in range(C):
        mid = 96 + 192 * c
        for k in range(cols):
            x = 96 * k + 48 + round(squeeze * ((cols - 1) / 2 - k) / max(1, (cols - 1) / 2) / 2) * 2 + (off if c % 2 else 0); a, b = by.get((2 * c, k)), by.get((2 * c + 1, k))
            it = [('bay', a.id, mid - 14, 'W', long), ('bay', b.id, mid + 14, 'E', long)] if b else [('bay', a.id, H[c + 1] + N0 - 12, 'W' if k % 2 else 'E', long)]
            V.append(Vert(x, c, c + 1, [it]))
    N = wall(H, V, **{'turns': NO, **kw}); return back_(N, S) if turn else N
def series(S, turn=False, squeeze=0, off=4, bay=False, **kw):
    """Two courses whatever the number of rows. The side road of a column carries all its stations of that course one after another, each on a second
    track beside the road (bay: in a dead-end bay across it), so the road itself stays free. No train ever needs to change highway."""
    S1 = turned(S) if turn else S; by = {(int(s.y // 96), int(s.x // 96)): s for s in S1.sites}; rows = 1 + max(r for r, _ in by); cols = 1 + max(c for _, c in by); V = []; h = (rows + 1) // 2
    H = [48 - S0 - 14 + (24 if bay else 0) - (14 if not bay else 0) + 14, 96 * h, 96 * rows - 48 + 14 - (24 if bay else 0) + 26]
    if not bay: H = [2, 96 * h, 96 * rows - 2]
    for c, rs in ((0, range(h)), (1, range(h, rows))):
        for k in range(cols):
            x = 96 * k + 48 + round(squeeze * ((cols - 1) / 2 - k) / max(1, (cols - 1) / 2) / 2) * 2 + (off if c else 0); it = []; y0, y1 = H[c] + S0, H[c + 1] + N0; last = y0
            for i, r in enumerate(rs):
                s = by[r, k]; lim = (s.y - R, s.y + R)
                if bay: at = max(last + 14, min(s.y + (30 if r == 0 else -30 if r == rows - 1 else 0), y1 - 12 - 26 * (len(rs) - 1 - i))); it.append(('bay', s.id, at, 'WE'[(i + k) % 2], 12)); last = at + 12
                else: at = max(last, min(s.y - 28, y1 - 54 * (len(rs) - i))); it.append(('twin', s.id, None, at, 26, 4, lim, lim)); last = at + 54
            V.append(Vert(x, c, c + 1, [it]))
    N = wall(H, V, **{'turns': NO, **kw}); return back_(N, S) if turn else N
def single(S, turn=False, squeeze=0, off=4, passing=1, **kw):
    """A course for every row, one station a side road; passing: with a free track beside it, so that every side road lets trains through."""
    S1 = turned(S) if turn else S; by = {(int(s.y // 96), int(s.x // 96)): s for s in S1.sites}; rows = 1 + max(r for r, _ in by); cols = 1 + max(c for _, c in by); V = []
    H = [96 - 84] + [96 * c for c in range(1, rows)] + [96 * (rows - 1) + 84]
    for r in range(rows):
        for k in range(cols):
            x = 96 * k + 48 + round(squeeze * ((cols - 1) / 2 - k) / max(1, (cols - 1) / 2) / 2) * 2 + (off if r % 2 else 0); s = by[r, k]; lim = (s.y - R, s.y + R); L = 26; at = (H[r] + S0 + H[r + 1] + N0) // 4 * 2 - 28 + (0 if r else 0); at = max(H[r] + S0, min(at, H[r + 1] + N0 - 54)); L = 26
            V.append(Vert(x, r, r + 1, [[('twin', s.id, None if passing == 1 else '', at, L, 4, lim, lim)] if passing else [('in', s.id, *lim)]]))
    N = wall(H, V, **{'turns': NO, **kw}); return back_(N, S) if turn else N
def even_pitch(n, pitch, off, high=120, **kw):
    """Not one of the scenes: n stations in two courses of twins, one kind a side road, a side road every `pitch` tiles and the lower course shifted by `off`. How
    much road do trains need between two joints?"""
    V, sites = [], []; H = [0, high, 2 * high]
    for c in (0, 1):
        for k in range(n // 4):
            kind = 'AB'[(k + (c if abs(off) >= 26 else 0)) % 2]; x = pitch * k + off * c; ids = [f'{kind}{c}_{k}{q}' for q in 'we']; at = H[c] + S0 + (high - 30 - 54) // 4 * 2
            V.append(Vert(x, c, c + 1, [[('twin', *ids, at, 26, 4)]])); sites += [bench.Site(i, kind, x + 1, at + 27, 1) for i in ids]
    return bench.Scene(f'pitch{pitch}', 0, 0, sites, []), wall(H, V, **{'turns': NO, **kw})
NO = NEAR + FAR + ALONG                              # every turn, but not straight over
