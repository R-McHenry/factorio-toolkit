"""fk.rail.signals: chain signals inside a junction, so that trains whose ways do not meet drive at once (RL15).

Rails that touch or overlap are one block unless a signal parts them, and one train at a time is in a block. Two ways can
be driven at once when they have no block in common. A joint can be cut, by a signal, where one stands clear of every rail and
speaks for that joint alone. Cutting every such joint gives the smallest blocks the track allows, and so the most
pairs of ways that can be driven at once; then the fewest cuts that keep those pairs are looked for.
"""
from __future__ import annotations

# TEST: RL15 tests/test_rails.py InnerSignals: the blocks, the pairs, the fewest signals, what keeps one out

import collections
import functools
import heapq
import itertools
import math

from . import track as T

#: direction of a signal -> every joint it may speak for: the heading, and its place from the joint
SPEAKS = {d: tuple((h, x, y) for h, at in T.D.PLACES.items() for x, y, e in at if e == d) for d in range(16)}
EFFORT = 400_000        # sets of cuts looked at before the smallest found is taken


def axis(j):
    """A joint, whichever way it is crossed."""
    return j if j.h < 8 else j.back


def _behind(j, place):
    """Whether a signal for joint ``j`` at ``place`` belongs to the rail that ends there, or to the one that begins."""
    n = T.D.PLACES[j.h].index((place[0] - j.x, place[1] - j.y, place[2]))
    return n == 0 or (n == 2 and j.h % 4 == 1)


