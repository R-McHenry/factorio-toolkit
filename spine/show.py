"""A layout as characters: python show.py NAME [X0,Y0,X1,Y1]"""
import sys
from base import *
SIGN = {"transport-belt": None, "underground-belt": "u", "splitter": "s", "inserter": "i", "long-handed-inserter": "l", "fast-inserter": "f",
        "pipe": "=", "pipe-to-ground": "g", "medium-electric-pole": "P", "small-electric-pole": "p", "big-electric-pole": "B", "substation": "Q"}
lay = read_layout(os.path.join(OUT, sys.argv[1] + ".fkp"))
at = {}
for e in lay.entities.values():
    s = SIGN.get(e.name, e.name[0].upper())
    for c in lay.cells(CAT, e):
        at[tuple(c)] = s or "^>v<"[(lay.dir(e) or 0) // 4]
box = list(map(int, sys.argv[2].split(","))) if len(sys.argv) > 2 else [min(c[0] for c in at), min(c[1] for c in at), max(c[0] for c in at), max(c[1] for c in at)]
print("x from", box[0])
for y in range(box[1], box[3] + 1):
    print(f"{y:4} " + "".join(at.get((x, y), ".") for x in range(box[0], box[2] + 1)))
