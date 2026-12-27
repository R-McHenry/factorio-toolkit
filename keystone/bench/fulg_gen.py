"""Writes keystone/blocks/ents/fulg_scrap.ent (one segment of the scrap sorter): python3.12 keystone/bench/fulg_gen.py
Geometry is described at the head of keystone/blocks/fulg_scrap.fk."""
import os
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B, U, SP = "fast-transport-belt", "fast-underground-belt", "fast-splitter"
W = 36
# goods in the order of their lanes: (item, priority column e)
GOODS = [("iron-gear-wheel", 2), ("ice", 8), ("stone", 10), ("copper-cable", 12), ("holmium-ore", 14), ("low-density-structure", 16),
         ("solid-fuel", 18), ("concrete", 20), ("steel-plate", 22), ("battery", 24), ("processing-unit", 26),
         ("electronic-circuit", 28), ("plastic-bar", 30)]
RED = 6
def lane_row(i): return 25 + 7 * (i // 3) + 2 * (i % 3)
L = []; used = {}
def put(name, x, y, rest="", cells=None):
    for c in cells or [(x, y)]:
        assert c not in used, (c, used[c], name, x, y); used[c] = name
        assert 0 <= c[0] < W, (name, x, y)
    L.append(f"{name} {x},{y} {rest}".rstrip())
def belt(x, y, d): put(B, x, y, d)
def run(x0, y0, x1, y1, d):
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1): belt(x, y, d)
def ug(x, y, d, kind): put(U, x, y, f"{d} ug={kind}")
def recycler(c, r): put("recycler", c, r + 1, "S", [(c + i, r + j) for i in range(2) for j in range(4)])   # drops at (c+1, r+4)
def hand(x, y, d): put("bulk-inserter", x, y, d)
def pole(x, y): put("medium-electric-pole", x, y)

# the two void loops (top): 7 recyclers each. A: west, fed by collect A up column 0. B: east, mirrored, up column 35.
for c in range(2, 16, 2): recycler(c, 2); hand(c, 1, "N")
for c in range(20, 34, 2): recycler(c, 2); hand(c, 1, "N")
put(SP, 1, 1, "N input_priority=right output_priority=right", [(0, 1), (1, 1)])
run(1, 0, 14, 0, "E"); run(2, 6, 15, 6, "W"); belt(1, 6, "N"); run(1, 2, 1, 5, "N")
put(SP, 35, 1, "N input_priority=left output_priority=left", [(34, 1), (35, 1)])
run(20, 0, 34, 0, "W"); run(21, 6, 33, 6, "E"); belt(34, 6, "N"); run(34, 2, 34, 5, "N")
run(0, 2, 0, 21, "N"); run(35, 2, 35, 21, "N")
# scrap in from the north at column 18, to the twelve recyclers
run(18, 0, 18, 6, "S"); run(7, 7, 18, 7, "W"); belt(6, 7, "S"); belt(6, 8, "E"); run(7, 8, 28, 8, "E")
for c in range(6, 30, 2): recycler(c, 10); hand(c, 9, "N")
# the red circuit recycler, its drop on the first mixed belt
recycler(2, 10); hand(4, 12, "E")
# mixed belt 1 (west six and red) along row 14 then 15, onto the north lane at (33,17); belt 2 (east six) onto the south lane
run(3, 14, 17, 14, "E"); belt(18, 14, "S"); run(18, 15, 32, 15, "E"); belt(33, 15, "S"); belt(33, 16, "S")
run(19, 14, 33, 14, "E"); run(34, 14, 34, 16, "S"); belt(34, 17, "W"); belt(33, 17, "W"); belt(32, 17, "W")
# the sorter, westbound on row 17: a filtered splitter a good, its own thing southward
filt = [(e, item) for item, e in GOODS[1:]] + [(RED, "advanced-circuit")]
splitcols = {e + 1 for e, _ in filt}
for e, item in filt:
    put(SP, e + 1, 17, f"W filter={item} output_priority=left", [(e + 1, 17), (e + 1, 18)])
    belt(e, 18, "S")
for x in range(3, 32):
    if x not in splitcols: belt(x, 17, "W")
belt(2, 17, "S"); belt(2, 18, "S")
# overflow splitters: the priority side goes on to the good's lane, the other into the collect belt of a void
for e in [e for _, e in GOODS] + [RED]:
    belt(e, 19, "S")
    put(SP, e, 20, "S output_priority=right", [(e, 20), (e + 1, 20)])
    belt(e + 1, 21, "S")
run(1, 22, 17, 22, "W"); belt(0, 22, "N"); run(19, 22, 34, 22, "E"); belt(35, 22, "N")
# red: the priority side goes back north up column 5 to its recycler
belt(6, 21, "W"); belt(5, 21, "N"); belt(5, 20, "N"); belt(5, 19, "N")
ug(5, 18, "N", "in"); ug(5, 16, "N", "out"); ug(5, 15, "N", "in"); ug(5, 13, "N", "out"); belt(5, 12, "N")
# lanes and the columns that reach them
for i, (item, e) in enumerate(GOODS):
    ug(e, 21, "S", "in"); ug(e, 23, "S", "out")
    target = lane_row(i); g, k = i // 3, i % 3
    y = 24
    for gg in range(g):                        # under a whole group of three lanes
        s = 25 + 7 * gg
        ug(e, s - 1, "S", "in"); ug(e, s + 5, "S", "out")
    s = 25 + 7 * g
    if k == 0: belt(e, s - 1, "S")
    else: ug(e, s - 1, "S", "in"); ug(e, target - 1, "S", "out")
    run(0, target, W - 1, target, "W")
for c in (3, 9, 15, 21, 27, 33): pole(c, 1)
for c in (3, 7, 13, 19, 25, 31): pole(c, 9)
# the block's own lightning rods, on cells nothing else wants
for x, y in ((24, 7), (4, 31), (19, 31), (33, 31), (4, 47), (19, 47), (33, 47)): put("lightning-rod", x, y)
open(os.path.join(K, "blocks", "ents", "fulg_scrap.ent"), "w").write(
    "# written by bench/fulg_gen.py: one scrap segment, 36 x 54\n" + "\n".join(L) + "\n")
src = ["""# The scrap sorter of Fulgora. A segment (36 x 54) takes one fast belt of scrap (30 a second) from the north at column 18
# and gives each good on a lane of its own running WEST through every segment. A segment stands east of the last and nothing
# standing is touched; open lanes simply end.
# Rows: 0-6 two void loops (recyclers fed by their own return, merged with priority) | 7-13 scrap belt, 12 recyclers and one
# for red circuits (its plastic, cable and green go back onto the mixed belt) | 14-16 the two mixed belts, one a lane |
# 17 the sorter, a filtered splitter a good | 20 an overflow splitter a good: its priority side to the lane, the rest to a
# void, so no full good ever stops the others | 22 the two collect belts | 25 on: the lanes, a free row under each.
# Every lane is fed on its north side only (15 a second). Fed by bench/fulg_gen.py (ents/fulg_scrap.ent).
module ScrapSeg box (0, 0) (35, 53) {
  b = Literal<file="ents/fulg_scrap.ent"> @(0, 0)
  port scrap: in scrap @(18, 0, n)"""]
for i, (item, e) in enumerate(GOODS):
    src.append(f"  port p{i}: out {item} @(0, {lane_row(i)}, w) rate=1/s")
src.append("}\n")
open(os.path.join(K, "blocks", "fulg_scrap.fk"), "w").write("\n".join(src))
print(len(L), "pieces")
