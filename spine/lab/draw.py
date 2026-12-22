"""A layout drawn as characters: python lab/draw.py out/F.fkp[,out/G.fkp] X0,Y0,X1,Y1"""
import sys
from fk.api import *
C, m = Catalog.load(), {}
ARROW = {0: "^", 4: ">", 8: "v", 12: "<", None: "^"}
SHOW = {"electromagnetic-plant": "E", "recycler": "R", "big-mining-drill": "D", "accumulator": "a", "boiler": "b", "steam-engine": "s", "foundry": "F",
        "chemical-plant": "C", "biochamber": "B", "cryogenic-plant": "Y", "pipe": "=", "pipe-to-ground": "o", "substation": "P", "roboport": "O", "splitter": "S"}
for f in sys.argv[1].split(","):
    l = read_layout(f)
    for e in l.entities.values():
        n = e.name
        ch = SHOW.get(n) or (ARROW[l.dir(e)] if "transport-belt" in n else "u" if "underground" in n else "i" if "inserter" in n else "P" if "pole" in n
                             else "c" if "chest" in n else "S" if "splitter" in n else "A")
        for c in l.cells(C, e):
            m[tuple(c)] = ch
x0, y0, x1, y1 = map(int, sys.argv[2].split(","))
print(f"x from {x0}")
for y in range(y0, y1 + 1):
    print("%5d " % y + "".join(m.get((x, y), ".") for x in range(x0, x1 + 1)))
