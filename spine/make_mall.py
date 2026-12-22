import re
from base import *
from make_lantern import ent


def ring(name, x0, x1, t, b, read):
    """ents/NAME.ent: a loop's belt, clockwise round x0..x1, t..b, without the tile that counts it"""
    loop = [(x, t, "E") for x in range(x0, x1)] + [(x1, y, "S") for y in range(t, b)] + [(x, b, "W") for x in range(x1, x0, -1)] + [(x0, y, "N") for y in range(b, t, -1)]
    ent(name, [f"$belt {x},{y} {d}" for x, y, d in loop if (x, y) != read])


if __name__ == "__main__":
    ring("mallring", 46, 86, 147, 153, (86, 149))
    ring("ring38", 0, 38, 0, 6, (38, 2))                           # the second mall's and the third's
    for name, n in (("shelf", 40), ("shelf38", 38)):
        ent(name, [f"$belt {x},0 E" for x in range(n)])
    late = ("outs", "stores", "shelfs", "st", "br", "so", "rc", "i9")
    under = Scoped((), nets=tuple((n, ("shelfs",)) for n in ("copper", "steel", "stone", "brick")))        # these pass under the south shelf
    d, lay = district("mall", pole=WOOD, box=(44, 140, 93, 163), options=dict(cross=under))
    first = [p for p in d.instances if "/" not in p and p not in late and not re.fullmatch("s[0-9]+", p)]
    part("mall1", d, lay, first, nets=["iron", "circuit", "copper"])
