"""Rails for a tree, as plain runs of track: a `Yard` collects pieces and stops, `autosignal` does the signals.
All places are given by a trunk with its middle on the line y = 3 (tracks at y = 1 and 5), driven on the right, and a turn `k`."""
from kit import Module, Stop, turn, back, piece
class Rails(Module):
    """Pieces, stops, and `ways`: how each piece may be driven, {piece: {(joint in, joint out), ...}}. `run` lays track as it is
    driven, one way; with both=True it may be driven back as well."""
    def __init__(self): super().__init__('rails', False); self.ways = {}
    def run(self, joint, steps, both=False):
        for s in steps:
            p = piece(joint, s); self.pieces.setdefault(p.key, p); w = self.ways.setdefault(p.key, set()); w.add((joint, p.b))
            if both: w.add((back(p.b), back(joint)))
            joint = p.b
        return joint
    def lay(self, m, k=0, dx=0, dy=0):
        """Put another lot of rails in, turned k quarter turns and moved."""
        f = lambda j: (turn(k, *j[:2])[0] + dx, turn(k, *j[:2])[1] + dy, (j[2] + 4 * k) % 16, *j[3:])
        for key, p in m.pieces.items():
            q = p.moved(k, dx, dy); self.pieces.setdefault(q.key, q); self.ways.setdefault(q.key, set()).update((f(a), f(b)) for a, b in m.ways[key])
        new = m.moved(k, dx, dy); self.stops += new.stops; return f
    def bay(self, j, n, name):
        """n straight rails from joint j to a stop."""
        e = self.run(j, 'S' * n, True); (x, y) = turn((e[2] - 4) // 4, -1, 2); self.stops.append(Stop(e, (e[0] + x, e[1] + y), e[2], name)); return e
    def put(self, m, k=0, dx=0, dy=0):
        """A junction of the kit (ports with a track or two each way), driven as its routes go."""
        from junctions import routes
        q = m.moved(k, dx, dy)
        for key, p in q.pieces.items(): self.pieces.setdefault(key, p)
        at = {(back(a), b): p.key for p in q.pieces.values() for a, b in ((p.a, p.b), (p.b, p.a))}
        for js in routes(q).values():
            for e in zip(js, js[1:]): self.ways.setdefault(at[e], set()).add(e)
        return q
def tap(m, c, side, w=2, y=1):
    """A branch of one track off a trunk of two (tracks y and y + 4) or one (y), all four turns. -> the joint the branch goes on from."""
    if w == 1:
        e = (c, y + 13, 8) if side == 'S' else (c, y - 13, 0); r, l = ('RRRR', 'LLLL') if side == 'S' else ('LLLL', 'RRRR')
        m.run((c - 13, y, 4), r, True); m.run((c + 13, y, 12), l, True); return e
    if side == 'S': m.run((c - 13, y + 4, 4), 'RRRR'); m.run((c, y + 17, 0), 'RRRR'); m.run((c + 13, y, 12), 'LLLLSS'); m.run((c, y + 17, 0), 'SSLLLL'); return c, y + 17, 8
    m.run((c + 13, y, 12), 'RRRR'); m.run((c, y - 13, 8), 'RRRR'); m.run((c - 13, y + 4, 4), 'LLLLSS'); m.run((c, y - 13, 8), 'SSLLLL'); return c, y - 13, 0
def across(m, c, w=2, y=1):
    """The way straight across a trunk from a branch north to a branch south at the same place."""
    m.run((c, y - 13, 8), 'S' * (15 if w == 2 else 13), True)
def fork(m, c, y=1, west=True, w=2, sides='NS'):
    """The end of a trunk: a branch north and/or south. `west`: the trunk is on the west side."""
    if w == 1:
        for t, e in (('RRRR', 'S'), ('LLLL', 'N')) if west else (('RRRR', 'N'), ('LLLL', 'S')):
            if e in sides: m.run((c - 13, y, 4) if west else (c + 13, y, 12), t, True)
        return (c, y - 13, 0), (c, y + 13, 8)
    if west and 'S' in sides: m.run((c - 13, y + 4, 4), 'RRRR'); m.run((c, y + 17, 0), 'SSLLLL')
    if west and 'N' in sides: m.run((c - 13, y + 4, 4), 'LLLLSS'); m.run((c, y - 13, 8), 'RRRR')
    if not west and 'N' in sides: m.run((c + 13, y, 12), 'RRRR'); m.run((c, y - 13, 8), 'SSLLLL')
    if not west and 'S' in sides: m.run((c + 13, y, 12), 'LLLLSS'); m.run((c, y + 17, 0), 'RRRR')
    return (c, y - 13, 0), (c, y + 17, 8)
def mixed(m, c, y=1, sides='NS'):
    """A branch place where two tracks on the west (y, y + 4) become one on the east (y + 4): the split lies inside the junction."""
    m.run((c - 13, y + 4, 4), 'S' * 13); m.run((c + 13, y + 4, 12), 'RSL' + 'S' * 6)
    if 'S' in sides: m.run((c - 13, y + 4, 4), 'RRRR'); m.run((c, y + 17, 0), 'RRRR'); m.run((c + 13, y + 4, 12), 'LLLL'); m.run((c, y + 17, 0), 'SSLLLL')
    if 'N' in sides: m.run((c + 13, y + 4, 12), 'RRRR'); m.run((c, y - 13, 8), 'RRRR'); m.run((c - 13, y + 4, 4), 'LLLLSS'); m.run((c, y - 13, 8), 'SSLLLL'); m.run((c, y - 9, 0), 'SS')
    return (c, y - 13, 0), (c, y + 17, 8)
def fat_tee(m):
    """A T with its middle at (1, 1): two tracks north and south, four to the east. Traffic that turns right has the outer lanes to itself, traffic
    that turns left the inner ones, so on the wide side nothing merges. -> road ends N, S (y = -18, 20) and E (x = 16, the inner pair)"""
    for a, st in (((-1, -18, 8), 'S' * 19), ((3, 20, 0), 'S' * 19), ((-1, -18, 8), 'SSSSLLLLSS'), ((16, -1, 12), 'SSLLLLSSSS'), ((3, 20, 0), 'RRRR'), ((16, -5, 12), 'RRRR')): m.run(a, st)
    return {'N': (3, -18, 0), 'S': (-1, 20, 8), 'E': (16, 3, 4)}
def road4(m, g, n):
    """n straight rails of four tracks on from road end g (the inner track out)."""
    def off(j, d): x, y = turn(j[2] // 4, d, 0); return (j[0] + x, j[1] + y, j[2])      # d tiles to the right
    e = off(g, 0)
    for d in (0, 4): e2 = m.run(off(g, d), 'S' * n); e = e if d else e2
    for d in (-4, -8): m.run(back(off(e, d)), 'S' * n)
    return e
def change(m, g, gap=1):
    """Lane change on four tracks, both ways at once: outer to inner, then inner to outer; 14 + gap rails on from road end g."""
    n = 14 + gap; e = road4(m, g, n); off = lambda j, d: (j[0] + turn(j[2] // 4, d, 0)[0], j[1] + turn(j[2] // 4, d, 0)[1], j[2])
    for a in (g, back(off(e, -4))):                                  # each way: a is the inner track as driven, the outer lies 4 to its right
        m.run(off(a, 4), 'LSR'); u = turn(a[2] // 4, 0, -1); k = 2 * (7 + gap); m.run((a[0] + u[0] * k, a[1] + u[1] * k, a[2]), 'RSL')
    return e
def plait_tee(m):
    """`fat_tee` with the four tracks of the wide side driven by turns west, east, west, east (from north to south) instead of west, west, east, east.
    Then the two left turns, which carry most in the middle of a tree, no longer cross each other; only the way straight through crosses each.
    -> road ends N, S and E (the northern track out; the other one out lies 8 to its right, those in 4 to its right and 4 to its left)"""
    for a, st in (((-1, -18, 8), 'S' * 19), ((3, 20, 0), 'S' * 19), ((-1, -18, 8), 'SSLLLLSS'), ((16, 3, 12), 'SSLLLLSS'), ((3, 20, 0), 'RRRR'), ((16, -5, 12), 'RRRR')): m.run(a, st)
    return {'N': (3, -18, 0), 'S': (-1, 20, 8), 'E': (16, -1, 4)}
def _off(j, d): x, y = turn(j[2] // 4, d, 0); return (j[0] + x, j[1] + y, j[2])            # d tiles to the right
def plait(m, g, n):
    """n straight rails of such four tracks on from road end g."""
    e = m.run(g, 'S' * n); m.run(_off(g, 8), 'S' * n)
    for d in (4, -4): m.run(back(_off(e, d)), 'S' * n)
    return e
def swap(m, g, long=False):
    """Where trains may change to the other track of their direction, across the one between: first one direction, then the other. 24 rails on from g;
    `long`: 48 rails, each of the four changes at a place of its own."""
    e = plait(m, g, 48 if long else 24); f = back(_off(e, 4)); ahead = lambda j, n: (j[0] + turn(j[2] // 4, 0, -2 * n)[0], j[1] + turn(j[2] // 4, 0, -2 * n)[1], j[2])
    for a in (g, f): m.run(a, 'RSSSL'); m.run(ahead(_off(a, 8), 12 if long else 0), 'LSSSR')
    return e
def split(m, x, y=1, east=True):
    """One track (y) becomes two (y, y + 4) in 14 tiles, going east from x (or west from x)."""
    if east: m.run((x, y, 4), 'RSL'); m.run((x + 14, y, 12), 'S' * 7)
    else: m.run((x - 14, y + 4, 4), 'LSR'); m.run((x, y, 12), 'S' * 7)
def road(m, x0, x1, w0, w1, g, y=1):
    """Trunk from x0 to x1: `g` tracks between, w0 and w1 at the ends."""
    if g == 1: assert w0 == w1 == 1; m.run((x0, y, 4), 'S' * int((x1 - x0) // 2), True); return
    if w0 == 1: split(m, x0, y); x0 += 14
    if w1 == 1: split(m, x1, y, False); x1 -= 14
    if x1 < x0: raise ValueError('no room for a second track')
    m.run((x0, y + 4, 4), 'S' * int((x1 - x0) // 2)); m.run((x1, y, 12), 'S' * int((x1 - x0) // 2))
def spine(m, items, widths=None, gaps=None, y=1, west='fork', east='fork'):
    """A trunk along x. items: [(x, north, south)], each side None or (name, rails in the bay). `widths`: tracks at each item,
    `gaps`: tracks between it and the next (default 2). The first and the last item end the trunk ('fork') or not ('open').
    -> the open ends: {(x, side): joint} for sides given as 'open', and 'W', 'E'."""
    n = len(items); W = widths or [2] * n; G = gaps or [2] * (n - 1); out = {}
    for i, ((c, north, south), w) in enumerate(zip(items, W)):
        end = i == 0 and west == 'fork' or i == n - 1 and east == 'fork'; js = {}
        if end: js['N'], js['S'] = fork(m, c, y, west=i > 0 or west != 'fork', w=w, sides=''.join(t for t, q in (('N', north), ('S', south)) if q))
        else:
            for side, q in (('N', north), ('S', south)):
                if q: js[side] = tap(m, c, side, w, y)
            m.run((c - 13, y, 4), 'S' * 13, True) if w == 1 else (m.run((c - 13, y + 4, 4), 'S' * 13), m.run((c + 13, y, 12), 'S' * 13))
        if north and south and (north == 'open' or south == 'open' or north[0][0] != south[0][0]): across(m, c, w, y)
        for side, q in (('N', north), ('S', south)):
            if q == 'open': out[c, side] = js[side]
            elif q: m.bay(js[side], q[1], q[0])
        if i: road(m, items[i - 1][0] + 13, c - 13, W[i - 1], w, G[i - 1], y)
    return out
