"""fk.rail.track: joints and rail pieces. Points are the game's, whole numbers; a heading is 0 to 15, 0 north, 4 east."""
from __future__ import annotations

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


def turn(x, y, k):
    """A point ``k`` quarter turns clockwise about (0, 0)."""
    for _ in range(k % 4):
        x, y = -y, x
    return x, y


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


def hits(p, x, y) -> bool:
    """Whether a signal centred at (x, y) collides with piece ``p``."""
    return turn(x - p.x, y - p.y, -(p.d // 4) % 4) in D.HITS[p.name, p.d % 4]


def signal(j, facing=False):
    """Where the signal for a train crossing ``j`` stands: its centre and direction. ``facing``: opposite the other
    signal of a track used both ways."""
    x, y, d = D.OPPOSITE[(j[2] + 8) % 16] if facing else D.SIGNAL[j[2]]
    return j[0] + x, j[1] + y, d
