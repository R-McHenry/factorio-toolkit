"""fk.rail.junction: the track of a junction, designed from where its ports stand (RL10).

Each way through a junction is a track from the joint a train comes in by to the joint it leaves by. A way has many
shapes: a turn can cut the corner or keep to its lane for longer, and lanes can be moved apart before they cross. What a junction
is worth is how many pairs of its ways can be driven at once, once signals stand in it (``signals``). So shapes are changed one
kind of way at a time while that number grows, from a few starts; at the same number the shorter ways win, then the fewer rails.
"""
from __future__ import annotations

# TEST: RL10 tests/test_rails.py Junctions: every way driven, the pairs at once, what is refused, the same when turned

import functools
import itertools
import math
from typing import NamedTuple

from . import track as T
from .route import NoRoute, route
from .signals import Yard, inner, overlaps

SPREAD = (0, 2, -2, 4, -4)      # how far a lane may be moved aside before the ways cross, in tiles, to the right
MOST = 48                       # shapes of one way that are looked at, the shortest first
TRIES = 60                      # choices, the best first, whose signals are placed until one keeps the pairs it promises
ALL = 400                       # combinations of shapes that are all looked at
STARTS = ((0, 0), (2, 0), (2, 2), (4, 0), (4, 4))       # where the search starts: how far straight and left ways, and right turns, are moved


class Way(NamedTuple):
    """One way through: the joint a train comes in by, the joint it leaves by, and its name."""
    name: str
    a: T.Joint
    b: T.Joint


class Shape(NamedTuple):
    steps: str
    spread: int                 # how far its lane is moved aside at the start
    length: float


class Junction(NamedTuple):
    pieces: tuple               # the rails, each once
    ways: dict                  # name -> joints as driven
    signals: dict               # joint as driven -> place of a chain signal
    pairs: tuple                # the pairs of ways that can be driven at once


