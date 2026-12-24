"""fk.rail.track: joints and rail pieces. Points are the game's, whole numbers; a heading is 0 to 15, 0 north, 4 east."""
from __future__ import annotations

# TEST: RL1 RL3 tests/test_rails.py TheGrid: one place for each rail; a signal clear of the rails

import functools
from typing import NamedTuple

from fk.facts import raildata as D
from fk.facts import railtiles

SYMMETRIC = ("straight-rail", "half-diagonal-rail")
LENGTH = {"straight-rail": 2.0, "curved-rail-a": 5.13, "curved-rail-b": 4.5, "half-diagonal-rail": 4.47}


class Joint(NamedTuple):
    x: int
    y: int
    h: int

    @property
    def back(self):
        """The same joint, crossed the other way."""
        return Joint(self.x, self.y, (self.h + 8) % 16)


class Piece(NamedTuple):
    name: str
    x: int
    y: int
    d: int

    @property
    def length(self):
        return LENGTH[self.name] * (1.414 if self.name == "straight-rail" and self.d % 4 else 1)


#: heading -> the one spot of the two-tile rail grid a joint of that heading stands on
SPOT = {0: (1, 0), 1: (0, 1), 2: (1, 1), 3: (1, 0), 4: (0, 1), 5: (1, 0), 6: (1, 1), 7: (0, 1)}


def on_grid(j) -> bool:
    return (j[0] % 2, j[1] % 2) == SPOT[j[2] % 8]


def off_joint(j):
    """How far a joint is from its spot of the grid: (0 or 1, 0 or 1)."""
    return tuple((s - v) % 2 for s, v in zip(SPOT[j[2] % 8], j))


#: (rail, direction) -> its one spot of the grid
PLACE = {(n, d): ((SPOT[h % 8][0] + px) % 2, (SPOT[h % 8][1] + py) % 2)
         for (h, _s), (n, px, py, d, *_to) in D.STEP.items()}


def off_grid(p):
    """How far a piece is from its spot of the grid: (0 or 1, 0 or 1)."""
    want = PLACE.get((p.name, p.d % 8 if p.name in SYMMETRIC else p.d), (p.x, p.y))
    return (want[0] - p.x) % 2, (want[1] - p.y) % 2


def turn(x, y, k):
    """A point ``k`` quarter turns clockwise about (0, 0)."""
    for _ in range(k % 4):
        x, y = -y, x
    return x, y


def turned(v, k):
    """A joint or a piece ``k`` quarter turns clockwise about the point (0, 0)."""
    x, y = turn(v[-3], v[-2], k)
    if isinstance(v, Piece):
        d = (v.d + 4 * k) % 16
        return Piece(v.name, x, y, d % 8 if v.name in SYMMETRIC else d)
    return Joint(x, y, (v[2] + 4 * k) % 16)


def turned_cells(cells, k):
    """Cells turned the same way: a cell is the corners (x, y) to (x + 1, y + 1)."""
    for _ in range(k % 4):
        cells = {(-y - 1, x) for x, y in cells}
    return cells


def step(j, s):
    """The piece laid from joint ``j`` by step ``s`` (S straight, L or R a sixteenth of a turn) and the joint it ends at."""
    n, px, py, d, gx, gy, gh = D.STEP[j[2], s]
    return Piece(n, j[0] + px, j[1] + py, d), Joint(j[0] + gx, j[1] + gy, gh)


def run(j, steps):
    """The pieces of a run of steps from ``j``, and every joint on the way, the first and the last included."""
    pieces, joints = [], [Joint(*j)]
    for s in steps:
        p, j = step(j, s)
        pieces.append(p)
        joints.append(j)
    return pieces, joints


def cells(p):
    """The cells a piece takes."""
    return {(p.x + dx, p.y + dy) for dx, dy in railtiles.shape(p.name, p.d)}


def overlap(p, q) -> bool:
    """Whether two pieces that are not joined overlap: the game keeps them in one block."""
    k = -(p.d // 4) % 4
    e = (q.d + 4 * k) % 16
    return turn(q.x - p.x, q.y - p.y, k) in D.CLASH.get((p.name, p.d % 4, q.name, e % 8 if q.name in SYMMETRIC else e), ())


@functools.lru_cache(maxsize=1 << 16)
def shut(p):
    """The places a signal cannot stand for piece ``p``: ({centre}, its one centre that some directions alone collide at or
    None, those directions modulo 4)."""
    k, key = p.d // 4 % 4, (p.name, p.d % 4)
    at = lambda c: (p.x + turn(*c, k)[0], p.y + turn(*c, k)[1])                                         # noqa: E731
    one, ways = D.HITS_FACING.get(key, (None, ()))
    return frozenset(map(at, D.HITS.get(key, ()))), at(one) if one else None, ways


def hits(p, x, y, d) -> bool:
    """Whether a signal centred at (x, y) with direction ``d`` collides with piece ``p``."""
    always, one, ways = shut(p)
    return (x, y) in always or ((x, y) == one and d % 4 in ways)


def signal(j, facing=False):
    """Where the signal for a train crossing ``j`` stands: its centre and direction. ``facing``: opposite the other
    signal of a track used both ways."""
    x, y, d = D.OPPOSITE[(j[2] + 8) % 16] if facing else D.SIGNAL[j[2]]
    return j[0] + x, j[1] + y, d


def stop_joint(x, y, d):
    """The joint the front of a train stands at when it is stopped by a train stop centred at (x, y): the stop is
    right of the track, its direction the train's."""
    dx, dy = turn(-2, -1, d // 4)
    return Joint(x + dx, y + dy, d)


def places(j):
    """Every place a signal that a train crossing ``j`` obeys may stand: its centre and direction."""
    return [(j[0] + x, j[1] + y, d) for x, y, d in D.PLACES[j[2]]]


_ENDS = {(n, d): (Joint(-px, -py, (h + 8) % 16), Joint(gx - px, gy - py, gh))
         for (h, _s), (n, px, py, d, gx, gy, gh) in D.STEP.items()}


def ends_of(p):
    """The two joints of a piece, each heading out of it."""
    got = _ENDS.get((p.name, p.d % 8 if p.name in SYMMETRIC else p.d))
    if got is None:
        raise ValueError(f"a {p.name} has no direction {p.d}")
    return tuple(Joint(p.x + j.x, p.y + j.y, j.h) for j in got)
