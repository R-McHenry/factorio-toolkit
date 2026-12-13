"""hourglass-wall's build script: the wall and the bench's routing box as cells to keep off (Z4,
Z5), then the corpus rounds (C6) until the judge says complete.

The wall is three cells thick (x 17..19) and runs from y=0 to y=39 with one free cell at y=19.
The bench routed inside the box (0, 0)..(36, 39); here the box is a ring of keep-off cells just
outside it, so a route cannot go round the wall's ends.
"""
import os
import sys
from dataclasses import replace

from fk.api import *  # noqa: F401,F403 - the steps
from fk.corpus.rounds import ROUNDS

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "design.fk")

X0, Y0, X1, Y1 = 0, 0, 36, 39           # the bench's routing box
WALL = {(x, y) for x in (17, 18, 19) for y in range(Y0, Y1 + 1) if y != 19}
RING = ({(x, Y0 - 1) for x in range(X0 - 1, X1 + 2)} | {(x, Y1 + 1) for x in range(X0 - 1, X1 + 2)}
        | {(X0 - 1, y) for y in range(Y0 - 1, Y1 + 2)} | {(X1 + 1, y) for y in range(Y0 - 1, Y1 + 2)})
KEEP_OFF = frozenset(WALL | RING)


def build(out=None):
    out = out or out_dir(os.path.join(HERE, "out"))
    d = elaborate(SOURCE)
    t = asks(d)
    standing = standing_layout(d, None)
    lay = j = None
    for options in ROUNDS:
        options = replace(options, keep_off=KEEP_OFF)
        r = route(d, standing, t, options=options)
        lay = r.layout
        j = judge(d, lay, t, routed=r, options=options)
        if j.verdict.complete:
            break
    write_layout(lay, os.path.join(out, "layout.fkp"))
    return j


if __name__ == "__main__":
    build()