def _shift(n):
    """The steps that move a track ``n`` tiles to the right."""
    if not n:
        return ""
    s = "R" + "S" * (abs(n) // 2 - 1) + "L"
    return s if n > 0 else s.translate(str.maketrans("LR", "RL"))


def _end(steps):
    return T.run(T.Joint(1, 0, 0), steps)[1][-1]


@functools.lru_cache(maxsize=None)
def _length(steps, h):
    return sum(p.length for p in T.run(T.Joint(*T.SPOT[h % 8], h), steps)[0])


@functools.lru_cache(maxsize=4096)
def shapes(dx, dy, h) -> tuple:
    """The shapes of a way from a joint heading north to the one ``dx, dy`` from it with heading ``h``, the shortest first."""
    if h == 12:                                                     # a left turn is a right one in a mirror
        flip = str.maketrans("LR", "RL")
        return tuple(Shape(s.steps.translate(flip), -s.spread, s.length) for s in shapes(-dx, dy, 4))
    out = {}

    def add(steps, spread):
        e = _end(steps)
        if (e.x - 1, e.y, e.h) == (dx, dy, h):
            out.setdefault(steps, Shape(steps, spread, _length(steps, 0)))
    if h == 0:
        for u in SPREAD:
            for v in {-u, dx - u}:
                a, b = _shift(u), _shift(v)
                free = -dy + _end(a + b).y
                if free >= 0 and free % 2 == 0:
                    n = free // 2
                    for i in {0, n // 2, n} if u == dx or not u else {0}:
                        add("S" * i + a + "S" * (n - i) + b if v else "S" * i + a + "S" * (n - i), u)
        for k in range(24):                                         # to one side at 45 degrees
            s = "RR" + "S" * k + "LL"
            if dx < 0:
                s = s.translate(str.maketrans("LR", "RL"))
            free = -dy + _end(s).y
            if abs(_end(s).x - 1) == abs(dx) and free >= 0:
                for i in {0, free // 4, free // 2}:
                    add("S" * i + s + "S" * (free // 2 - i), 0)
    elif h == 4:
        for u in SPREAD:
            for v in {0, -u}:
                a, b = _shift(u), _shift(v)
                for m in range(40):
                    e = _end(a + "RR" + "S" * m + "RR" + b)
                    p, q = -(dy - e.y), dx - (e.x - 1)
                    if p < 0 or q < 0:
                        break
                    if p % 2 == 0 and q % 2 == 0:
                        for a2 in {a + "S" * (p // 2), "S" * (p // 2) + a}:
                            add(a2 + "RR" + "S" * m + "RR" + "S" * (q // 2) + b, u)
    return tuple(sorted(out.values(), key=lambda s: (round(s.length, 3), s.steps)))


class _Search:
    def __init__(self, ways, blocked, held, free):
        self.ways, self.held, self.free = ways, held, free
        self.kinds = {}                                             # kind of way -> the names of its ways
        self.drawn = {}                                             # (name, steps) -> (pieces, joints)
        self.score, self.over, self.shared = {}, {}, {}
        self.looked = {}                                            # steps of a choice -> (its score, the choice)
        by, back = {}, {}
        for w in ways:                                              # a track used both ways is one track
            twin = next((o for o in ways if (o.a, o.b) == (w.b.back, w.a.back)), None)
            if twin is not None and twin.name < w.name:
                back[w.name] = twin.name
        self.back = back
        for w in ways:
            if w.name in back:
                continue
            k = -(w.a.h // 4) % 4
            x, y = T.turn(w.b.x - w.a.x, w.b.y - w.a.y, k)
            h = (w.b.h - w.a.h) % 16
            fit = []
            for s in shapes(x, y, h):
                ps, js = T.run(w.a, s.steps)
                if not any(c in blocked for p in ps for c in T.cells(p)) and not _over(ps):
                    self.drawn[w.name, s.steps] = ps, tuple(js)
                    fit.append(s)
                    if len(fit) >= MOST:
                        break
            if not fit:                                             # an odd corner: the shortest track there is
                try:
                    r = route(w.a, w.b, blocked)
                except NoRoute as err:
                    no = NoRoute(f"from {w.name.replace('>', ' to ')}: {err}")
                    no.way = w.name
                    raise no from None
                steps = " ".join("{}{},{}".format(*j) for j in r.tracks[0])
                self.drawn[w.name, steps] = r.pieces[0], r.tracks[0]
                fit = [Shape(steps, 0, r.cost)]
            by.setdefault((x, y, h, tuple(fit)), []).append(w.name)
        for i, ((_x, _y, h, fit), names) in enumerate(sorted(by.items(), key=lambda kv: kv[1])):
            self.kinds[i] = h, fit, names

    def yard(self, choice):
        pieces, ways, tracks = {}, {}, [(n, choice[i].steps) for i in self.kinds for n in self.kinds[i][2]]
        for t in tracks:
            ps, ways[t[0]] = self.drawn[t]
            pieces.update((p, p) for p in ps)
        for n, twin in self.back.items():
            ways[n] = tuple(j.back for j in reversed(ways[twin]))
        over = set()
        for t, u in itertools.combinations(tracks, 2):              # two tracks keep to where they are: looked at once
            self.touch(t, u)
            over.update(self.over[t, u])
        return Yard(pieces, ways, self.held, self.free, over)

    def value(self, choice, least=(-1, 0, 0)):
        """(pairs at once, less the length of the ways, less the rails): larger is better. None where it cannot be more than
        ``least``, which is told without looking at signals where too many of the ways touch."""
        key = tuple(choice[i].steps for i in self.kinds)
        if key not in self.score:
            short = -round(sum(choice[i].length * len(self.kinds[i][2]) for i in self.kinds), 3)
            rails = -len({p for i in self.kinds for n in self.kinds[i][2] for p in self.drawn[n, choice[i].steps][0]})
            if least[0] >= 0 and (self.apart(choice), short, rails) <= least:
                return None
            y = self.yard(choice)
            self.score[key] = len(y.together(y.places)), short, rails
            self.looked[key] = self.score[key], choice
        return self.score[key]

    def apart(self, choice):
        """The pairs of ways that share no rail and overlap nowhere: no signals give more."""
        tracks = [(n, choice[i].steps) for i in self.kinds for n in self.kinds[i][2]]
        tracks += [next(t for t in tracks if t[0] == twin) for twin in self.back.values()]
        return sum(not self.touch(t, u) for t, u in itertools.combinations(tracks, 2))

    def touch(self, t, u):
        if t == u:
            return True
        if (t, u) not in self.over:
            a, b = ({p: p for p in self.drawn[v][0]} for v in (t, u))
            self.over[t, u] = overlaps(a, b)
            self.shared[t, u] = not a.keys().isdisjoint(b)
        return self.shared[t, u] or bool(self.over[t, u])

    def climb(self, choice):
        """The best that changing one kind of way at a time comes to."""
        best, stay = self.value(choice), 0
        order = sorted(self.kinds, key=lambda i: -len(self.kinds[i][1]))
        while stay < len(order):
            i = order[0]
            order = order[1:] + [i]
            stay += 1
            for s in self.kinds[i][1]:
                other = {**choice, i: s}
                v = self.value(other, best)
                if v is not None and v > best:
                    best, choice, stay = v, other, 0
        return best, choice

    def run(self):
        if math.prod(len(fit) for _h, fit, _names in self.kinds.values()) <= ALL:
            top = -1, 0, 0
            for c in itertools.product(*(fit for _h, fit, _names in self.kinds.values())):
                c = dict(zip(self.kinds, c))
                top = max(top, self.value(c, (top[0] - 1, 0, 0) if top[0] > 0 else (-1, 0, 0)) or top)
        for wide, right in STARTS if not self.looked else ():
            start = {}
            for i, (h, fit, _names) in self.kinds.items():
                want = -wide if h == 12 else right if h == 4 else wide
                start[i] = next((s for s in fit if s.spread == want), fit[0])
            self.climb(start)
        best, tries = None, 0
        for v, c in sorted(self.looked.values(), key=lambda vc: vc[0], reverse=True):
            if best is not None and (v[0] <= best[0][0] or tries >= TRIES):
                break                                               # it cannot have more pairs than cutting everywhere gives
            tries += 1
            y = self.yard(c)
            ways = {w.name: y.shortest(w.a, w.b) for w in self.ways}
            if ways != y.ways:                                      # a train takes the shortest way there is, by whosever track
                y = Yard(y.pieces, ways, self.held, self.free)
            lights, pairs = inner(y)
            v = len(pairs), *v[1:]
            if best is None or v > best[0]:
                best = v, y, lights, tuple(pairs)
        _v, y, lights, pairs = best
        return Junction(tuple(sorted(y.pieces)), y.ways, lights, pairs)


def _over(ps):
    """Whether a track lies across itself."""
    return any(T.overlap(p, q) for i, p in enumerate(ps) for q in ps[i + 2:]
               if math.hypot(p.x - q.x, p.y - q.y) < 9)


def design(ways, blocked, held, free=lambda cell: True) -> Junction:
    """The rails and inner signals of a junction. ``ways`` are the ``Way`` a train must be able to drive; ``blocked`` the cells
    no rail may take, what lies outside the module among them; ``held`` is {joint: places} of the signals at the ports, and
    ``free`` says whether a signal may take a cell. ``NoRoute`` where a way has no track."""
    return _Search(tuple(sorted(ways)), blocked, held, free).run()
