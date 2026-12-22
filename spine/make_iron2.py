"""The far iron patch: its lines to the ore trunk, their poles and roboports, then the field."""
from base import *
from trail import *
from make_all import ORDER
from make_lantern import ent

ROWS = [  # the field's row, the trunk's row, where it comes down, its first row under the trunk (none: the fourth column's own)
    (-43, 31, 104, 37), (-50, 30, 88, 37), (-57, 29, 76, 38), (-64, 28, 63, None)]
PORTS = [(145, 20), (190, 10), (232, -20), (268, -50)]
before = ORDER[:ORDER.index("iron2")]
stands = Stands(before)
field = rect(274, -68, 308, -39)
bad = HARD | stands.cells | field
L, turn = [], 216
for y, row, x, out in ROWS:
    way = []            # west, south, west: each line turns further west than the one below it
    for a, b, start, end in [((273, y), (turn, y), "W", "S"), ((turn, y + 1), (turn, row), "S", "W"), ((turn - 1, row), (x, row), "W", "S")]:
        way += trail(a, b, bad | {c for c, _, _ in way}, start, end)
    turn -= 3
    bad = bad | {c for c, _, _ in way}
    dive = 32 if x > 63 else 33           # under the ore trunk, and into the column's own ore at a splitter
    L += belts(way) + [f"transport-belt {x},{r} S" for r in range(row + 1, dive)]
    if out:
        L += [f"join{out}{x}: splitter {x if x > 100 else x - 1},{out + 1} S"]
    if out == 37:                           # the longer dives are fast ones, pasted with the fourth column
        L += [f"underground-belt {x},{dive} S ug=in", f"underground-belt {x},{out} S ug=out"]
    bad = bad | rect(x, row, x, 39)
    print(f"row {y}: {len(way)} belts")
# the four rows are not worth the same (the southern one is a third of the others), and steel lives on one column alone: a balancer where
# they run side by side, Rory's (ents/rory4.ent, C:/fk/corpus), turned to run west: its cell (x, y) comes to (BX + y, 31 - x)
BX, WEST = 160, dict(zip("NESW", "WNES"))
over = rect(BX, 28, BX + 14, 31)
at = lambda l: tuple(map(int, l.split(": ")[-1].split()[1].split(",")))
L = [l for l in L if at(l) not in over]
for l in open(os.path.join(HERE, "ents", "rory4.ent"), encoding="utf8"):
    w = l.split()
    if w and w[0][0] != "#":
        x, y = map(int, w[1].split(","))
        L.append(" ".join([w[0], f"{BX + y},{31 - x}", WEST[w[2]]] + w[3:]))
stop = []
for p in PORTS:
    q = next((x, y) for r in range(0, 20) for x, y in sorted(rect(p[0] - r, p[1] - r, p[0] + r, p[1] + r)) if not rect(x - 2, y - 2, x + 1, y + 1) & bad)
    stop.append(q)
    bad = bad | rect(q[0] - 2, q[1] - 2, q[0] + 1, q[1] + 1)
L += [f"roboport {x},{y}" for x, y in stop] + [f"big-electric-pole {x},{y}" for x, y in poles(way, bad)]
L += ["big-electric-pole 193,13"]            # the second port's power, from where the first port's robots reach (up to x 199)
print("roboports", stop)
ent("iron2", L)
d, lay = district("iron2", box=(60, -72, 312, 40), edit=worked_out(), later={"iron2_join": ["lines/join"]})
part("iron2_lines", d, lay, ["lines"])       # its roboports show the ground the field stands on
