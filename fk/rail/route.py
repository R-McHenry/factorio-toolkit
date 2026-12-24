"""fk.rail.route: the track that joins two ports, found as the game's own rail planner finds it: a shortest-path search
over the rail pieces themselves. One track, or a pair laid together, right-hand running."""
from __future__ import annotations

import functools
import heapq
import itertools
import math
from typing import NamedTuple

from .track import Joint, cells, ends_of, hits, on_grid, overlap, run, signal, turn, turned, turned_cells

BEND = 3.0        # what a sixteenth of a turn costs beyond its length, in tiles
#: where the left track of a pair stands from the right one, by heading (north to the last before east); the rest by turning
PAIR = {0: ((-4, 0),), 1: ((-4, -2),), 2: ((-4, -2), (-2, -4), (-4, -4)), 3: ((-2, -4),)}


class Route(NamedTuple):
    tracks: tuple            # for each track its joints in the order driven, the first and the last included
    pieces: tuple            # for each track its pieces, in the same order
    cost: float
    looked: int              # places the search looked at


class NoRoute(Exception):
    """No track joins the two ports; the text says why."""


def _offsets(h):
    return tuple(turn(*o, h // 4) for o in PAIR[h % 4])


class _Move(NamedTuple):
    steps: tuple             # the steps of each track
    dx: int
    dy: int
    h: int
    o: int                   # which spacing the pair has after it
    cells: frozenset
    joints: tuple            # the joints it adds, from (0, 0)
    cost: float


def _move(starts, steps, o):
    got = [run(j, s) for j, s in zip(starts, steps)]
    ps = [p for g in got for p in g[0]]
    a, b = starts[0], got[0][1][-1]
    long = sum(p.length for p in ps) / len(starts)
    bends = sum(c != "S" for c in steps[0])
    return _Move(tuple(steps), b.x - a.x, b.y - a.y, b.h, o,
                 frozenset((x - a.x, y - a.y) for p in ps for x, y in cells(p)),
                 tuple((j.x - a.x, j.y - a.y, j.h) for g in got for j in g[1][1:]), long + BEND * bends)


@functools.lru_cache(maxsize=None)
def _moves(h, o, pair):
    """What can be laid next from a joint of heading ``h`` (and, for a pair, spacing ``o``)."""
    from .track import SPOT
    a = Joint(*SPOT[h % 8], h)
    if not pair:
        return tuple(_move((a,), (s,), 0) for s in "SLR")
    off = _offsets(h)[o]
    starts = (a, Joint(a.x + off[0], a.y + off[1], h))
    out = [_move(starts, ("S", "S"), o)]
    for s in ("RL", "LR"):
        if not any(overlap(p, q) for p in run(starts[0], s)[0] for q in run(starts[1], s)[0]):
            out.append(_move(starts, (s, s), o))
    for s, dh in (("R", 1), ("L", -1), ("RR", 2), ("LL", -2)):
        for o2, want in enumerate(_offsets((h + dh) % 16)):
            best = None
            for n in sorted(itertools.product(range(3), repeat=4), key=sum):
                if best and sum(n) >= sum(best[0]):
                    break
                sa, sb = "S" * n[0] + s + "S" * n[1], "S" * n[2] + s + "S" * n[3]
                (pa, ja), (pb, jb) = run(starts[0], sa), run(starts[1], sb)
                if (jb[-1].x - ja[-1].x, jb[-1].y - ja[-1].y) == want \
                        and not any(overlap(p, q) for p in pa for q in pb):
                    best = n, sa, sb
            if best:
                out.append(_move(starts, best[1:], o2))
    return tuple(out)


class _Crosses(NoRoute):
    """The shortest track lies across itself; ``cells``: where."""
    cells = frozenset()


def route(a, b, blocked, *, rails=(), cross=None, limit=400_000, again=12):
    """:func:`_route`, and where the shortest track would lie across itself, the shortest that keeps off that place.
    It is looked for with the first port turned north, so that a design turned gives the same track turned (G26)."""
    pair = isinstance(a[0], tuple)
    k = -(a[0] if pair else a)[2] // 4 % 4
    ends = [tuple(turned(Joint(*j), k) for j in e) if pair else turned(Joint(*e), k) for e in (a, b)]
    shut, rails = frozenset(turned_cells(blocked, k)), tuple(turned(p, k) for p in rails)
    for n in range(again + 1):
        try:
            r = _route(*ends, shut, rails=rails, cross=cross, limit=limit, back=-k)
            return r._replace(tracks=tuple(tuple(turned(j, -k) for j in t) for t in r.tracks),
                              pieces=tuple(tuple(turned(p, -k) for p in t) for t in r.pieces))
        except _Crosses as err:
            if n == again:
                raise
            shut |= err.cells
        except NoRoute:
            if n:
                raise NoRoute("no track found that does not cross itself: there is no room to turn") from None
            raise


def _route(a, b, blocked, *, rails, cross, limit, back):
    """The track from joint ``a`` (heading out of its port) to joint ``b`` (heading into the other). Each may be a
    pair of joints, the right-hand track first as driven from ``a``. ``blocked`` holds the cells that are taken.
    ``rails``: track that stands already; it is not touched, or crossed at ``cross`` tiles a time where that is given."""
    pair = isinstance(a[0], tuple)
    said = lambda v: "{},{}".format(*turned(v, back)[-3:-1])              # as it is written          # noqa: E731
    A, B = (tuple(Joint(*j) for j in e) if pair else (Joint(*e),) for e in (a, b))
    for j in A + B:
        if not on_grid(j):
            raise NoRoute(f"the rail end at {said(j)} is off the two-tile rail grid")
    start = (*A[0], 0)
    goal = (*B[0], 0)
    if pair:
        for ends, n in ((A, "first"), (B, "second")):
            d = (ends[1].x - ends[0].x, ends[1].y - ends[0].y)
            if ends[0].h != ends[1].h or ends[0].h % 2 or d not in _offsets(ends[0].h):
                raise NoRoute(f"the two tracks of the {n} port do not stand side by side as a pair does")
        start = (*A[0], _offsets(A[0].h).index((A[1].x - A[0].x, A[1].y - A[0].y)))
        goal = (*B[0], _offsets(B[0].h).index((B[1].x - B[0].x, B[1].y - B[0].y)))
    under, theirs = set(), set()
    for p in rails:
        under |= cells(p)
    if cross is not None:
        theirs = {(j[0], j[1], j[2] % 8) for p in rails for j in ends_of(p)}
    shut = blocked if cross is not None else blocked | under
    if _shut(tuple(j.back for j in reversed(B)), shut, pair) and not _shut(A, shut, pair):
        raise NoRoute(f"the way into the port at {said(B[0])} is closed")
    gx, gy, gh, _ = goal

    def left(x, y, h):
        t = abs((h - gh + 8) % 16 - 8)
        return math.hypot(gx - x, gy - y) * 0.995 + BEND * t

    seen, prev, looked = {start: 0.0}, {}, 0
    heap = [(left(*start[:3]), 0.0, start)]
    while heap:
        _, d, at = heapq.heappop(heap)
        if d > seen[at]:
            continue
        if at == goal:
            break
        looked += 1
        if looked > limit:
            raise NoRoute(f"no track found in {limit} places looked at")
        x, y, h, o = at
        for m in _moves(h, o, pair):
            to = (x + m.dx, y + m.dy, m.h, m.o)
            c = d + m.cost
            if c >= seen.get(to, math.inf):
                continue
            here = {(x + i, y + k) for i, k in m.cells}
            if not blocked.isdisjoint(here):
                continue
            if not under.isdisjoint(here):
                if cross is None or any((x + i, y + k, t % 8) in theirs for i, k, t in m.joints):
                    continue
                c += cross
                if c >= seen.get(to, math.inf):
                    continue
            seen[to] = c
            prev[to] = at, m
            heapq.heappush(heap, (c + left(*to[:3]), c, to))
    else:
        raise NoRoute(f"the way out of the port at {said(A[0])} is closed: only {looked} places can be reached from it"
                      + (", for there is no room to turn" if looked < 100 else ""))
    runs = []
    while at != start:
        at, m = prev[at]
        runs.append(m.steps)
    tracks, laid = [], []
    for i, j in enumerate(A):
        p, js = run(j, "".join(s[i] for s in reversed(runs)))
        laid.append(tuple(p))
        tracks.append(tuple(js))
    mine = [(k, p) for k, t in enumerate(laid) for p in enumerate(t)]
    for (ka, (na, p)), (kb, (nb, q)) in itertools.combinations(mine, 2):
        if (ka != kb or abs(na - nb) > 1) and overlap(p, q):
            err = _Crosses(f"the shortest track crosses itself near {said(p)}")
            err.cells = frozenset(cells(p) & cells(q)) or frozenset(cells(q))
            raise err
    return Route(tuple(tracks), tuple(laid), seen[goal], looked)


def _shut(ends, blocked, pair, enough=1500):
    """Whether only a few places can be reached from these ends. Where that is so of one port and not of the other, the
    one is walled in, which is told at once; where it is so of both, they may share a small box."""
    o = _offsets(ends[0].h).index((ends[1].x - ends[0].x, ends[1].y - ends[0].y)) if pair else 0
    seen = {(*ends[0], o)}
    todo = list(seen)
    while todo:
        x, y, h, o = todo.pop(0)
        for m in _moves(h, o, pair):
            to = (x + m.dx, y + m.dy, m.h, m.o)
            if to not in seen and blocked.isdisjoint((x + i, y + k) for i, k in m.cells):
                seen.add(to)
                todo.append(to)
                if len(seen) > enough:
                    return False
    return True


def block_signals(joints, pieces, free, others=(), every=24.0):
    """Joints along one track, driven one way, for a signal every ``every`` tiles or a little more: where its cell is
    free and it stands clear of every rail. Not at the two ends, which are the ports'."""
    out, since = [], 0.0
    near = tuple(pieces) + tuple(others)
    total = sum(p.length for p in pieces)
    gone = 0.0
    for j, p in zip(joints[1:-1], pieces):
        since += p.length
        gone += p.length
        if since < every or total - gone < every:
            continue
        x, y, d = signal(j)
        if free((math.floor(x), math.floor(y))) and not any(abs(q.x - x) < 6 and abs(q.y - y) < 6 and hits(q, x, y, d) for q in near):
            out.append(j)
            since = 0.0
    return out
