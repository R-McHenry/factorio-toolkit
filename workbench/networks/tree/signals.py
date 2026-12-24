"""Chain signals inside a junction, placed by an algorithm.

Input: rail pieces and the routes over them (each a list of joints, as driven). Output: the joints that get a chain
signal and the place each one stands. A joint can be cut if a signal for it fits clear of every rail (clash.txt,
measured in the game). Cutting every such joint gives the smallest blocks the track allows, so the most pairs of
routes that share no block; then the fewest cuts that keep all those pairs are looked for.
"""
import os, math, collections, itertools
from kit import HERE, SYMMETRIC, UP, turn, back
axis = lambda j: j if j[2] < 8 else back(j)                         # a joint whichever way it is crossed

# ---- measured facts --------------------------------------------------------------------------------------
END = {}                                                            # heading -> the places at a rail end facing it
for L in open(os.path.join(HERE, 'geom.txt')):
    w = L.split()
    if w and w[0] == 'END':
        f = lambda t: None if t == '-' else tuple(int(v) if i == 2 else float(v) for i, v in enumerate(t.split(',')))
        END[int(w[1])] = {'out': f(w[4]), 'in': f(w[6]), 'aout': f(w[8]), 'ain': f(w[10])}
CLASH, HITS = {}, {}
for L in open(os.path.join(HERE, 'clash.txt')):
    w = L.split(); xy = lambda ts: {tuple(map(float, t.split(','))) for t in ts}
    if w[0] == 'O': CLASH[w[1], int(w[2]), w[3], int(w[4])] = xy(w[5:])
    else: HITS[w[1], int(w[2])] = xy(w[3:])
# raised rails, ramps: clash3.txt (measure3.py). Raised and ground rails never share a block; a ramp fills both levels
CLASH |= {(UP + a, da, UP + b, db): v for (a, da, b, db), v in list(CLASH.items())}
RAMP = {}                                                           # what cannot stand where a ramp (up, north) stands
for L in open(os.path.join(HERE, 'clash3.txt')):
    w = L.split(); xy = {tuple(map(float, t.split(','))) for t in w[5:]}
    if w[0] == 'C' and w[1] == 'rail-ramp': RAMP[w[3], int(w[4])] = xy
