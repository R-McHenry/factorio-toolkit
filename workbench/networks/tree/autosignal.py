"""Rails and stops in, a signalled `Track` out: where trains may wait is read off the track itself.

  T = compile(rails, zone=26)          # rails: a parts.Rails

Every way a train can drive between two stops of different kind (A, B: the first letter of a stop's name) is followed.
A rail driven one way only, that nothing crosses, joins or leaves, is *plain*. A run of plain rails as long as a train is a
waiting zone: it is cut into blocks of at least `zone` tiles, each behind a rail signal. A dead end with a stop is a bay, behind
a rail signal at most FAR tiles from the stop. All other track gets chain signals: at both ends of every plain stretch, and inside the junctions between them
the fewest that let the most pairs of routes run at once (`signals.reach`).
So by construction a train only ever stands in a bay or in a zone with one direction, and it fits in there whole.
`nozone(x, y, h)`: true where a run must not become a waiting zone (to try networks without some of them).
"""
import collections, heapq, functools, math
import signals as sg
from kit import back, Track, Piece
TRAIN = 21; ROOM = TRAIN + 3
FAR = 60                            # a bay reaches this far from its stop at most: a train that waits to leave must still count as being at its station (45 tiles in the bench)
axis = sg.axis
class Fake:                                                          # stands in for kit.Net: who owns a piece, and may a train wait there
    def __init__(self): self.mods, self.train, self.kisses = {}, TRAIN, []
class Mod:
    def __init__(self, wait): self.wait = wait
def follow(at, starts):
    """Joints, as driven, that can be reached from `starts`."""
    seen = set(starts); q = list(seen)
    while q:
        for _, e, _ in at.get(q.pop(), ()):
            if e not in seen: seen.add(e); q.append(e)
    return seen
def driven(pieces, stops, ways):
    """{piece: set of (joint in, joint out) it is driven by}, and the joints as driven."""
    at, go, come = (collections.defaultdict(list) for _ in range(3))
    for k, p in pieces.items():
        at[back(p.a)].append((k, p.b, p.length)); at[back(p.b)].append((k, p.a, p.length))
        for a, b in ways[k]: go[a].append((k, b, p.length)); come[b].append((k, a, p.length))
    kind = lambda s: s.name[0]; F = {c: follow(go, {back(s.at) for s in stops if kind(s) == c}) for c in 'AB'}
    B = {c: follow(come, {s.at for s in stops if kind(s) == c}) for c in 'AB'}
    use = collections.defaultdict(set)
    for a, b in ('AB', 'BA'):
        for j in F[a] & B[b]:
            for k, e, _ in go.get(j, ()):
                if e in B[b]: use[k].add((j, e))
    return dict(at), use
