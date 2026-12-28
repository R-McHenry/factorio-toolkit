"""Writes the Gleba pack chain: keystone/blocks/gleb_chain.fk and ents/gleb_chain.ent (one segment), and
ents/gleb_chain.wires (its copper wires, which a Literal does not carry). python3.12 keystone/bench/gleb_gen.py
The geometry is described at the head of gleb_chain.fk."""
import os, math
K_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B, U, SP = "fast-transport-belt", "fast-underground-belt", "fast-splitter"
W, H = 38, 46
L = []; used = {}; labels = {}; electric = []; poles = []
def put(name, x, y, rest="", cells=None, label=None, grid=None):
    cells = cells or [(x, y)]
    for c in cells:
        assert c not in used, (c, used[c], name, x, y); used[c] = name
        assert 0 <= c[0] < W and 0 <= c[1] < H, (name, x, y)
    L.append(f"{label + ': ' if label else ''}{name} {x},{y} {rest}".rstrip())
    if grid: electric.append((name, label, cells, grid))
def sq(x, y, n): return [(x + i, y + j) for i in range(-(n // 2), n - n // 2) for j in range(-(n // 2), n - n // 2)]
def big(name, x, y, n, rest="", **kw): put(name, x, y, rest, sq(x, y, n), **kw)
D = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
def belt(x, y, d, rest="", **kw): put(B, x, y, f"{d} {rest}".strip(), **kw)
def run(x0, y0, x1, y1):
    d = "E" if x1 > x0 else "W" if x1 < x0 else "S" if y1 > y0 else "N"
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1): belt(x, y, d)
def ug(x, y, d, kind): put(U, x, y, f"{d} ug={kind}")
def cb(s): return "control_behavior='" + s + "'"
def cond(item, cmp, n): return cb('{"circuit_enabled":true,"circuit_condition":{"first_signal":{"type":"item","name":"%s"},"comparator":"%s","constant":%d}}' % (item, cmp, n))
# a hand: it stands at x,y and faces the side it picks from
def hand(kind, x, y, d, filt=None, grid="main", label=None, rest=""):
    name = {"f": "fast-inserter", "l": "long-handed-inserter", "b": "bulk-inserter", "u": "burner-inserter"}[kind]
    r = f"{d}" + (f" filter={filt}" if filt else "") + (f" {rest}" if rest else "")
    put(name, x, y, r, label=label, grid=None if kind == "u" else grid)

# ---- fruit (rows 0..3): yumako dips to row 3 for its chamber, jellynut runs straight on row 2
belt(0, 0, "E"); run(1, 0, 1, 2); run(1, 3, 6, 3); belt(7, 3, "E", cb('{"circuit_read_hand_contents":true,"circuit_contents_read_mode":2}'), label="fruit"); belt(8, 3, "E"); run(9, 3, 9, 1); run(9, 0, 37, 0)
ug(2, 2, "E", "out"); run(3, 2, 7, 2); ug(8, 2, "E", "in"); ug(10, 2, "E", "out"); belt(11, 2, "E", cb('{"circuit_read_hand_contents":true,"circuit_contents_read_mode":2}'), label="jread"); run(12, 2, 35, 2); ug(36, 2, "E", "in")     # (in under the seam to the neighbour: its column 37 stays free for the rot)
# bioflux: out of B to row 3, east, down column 29 past the waste belt and the loop, to the pack chamber
belt(11, 3, "E", cb('{"circuit_read_hand_contents":true,"circuit_contents_read_mode":2}'), label="bread"); run(12, 3, 28, 3); run(29, 3, 29, 7); ug(29, 8, "S", "in"); ug(29, 12, "S", "out"); run(29, 13, 29, 14)

# ---- north chambers (rows 5..7): Y yumako, B bioflux, J jellynut, N nutrients
def chamber(label, x, y, recipe, extra="", rot=""):
    big("biochamber", x, y, 3, f"{rot} recipe={recipe} {extra}".strip(), label=label)
chamber("y", 7, 6, "yumako-processing"); chamber("b", 11, 6, "bioflux"); chamber("j", 15, 6, "jellynut-processing"); chamber("n", 21, 6, "nutrients-from-bioflux")
hand("b", 9, 6, "W"); hand("b", 13, 6, "E")                      # mash and jelly into B, hand to hand
hand("f", 7, 4, "N"); hand("l", 15, 4, "N")                      # fruit in
hand("f", 11, 4, "S"); hand("f", 21, 4, "N")                     # bioflux out of B, into N
for x in (7, 11, 15, 21):                                        # fuel from the loop, spoilage back to it
    hand("l", x - 1, 8, "S"); hand("l", x + 1, 8, "N", filt="spoilage")
for x, seed, lab in ((7, "yumako-seed", "relay"), (15, "jellynut-seed", None)): hand("f", x, 8, "N", filt=seed, label=lab)                # seeds to the waste belt (row 9)
for x, d, c in ((19, "E", 18), (23, "W", 24)):                   # N's nutrients out on both sides, down into the loop
    hand("b", x, 6, d); hand("b", x, 7, d); run(c, 6, c, 9)
# waste belt, westward: seeds. It dives under N's two columns
run(37, 9, 26, 9); ug(25, 9, "W", "in"); ug(23, 9, "W", "out"); run(22, 9, 20, 9); ug(19, 9, "W", "in"); ug(17, 9, "W", "out"); run(16, 9, 4, 9); belt(3, 9, "W", cb('{"circuit_read_hand_contents":true,"circuit_contents_read_mode":2}'), label="seedbelt"); run(2, 9, 0, 9)

# ---- the nutrient loop (rows 10, 11): west on 10, east on 11; a splitter takes the spoilage out of it
run(35, 10, 3, 10); belt(2, 10, "S"); belt(2, 11, "E")
put(SP, 3, 12, "E filter=spoilage output_priority=right", [(3, 11), (3, 12)])
for x in range(4, 35):
    if x == 8: belt(x, 11, "E", cb('{"circuit_read_hand_contents":true,"circuit_contents_read_mode":2}'), label="loop")
    else: belt(x, 11, "E")
belt(35, 11, "N")
# the spoilage it takes: south past the store, under eggs, packs, rot and water, down to the keeper's chest (row 35),
# and back up column 0 to row 20 and east to the fire
belt(4, 12, "S"); run(4, 13, 4, 16); ug(4, 17, "S", "in"); ug(4, 23, "S", "out"); run(4, 24, 4, 34); run(4, 35, 1, 35); belt(0, 35, "N")
run(0, 34, 0, 24); ug(0, 23, "N", "in"); ug(0, 21, "N", "out"); belt(0, 20, "E")
run(1, 20, 4, 20); belt(5, 20, "N"); ug(5, 19, "N", "in"); ug(5, 17, "N", "out"); belt(5, 16, "E"); belt(6, 16, "E"); belt(7, 16, "S"); ug(7, 17, "S", "in"); ug(7, 19, "S", "out"); run(7, 20, 12, 20)     # past the store: the keeper chest, upstream, fills first
ug(13, 20, "E", "in"); ug(15, 20, "E", "out"); run(16, 20, 32, 20); belt(33, 20, "N")
# the fruit belts' ends: what has rotted goes down column 37 to the fire (harmless in a segment that has a neighbour)
# (the three ends' filters come from the circuit: spoilage always, and the belt's own good too while there is rot anywhere
# on that belt: rot queued behind a fresh item that nobody takes would lie there for ever, at the very place a chamber
# picks from. What is burnt then is older than the rot behind it)
DRAIN = "use_filters=true " + cb('{"circuit_set_filters":true}')
hand("f", 37, 1, "N", label="dy", rest=DRAIN); hand("f", 36, 3, "N", label="dj", rest=DRAIN); belt(36, 4, "E")
run(37, 2, 37, 7); ug(37, 8, "S", "in"); ug(37, 10, "S", "out"); run(37, 11, 37, 16); ug(37, 17, "S", "in"); ug(37, 19, "S", "out"); belt(37, 20, "W"); run(36, 20, 34, 20)

# ---- south row (rows 13..15): the store and the assembler that starts the loop, breeders E1 E2 E3, the pack chamber P
put("steel-chest", 6, 14, cb('{"read_contents":true}'), label="store")
big("assembling-machine-1", 9, 14, 3, "recipe=nutrients-from-spoilage", label="a", grid="main")
hand("f", 6, 15, "S"); hand("f", 7, 14, "W", label="sfeed", rest=cond("signal-E", ">", 0).replace('"type":"item","name":"signal-E"', '"type":"virtual","name":"signal-E"'))     # the store is spent only while the loop is bare and fruit comes
def both(item, cmp, n, item2, type2, item3=None):
    more = ',{"first_signal":{"type":"virtual","name":"%s"},"comparator":">","constant":0,"compare_type":"and"}' % item3 if item3 else ""
    return cb('{"decider_conditions":{"conditions":[{"first_signal":{"type":"item","name":"%s"},"comparator":"%s","constant":%d},{"first_signal":{"type":"%s","name":"%s"},"comparator":">","constant":0,"compare_type":"and"}' % (item, cmp, n, type2, item2) + more + '],"outputs":[{"signal":{"type":"virtual","name":"signal-E"},"copy_count_from_input":false}]}}')
put("decider-combinator", 10, 19, "E " + both("nutrients", "<", 10, "yumako", "item", "signal-F").replace('"copy_count_from_input":false', '"copy_count_from_input":false').replace('],"outputs"', ',{"first_signal":{"type":"item","name":"yumako-seed"},"comparator":"<","constant":30,"compare_type":"and"},{"first_signal":{"type":"item","name":"jellynut-seed"},"comparator":"<","constant":30,"compare_type":"and"}],"outputs"'), [(10, 19), (11, 19)], label="db", grid="main")
hand("f", 9, 12, "S", label="boot", rest=cond("nutrients", "<", 10))      # into the loop when it is bare
hand("f", 10, 12, "S", filt="spoilage")     # nutrients that rotted in the assembler, or it stops for good
# the rotter: while the loop brims, a chest takes nutrients, which rot in five minutes to spoilage for the stores
put("wooden-chest", 2, 13)
put("inserter", 2, 12, "N " + cb('{"circuit_enabled":true,"circuit_condition":{"first_signal":{"type":"virtual","name":"signal-E"},"comparator":">","constant":0}}'), label="rot", grid="main")
# the loop brims and the store (filled after the keeper's chest) is not full: only then do the rotter and the tap take from the loop
put("decider-combinator", 1, 13, "N " + cb('{"decider_conditions":{"conditions":[{"first_signal":{"type":"item","name":"nutrients"},"comparator":">","constant":130},{"first_signal":{"type":"item","name":"spoilage"},"comparator":"<","constant":9000,"compare_type":"and"}],"outputs":[{"signal":{"type":"virtual","name":"signal-E"},"copy_count_from_input":false}]}}'), [(1, 12), (1, 13)], label="dr", grid="main"); hand("f", 3, 13, "W", filt="spoilage")
READ = cb('{"read_contents":true}')
def water(x, y):     # the column of a breeder's water, down from its east side under eggs, packs and rot to the water row
    for yy in (13, 14, 15): put("pipe", x, yy)
    put("pipe-to-ground", x, 16, "N"); put("pipe-to-ground", x, 21, "S")
for label, cx in (("e1", 13), ("e2", 17), ("e3", 21)):
    chamber(label, cx, 14, "pentapod-egg", READ, rot="E"); water(cx + 2, 14)
chamber("p", 26, 14, "agricultural-science-pack", READ)
# nutrients in (from the loop), spoilage out (back to it)
# (a breeder takes nutrients only while the loop holds plenty: after a stop what little there is goes to the chambers that
# make more)
for k, cx in ((1, 13), (2, 17), (3, 21)):
    hand("b", cx - 1, 12, "N", label=f"e{k}a", rest=cond("nutrients", ">", 60)); hand("f", cx, 12, "S", filt="spoilage")
    hand("b", cx + 1, 12, "N", label=f"e{k}b", rest=cond("nutrients", ">", 60))
hand("f", 26, 12, "N"); hand("f", 27, 12, "S", filt="spoilage")
hand("f", 28, 14, "E")                                           # bioflux into P
hand("f", 30, 14, "W", label="df", rest=DRAIN)                   # the bioflux belt's end: what rots goes to the egg belt and the fire
for i, (k, item, x, y) in enumerate((("y", "yumako", 30, 5), ("j", "jellynut", 32, 5), ("f", "bioflux", 30, 7))):
    put("decider-combinator", x, y, "E " + cb('{"decider_conditions":{"conditions":[{"first_signal":{"type":"item","name":"spoilage"},"comparator":">","constant":0}],"outputs":[{"signal":{"type":"item","name":"%s"},"copy_count_from_input":false}]}}' % item), [(x, y), (x + 1, y)], label="q" + k, grid="main")
    put("constant-combinator", 33 + i, 7, cb('{"sections":{"sections":[{"index":1,"filters":[{"index":1,"type":"item","name":"spoilage","quality":"normal","comparator":"=","count":1}]}]}}'), label="r" + k)
# eggs: fast hands (never burner ones: a burner hand takes an egg into its fuel slot, where it lies till it hatches). A breeder takes an egg only while it holds nutrients,
# the pack chamber only while it holds bioflux: no egg lies in an idle machine. The keeper takes one whenever it has none.
EGG = cb('{"circuit_enabled":true,"circuit_condition":{"first_signal":{"type":"virtual","name":"signal-E"},"comparator":">","constant":0}}') + " override_stack_size=1"
def dec(item, cmp, n, eggs="=", held=0):
    return cb('{"decider_conditions":{"conditions":[{"first_signal":{"type":"item","name":"%s"},"comparator":"%s","constant":%d},{"first_signal":{"type":"item","name":"pentapod-egg"},"comparator":"%s","constant":%d,"compare_type":"and"}],"outputs":[{"signal":{"type":"virtual","name":"signal-E"},"copy_count_from_input":false}]}}' % (item, cmp, n, eggs, held))
for label, cx in (("e1", 13), ("e2", 17), ("e3", 21)):
    hand("f", cx - 1, 16, "N"); hand("f", cx + 1, 16, "S", label=label + "i", rest=EGG)
hand("f", 25, 16, "S", label="pi", rest=EGG); hand("f", 27, 16, "S", label="pj", rest=EGG)
for lab, x, item, n in (("d1", 15, "nutrients", 29), ("d2", 17, "nutrients", 29), ("d3", 21, "nutrients", 29), ("dp", 24, "bioflux", 0)):
    put("decider-combinator", x, 19, "E " + dec(item, ">", n, *(("<", 3) if lab == "dp" else ())), [(x, 19), (x + 1, 19)], label=lab, grid="main")
run(12, 17, 22, 17)
for x in range(23, 29): put("transport-belt", x, 17, "E")          # slow past the pack chamber, so its hand misses no egg
run(29, 17, 30, 17); belt(31, 17, "N"); run(31, 16, 31, 15); belt(31, 14, "E"); run(32, 14, 34, 14)
# packs: out of P to row 18, west, under the fire
hand("l", 26, 16, "N")
run(37, 18, 36, 18); ug(35, 18, "W", "in"); ug(31, 18, "W", "out"); run(30, 18, 16, 18); ug(15, 18, "W", "in"); ug(13, 18, "W", "out"); run(12, 18, 3, 18)
put(SP, 2, 18, "W filter=spoilage output_priority=left", [(2, 18), (2, 19)]); run(1, 18, 0, 18); belt(1, 19, "S")     # rotted packs stay here, not in the silo
# the fire: the egg belt ends on it through three burner hands, the spoilage belt through a fast one
big("heating-tower", 33, 17, 3, label="fire")
for x in (32, 33, 34): hand("f", x, 15, "N")
hand("f", 33, 19, "S")
# water
for x in range(0, 38): put("pipe", x, 22)
# guard: turrets beside the breeders, fed from requester chests
for tx in (8, 16, 20, 29, 34):
    put("gun-turret", tx, 24, "", [(tx - 1, 23), (tx, 23), (tx - 1, 24), (tx, 24)], label=f"t{tx}")
    hand("f", tx - 1, 25, "S"); put("requester-chest", tx - 1, 26, "")
put("roboport", 32, 30, "", [(x, y) for x in range(30, 34) for y in range(28, 32)], grid="main")
# ---- the keeper (rows 34..43), on its own sun. While the loop holds plenty a hand takes nutrients from it onto the
# branch (column 24, then row 34 westward) that passes the keeper; what rots there goes into the keeper's assembler. Only
# while the branch is bare does the assembler's hand give the keeper nutrients of spoilage from the keeper's chest.
put("inserter", 24, 12, "N " + cond("nutrients", ">", 130), label="tap", grid="main")
run(24, 13, 24, 15); ug(24, 16, "S", "in"); ug(24, 23, "S", "out"); run(24, 24, 24, 33); run(24, 34, 16, 34); ug(15, 34, "W", "in"); ug(11, 34, "W", "out")
belt(10, 34, "W"); belt(9, 34, "W", cb('{"circuit_read_hand_contents":true,"circuit_contents_read_mode":2}'), label="branch"); run(8, 34, 5, 34)     # its end runs on into the stores: nothing lies still
hand("f", 10, 35, "N", grid="keep")                                        # nutrients off the branch into K
put("steel-chest", 3, 37, label="kstore")
hand("f", 3, 36, "N", grid="keep")
big("assembling-machine-1", 6, 37, 3, "recipe=nutrients-from-spoilage", label="ka", grid="keep")
big("biochamber", 10, 37, 3, "E recipe=pentapod-egg " + cb('{"read_contents":true}'), label="k")
put("fast-inserter", 4, 37, "W " + cb('{"circuit_enabled":true,"circuit_condition":{"first_signal":{"type":"virtual","name":"signal-E"},"comparator":">","constant":0}}'), grid="keep", label="kfeed")
hand("f", 6, 39, "N", filt="spoilage", grid="keep"); run(6, 40, 2, 40); run(1, 40, 1, 36)     # rot out of the assembler, back to the spoil belt
hand("f", 10, 39, "N", filt="spoilage", grid="keep")                                    # rot out of K, onto the egg belt to the fire
hand("f", 8, 37, "W", grid="keep", label="kboot", rest=cond("nutrients", "<", 5))
put("decider-combinator", 5, 33, "E " + both("nutrients", "<", 5, "signal-E", "virtual"), [(5, 33), (6, 33)], label="dk", grid="keep")
for y in range(23, 39): put("pipe", 12, y)
hand("f", 9, 39, "N", grid="keep"); hand("f", 11, 39, "S", grid="keep", label="kin", rest=cond("pentapod-egg", "=", 0) + " override_stack_size=1")     # one egg, never two
run(9, 40, 13, 40); belt(14, 40, "N"); run(14, 39, 14, 24); ug(14, 23, "N", "in"); ug(14, 21, "N", "out"); run(14, 20, 14, 18)
for px in (17, 21, 25, 29, 33): big("solar-panel", px, 37, 3, grid="keep")
for px in (17, 21, 25, 29, 33): big("solar-panel", px, 41, 3, grid="keep")
big("solar-panel", 21, 44, 3, grid="keep")
for x, y in ((36, 38), (36, 40), (36, 42), (36, 44), (36, 36)):
    put("accumulator", x, y, "", [(x - 1, y - 1), (x, y - 1), (x - 1, y), (x, y)], grid="keep")
SMALL = [(3, 33), (2, 37), (7, 39), (9, 35), (12, 39), (13, 39), (15, 39), (19, 39), (23, 39), (27, 39), (31, 39), (34, 39), (34, 35), (34, 43), (23, 43)]
MEDIUM = [(1, 14), (26, 19), (5, 4), (9, 4), (17, 4), (24, 4), (30, 4), (35, 4), (9, 8), (13, 8), (17, 8), (25, 8), (7, 12), (11, 12), (19, 12), (23, 12), (28, 12),
          (13, 19), (19, 19), (28, 16), (30, 19), (35, 12), (9, 25), (17, 25), (29, 25), (35, 25)]
for i, (x, y) in enumerate(SMALL): put("small-electric-pole", x, y, "", label=f"s{i}"); poles.append((x, y, "keep", f"s{i}"))
for i, (x, y) in enumerate(MEDIUM): put("medium-electric-pole", x, y, "", label=f"m{i}"); poles.append((x, y, "main", f"m{i}"))
for x, y in ((3, 6), (27, 6), (10, 16), (30, 21), (11, 24)): put("small-lamp", x, y)

for c in ((7, 33), (8, 32), (8, 33), (9, 32), (9, 33), (1, 16), (2, 15), (2, 16), (3, 15), (3, 16)): assert c not in used, ("the clock of gleb_chain.fk", c, used[c])
# every electric piece is under a pole of its own grid and under none of the other
for name, label, cells, grid in electric:
    near = {g for px, py, g, _ in poles for cx, cy in cells if abs(cx - px) <= (2 if g == "keep" else 3) and abs(cy - py) <= (2 if g == "keep" else 3)}
    assert near == {grid}, (name, label, cells[0], grid, near)
# the wires: a tree for each grid, the shortest reach first
wires = []
for g, reach in (("keep", 7.5), ("main", 9)):
    ps = [p for p in poles if p[2] == g]; inn = [ps[0]]; out = ps[1:]
    while out:
        d, a, b = min((math.dist(a[:2], b[:2]), a, b) for a in inn for b in out)
        assert d <= reach, ("no wire", g, a, b, d)
        wires.append((a[3], b[3])); inn.append(b); out.remove(b)

for a in poles:
    for b in poles:
        if a[2] == "keep" and b[2] == "main": assert math.dist(a[:2], b[:2]) > 7.6, ("grids would join", a, b)
ent = "# written by bench/gleb_gen.py: one segment of the Gleba pack chain, 38 x 46\n" + "\n".join(L) + "\n"
open(os.path.join(K_, "blocks", "ents", "gleb_chain.ent"), "w").write(ent)
open(os.path.join(K_, "blocks", "ents", "gleb_chain.wires"), "w").write("".join(f"{a} {b}\n" for a, b in wires))
print(len(L), "pieces,", len(wires), "copper wires")
