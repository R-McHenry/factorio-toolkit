"""Writes keystone/blocks/ents/gleb_yard.ent, gleb_yard.fk and gleb_yard.wires-free circuit statements: the yard of the
first Gleba base, in world cells (x -48..2, y 0..46), west of the chain. python3.12 keystone/bench/gleb_yard_gen.py
The geometry is described at the head of blocks/gleb_yard.fk. Poles are placed by gleb_yard_make.py."""
import os
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B, U, SP = "fast-transport-belt", "fast-underground-belt", "fast-splitter"
X0, Y0 = -48, 0                  # the module's box starts here; entity lines are written relative to it
L = []; used = {}
def put(name, x, y, rest="", cells=None, label=None):
    cells = cells or [(x, y)]
    for c in cells:
        assert c not in used, (c, used[c], name, x, y); used[c] = name
    L.append(f"{label + ': ' if label else ''}{name} {x - X0},{y - Y0} {rest}".rstrip())
def big(name, x, y, n, rest="", **kw): put(name, x, y, rest, [(x + i, y + j) for i in range(-(n // 2), n - n // 2) for j in range(-(n // 2), n - n // 2)], **kw)
def belt(x, y, d, rest="", **kw): put(B, x, y, f"{d} {rest}".strip(), **kw)
def run(x0, y0, x1, y1):
    d = "E" if x1 > x0 else "W" if x1 < x0 else "S" if y1 > y0 else "N"
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1): belt(x, y, d)
def ug(x, y, d, kind): put(U, x, y, f"{d} ug={kind}")
def cb(s): return "control_behavior='" + s + "'"
def cond(item, cmp, n, sig="item"): return cb('{"circuit_enabled":true,"circuit_condition":{"first_signal":{"type":"%s","name":"%s"},"comparator":"%s","constant":%d}}' % (sig, item, cmp, n))
READ = cb('{"circuit_read_hand_contents":true,"circuit_contents_read_mode":2}')
def request(*items):
    f = ",".join('{"index":%d,"name":"%s","quality":"normal","comparator":"=","count":%d}' % (i + 1, n, k) for i, (n, k) in enumerate(items))
    return "request_filters='{\"sections\":[{\"index\":1,\"filters\":[%s]}]}'" % f
def chest(kind, x, y, rest="", **kw): put({"req": "requester-chest", "pas": "passive-provider-chest", "act": "active-provider-chest"}[kind], x, y, rest, **kw)
def hand(k, x, y, d, filt=None, rest="", label=None):
    name = {"f": "fast-inserter", "l": "long-handed-inserter", "b": "bulk-inserter", "u": "burner-inserter"}[k]
    put(name, x, y, f"{d}" + (f" filter={filt}" if filt else "") + (f" {rest}" if rest else ""), label=label)
def chamber(x, y, recipe, rot="", **kw): big("biochamber", x, y, 3, f"{rot} recipe={recipe}".strip(), **kw)

# ---- the freight (y 0..11): the landing pad, the silo and its three requester chests
big("cargo-landing-pad", -43, 5, 8)
big("rocket-silo", -32, 5, 9)
for x, item, n in ((-35, "processing-unit", 100), (-32, "low-density-structure", 100), (-29, "rocket-fuel", 100)):
    hand("f", x, 10, "S"); chest("req", x, 11, request((item, n)))

# ---- the chambers (y 15..17): C carbon, F fiber, Y yumako, B bioflux, J jellynut, R rocket fuel, N nutrients
chamber(-45, 16, "burnt-spoilage"); chamber(-41, 16, "carbon-fiber"); chamber(-37, 16, "yumako-processing")
chamber(-33, 16, "bioflux"); chamber(-29, 16, "jellynut-processing"); chamber(-25, 16, "rocket-fuel-from-jelly", "E")
chamber(-19, 16, "nutrients-from-bioflux")
hand("b", -43, 16, "W")          # carbon into F
hand("b", -39, 16, "E")          # mash into F
hand("b", -35, 16, "W")          # mash into B
hand("b", -31, 16, "E")          # jelly into B
hand("b", -27, 16, "W")          # jelly into R
chest("req", -45, 13, request(("spoilage", 100))); hand("f", -45, 14, "N")              # spoilage into C
hand("f", -41, 14, "S"); chest("pas", -41, 13, "bar=10")                                  # fiber out
# rocket fuel out, north of R, between the two ends of an underground run of the yumako belt
hand("f", -25, 14, "S"); chest("pas", -25, 13, "bar=20")

# ---- fruit, tapped from the farm's belts on the east (the hands at y 13 and y -9 are the taps)
# yumako: a hand takes from the farm's northward belt at x 5 and lays it westward on row 13 to Y
hand("f", 4, 13, "E", rest=cond("yumako", "<", 30), label="ytap")
run(3, 13, -22, 13); ug(-23, 13, "W", "in"); ug(-27, 13, "W", "out"); run(-28, 13, -36, 13); belt(-37, 13, "W", READ, label="yin")
hand("f", -37, 14, "N")
hand("f", -38, 13, "E", filt="spoilage"); chest("act", -39, 13)                          # what rots at the belt's end
# jellynut: from the farm's belt on row -10, south down column 0, west on row 12 to J
hand("f", 0, -9, "N", rest=cond("jellynut", "<", 30), label="jtap")
run(0, -8, 0, 11); run(0, 12, -28, 12); belt(-29, 12, "W", READ, label="jin")
hand("l", -29, 14, "N")
hand("f", -30, 12, "E", filt="spoilage"); chest("act", -31, 12)

# ---- bioflux: out of B to row 19, east past J and R to N, which takes the end; a chest for the ships takes some
hand("f", -33, 18, "N"); run(-33, 19, -24, 19); ug(-23, 19, "E", "in"); ug(-21, 19, "E", "out"); run(-20, 19, -17, 19)
hand("f", -19, 18, "S")
hand("f", -17, 18, "S"); chest("pas", -17, 17, "bar=3")
hand("f", -16, 19, "W", filt="spoilage"); chest("act", -15, 19)
# N's nutrients out on its west side, down column -22 into the loop
hand("b", -21, 16, "E"); run(-22, 16, -22, 19)

# ---- under each chamber: fuel from the loop, rot and seeds back into it
for x in (-45, -41, -37, -33, -29, -25, -19):
    hand("l", x - 1, 18, "S"); hand("l", x + 1, 18, "N", filt="spoilage")
for x, s in ((-37, "yumako-seed"), (-29, "jellynut-seed")): hand("l", x, 18, "N", filt=s)

# ---- the loop: west on row 20, east on row 21; three filtered splitters take rot and seeds out of it
run(-9, 20, -46, 20); belt(-47, 20, "S"); belt(-47, 21, "E")
for x in range(-46, -9):
    if x in (-44, -40, -35): continue
    if x == -30: belt(x, 21, "E", READ, label="loop")
    else: belt(x, 21, "E")
belt(-9, 21, "N")
for x, item in ((-44, "spoilage"), (-40, "yumako-seed"), (-35, "jellynut-seed")):
    put(SP, x, 22, f"E filter={item} output_priority=right", [(x, 21), (x, 22)])
# seeds into chests that robots empty
for x in (-40, -35):
    belt(x + 1, 22, "S"); hand("f", x + 1, 23, "N"); chest("act", x + 1, 24)
# rot: a chest of it for the carbon chamber and the boot, the rest into the heating tower
belt(-43, 22, "S"); run(-43, 23, -43, 27)
hand("f", -44, 23, "E"); chest("act", -45, 23, "bar=4")
# ---- the boot: spoilage into nutrients, onto the loop only while it is bare
big("assembling-machine-1", -12, 24, 3, "recipe=nutrients-from-spoilage")
hand("f", -12, 26, "S"); chest("req", -12, 27, request(("spoilage", 100)))
hand("l", -12, 22, "S", rest=cond("nutrients", "<", 5), label="boot")
hand("l", -11, 22, "S", filt="spoilage")

# ---- power: the heating tower, two exchangers and four turbines; fuel by a burner hand (it feeds itself), only while
# the tower is under 600 degrees, so it starts again with the whole base dark
big("heating-tower", -40, 28, 3, cb('{"read_temperature":true,"temperature_signal":{"type":"virtual","name":"signal-T"}}'), label="tower")
hand("u", -38, 28, "E", rest=cond("signal-T", "<", 600, "virtual"), label="fuel")
chest("req", -37, 28, request(("rocket-fuel", 20)), label="fchest")
hand("f", -42, 28, "W")          # rot into the tower
for y in (30, 31): put("heat-pipe", -40, y)
for x in (-42, -41, -39, -38): put("heat-pipe", x, 31)
def rect(x0, y0, x1, y1): return [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
for x in (-42, -38):
    put("heat-exchanger", x, 32, "S", rect(x - 1, 32, x + 1, 33))
    for y in (36, 41): put("steam-turbine", x, y, "S", rect(x - 1, y - 2, x + 1, y + 2))
# water: from the south edge up column -40 to the exchangers, and east along row 30 and north to R
for y in range(32, 46): put("pipe", -40, y)
# ---- and east to R: up from the exchangers' pipe, along row 34, then column -23 past the loop by underground pipe
for x in range(-36, -22): put("pipe", x, 32)
for y in range(24, 32): put("pipe", -23, y)
put("pipe-to-ground", -23, 23, "S"); put("pipe-to-ground", -23, 17, "N"); put("pipe", -23, 16); put("pipe", -23, 15)

# ---- robots' ports, a radar, and the yard's own guard
def port(x, y): put("roboport", x, y, "", [(i, j) for i in range(x - 2, x + 2) for j in range(y - 2, y + 2)])
port(0, 24); port(-28, 40); port(-7, 34)
big("radar", -6, 41, 3)
for x in (-32, -20, -14):
    put("gun-turret", x, 44, "", [(x - 1, 43), (x, 43), (x - 1, 44), (x, 44)])
    hand("f", x - 1, 42, "N"); chest("req", x - 1, 41, request(("piercing-rounds-magazine", 30)))

open(os.path.join(K, "blocks", "ents", "gleb_yard.ent"), "w").write("# written by bench/gleb_yard_gen.py: the yard\n" + "\n".join(L) + "\n")
print(len(L), "pieces")
