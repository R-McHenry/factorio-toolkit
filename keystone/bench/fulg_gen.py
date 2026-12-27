"""Writes keystone/blocks/ents/fulg_scrap.ent (one segment of the scrap sorter) and keystone/blocks/fulg_scrap.fk:
python3.12 keystone/bench/fulg_gen.py. The geometry is described at the head of fulg_scrap.fk."""
import os
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B, U, SP = "fast-transport-belt", "fast-underground-belt", "fast-splitter"
W, H = 36, 64
# goods in the order of their lanes: (item, priority column e)
GOODS = [("iron-gear-wheel", 2), ("ice", 8), ("stone", 10), ("copper-cable", 12), ("holmium-ore", 14), ("low-density-structure", 16),
         ("solid-fuel", 18), ("concrete", 20), ("steel-plate", 22), ("battery", 24), ("processing-unit", 26),
         ("electronic-circuit", 28), ("plastic-bar", 30)]
RED = 6
# what overflows of these goes one way, through recyclers of its own, before it may reach a loop
ONEWAY = {"iron-gear-wheel", "low-density-structure", "processing-unit", "electronic-circuit", "advanced-circuit"}
def lane_row(i): return 35 + 7 * (i // 3) + 2 * (i % 3)
L = []; used = {}
def put(name, x, y, rest="", cells=None):
    for c in cells or [(x, y)]:
        assert c not in used, (c, used[c], name, x, y); used[c] = name
        assert 0 <= c[0] < W and 0 <= c[1] < H, (name, x, y)
    L.append(f"{name} {x},{y} {rest}".rstrip())
def belt(x, y, d): put(B, x, y, d)
def run(x0, y0, x1, y1, d):
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1): belt(x, y, d)
def ug(x, y, d, kind): put(U, x, y, f"{d} ug={kind}")
def recycler(c, r): put("recycler", c, r + 1, "S", [(c + i, r + j) for i in range(2) for j in range(4)])   # drops at (c+1, r+4)
def hand(x, y, d): put("bulk-inserter", x, y, d)
def pole(x, y): put("medium-electric-pole", x, y)

# -- the one-way bank (rows 0..6): two steps of five recyclers, what neither takes runs on to the next
ug(19, 7, "N", "in"); ug(19, 5, "N", "out"); run(19, 1, 19, 4, "N")               # the one-way goods, from row 14
run(19, 0, 29, 0, "E"); run(30, 0, 30, 5, "S")                                    # step 1's belt, its end down to its output
for c in range(20, 30, 2): recycler(c, 2); hand(c, 1, "N")
run(16, 6, 18, 6, "W"); run(19, 6, 30, 6, "W"); belt(15, 6, "N"); run(15, 1, 15, 5, "N")   # step 1's output, to step 2
run(4, 0, 15, 0, "W"); run(3, 0, 3, 5, "S")                                       # step 2's belt, its end down to its output
for c in range(4, 14, 2): recycler(c, 2); hand(c, 1, "N")
run(1, 6, 14, 6, "W"); run(0, 6, 0, 13, "S"); belt(0, 14, "E")                    # what falls out: into loop A's new side

# -- the two loops (rows 7..13). Their own leavings come first at the splitter; new goods only where there is room.
for c in range(4, 16, 2): recycler(c, 9); hand(c, 8, "N")
for c in range(20, 34, 2): recycler(c, 9); hand(c, 8, "N")
put(SP, 2, 8, "N input_priority=right output_priority=right", [(1, 8), (2, 8)])
run(2, 7, 14, 7, "E"); run(3, 13, 15, 13, "W"); belt(2, 13, "N"); run(2, 9, 2, 12, "N")
put(SP, 35, 8, "N input_priority=left output_priority=left", [(34, 8), (35, 8)])
run(20, 7, 34, 7, "W"); run(21, 13, 33, 13, "E"); belt(34, 13, "N"); run(34, 9, 34, 12, "N")
run(1, 9, 1, 31, "N"); run(35, 9, 35, 31, "N")

# -- scrap in from the north at column 17, to the twelve recyclers
run(17, 0, 17, 4, "S"); ug(17, 5, "S", "in"); ug(17, 7, "S", "out"); run(17, 8, 17, 14, "S")
run(7, 15, 17, 15, "W"); belt(6, 15, "S"); belt(6, 16, "E"); run(7, 16, 28, 16, "E")
for c in range(6, 30, 2): recycler(c, 18); hand(c, 17, "N")
# the red circuit recycler, its drop on the first mixed belt
recycler(2, 18); hand(4, 20, "E")
# mixed belt 1 (west six and red) along row 22 then 23, onto the north lane at (33,25); belt 2 (east six) onto the south lane
run(3, 22, 17, 22, "E"); belt(18, 22, "S"); run(18, 23, 31, 23, "E"); belt(33, 23, "S"); belt(33, 24, "S")
belt(32, 23, "E")
run(19, 22, 33, 22, "E"); run(34, 22, 34, 24, "S"); belt(34, 25, "W"); belt(33, 25, "W"); belt(32, 25, "W")
# the sorter, westbound on row 25: a filtered splitter a good, its own thing southward
filt = [(e, item) for item, e in GOODS[1:]] + [(RED, "advanced-circuit")]
splitcols = {e + 1 for e, _ in filt}
for e, item in filt:
    put(SP, e + 1, 25, f"W filter={item} output_priority=left", [(e + 1, 25), (e + 1, 26)])
    belt(e, 26, "S")
for x in range(3, 32):
    if x not in splitcols: belt(x, 25, "W")
