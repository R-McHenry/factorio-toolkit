"""bay-yelbay's build script: the bay's box (the design's area, 0,0 to 33,127) as a ring of
keep-off cells just outside it (Z4, Z5), then the corpus rounds (C6) until the judge says complete.

The ring is there because the router lays route pieces outside the design's area (I1): without
it, the lane pair that joins the structures and the units onto the lines' west belts runs out
past the east edge, through the cells outside the h_lds port where its outside connection (and
the oracle's stand-in) stands, and the oracle cannot supply h_lds. Repro:
C:\\Users\\Admin\\AppData\\Local\\Temp\\claude\\s\\304656805346\\scratchpad\\corpus10\\repro_yel.
"""
import os
from dataclasses import replace

from fk.api import *  # noqa: F401,F403 - the steps
from fk.corpus.rounds import ROUNDS

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "design.fk")

X0, Y0, X1, Y1 = 0, 0, 33, 127          # the design's box
RING = frozenset({(x, Y0 - 1) for x in range(X0 - 1, X1 + 2)}
                 | {(x, Y1 + 1) for x in range(X0 - 1, X1 + 2)}
                 | {(X0 - 1, y) for y in range(Y0 - 1, Y1 + 2)}
                 | {(X1 + 1, y) for y in range(Y0 - 1, Y1 + 2)})


def build(out=None):
    out = out or out_dir(os.path.join(HERE, "out"))
    d = elaborate(SOURCE)
    t = asks(d)
    standing = standing_layout(d, None)
    lay = j = None
    for n, options in enumerate(ROUNDS, 1):
        options = replace(options, keep_off=RING)
        r = route(d, standing, t, options=options)
        lay = r.layout
        j = judge(d, lay, t, routed=r, options=options)
        if j.verdict.complete:
            print(f"complete at round {n}")
            break
    write_layout(lay, os.path.join(out, "layout.fkp"))
    return j


if __name__ == "__main__":
    build()
