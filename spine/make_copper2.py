"""The far copper patch: its two lines to the copper columns, their poles and roboports, then the field."""
from base import *
from trail import *
from make_all import ORDER
from make_lantern import ent

FAR = read_terrain(os.path.join(HERE, "ground-copper.txt"))        # x 150..580, y -180..45
PORTS = [(278, 20), (322, 0), (322, -48), (322, -96), (350, -128), (398, -128), (446, -128), (494, -128), (534, -126)]
bad = HARD | frozenset(FAR.blocking()) | frozenset(FAR.cliffs) | Stands(ORDER[:ORDER.index("copper2")]).cells | rect(512, -162, 562, -129)
L = []
for y, turn, row in [(-135, 331, 33), (-149, 330, 32)]:        # west, south, west: the field's southern line is the inner one of the first bend, the outer of the second
    way = []
    for a, b, start, end in [((511, y), (turn, y), "W", "S"), ((turn, y + 1), (turn, row), "S", "W"), ((turn - 1, row), (145, row), "W", "W")]:
        way += trail(a, b, bad | {c for c, _, _ in way}, start, end)
    bad = bad | {c for c, _, _ in way}
    L += belts(way)
    print(f"row {y}: {len(way)} belts")
    # the row above comes down beside it, and a splitter makes one belt of the two: both lanes full, where a side load fills one
    L += [f"transport-belt {x},{y} W" for x in (515, 514, 513)] + [f"splitter 512,{y - 1} W", f"transport-belt 515,{y - 7} W", f"transport-belt 514,{y - 7} W"]
    L += [f"transport-belt 513,{y - i} S" for i in range(7, 1, -1)] + [f"transport-belt 513,{y - 1} W"]
# at the trunk: each goes under the stone's way down, then into its column's own ore
L += ["transport-belt 144,32 W", "transport-belt 143,32 W", "transport-belt 142,32 W"] + [f"transport-belt 141,{y} S" for y in (32, 33, 34)] + ["transport-belt 141,35 W"]
L += ["underground-belt 140,35 W ug=in", "underground-belt 138,35 W ug=out"] + [f"transport-belt {x},35 W" for x in range(137, 130, -1)] + ["transport-belt 130,35 S", "transport-belt 130,36 S"]
L += ["transport-belt 144,33 W"] + [f"transport-belt 143,{y} S" for y in (33, 34, 35)] + [f"transport-belt {x},36 W" for x in (143, 142, 141)]
L += ["underground-belt 140,36 W ug=in", "underground-belt 138,36 W ug=out"] + [f"transport-belt {x},36 W" for x in range(137, 131, -1)]
L += ["underground-belt 131,36 W ug=in", "underground-belt 128,36 W ug=out"] + [f"transport-belt {x},36 W" for x in range(127, 118, -1)] + ["transport-belt 118,36 S"]
L += ["join129: splitter 129,37 S", "join117: splitter 117,37 S"]
bad = bad | rect(112, 28, 145, 42)
stop = []
for p in PORTS:
    q = next((x, y) for r in range(0, 20) for x, y in sorted(rect(p[0] - r, p[1] - r, p[0] + r, p[1] + r)) if not rect(x - 3, y - 3, x + 2, y + 2) & bad)
    stop.append(q)
    bad = bad | rect(q[0] - 2, q[1] - 2, q[0] + 1, q[1] + 1)
first = next(i for i, (c, _, _) in enumerate(way) if c[1] >= 30 and c[0] <= 230)         # there the far iron's poles stand near
L += [f"roboport {x},{y}" for x, y in stop] + [f"big-electric-pole {x},{y}" for x, y in poles(way[:first], bad, ports=stop)]
print("roboports", stop)
ent("copper2", L)
# mines round the field, two rows of them as in make_guard.py: its own two ports set them again
near = lambda x, y: any(px - 55 <= x < px + 55 and py - 55 <= y < py + 55 for px, py in stop)
taken = bad | {(int(w[1].split(",")[0]), int(w[1].split(",")[1])) for l in L for w in [l.split(": ")[-1].split()]}
ring = [(502 + i, -173 + i // 2 % 2 * 2) for i in range(0, 72, 2)] + [(502 + i, -115 - i // 2 % 2 * 2) for i in range(0, 72, 2)] \
    + [(576 - i // 2 % 2 * 2, -172 + i) for i in range(0, 58, 2)] + [(500 + i // 2 % 2 * 2, -170 + i) for i in range(0, 54, 2)]
ent("copper2_mines", [f"land-mine {x},{y}" for x, y in ring if (x, y) not in taken and near(x, y)])
if __name__ == "__main__":
    d, lay = district("copper2", box=(112, -174, 577, 42), edit=worked_out(ground=FAR), later={"copper2_join": ["lines/join"]})
    part("copper2_lines", d, lay, ["lines"])