def overlaps(pieces, others=None):
    """The pairs of keys of pieces that overlap and are not joined: within ``pieces``, or of one with one of ``others``."""
    spot = collections.defaultdict(list)
    for k, p in (pieces if others is None else others).items():
        spot[p.x // 12, p.y // 12].append((k, p, {e.back for e in T.ends_of(p)}))
    out = []
    for a, p in pieces.items():
        x, y, ends = p.x // 12, p.y // 12, set(T.ends_of(p))
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for b, q, theirs in spot.get((x + i, y + j), ()):
                    if (others is not None or a < b) and p != q and not ends & theirs and T.overlap(p, q):
                        out.append((a, b))
    return out


class Yard:
    """Rails, the ways over them, and what a signal at any joint does to the blocks.

    ``pieces`` is {key: Piece}; ``ways`` is {name: joints as driven}, over those pieces; ``held`` is {joint: places}, where
    signals stand or will, at the ends of the ways; ``free`` says of a cell whether a signal may take it. ``over``: the pairs of
    pieces that overlap, where they are known (``overlaps``)."""

    def __init__(self, pieces, ways, held, free=lambda cell: True, over=None):
        self.pieces, self.ways, self.held = pieces, ways, held
        self.ends = {axis(j) for j in held}
        self.at = collections.defaultdict(list)                     # joint -> [(piece, the joint it leads to)]
        for k, p in pieces.items():
            a, b = T.ends_of(p)
            self.at[a.back].append((k, b))
            self.at[b.back].append((k, a))
        self.joints = {i for j in self.at for i in (j, j.back)}
        self.track = {n: frozenset(k for a, b in zip(js, js[1:]) for k, to in self.at[a] if to == b) for n, js in ways.items()}
        self.near = collections.defaultdict(set)                    # piece -> those it overlaps and is not joined to
        for a, b in overlaps(pieces) if over is None else over:
            self.near[a].add(b)
            self.near[b].add(a)
        self.pairs = list(itertools.combinations(sorted(ways), 2))
        self.places = self._places(free)
        self._links = None

    @functools.cached_property
    def rivals(self):
        """{joint: those that cannot have a signal beside its own}."""
        out = collections.defaultdict(set)
        for a, b in itertools.combinations(sorted(self.places), 2):
            if abs(a.x - b.x) + abs(a.y - b.y) < 12 and all(
                    self.crowd(v, w) for v in self.places[a] for w in self.places[b]):
                out[a].add(b)
                out[b].add(a)
        return out

    def shortest(self, a, b):
        """The joints of the shortest way from joint ``a`` to joint ``b``, the one a train takes, or None."""
        far, came, heap = {a: 0.0}, {}, [(0.0, a)]
        while heap:
            d, j = heapq.heappop(heap)
            if j == b:
                out = [j]
                while j != a:
                    j = came[j]
                    out.append(j)
                return tuple(reversed(out))
            if d > far[j]:
                continue
            for k, to in self.at.get(j, ()):
                c = d + self.pieces[k].length
                if c < far.get(to, math.inf):
                    far[to], came[to] = c, j
                    heapq.heappush(heap, (c, to))
        return None

    def _rails(self, j):
        return {k for i in (j, j.back) for k, _to in self.at.get(i, ())}

    def _tied(self, j, place):
        """The rails a signal for ``j`` at ``place`` belongs to."""
        return {k for k, _to in self.at.get(j.back if _behind(j, place) else j, ())}

    def crowd(self, v, w):
        """Whether the signals of two joints ({joint: place} each) are in each other's way. Measured: the game refuses two
        on one tile, two for joints of one rail nearer than 1.5 tiles, and two that belong to one rail nearer than 2.3."""
        for i, s in v.items():
            for j, t in w.items():
                d = math.hypot(s[0] - t[0], s[1] - t[1])
                if d >= 2.3:
                    continue
                if d < 0.5 or (d < 1.5 and self._rails(i) & self._rails(j)) or (
                        self._tied(i, s) & self._tied(j, t)):
                    return True
        return False

    def _places(self, free):
        """{joint that can be cut: [{joint as driven: place}, ...]}, every way to stand its signals."""
        always, facing = set(), {}
        for p in self.pieces.values():
            every, one, ways = T.shut(p)
            always |= every
            if one:
                facing.setdefault(one, set()).update(ways)

        def clear(j, s):
            """Whether a signal at ``s`` has room and speaks for joint ``j`` alone."""
            x, y, d = s
            return (x, y) not in always and d % 4 not in facing.get((x, y), ()) and free((math.floor(x), math.floor(y))) and not any(
                i in self.joints and i != j for i in ((x - dx, y - dy, h) for h, dx, dy in SPEAKS[d]))
        used = {j for js in self.ways.values() for j in js}
        held = collections.defaultdict(list)                        # a cell -> the signals at the ends near it
        for j, places in self.held.items():
            for s in places:
                for i, k in itertools.product(range(-3, 4), repeat=2):
                    held[math.floor(s[0]) + i, math.floor(s[1]) + k].append({j: s})
        out = {}
        for j in {axis(j) for j in used} - self.ends:
            ahead, behind = self.at.get(j), self.at.get(j.back)
            if not ahead or not behind:
                continue
            # a third rail over both sides ties them whatever is cut, and the game refuses a signal there
            if any(p == q or self.near[p] & self.near[q] for p, _ in ahead for q, _ in behind):
                continue
            driven = [i for i in (j, j.back) if i in used]
            if len(driven) == 1:
                opts = [{driven[0]: s} for s in T.places(driven[0])]
            else:                                                   # used both ways: a pair, face to face at one rail end
                opts = [{i: T.signal(i), i.back: T.signal(i.back, facing=True)} for i in (j, j.back)]
            opts = [o for o in opts if all(clear(i, s) and not any(
                self.crowd({i: s}, h) for h in held.get((math.floor(s[0]), math.floor(s[1])), ())) for i, s in o.items())]
            if opts:
                out[j] = opts
        return out

    def blocks(self, cuts):
        """{piece: the block it is in} with signals at ``cuts`` and at the ends."""
        cuts = self.ends | set(cuts)
        up = {k: k for k in self.pieces}

        def find(k):
            while up[k] != k:
                up[k] = up[up[k]]
                k = up[k]
            return k
        for j, on in self.at.items():
            first = find(on[0][0])
            for k, _to in on[1:]:
                up[find(k)] = first
            if axis(j) not in cuts:
                for k, _to in self.at.get(j.back, ()):
                    up[find(k)] = find(first)
        for a, others in self.near.items():
            for b in others:
                up[find(a)] = find(b)
        return {k: find(k) for k in self.pieces}

    def together(self, cuts):
        """The pairs of ways that can be driven at once."""
        block = self.blocks(cuts)
        on = {n: {block[k] for k in ks} for n, ks in self.track.items()}
        return [(a, b) for a, b in self.pairs if not on[a] & on[b]]

    def apart(self):
        """The pairs that share no rail and overlap nowhere: no signals can give more."""
        return [(a, b) for a, b in self.pairs if not any(k in self.track[b] or self.near[k] & self.track[b] for k in self.track[a])]

    def stand(self, cuts):
        """{joint as driven: place} for the signals of ``cuts``, none in the way of another, or None."""
        order, out = sorted(cuts, key=lambda j: (len(self.places[j]), j)), []

        def go(i):
            if i == len(order):
                return True
            for o in self.places[order[i]]:
                if not any(self.crowd(o, p) for p in out):
                    out.append(o)
                    if go(i + 1):
                        return True
                    out.pop()
            return False
        return {j: s for o in out for j, s in o.items()} if go(0) else None

    # -- the fewest cuts ----------------------------------------------------------------------------
    def _tie(self, cuts, a, b):
        """The joints to choose from on a way that ties way ``a``'s blocks to way ``b``'s past ``cuts``, as few as can
        be: one of them has to be cut. None where nothing ties them."""
        if self._links is None:
            self._links = collections.defaultdict(list)             # piece -> [(piece tied to it, the joint to cut or None)]

            def tie(p, q, j):
                self._links[p].append((q, j))
                self._links[q].append((p, j))
            for j, on in self.at.items():
                for k, _to in on[1:]:
                    tie(on[0][0], k, None)
                if j.h < 8 and j not in self.ends and self.at.get(j.back):
                    tie(on[0][0], self.at[j.back][0][0], j if j in self.places else None)
            for p, others in self.near.items():
                for q in others:
                    if p < q:
                        tie(p, q, None)
        far = {k: 0 for k in sorted(self.track[a])}
        came, todo = {k: None for k in far}, collections.deque(far)
        while todo:
            k = todo.popleft()
            for m, j in self._links[k]:
                if j in cuts:
                    continue
                d = far[k] + (j is not None)
                if d < far.get(m, math.inf):
                    far[m], came[m] = d, (k, j)
                    (todo.append if j is not None else todo.appendleft)(m)
        ends = [k for k in self.track[b] if k in far]
        if not ends:
            return None
        k, out = min(ends, key=lambda k: (far[k], k)), set()
        while came[k]:
            k, j = came[k]
            if j is not None:
                out.add(j)
        return frozenset(out)

    def fewest(self, want, effort=EFFORT):
        """The fewest joints to cut so that every pair of ``want`` can be driven at once, or None. Each round solves for the
        ties found so far, then looks for those it missed."""
        ties = set()
        while True:
            cuts = _smallest(ties, self.rivals, effort)
            if cuts is None:
                return None
            new = set()
            for a, b in want:
                more = set(cuts)
                while (t := self._tie(more, a, b)) is not None:     # several ties a round, each past the last one's joints
                    if not t:
                        return None
                    new.add(t)
                    more |= t
            if not new:
                return cuts if self.stand(cuts) is not None else None
            ties |= new


def _smallest(sets, rivals, effort):
    """A smallest set that meets every one of ``sets`` and holds no two rivals, or None."""
    best, size, clock = None, math.inf, effort

    def go(left, chosen):
        nonlocal best, size, clock
        clock -= 1
        if clock < 0:
            return
        if not left:
            if len(chosen) < size:
                best, size = set(chosen), len(chosen)
            return
        seen, low = set(), 0                                        # sets with nothing in common need one each
        for s in left:
            if not s & seen:
                seen |= s
                low += 1
        if len(chosen) + low >= size:
            return
        n = collections.Counter(j for s in left for j in s)
        first = min(left, key=lambda s: (len(s), -max(n[j] for j in s), sorted(s)))
        gone = set()
        for j in sorted(first, key=lambda j: (-n[j], j)):           # j in, and those tried before it out
            out = gone | rivals.get(j, set())
            rest = [s - out for s in left if j not in s]
            if all(rest):
                go(sorted(set(rest), key=lambda s: (len(s), sorted(s))), chosen + [j])
            gone.add(j)
    order = sorted(sets, key=lambda s: (len(s), sorted(s)))
    go([s for i, s in enumerate(order) if not any(t < s for t in order[:i])], [])
    return best


def inner(yard):
    """({joint as driven: place}, the pairs of ways that can be driven at once): the fewest chain signals that let the
    most pairs through. Where the signals for all of those get in each other's way, pairs are added one by one while they can
    all be had: none can be added to the result."""
    want = yard.together(yard.places)
    cuts = yard.fewest(want)
    if cuts is None:
        have, cuts = [], set()
        for p in want:
            more = yard.fewest([*have, p], EFFORT // 20)
            if more is not None:
                cuts = more
                have.append(p)
    return yard.stand(cuts), yard.together(cuts)
