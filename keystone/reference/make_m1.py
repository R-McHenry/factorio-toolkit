"""M1. The long lines are drawn here, nested so that none crosses another but the coal, which goes under."""
from base import *
Y = (23, 32, 41, 50)                                    # the smelters' inputs, east side, x 189
L, P = [], lambda s: L.extend(s)
U = lambda x0, y0, x1, y1, d: [f"underground-belt {x0},{y0} {d} ug=in", f"underground-belt {x1},{y1} {d} ug=out"]
# ore: the northernmost mine turns south furthest west and feeds the northernmost smelter. It enters from the south, so it takes the left lane
for (mx, my), col, y in zip(((276, -65), (275, -58), (274, -51), (276, -44)), (264, 266, 268, 270), Y):
    P(line((mx, my), (col, my), (col, y + 1), (190, y + 1), (190, y))[:-1]); P([f"transport-belt 190,{y} W", f"transport-belt 189,{y} W"])
# coal: east along row 57, under the plates, up east of the smelters, and down past each input with a splitter
P(line((56, 63), (56, 57)))
L[-1] = "transport-belt 56,57 E"                       # the two shelf trunks of the base stand across the row: under them
for a, b in ((57, 59), (99, 102)): P(U(a, 57, b, 57, "E"))
P(line((60, 57), (98, 57))); P(line((103, 57), (154, 57))); P(U(155, 57, 160, 57, "E")); P(line((161, 57), (196, 57), (196, 53)))
at = 52
for y in reversed(Y): P(U(196, y + 2, 196, y, "N")); nxt = y - 6 if y != Y[0] else None; P(line((196, y - 1), (196, y - 6 if nxt else 16)) if nxt else line((196, y - 1), (196, 16), (191, 16), (191, y - 3)))
for i, y in enumerate(Y):
    P([f"splitter 190,{y - 2} S", f"transport-belt 190,{y - 1} S"]) if i < 3 else P([f"transport-belt 191,{y - 2} S", f"transport-belt 191,{y - 1} W", f"transport-belt 190,{y - 1} S"])
    if i < 3: P(U(191, y - 1, 191, y + 3, "S")); P(line((191, y + 4), (191, Y[i + 1] - 3)))
# plates: west out of each smelter, then south side by side to the bus
for x, y in zip((156, 157, 158, 159), Y): P(line((164, y - 5), (x, y - 5), (x, 92)))
ent("m1_trunks", L)
ent("m1_ports", ["a: roboport 145,80", "b: roboport 192,66", "c: roboport 232,18", "d: roboport 278,-24"])
seen = {}
for l in L:
    k = l.split()[1]
    if k in seen: print("OVERLAP in the trunks", seen[k], "|", l)
    seen[k] = l
K = ["logistics", "advanced-material-processing"]
trunk_cells = {tuple(map(int, l.split()[1].split(","))) for l in L}; trunk_cells |= {(x - 0 + 1, y) for l in L if l.startswith("splitter") for x, y in [map(int, l.split()[1].split(","))]}
district("m1", box=(50, -72, 312, 96), stands=Stands("f6.json"), keep=trunk_cells, research=K, parts={"m1_ports": ["ports"], "m1_mine": ["m1", "m2", "m3", "m4"], "m1_smelt": ["s1", "s2", "s3", "s4"], "m1_coal": []})
district("m1_trunks", box=(50, -72, 312, 96), stands=Stands("f6.json"), research=K, keep=(), parts={"m1_long": []})
print("belts end at", belt_ends("m1_mine", "m1_smelt", "m1_coal", "m1_long"))
