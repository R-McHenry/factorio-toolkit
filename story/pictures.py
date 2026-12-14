"""Draws pictures of five of the story's builds on their ground (V1-V3): out/i0m0.png (the
seed), out/i4m1.png, out/i5m2.png (the spine red), out/i6m2.png (the spine widened),
out/i8m3.png (the end), from the layouts and ground.txt.

    python story/pictures.py [NAME ...]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                                   # the repo

from fk.api import elaborate, picture, read_layout, read_terrain, force    # noqa: E402

BUILDS = ("i0m0", "i4m1", "i5m2", "i6m2", "i8m3")
#: the cells drawn: the whole factory of the last build, so the four pictures line up
BOX = (-66, -36, 90, 46)
ZOOM = 16


def main(names):
    force(research="all")
    ground = read_terrain(os.path.join(HERE, "ground.txt"))
    for name in names:
        lay = read_layout(os.path.join(HERE, "out", name + ".fkp"))
        p = picture(lay, os.path.join(HERE, "out", name + ".png"), box=BOX, zoom=ZOOM,
                    terrain=ground)
        print(f"{name}: drawn {p.drawn} {p.size} entities {p.entities} built {p.built} "
              f"refused {len(p.refused)} {p.why}".rstrip(), flush=True)
        for r in p.refused[:5]:
            print(f"  refused {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or BUILDS))
