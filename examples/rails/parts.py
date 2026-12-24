"""Write tee.ent, split.ent and station.ent: rail modules of workbench/junction as entity lists a Literal brings in.

    python parts.py

The junction's inner chain signals are found by the generator. The signals at the ports are not here: the compile
stands them (RL12)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "workbench", "junction")]
from fk.facts.catalog import Catalog            # noqa: E402
from junctions import cross2, signalled         # noqa: E402
from kit import split, stub                     # noqa: E402

CAT = Catalog.load()
D16 = "N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split()


def line(name, x, y, d, label=""):
    cx, cy = CAT.origin_of(name, x, y, d)
    return f"{label}{name} {cx},{cy} {D16[d % 16]}"


def write(file, m):
    out = [line(p.name, p.x, p.y, p.d) for p in m.pieces.values()]
    out += [line("rail-chain-signal", *at) for at in m.inner.values()]
    out += [line("train-stop", *s.pos, s.d, "stop: ") for s in m.stops]
    with open(os.path.join(HERE, file), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


write("tee.ent", signalled(cross2("NES")))
write("split.ent", split())
write("station.ent", stub("", 14))