RAMP |= {(UP + n, d): v for (n, d), v in RAMP.items() if n != 'rail-ramp'}
HITS |= {(UP + n, d): v for (n, d), v in list(HITS.items())}
def _norm(name, d): return d % 8 if name in SYMMETRIC else d % 16
def overlap(p, q):
    """Whether two rails that are not joined overlap: the game then keeps them in one block, or, with a ramp, refuses them."""
    if q.name == 'rail-ramp': p, q = q, p
    if p.name == 'rail-ramp': k = -(p.d // 4) % 4; return turn(k, q.x - p.x, q.y - p.y) in RAMP.get((q.name, _norm(q.name, q.d + 4 * k)), ())
    k = (-(p.d // 4)) % 4; dx, dy = turn(k, q.x - p.x, q.y - p.y)
    return (dx, dy) in CLASH.get((p.name, p.d % 4, q.name, _norm(q.name, q.d + 4 * k)), ())
def hits(p, x, y):
    """Whether a signal centred at (x, y), on the level of rail p, collides with it."""
    if p.name == 'rail-ramp': dx, dy = turn(-(p.d // 4) % 4, x - p.x, y - p.y); return abs(dx) < 1.8 and abs(dy) < 7.8
    k = (-(p.d // 4)) % 4; return turn(k, x - p.x, y - p.y) in HITS[p.name, p.d % 4]
def overlaps(pieces):
    """Pairs of rails that overlap, leaving out those joined end to end."""
    cell = collections.defaultdict(list)
    for k, p in pieces.items(): cell[int(p.x // 12), int(p.y // 12)].append(k)
    for (cx, cy), ks in cell.items():
        near = [k for i in (-1, 0, 1) for j in (-1, 0, 1) for k in cell.get((cx + i, cy + j), ())]
        for a in ks:
            p = pieces[a]
            for b in near:
                if a < b:
                    q = pieces[b]
                    if {p.a, p.b} & {back(q.a), back(q.b)}: continue
                    if overlap(p, q): yield a, b

# ---- supports --------------------------------------------------------------------------------------------
REACH, REACH_RAMP = 11, 9                                           # tiles of track a support and a ramp's top hold up (measured)
PILLAR = {}                                                         # what cannot stand by a support on a joint of heading 0-3
for L in open(os.path.join(HERE, 'clash3.txt')):
    w = L.split()
    if w[0] in 'CB' and 'rail-support' in w[1:3]: PILLAR[(int(w[2]), w[3], int(w[4])) if w[0] == 'C' else (int(w[3]), 'signal')] = {tuple(map(float, t.split(','))) for t in w[5 if w[0] == 'C' else 4:]}
def stands(j, pieces, lights=(), pillars=()):
    """Whether a support fits under raised joint j, clear of ground rails, ramps, ground signals and other supports."""
    h = j[2] % 8; k = -(h // 4) % 4; at = lambda x, y: turn(k, x - j[0], y - j[1])
    for p in pieces:
        if not p.name.startswith(UP) and abs(p.x - j[0]) < 14 and abs(p.y - j[1]) < 14 and at(p.x, p.y) in PILLAR.get((h % 4, p.name, _norm(p.name, p.d + 4 * k)), ()): return False
    return not any(at(*s[:2]) in PILLAR[h % 4, 'signal'] for s in lights) and not any(at(*q[:2]) in PILLAR.get((h % 4, 'rail-support', (q[2] + 4 * k) % 8), ()) for q in pillars)
def reach_of(pieces):
    """j, far -> the raised rails that lie wholly within `far` tiles of raised joint j along the track, either way."""
    at = collections.defaultdict(list)
    for k, p in pieces.items(): at[back(p.a)].append((k, p.b, p.length)); at[back(p.b)].append((k, p.a, p.length))
    def held(j, far):
        out = set(); q = [(i, 0.) for i in (j, back(j))]
        while q:
            i, d = q.pop()
            for k, e, L in at.get(i, ()):
                if pieces[k].name.startswith(UP) and d + L <= far: out.add(k); q.append((e, d + L))
        return out
    return held
def loose(pieces, pillars):
    """Raised rails that neither a support nor a ramp holds up."""
    held = reach_of(pieces); left = {k for k, p in pieces.items() if p.name.startswith(UP)}
    for p in pieces.values():
        if p.name == 'rail-ramp': left -= held(p.a if len(p.a) == 4 else p.b, REACH_RAMP)
    return left.difference(*(held(j, REACH) for j in pillars))
def supports(pieces, lights=(), have=()):
    """Joints for supports that hold up all raised rails: `have`, less those that are not needed, else chosen greedily; None if some hang free."""
    held = reach_of(pieces); left = loose(pieces, ()); need, take = set(left), []
    if have:
        can = {j: held(j, REACH) for j in have}; take = [j for i, j in enumerate(have) if stands(j, pieces.values(), lights, have[:i])]; left -= set().union(*(can[j] for j in take))
    can = {j: held(j, REACH) for j in {axis(e) for k in left for e in (pieces[k].a, pieces[k].b)} if stands(j, pieces.values(), lights)} | {j: held(j, REACH) for j in take}
    while left:
        ok = [j for j in can if j not in take and stands(j, (), (), take)]; j = max(ok, key=lambda j: (len(can[j] & left), j), default=None)
        if j is None or not can[j] & left: return None
        take.append(j); left -= can[j]
    for j in sorted(take, key=lambda j: (len(can[j]), j)):
        if need <= set().union(*(can[i] for i in take if i != j)): take.remove(j)
    return take

# ---- track with routes over it ---------------------------------------------------------------------------
class Yard:
    """Rail pieces, the routes over them, and what a cut at any joint does to the blocks."""
    def __init__(self, pieces, routes, fixed, pillars=()):
        """`fixed`: joints that carry a signal already (the junction's ports) -> the place it stands."""
        self.pillars = pillars; self.pieces, self.fixed, self.held = pieces, {axis(j) for j in fixed}, dict(fixed)
        self.at = collections.defaultdict(list)                     # joint -> pieces that start there, as driven in
        for k, p in pieces.items(): self.at[back(p.a)].append((k, p.b)); self.at[back(p.b)].append((k, p.a))
        self.routes = {n: tuple(js) for n, js in routes.items()}
        self.track = {n: frozenset(k for a, b in zip(js, js[1:]) for k, e in self.at[a] if e == b) for n, js in self.routes.items()}
        self.clash = list(overlaps(pieces)); self.used = {j for js in self.routes.values() for j in js}
        near = self.near = collections.defaultdict(set)
        for a, b in self.clash: near[a].add(b); near[b].add(a)
        self.pairs = [(a, b) for a, b in itertools.combinations(sorted(self.routes), 2)]
        free = lambda a, b: not any(k in self.track[b] or near[k] & self.track[b] for k in self.track[a])
        self.most = {(a, b) for a, b in self.pairs if free(a, b)}    # share no rail and overlap nowhere
        self.places = self._places(); self.rivals = collections.defaultdict(set)
        for a, b in itertools.combinations(sorted(self.places), 2):   # joints that cannot both carry a signal
            if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 12 and all(self.crowd(x, y) for x in self.places[a] for y in self.places[b]):
                self.rivals[a].add(b); self.rivals[b].add(a)
    def crowd(self, v, w):
        """Whether two joints' signals ({joint: place}) are in each other's way: on one tile, by joints that share a rail and
        nearer than two tiles, or both tied to one rail and nearer than 2.3 (the game refuses all three; t_places.py)."""
        for i, s in v.items():
            for j, t in w.items():
                if i[3:] != j[3:]: continue                             # raised signals and those below them stand apart
                d = math.hypot(s[0] - t[0], s[1] - t[1])
                if d < 0.5 or d < 1.5 and self.rails(i) & self.rails(j) or d < 2.3 and self.tied(i, s) & self.tied(j, t): return True
        return False
    def tied(self, j, s):
        """The rails a signal at place s belongs to: those that end at joint j, or those that start there."""
        o = (s[0] - j[0], s[1] - j[1], s[2]); E = END[j[2]]; return {k for k, _ in self.at.get(back(j) if o in (E['out'], E['aout']) else j, ())}
    def rails(self, j): return {k for i in (j, back(j)) for k, _ in self.at.get(i, ())}
    def _places(self):
        """Joints that can be cut -> [{joint as driven: (x, y, direction)}, ...], every way to stand the signals."""
        cell = collections.defaultdict(list); out = {}; owner = collections.defaultdict(set)
        for p in self.pieces.values():
            for i in (-2, -1, 0, 1, 2):
                for j in (-2, -1, 0, 1, 2): cell[int(p.x // 6) + i, int(p.y // 6) + j].append(p)
        put = lambda j, o: (j[0] + o[0], j[1] + o[1], o[2]); up = lambda j: j[3:]
        for j in {i for j in self.at for i in (j, back(j))}:          # every joint that a place would speak for
            for n, o in END[j[2]].items():
                if o: owner[put(j, o), up(j)].add(axis(j))
        same = lambda p, u: p.name == 'rail-ramp' or p.name.startswith(UP) == bool(u)
        clear = lambda s, u: len(owner[s, u]) == 1 and not any(same(p, u) and hits(p, *s[:2]) for p in cell[int(s[0] // 6), int(s[1] // 6)]) and (u or not any(math.hypot(s[0] - q[0], s[1] - q[1]) < 2.2 for q in self.pillars))
        for j in {axis(j) for j in self.used} - self.fixed:
            ahead, behind = self.at.get(j), self.at.get(back(j))
            if not ahead or not behind: continue
            # a third rail over both sides ties them whatever is cut, and the game refuses a signal there
            if any(p == q or self.near[p] & self.near[q] for p, _ in ahead for q, _ in behind): continue
            ways = [i for i in (j, back(j)) if i in self.used]; opts = []
            if len(ways) == 1:
                i, = ways; E, F = END[i[2]], END[back(i)[2]]
                opts = [{i: put(i, o)} for o in (E['out'], F['in'], E['aout'], F['ain']) if o]
            else:                                                     # two-way track: a pair at one rail end, face to face
                opts = [{i: put(i, END[i[2]]['out']), back(i): put(i, END[i[2]]['in'])} for i in (j, back(j))]
            opts = [o for o in opts if all(clear(s, up(j)) for s in o.values()) and not self.crowd(o, self.held)]
            if opts: out[j] = opts
        return out
    def blocks(self, cuts):
        """The block of every piece when `cuts` (and the fixed joints) carry signals."""
        cuts = self.fixed | {axis(j) for j in cuts}; up = {k: k for k in self.pieces}
        def find(k):
            while up[k] != k: up[k] = up[up[k]]; k = up[k]
            return k
        for j, ps in self.at.items():
            for q in ps[1:]: up[find(q[0])] = find(ps[0][0])
            if axis(j) not in cuts:
                for q in self.at.get(back(j), ()): up[find(q[0])] = find(ps[0][0])
        for a, b in self.clash: up[find(a)] = find(b)
        ids = {}; return {k: ids.setdefault(find(k), len(ids)) for k in sorted(self.pieces)}
    def together(self, cuts):
        """The pairs of routes that share no block."""
        B = self.blocks(cuts); on = {n: {B[k] for k in ks} for n, ks in self.track.items()}
        return {(a, b) for a, b in self.pairs if not on[a] & on[b]}
    def stand(self, cuts):
        """A place for each signal, none in the way of another; None if they do not fit together."""
        order = sorted(cuts, key=lambda j: (len(self.places[j]), j)); out = []
        def go(i):
            if i == len(order): return True
            for o in self.places[order[i]]:
                if any(self.crowd(o, p) for p in out): continue
                out.append(o)
                if go(i + 1): return True
                out.pop()
            return False
        return {j: s for o in out for j, s in o.items()} if go(0) else None

# ---- the fewest cuts -------------------------------------------------------------------------------------
def _hit(sets, rivals, clock):
    """A smallest set that meets every one of `sets` (frozensets) and holds no two rivals, or None."""
    best = [None, 10**6]
    def go(left, chosen):
        clock[0] -= 1
        if clock[0] < 0: return
        if not left:
            if len(chosen) < best[1]: best[:] = [set(chosen), len(chosen)]
            return
        seen, low = set(), 0                                          # sets that share nothing need one each
        for s in left:
            if not s & seen: seen |= s; low += 1
        if len(chosen) + low >= best[1]: return
        n = collections.Counter(j for s in left for j in s); s = min(left, key=lambda s: (len(s), -max(n[j] for j in s)))
        gone = set()
        for j in sorted(s, key=lambda j: (-n[j], j)):                 # j in, and those tried before it out
            out = gone | rivals.get(j, set()); rest = [t - out for t in left if j not in t]
            if all(rest): go(sorted(set(rest), key=len), chosen + [j])
            gone.add(j)
    m = sorted(set(sets), key=len); m = [s for i, s in enumerate(m) if not any(t < s for t in m[:i])]
    go(m, []); return best[0]
def bridge(Y, cuts, a, b):
    """The cuttable joints on a way that ties route a's block to route b's, as few of them as can be; None if untied."""
    if not hasattr(Y, 'link'):
        Y.link = collections.defaultdict(list)                       # piece -> (piece tied to it, the joint to cut or None)
        def tie(p, q, j): Y.link[p].append((q, j)); Y.link[q].append((p, j))
        for j, ps in Y.at.items():
            for q in ps[1:]: tie(ps[0][0], q[0], None)
            if j[2] < 8 and j not in Y.fixed:
                for p in ps[:1]:
                    for q in Y.at.get(back(j), ())[:1]: tie(p[0], q[0], j if j in Y.places else None)
        for p, q in Y.clash: tie(p, q, None)
    D = {k: 0 for k in Y.track[a]}; prev = {k: None for k in D}; q = collections.deque(D)
    while q:
        k = q.popleft()
        for m, j in Y.link[k]:
            if j in cuts: continue
            d = D[k] + (j is not None)
            if d < D.get(m, 1e9):
                D[m] = d; prev[m] = (k, j); (q.append if j is not None else q.appendleft)(m)
    ends = [k for k in Y.track[b] if k in D]
    if not ends: return None
    k, out = min(ends, key=lambda k: (D[k], k)), set()
    while prev[k]:
        k, j = prev[k]
        if j is not None: out.add(j)
    return frozenset(out)
def fewest(Y, want=None, effort=400000):
    """The fewest joints to cut so that every pair in `want` (default: all that cutting everywhere gives) shares no
    block -> (cuts, whether proved fewest). Each round solves for the ties found so far and looks for ties it missed."""
    want = sorted(Y.together(Y.places) if want is None else want); ties, proved = set(), True
    while True:
        clock = [effort]; c = _hit(ties, Y.rivals, clock) if ties else set(); proved &= clock[0] >= 0
        if c is None: raise ValueError('no signals that stand clear of each other part all these pairs' if proved else 'gave up')
        new = set()
        for a, b in want:
            t, more = bridge(Y, c, a, b), set(c)
            while t is not None:                                      # several ties a round, each past the last one's joints
                if not t: raise ValueError(f'{a} and {b} cannot be parted')
                new.add(t); more |= t; t = bridge(Y, more, a, b)
        if not new: break
        ties |= new
    if Y.stand(c) is None: raise ValueError('the signals do not all find a place of their own')
    return c, proved
def reach(Y, effort=400000):
    """The best score the signals can have, with the fewest of them -> (cuts, pairs that run at once, whether these are all
    the pairs that cutting everywhere would give). Where the signals for all of those get in each other's way, pairs are
    added one by one while they can all be had: none can be added to the result, but another choice might hold more."""
    want = sorted(Y.together(Y.places))
    try: return fewest(Y, want, effort)[0], want, True
    except ValueError: pass
    have, cuts = [], set()
    for p in want:
        try: cuts = fewest(Y, have + [p], effort)[0]; have.append(p)
        except ValueError: pass
    return cuts, sorted(Y.together(cuts)), False