def compile(m, zone=26, nozone=lambda x, y, h: False, inner=True, drop=True, room=ROOM):
    pieces, stops = m.pieces, m.stops; at, use = driven(pieces, stops, m.ways)
    if drop: pieces = {k: p for k, p in pieces.items() if k in use}; at, use = driven(pieces, stops, m.ways)
    clash = list(sg.overlaps(pieces)); bad = {k for ab in clash for k in ab}
    fan = collections.Counter()                                      # how many pieces start from a joint, as driven
    for j, ps in at.items(): fan[j] = len(ps)
    two = {k: len(use[k]) == 2 for k in pieces}; plain = {k for k in pieces if k not in bad}
    ends = {s.at for s in stops}
    # -- runs of plain rails, all driven the same ways
    runs = []; seen = set()
    def grow(k, j):
        """Pieces on from joint j (as driven out of piece k) while the run goes on."""
        out = []
        while fan[j] == 1 and fan[back(j)] == 1:
            n, e, _ = at[j][0]
            if n not in plain or n in seen or two[n] != two[k]: break
            if not two[k] and (j, e) not in use[n]: break
            seen.add(n); out.append((n, j, e)); j = e
        return out
    for k in pieces:
        if k in seen or k not in plain: continue
        seen.add(k); a, b = sorted(use[k])[0]; fwd = grow(k, b)
        bwd = [(n, back(e), back(j)) for n, j, e in _back(grow, at, fan, plain, two, use, k, a, seen)]
        runs.append((two[k], bwd[::-1] + [(k, a, b)] + fwd))
    Y = Places(pieces, {j for s in use.values() for ab in s for j in ab}, clash)
    S, spot = {}, {}                                                 # joint as driven -> kind; -> the place it stands
    def put(j, both, want='chain', back_want='chain'):
        """A signal at joint j as driven (and at its other side when `both`), if there is room for it."""
        for o in Y.places.get(axis(j), ()):
            if (j in o) and (len(o) == 2) == both and not any(Y.crowd(o, {q: spot[q]}) for q in Y.close(j) if q in spot):
                for q, s in o.items(): spot[q] = s; S[q] = want if q == j else back_want
                return True
        return False
    wait = set(); zones = []; loose = []
    for both, run in sorted(runs, key=lambda r: -len(r[1])):
        js = [run[0][1]] + [e for _, _, e in run]; d = [0.]
        for k, _, _ in run: d.append(d[-1] + pieces[k].length)
        L = d[-1]; free = lambda i: sum(fan[q] for q in (js[i], back(js[i]))) > 0
        if both and (js[-1] in ends or back(js[0]) in ends):         # a bay
            if back(js[0]) in ends: js = [back(j) for j in js[::-1]]; d = [L - x for x in d[::-1]]; run = run[::-1]
            i = next((i for i in range(len(js)) if FAR >= L - d[i] >= room - 1 and put(js[i], True, 'rail', 'chain')), None)
            if i is None: raise BayShort(next(s.name for s in stops if s.at == js[-1]))
            i = max((i for i in range(len(js)) if js[i] in spot)); wait |= {k for k, _, _ in run[i:]}
            if d[i] >= 8: next((h for h in range(i) if d[i] - d[h] >= 8 and put(js[h], True)), None)      # a long branch: the rest is track to pass, not to stand on
            continue
        if both:
            if L >= 8:
                for ids in (range(len(js)), range(len(js) - 1, -1, -1)): next((i for i in ids if (axis(js[i]) in {axis(q) for q in S}) or put(js[i], True)), None)
            else: loose.append((js, True))
            continue
        a = next((i for i in range(len(js)) if js[i] in spot or put(js[i], False)), None)
        if a is None: continue
        b = next((i for i in range(len(js) - 1, a, -1) if d[i] - d[a] >= 8 and (js[i] in spot or put(js[i], False))), None)
        if b is None: continue
        mid = js[len(js) // 2]
        if d[b] - d[a] < room or nozone(*mid[:3]): continue
        cut = [a]; n = max(1, int((d[b] - d[a]) // zone))            # n blocks, about alike
        for m in range(1, n):
            goal = d[a] + (d[b] - d[a]) * m / n
            for i in sorted(range(cut[-1] + 1, b), key=lambda i: abs(d[i] - goal)):
                if abs(d[i] - goal) > 8: break
                if d[i] - d[cut[-1]] >= room and d[b] - d[i] >= room and put(js[i], False, 'rail'): cut.append(i); break
        for i in cut: S[js[i]] = 'rail'
        wait |= {k for k, _, _ in run[a:b]}; zones.append((js[a], d[b] - d[a], len(cut)))
    # -- the junctions between: pieces tied together with no signal between them
    up = {k: k for k in pieces}
    def find(k):
        while up[k] != k: up[k] = up[up[k]]; k = up[k]
        return k
    def tie(p, q): up[find(p)] = find(q)
    for j, ps in at.items():
        for q in ps[1:]: tie(q[0], ps[0][0])
        if j not in S and back(j) not in S:
            for q in at.get(back(j), ()): tie(q[0], ps[0][0])
    for p, q in clash: tie(p, q)
    parts = collections.defaultdict(list); [parts[find(k)].append(k) for k in pieces]
    if inner:
        come = collections.defaultdict(list); go = collections.defaultdict(list); [(go[a].append((0, b, 0)), come[b].append((0, a, 0))) for u in use.values() for a, b in u]; memo = {}
        def count(j, g):                                             # how many A and B stops lie behind a joint, or ahead of it
            if (j, g is go) not in memo: q = follow(g, {j}); memo[j, g is go] = [sum((back(s.at) if g is come else s.at) in q for s in stops if s.name[0] == c) for c in 'AB']
            return memo[j, g is go]
        def W(js): a, b = count(js[0], come), count(js[-1], go); return a[0] * b[1] + a[1] * b[0]
        for ks in parts.values():
            if len(ks) < 3 or all(k in wait for k in ks) or not any(fan[j] > 1 for k in ks for ab in use[k] for j in (ab[0], back(ab[1]))) and not any(k in bad for k in ks): continue
            for j, s in _inner({k: pieces[k] for k in ks}, {k: use[k] for k in ks}, S, spot, Y, W).items(): S[j] = 'chain'; spot[j] = s
    N = Fake(); N.mods = {'zone': Mod(True), 'way': Mod(False)}; N.zones = zones
    T = Track(dict(pieces), {k: 'zone' if k in wait else 'way' for k in pieces}, S, [(s.name, s) for s in stops], N, spot); T.use = use
    return T
def _back(grow, at, fan, plain, two, use, k, a, seen):
    out = []; j = back(a)                                            # walk away from the first joint, against the traffic
    while fan[j] == 1 and fan[back(j)] == 1:
        n, e, _ = at[j][0]
        if n not in plain or n in seen or two[n] != two[k] or (not two[k] and (back(e), back(j)) not in use[n]): break
        seen.add(n); out.append((n, j, e)); j = e
    return out
_seen = {}
class Small(sg.Yard):
    """One junction, with the places for signals as the whole network allows them (rails and signals next door count)."""
    def __init__(self, pieces, routes, held, given): self.given = given; super().__init__(pieces, routes, held)
    def _places(self): return {j: o for j, o in self.given.items() if j not in self.fixed}
def cuts_for(pieces, R, held, free, W, tries=400, slack=.004):
    """Which joints of a junction get a chain signal. A train let in by route r keeps route s shut until its tail has left the last block the
    two share, so the cost of a choice is the sum over pairs of routes of (how often) x (how far r must go to set s free). Searched by
    trying signals in many orders, each put wherever it still fits; then those that hardly help are taken out again."""
    import random
    Y = Small.__new__(Small); Y.pillars = (); Y.pieces = pieces; Y.at = collections.defaultdict(list); Y.near = collections.defaultdict(set)
    for k, p in pieces.items(): Y.at[back(p.a)].append((k, p.b)); Y.at[back(p.b)].append((k, p.a))
    clash = list(sg.overlaps(pieces)); [(Y.near[a].add(b), Y.near[b].add(a)) for a, b in clash]
    ids = {k: i for i, k in enumerate(pieces)}; n = len(ids); base = []; cut_at = collections.defaultdict(list); shut = {axis(j) for j in held}
    for j, ps in Y.at.items():
        for q in ps[1:]: base.append((ids[q[0]], ids[ps[0][0]]))
        for q in Y.at.get(back(j), ()):
            if axis(j) in shut: continue
            (cut_at[axis(j)] if axis(j) in free else base).append((ids[q[0]], ids[ps[0][0]]))
    base += [(ids[a], ids[b]) for a, b in clash]; edge = {(j, e): (ids[k], pieces[k].length) for j, v in Y.at.items() for k, e in v}
    way = []
    for js in R.values():
        d = 0.; w = []
        for e in zip(js, js[1:]): k, L = edge[e]; d += L; w.append((k, d))
        way.append(w)
    root0 = list(range(n))
    def find(up, k):
        while up[k] != k: up[k] = up[up[k]]; k = up[k]
        return k
    for a, b in base: root0[find(root0, a)] = find(root0, b)
    def cost(cuts):
        up = root0[:]
        for j, v in cut_at.items():
            if j not in cuts:
                for a, b in v: up[find(up, a)] = find(up, b)
        last = [{find(up, k): d for k, d in w} for w in way]; c = 0.
        for i, p in enumerate(last):
            for m, q in enumerate(last):
                if i != m:
                    far = max((d for b, d in p.items() if b in q), default=None)
                    if far is not None: c += W[i] * W[m] * (far + TRAIN)
        return c
    opts = [(j, k, o) for j, os in free.items() if cut_at.get(j) for k, o in enumerate(os)]; foe = collections.defaultdict(set)
    for i, (j, _, o) in enumerate(opts):
        for m in range(i): 
            if abs(j[0] - opts[m][0][0]) + abs(j[1] - opts[m][0][1]) < 12 and (opts[m][0] == j or Y.crowd(o, opts[m][2])): foe[i].add(m); foe[m].add(i)
    rnd = random.Random(1); order = list(range(len(opts)))
    def pick(order):
        got = set(); no = set()
        for i in order:
            if i not in no: got.add(i); no |= foe[i]
        return got
    if not order: return {}
    memo = {}
    def value(got):
        c = frozenset(opts[i][0] for i in got)
        if c not in memo: memo[c] = cost(c)
        return memo[c]
    now = pick(order); best = value(now)
    for _ in range(tries):
        new = order[:]; i = new.pop(rnd.randrange(len(new))); new.insert(0 if rnd.random() < .7 else rnd.randrange(len(new) + 1), i); g = pick(new); v = value(g)
        if v <= best: order, now, best = new, g, v
    for i in sorted(now, key=lambda i: rnd.random()):
        if value(now - {i}) <= best * (1 + slack): now = now - {i}; best = value(now)
    out = {}; [out.update(opts[i][2]) for i in now]; return out
def _inner(pieces, use, S, spot, Big, W=lambda js: 1.):
    """The chain signals inside one junction. Junctions of the same shape are worked out once."""
    x0, y0 = min(int(p.x) // 2 * 2 for p in pieces.values()), min(int(p.y) // 2 * 2 for p in pieces.values()); f = lambda j, s=-1: (j[0] + s * x0, j[1] + s * y0, *j[2:])
    held = {j: spot[j] for k in pieces for ab in use[k] for q in ab for j in (q, back(q)) if j in S}
    free = {}
    for j in {axis(q) for u in use.values() for ab in u for q in ab} & set(Big.places):
        if j in S or back(j) in S or any(k not in pieces for i in (j, back(j)) for k, _ in Big.at.get(i, ())): continue
        o = [o for o in Big.places[j] if not Big.crowd(o, {q: spot[q] for q in Big.close(j) if q in spot})]
        if o: free[j] = o
    key = (frozenset((f(j), tuple(tuple(sorted((f(i), f(s)) for i, s in o.items())) for o in os)) for j, os in free.items()), frozenset(f((k[1], k[2], k[0], k[3])) for k in pieces), frozenset((f(a), f(b)) for u in use.values() for a, b in u), frozenset((f(j), f(s)) for j, s in held.items()))
    ends = sorted({q for u in use.values() for ab in u for q in ab if q in S or back(q) in S}); key += (tuple(W((q, q)) for q in ends),)
    if key not in _seen:
        go = collections.defaultdict(list)
        for k, u in use.items():
            for a, b in u: go[a].append(b)
        into = {b for u in use.values() for _, b in u}; starts = [j for j in go if j in S or j not in into]; R = {}
        def walk(path):
            j = path[-1]
            if len(path) > 1 and (j in S or not go.get(j)): R[f'{len(R):04}'] = tuple(path); return
            for e in go[j]:
                if e not in path: walk(path + [e])
        for s in sorted(starts): walk([s])
        got = cuts_for(pieces, R, held, free, [W(js) for js in R.values()])
        _seen[key] = {f(j): f(s) for j, s in got.items()}
    return {f(j, 1): f(s, 1) for j, s in _seen[key].items()}
class Places(sg.Yard):
    """Every joint of a whole network that a signal fits at, without the search over routes."""
    def __init__(self, pieces, used, clash):
        self.pillars = (); self.pieces, self.fixed, self.held = pieces, set(), {}; self.at = collections.defaultdict(list)
        for k, p in pieces.items(): self.at[back(p.a)].append((k, p.b)); self.at[back(p.b)].append((k, p.a))
        self.used = used; near = self.near = collections.defaultdict(set)
        for a, b in clash: near[a].add(b); near[b].add(a)
        self.places = self._places(); self.cell = collections.defaultdict(list)
        for j in used: self.cell[int(j[0] // 8), int(j[1] // 8)].append(j)
    def close(self, j): return [q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in self.cell.get((int(j[0] // 8) + a, int(j[1] // 8) + b), ())]
class BayShort(ValueError):
    """No signal fits so that a train has room behind it in this station's bay."""
def fitted(rails, **kw):
    """compile(rails({})), with a rail more in every bay that turns out too short. rails: {station: rails more} -> Rails"""
    more = collections.Counter()
    while True:
        try: return compile(rails(more), **kw)
        except BayShort as e:
            more[str(e)] += 1
            if more[str(e)] > 6: raise
def verify(T):
    """What the argument against lock-ups needs, read off the finished track: every block behind a rail signal holds a train, is a
    bay or has one direction, has no crossing in it, and every stop can be reached. -> list of faults"""
    import model
    G = model.Graph(T); T.graph = G; out = [f'zone of {L:.0f} tiles at {j}' for j, L in G._short()]; by = collections.defaultdict(list); [by[b].append(k) for k, b in G.block.items()]
    home = set(G.home); size = collections.Counter(); [size.update({b: T.pieces[k].length}) for k, b in G.block.items()]
    out += [f'the bay of {n} is {size[b]:.0f} tiles long' for n, b in zip(G.names, G.home) if size[b] > FAR + 1]
    for j, kind in T.signals.items():
        if kind != 'rail': continue
        b = G.block[G.at[j][0][0]]; ks = by[b]
        if b in home: continue
        if any(len(T.use[k]) == 2 for k in ks): out.append(f'a zone driven both ways at {j}')
        if any(len(G.at[q]) > 1 for k in ks for ab in T.use[k] for q in (ab[0], back(ab[1])) if q not in T.signals and back(q) not in T.signals): out.append(f'a switch in the zone at {j}')
    kind = [s.name[0] for s in G.stops]; out += [f'no way from {G.stops[a].name} to {G.stops[b].name}' for a in range(len(kind)) for b in range(len(kind)) if kind[a] != kind[b] and (a, b) not in G.path]
    return out