belt(2, 25, "S"); belt(2, 26, "S")
# overflow splitters (row 28): the priority side goes on to the good's lane, the other to row 30 (one way) or row 32 (loop)
for item, e in GOODS + [("advanced-circuit", RED)]:
    belt(e, 27, "S")
    put(SP, e, 28, "S output_priority=right", [(e, 28), (e + 1, 28)])
    if item in ONEWAY: belt(e + 1, 29, "S")
    else: ug(e + 1, 29, "S", "in"); ug(e + 1, 31, "S", "out")
# row 30: the one-way collect, east to column 32 and north
run(3, 30, 31, 30, "E"); run(32, 27, 32, 30, "N"); ug(32, 26, "N", "in"); ug(32, 21, "N", "out")
run(32, 15, 32, 20, "N"); belt(32, 14, "W"); run(20, 14, 31, 14, "W"); belt(19, 14, "N"); run(19, 8, 19, 13, "N")
# row 32: the loops' collect, west half to loop A, east half to loop B
run(2, 32, 9, 32, "W"); belt(1, 32, "N"); run(11, 32, 34, 32, "E"); belt(35, 32, "N")
# red: the priority side goes back north up column 5 to its recycler
belt(6, 29, "W"); belt(5, 29, "N"); belt(5, 28, "N"); belt(5, 27, "N")
ug(5, 26, "N", "in"); ug(5, 24, "N", "out"); ug(5, 23, "N", "in"); ug(5, 21, "N", "out"); belt(5, 20, "N")
# lanes and the columns that reach them
for i, (item, e) in enumerate(GOODS):
    ug(e, 29, "S", "in"); ug(e, 33, "S", "out")
    target = lane_row(i); g, k = i // 3, i % 3
    for gg in range(g):                        # under a whole group of three lanes
        s = 35 + 7 * gg
        ug(e, s - 1, "S", "in"); ug(e, s + 5, "S", "out")
    s = 35 + 7 * g
    if k == 0: belt(e, s - 1, "S")
    else: ug(e, s - 1, "S", "in"); ug(e, target - 1, "S", "out")
    run(0, target, W - 1, target, "W")
for c in (7, 13, 18, 23, 29): pole(c, 1)
for c in (7, 13, 18, 23, 29, 33): pole(c, 8)
for c in (3, 7, 13, 19, 25, 31): pole(c, 17)
# a second hand to every recycler of the banks where no pole stands: it is the hands that run short, not the recyclers
for c, r in [(c, 1) for c in (*range(4, 14, 2), *range(20, 30, 2))] + [(c, 8) for c in (*range(4, 16, 2), *range(20, 34, 2))]:
    if (c + 1, r) not in used: hand(c + 1, r, "N")
# the block's own lightning rods, on cells nothing else wants: none of its pieces far from one
for x, y in ((9, 1), (25, 1), (9, 8), (25, 8), (0, 1), (33, 1), (0, 18), (31, 17), (14, 28), (33, 19),
             (4, 41), (19, 41), (33, 41), (4, 55), (19, 55), (33, 55), (33, 29), (0, 29)):
    if (x, y) not in used: put("lightning-rod", x, y)
open(os.path.join(K, "blocks", "ents", "fulg_scrap.ent"), "w").write(
    f"# written by bench/fulg_gen.py: one scrap segment, {W} x {H}\n" + "\n".join(L) + "\n")
src = ["""# The scrap sorter of Fulgora. A segment (36 x 64) takes one fast belt of scrap (30 a second) from the north at column 17
# and gives each good on a lane of its own running WEST through every segment. A segment stands east of the last and nothing
# standing is touched; open lanes simply end.
# Rows: 0..6 the one-way bank | 7..13 two loops | 15..21 scrap belt, 12 recyclers and one for red circuits (its plastic,
# cable and green go back onto the mixed belt) | 22..24 the two mixed belts, one a lane | 25 the sorter, a filtered splitter a
# good | 28 an overflow splitter a good: its priority side to the lane, the rest away, so no full good ever stops the others |
# 30 and 32 the two collects (of 32 the first columns, ice, go to loop A, the rest to B) | 35 on: the lanes, a free row under each. Every lane is fed on its north side only (15 a second).
#
# WHAT OVERFLOWS, AND WHY IT CANNOT JAM. A recycler gives back a quarter of the ingredients, so most goods give less than one
# piece for one (gear .5, battery .5, concrete .15, plates, ice, stone, ore .25, cable .125); green circuits give 1, red 2,
# processing units 5.5, structures 6.75. A loop that feeds recyclers their own leavings fills and stops if pieces grow in it
# (the first sorter did, after two hours). So units, structures, red, green and gears (the last for room on the belts) go by
# row 30 through step 1 (5 recyclers), its leavings through step 2 (5), and only then, as new goods, to loop A. Nothing on
# that way goes back. The loops (6 and 7 recyclers) take the rest; their own leavings come first at a priority splitter, new
# goods only where there is room, so a loop's belts never hold more than it can swallow.
# Written by bench/fulg_gen.py (ents/fulg_scrap.ent).
module ScrapSeg box (0, 0) (35, 63) {
  b = Literal<file="ents/fulg_scrap.ent"> @(0, 0)
  port scrap: in scrap @(17, 0, n)"""]
for i, (item, e) in enumerate(GOODS):
    src.append(f"  port p{i}: out {item} @(0, {lane_row(i)}, w) rate=1/s")
src.append("}\n")
open(os.path.join(K, "blocks", "fulg_scrap.fk"), "w").write("\n".join(src))
open(os.path.join(K, "bench", "fulg_gen_info.py"), "w").write('"""The lanes of fulg_scrap.fk, for the benches (written by fulg_gen.py)."""\n'
    + f"GOODS = {GOODS!r}\nRED = {RED}\ndef lane_row(i): return 35 + 7 * (i // 3) + 2 * (i % 3)\n")
print(len(L), "pieces")
