"""The third opening: writes home/*.ent (absolute cells), compiles them with the plant's pipes on the kit's ground, wires and
poles the lot, and writes home/out/PART.fkp for the plan to paste.   python3.12 keystone/opening/gen.py"""
import dataclasses, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from fk.api import *

H = os.path.join(HERE, "home"); OUT = os.path.join(H, "out")
os.makedirs(OUT, exist_ok=True)
CAT = Catalog.load()
GROUND = read_terrain(os.path.join(HERE, "ground.txt"))
KIT = read_reading(os.path.join(HERE, "kit.json"))
POLE = "medium-electric-pole"


class Part:
    def __init__(s): s.lines, s.n = [], 0
    def add(s, what, x, y, d="", **kw):
        s.n += 1
        kvs = "".join(f" {k}={v}" for k, v in kw.items())
        s.lines.append(f"e{s.n}: {what} {x},{y}{' ' + d if d else ''}{kvs}")
    def belt(s, x0, y0, x1, y1, d):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                s.add("transport-belt", x, y, d)
    def pole(s, x, y): s.add(POLE, x, y)


parts = {}
def part(name):
    return parts.setdefault(name, Part())


# ---- row cells: n electric drills on the ore, m stone furnaces north of them, coal from a bus along the south end
def furnace_rows(m):
    seg = {8: [2, "P", 2, 2, "P", 2], 10: [2, "P", 2, 2, "P", 2, 1, "P", 1]}[m]
    rows, y = [], 0
    for k, s in enumerate(seg):
        if s == "P":
            rows.append(("P", y)); y += 1
        else:
            for i in range(s):
                # which row of the furnace its hands stand on: the one nearer its pole
                after = k > 0 and seg[k - 1] == "P"
                far = (i == 0) if not after else (i == 1)
                rows.append(("F", y, y + 1 if not after else y)); y += 2
    return rows, y


def cell(name, x0, ore, n, m, bus_y, pole=POLE):
    p = part(name)
    yd = bus_y - 3 * n - 2
    yj = yd - 1
    rows, L = furnace_rows(m)
    yf = yj - L
    for i in range(n):
        p.add("electric-mining-drill", x0 + 1, yd + 3 * i + 1, "E", resource=ore)
    # the ore belt: north up col 3 past the drills, west at the jog, north up col 0 past the furnaces
    p.belt(x0 + 3, yj + 1, x0 + 3, bus_y - 2, "N")
    p.belt(x0 + 1, yj, x0 + 3, yj, "W")
    p.belt(x0, yf, x0, yj, "N")
    for r in rows:
        if r[0] == "P":
            p.add(pole, x0 + 2, yf + r[1])
        else:
            y, hand = yf + r[1], yf + r[2]
            p.add("stone-furnace", x0 + 3, y + 1)
            p.add("inserter", x0 + 1, hand, "W")
            p.add("inserter", x0 + 4, hand, "W")
    p.belt(x0 + 5, yf - 1, x0 + 5, yj - 1, "N")          # plates north
    for y in range(yd + 2, yd + 3 * n, 7) if pole == POLE else range(yd + 1, yd + 3 * n, 5):
        p.add(pole, x0 + 4, y)
    return yf


FE_X = (-35, -29, -23, -17, -11)
CU_X = (-52, -46)
FE_BUS, CU_BUS = 87, 42
for i, x in enumerate(FE_X):
    yf = cell(f"fe{i}", x, "iron-ore", 5, 8, FE_BUS)
cell("fe5", -5, "iron-ore", 5, 8, FE_BUS, pole="small-electric-pole")     # small poles: the medium ones are all spoken for           # a sixth on the field's thin east edge: two or three drills' worth of ore
for i, x in enumerate(CU_X):
    cyf = cell(f"cu{i}", x, "copper-ore", 6, 10, CU_BUS)
TA, TB = yf - 4, yf - 2                                   # the two iron trunks
for i, x in enumerate(FE_X[:3]):                          # their plate belts go on up to the north trunk
    part(f"fe{i}").belt(x + 5, TA + 1, x + 5, yf - 2, "N")

# trunk A: from cell 0 east, plates of cells 0..2; trunk B from cell 3, of cells 3 and 4
AEND, BEND = 9, 9
part("trunkA0").belt(FE_X[0] + 5, TA, FE_X[1] + 4, TA, "E")
part("trunkA1").belt(FE_X[1] + 5, TA, FE_X[2] + 4, TA, "E")
p = part("trunkA2")
p.belt(FE_X[2] + 5, TA, 1, TA, "E")
p.add("splitter", 2, TA, "E", output_priority="right")     # main on; only what it will not take goes up to the chests
p.belt(3, TA, 4, TA, "E")
p.add("splitter", 5, TA, "E")                             # covers TA-1..TA
p.belt(6, TA, 6, TA, "E")
p.belt(7, TA, 7, TA, "S")
p.belt(6, TA - 1, 16, TA - 1, "E")
p.belt(17, TA - 1, 17, TA, "S")
part("trunkB3").belt(FE_X[3] + 5, TB, FE_X[4] + 4, TB, "E")
p = part("trunkB4")
p.belt(FE_X[4] + 5, TB, 0, TB, "E")
p.add("splitter", 1, TB + 1, "E", output_priority="right")    # covers TB..TB+1; steel first: the chests at the far end of the other way would take all
p.belt(2, TB, BEND, TB, "E")
p.belt(2, TB + 1, 2, TB + 2, "S")
p.belt(2, TB + 3, 5, TB + 3, "E")
for x in (6, 16):                                         # under the down belts of the first two columns
    p.add("underground-belt", x, TB + 3, "E", type="input")
    p.add("underground-belt", x + 2, TB + 3, "E", type="output")
p.belt(9, TB + 3, 15, TB + 3, "E")
p.belt(19, TB + 3, 26, TB + 3, "E")
p.belt(27, TB + 3, 27, TB + 3, "S")
# the plates' chests take overflow only, so that no row ever stands for them and nobody is starved by them
p = part("sinkA")
p.belt(3, TA - 4, 3, TA - 1, "N")
p.add("fast-inserter", 2, TA - 3, "E"); p.add("storage-chest", 1, TA - 3)
p.add("fast-inserter", 4, TA - 3, "W"); p.add("storage-chest", 5, TA - 3)
p.add("fast-inserter", 2, TA - 2, "E"); p.add("storage-chest", 1, TA - 2)
p.add("fast-inserter", 4, TA - 2, "W"); p.add("storage-chest", 5, TA - 2)
# the north and east: trunk B runs on to a belt that fills the works' chests, so that robots need not
p = part("feed")
p.belt(BEND + 1, TB, 21, TB, "E")
p.belt(22, -16, 22, TB, "N")
p = part("sinkF")                      # past the last taker, the belt turns west into chests; the science's tap splits off before them
p.belt(22, -18, 22, -17, "N")
p.belt(18, -19, 22, -19, "W")
for x, y, h, c in ((19, -20, "S", -21), (19, -18, "N", -17), (18, -20, "S", -21)):
    p.add("fast-inserter", x, y, h); p.add("storage-chest", x, c)
for y in (-20, -18):
    p.add("small-electric-pole", 20, y)
p = part("scitap")                      # stands where the belt turned: the science first, the chests get what it leaves
p.add("splitter", 22, -18, "N", output_priority="right")
p.belt(22, -19, 22, -19, "N")
for u, y, h in (("u2", 8, "fast-inserter"), ("u3", -8, "fast-inserter"), ("u1", 0, "inserter"), ("u4", -16, "inserter"), ("u5", 16, "inserter")):
    part("feed_" + u).add(h, 23, y, "W")
# copper trunk: east along the top of the cells, south past the pipes' end, east to its chests
CT = cyf - 2
part("trunkC0").belt(CU_X[0] + 5, CT, CU_X[1] + 4, CT, "E")
p = part("trunkC1")
p.belt(CU_X[1] + 5, CT, -40, CT, "E")
p.belt(-39, CT, -39, 7, "S")
p.belt(-39, 8, -4, 8, "E")
for x in (-12,):                           # one chest: copper is not what the first piece is short of
    p = part("sinkC")
    p.add("fast-inserter", x, 7, "S"); p.add("storage-chest", x, 6)

# ---- steel: three columns of ten stone furnaces; brick: six by the coal. Small poles (of the felled wood) between the furnaces.
def column(name, x0, m, base, chest, limit):
    """Furnaces heading north from `base`: input from the west, coal from the east, output up into a chest, stopping at `limit`."""
    p = part(name)
    L = 5 * (m // 2)
    yf = base - 3 - L
    p.belt(x0, yf, x0, base - 2, "N")
    for g in range(m // 2):
        y = yf + 5 * g
        for fy, h in ((y, y + 1), (y + 3, y + 3)):
            p.add("stone-furnace", x0 + 3, fy + 1)
            p.add("inserter", x0 + 1, h, "W")
            p.add("inserter", x0 + 4, h, "W")
        p.add("small-electric-pole", x0 + 2, y + 2)
    p.belt(x0 + 5, yf - 2, x0 + 5, yf + L - 1, "N")
    item, n = limit
    p.add("fast-inserter", x0 + 5, yf - 3, "S", connect_to_logistic_network="true",
          logistic_condition="'{\"first_signal\":{\"type\":\"item\",\"name\":\"%s\"},\"comparator\":\"<\",\"constant\":%d}'" % (item, n))
    p.add(chest, x0 + 5, yf - 4)


STEEL_X = (8, 18, 28)
for i, x0 in enumerate(STEEL_X):
    column(f"steel{i}", x0, 10, FE_BUS, ("passive-provider-chest", "storage-chest", "active-provider-chest")[i], ("steel-plate", 1900))
    p, col = part(f"steel{i}"), x0 - 1
    top = TA + 1 if i < 2 else TB + 4
    if i < 2:
        p.add("underground-belt", col, TB - 1, "S", type="input")
        p.add("underground-belt", col, TB + 1, "S", type="output")
        top = TB + 2
    p.belt(col, top, col, FE_BUS - 3, "S")
    p.belt(col, FE_BUS - 2, col, FE_BUS - 2, "E")
BX, BBASE = 52, 32
column("brick", BX, 6, BBASE, "storage-chest", ("stone-brick", 2000))
p = part("brick")
p.belt(59, -10, 59, -9, "S")
p.belt(51, -8, 59, -8, "W")
p.belt(50, -8, 50, BBASE - 3, "S")
p.belt(50, BBASE - 2, 51, BBASE - 2, "E")
p.add("electric-mining-drill", 48, 45, "N", resource="coal")
p.belt(48, BBASE, 48, 43, "N")
p.belt(48, BBASE - 1, 52, BBASE - 1, "E")
p.belt(53, BBASE - 1, 53, BBASE - 1, "N")
p.belt(53, BBASE - 2, 53, BBASE - 2, "W")
p.pole(46, 45)
for xy in ((50, 32), (50, 34), (47, 37)):
    p.add("small-electric-pole", *xy)
q = part("steelpoles")
for xy in ((29, 50), (30, 55), (25, 55), (20, 55), (15, 55), (10, 55)):
    q.add("small-electric-pole", *xy)

def tap(name, x0, bus_y):
    """A cell's share of the coal bus: a splitter, up and in from the east; the stub behind makes it a side-load."""
    p = part(name)
    p.add("splitter", x0 + 5, bus_y - 1, "W")
    p.add("transport-belt", x0 + 4, bus_y - 1, "N")
    p.add("transport-belt", x0 + 4, bus_y - 2, "W")
    p.add("transport-belt", x0 + 3, bus_y - 1, "N")
    p.add("transport-belt", x0 + 4, bus_y, "W")


# ---- coal: electric drills at the field's west side onto a belt south, then the bus west under the iron and north to the copper
p = part("coaldrills")
for y in (49, 52):
    p.add("electric-mining-drill", 44, y, "W", resource="coal")
p2 = part("coaldrills2")
for y in (55, 58):
    p2.add("electric-mining-drill", 44, y, "W", resource="coal")
for y in (50, 57):
    p.pole(46, y)
p = part("bus0")                      # coal to the three east cells
p.belt(42, 48, 42, FE_BUS - 1, "S")
p.belt(1, FE_BUS, 42, FE_BUS, "W")
p = part("bus0b")                     # and on to the two west ones
for x in FE_X:
    tap("bus0" if x >= FE_X[2] else "bus0b", x, FE_BUS)
own = {x + d for x in FE_X for d in (4, 5)}
p = part("fe5")                       # no splitter is left for a sixth tap: a hand lifts its coal off the bus
p.add("inserter", -1, FE_BUS - 1, "S")
p.add("transport-belt", -1, FE_BUS - 2, "W")
p.add("transport-belt", -2, FE_BUS - 1, "N")          # behind the ore belt's foot, so that the coal side-loads
for x in range(FE_X[0], 1):
    if x not in own:
        part("bus0" if x >= FE_X[2] else "bus0b").add("transport-belt", x, FE_BUS, "W")
for x0 in STEEL_X:
    q = part(f"steel{STEEL_X.index(x0)}")
    q.add("inserter", x0 + 1, FE_BUS - 1, "S")
    q.add("transport-belt", x0 + 1, FE_BUS - 2, "W")
    q.add("small-electric-pole", x0 + 2, FE_BUS - 1)
p = part("bus1")
p.belt(-39, FE_BUS, FE_X[0] - 1, FE_BUS, "W")
p.belt(-40, CU_BUS + 1, -40, FE_BUS, "N")
for x in CU_X:
    tap("bus1", x, CU_BUS)
own = {x + d for x in CU_X for d in (4, 5)}
for x in range(CU_X[0] + 4, -39):
    if x not in own:
        p.add("transport-belt", x, CU_BUS, "W")

# ---- the chains that join the cells and outposts to the kit's grid
part("tie").pole(0, 10); part("tie").pole(-9, 10)          # the plant's poles to the kit's
p = part("grid")
for xy in ((12, 25), (5, 23), (-2, 23), (-5, 24), (12, 33), (11, 41), (6, 44), (0, 46), (-4, 50),                 # south, to the iron cells
           (-20, -7), (-28, -5), (-34, 1), (-40, 4),                                  # west, to the copper cells
           (16, 42), (20, 42), (27, 46), (34, 48), (41, 47), (44, 40),                                    # to the coal
           (23, 12), (31, 8), (33, 1), (33, -6), (40, -1), (47, -4), (54, -7),                           # to the benches' port and the stone
           (-37, 62), (-38, 68), (-39, 12)):                                                     # to the west port
    p.pole(*xy)

# ---- burner pits and the kit's ore
def iron_pits(name, ys, xs):
    p = part(name)
    for r in ys:
        for x in xs:
            p.add("stone-furnace", x, r + 1)
            p.add("burner-mining-drill", x, r + 3, "N", resource="iron-ore")
iron_pits("pits1", (72,), (-33, -31, -29, -27, -25))
iron_pits("pits1", (78,), (-31,))
p = part("pitscu")
for x in (-35, -33):
    p.add("stone-furnace", x, 35)
    p.add("burner-mining-drill", x, 37, "N", resource="copper-ore")
p = part("orefe")
for y in (23, 26):
    for x in range(4):
        p.add("stone-furnace", 24 + 2 * x, y)
p = part("orecu")
for x in range(8):
    p.add("stone-furnace", 24 + 2 * x, 29)
p = part("coalpit")
for y in (54, 57):
    p.add("burner-mining-drill", 53, y, "W", resource="coal")
p.belt(51, 45, 51, 57, "N")
p.add("inserter", 51, 44, "S"); p.add("passive-provider-chest", 51, 43)
p.pole(52, 43)
p = part("stonepit")
for y in (-20, -17, -14):
    p.add("electric-mining-drill", 57, y, "E", resource="stone")
for y in (-20, -17, -14, -11):
    p.add("electric-mining-drill", 61, y, "W", resource="stone")
p.belt(59, -19, 59, -11, "S")
p.add("inserter", 58, -11, "E"); p.add("passive-provider-chest", 57, -11, bar=7)        # six stacks: the brick columns want the rest
p.pole(63, -16); p.pole(56, -9); p.pole(55, -18)

def filters(**items):
    fs = ",".join('{"comparator":"=","count":%d,"index":%d,"name":"%s","quality":"normal"}' % (n, i + 1, k.replace("_", "-")) for i, (k, n) in enumerate(items.items()))
    return "'{\"sections\":[{\"filters\":[%s],\"index\":1}]}'" % fs
REQ = {"gearasm": dict(stone=180), "redasm": dict(copper_plate=30), "red2": dict(copper_plate=30), "u1": dict(copper_plate=30, iron_plate=20),
       "u2": dict(iron_plate=30), "u3": dict(iron_plate=40), "u4": dict(iron_plate=15, electronic_circuit=8), "u5": dict(iron_plate=10, stone=40)}

# ---- the works: one red unit with its labs, and benches fed by robots
RX, RY = -10, 30
def unit(name, x, y, req=True, hand="fast-inserter"):
    p = part(name)
    if req:
        p.add("requester-chest", x, y, trash_not_requested="true", request_filters=filters(**REQ[name]))
    p.add(hand, x + 1, y, "W")
p = part("gearasm")
p.add("assembling-machine-1", RX + 3, RY, recipe="stone-furnace")
unit("gearasm", RX, RY)
p.pole(RX + 1, RY + 1)
p = part("gearout")                     # the gear place's own chest: the first furnaces, then gears to storage
p.add("inserter", RX + 3, RY - 2, "S", connect_to_logistic_network="true",
      logistic_condition="'{\"first_signal\":{\"type\":\"item\",\"name\":\"iron-gear-wheel\"},\"comparator\":\"<\",\"constant\":40}'")
p.add("passive-provider-chest", RX + 3, RY - 3)
p = part("redasm")
p.add("assembling-machine-1", RX + 3, RY + 4, recipe="automation-science-pack")
unit("redasm", RX, RY + 4, hand="inserter")
p = part("redhand")
p.add("inserter", RX + 3, RY + 2, "N")
TEMP = ("scitap", "lim_u2_belt", "lim_u4_ins", "lim_u3_lab", "lim_u3_am", "lim_u3_circ", "lim_u5_circ", "lim_gear_pole", "lim_gear_fast", "lim_gear_split", "lim_gear_furnace", "lim_u2_more", "lim_u4_more", "lim_u1free", "lim_gearfree", "pits1", "pitscu", "orefe", "orecu", "lim_u3_drill", "lim_u5_gearq")     # stand only for a while, on ground the base takes over
p = part("red2")
p.add("assembling-machine-1", RX + 7, RY, recipe="automation-science-pack")
p.add("requester-chest", RX + 10, RY, trash_not_requested="true", request_filters=filters(**REQ["red2"]))
p.add("inserter", RX + 9, RY, "E")                  # copper in
p.add("inserter", RX + 5, RY, "W")                  # gears from the gear asm
p.add("inserter", RX + 7, RY + 2, "N")              # packs south into the first lab
def labs(name, y, k0, k1):
    p = part(name)
    for k in range(k0, k1):
        p.add("inserter", RX + 5 + 4 * k, y, "W")
        p.add("lab", RX + 7 + 4 * k, y)
labs("labs1", RY + 4, 0, 2)
labs("labs2", RY + 4, 2, 4)
# ---- the works: pairs of assemblers on one requester; P's product goes straight into Q
UNITS = {"u1": (24, 0), "u2": (24, 8), "u3": (24, -8), "u4": (24, -16), "u5": (24, 16)}
def hand(name, what, x, y, d, limit=None):
    p = part(name)
    kw = {}
    if limit:
        item, n = limit
        kw = dict(connect_to_logistic_network="true",
                  logistic_condition="'{\"first_signal\":{\"type\":\"item\",\"name\":\"%s\"},\"comparator\":\"<\",\"constant\":%d}'" % (item, n))
    p.add(what, x, y, d, **kw)
def unit_hand(u, which, limit=None, name=None):
    X, Y = UNITS[u]
    fast_pq = "fast-inserter" if u in ("u1", "u2", "u3", "u5") else "inserter"
    at = {"hp": ("fast-inserter", X + 1, Y, "W"), "hq": ("long-handed-inserter", X, Y + 2, "N"), "pq": (fast_pq, X + 2, Y + 2, "N"),
          "po": ("inserter", X + 5, Y, "W"), "qo": ("inserter", X + 3, Y + 4, "W")}[which]
    hand(name or f"{u}_{which}", *at, limit=limit)
RCP = {"u1": ("copper-cable", "electronic-circuit"), "u2": ("iron-gear-wheel", "transport-belt"), "u3": ("iron-gear-wheel", "iron-gear-wheel"),
       "u4": ("iron-gear-wheel", "inserter"), "u5": ("iron-gear-wheel", "stone-furnace")}
PO = {"u1": ("copper-cable", 100)}
QO = {"u1": ("electronic-circuit", 40), "u2": ("transport-belt", 60), "u3": ("iron-gear-wheel", 120), "u4": ("inserter", 16), "u5": ("stone-furnace", 16)}
for u, (X, Y) in UNITS.items():
    p = part(u)
    p.add("requester-chest", X, Y, trash_not_requested="true", bar=9 if u == "u1" else 6, request_filters=filters(**REQ[u]))
    p.add("assembling-machine-1", X + 3, Y, recipe=RCP[u][0])
    if u in PO:
        p.add("passive-provider-chest", X + 6, Y)
    unit_hand(u, "hp", name=u)
    if u in PO:                              # only where the first one's product is wanted in stock
        unit_hand(u, "po", name=u, limit=PO[u])
    q = part(u + "q")
    q.add("assembling-machine-1", X + 1, Y + 4, recipe=RCP[u][1])
    q.add("passive-provider-chest", X + 4, Y + 4)
    for w in ("hq", "pq"):
        unit_hand(u, w, name=u + "q")
    unit_hand(u, "qo", name=u + "q", limit=QO.get(u))

unit_hand("u1", "qo", limit=("electronic-circuit", 1700), name="lim_u1free")
part("lim_gearfree").add("inserter", RX + 3, RY - 2, "S")
LIM = {"lim_u3_drill": ("u3", "qo", ("electric-mining-drill", 11)), "lim_u5_gearq": ("u5", "qo", ("stone-furnace", 20))}
for n, (u, w, lim) in LIM.items():
    unit_hand(u, w, limit=lim, name=n)

# hands for the mall that builds the science, and for the circuit pairs that follow it (pasted alone: the machines keep their recipes)
MALL = {"lim_u2_belt": ("u2", ("qo",), ("transport-belt", 420)), "lim_u4_ins": ("u4", ("qo",), ("inserter", 60)),
        "lim_u3_lab": ("u3", ("hq", "pq", "qo"), ("lab", 16)), "lim_u3_am": ("u3", ("hq", "pq", "qo"), ("assembling-machine-1", 21)),
        "lim_u3_circ": ("u3", ("hp", "hq", "pq", "qo"), ("electronic-circuit", 1680)), "lim_u5_circ": ("u5", ("hp", "hq", "pq", "qo"), ("electronic-circuit", 1680))}
for n, (u, ws, lim) in MALL.items():
    for w in ws:
        unit_hand(u, w, limit=lim if w == "qo" else None, name=n)
for n, u, item, count in (("lim_u2_more", "u2", "transport-belt", 900), ("lim_u4_more", "u4", "inserter", 200)):
    unit_hand(u, "qo", limit=(item, count), name=n)
for n, what, count in (("lim_gear_furnace", "steel-furnace", 192), ("lim_gear_pole", "small-electric-pole", 60), ("lim_gear_fast", "fast-inserter", 9), ("lim_gear_split", "splitter", 4)):
    part(n).add("inserter", RX + 1, RY, "W")            # a plain hand in: by now no fast one is left
    part(n).add("inserter", RX + 3, RY - 2, "S", connect_to_logistic_network="true",
                logistic_condition="'{\"first_signal\":{\"type\":\"item\",\"name\":\"%s\"},\"comparator\":\"<\",\"constant\":%d}'" % (what, count))

# ---- ports
for name, x, y in (("port_w", -44, 66), ("port_cu", -36, 20), ("port_coal", 43, 32), ("port_mid", 14, 38), ("port_ne", 33, -9)):
    part(name).add("roboport", x, y)


# ---- red and green science and sixteen labs, north of the kit; iron from the works' belt, copper from the copper trunk
p = part("scicu")
p.belt(-3, 8, -3, 8, "E")
p.belt(-2, -43, -2, 8, "N")
p.belt(-2, -44, 20, -44, "E")
p.add("underground-belt", 21, -44, "E", type="input"); p.add("underground-belt", 23, -44, "E", type="output")
p.belt(24, -44, 26, -44, "E")
for y in (-13, -19, -24):
    p.add("small-electric-pole", 32, y)
X0, Y0 = 29, -50
def at(dx, dy): return X0 + dx, Y0 + dy
def run(p, x0, y0, x1, y1, d): p.belt(X0 + x0, Y0 + y0, X0 + x1, Y0 + y1, d)
def ins(p, dx, dy, d, what="inserter"): p.add(what, *at(dx, dy), d)
def am(p, dx, dy, recipe): p.add("assembling-machine-1", *at(dx, dy), recipe=recipe)
def split(p, dx, dy, **kw): p.add("splitter", *at(dx, dy), "E", **kw)          # covers dy-1, dy
def under(p, dx, dy, d, t): p.add("underground-belt", *at(dx, dy), d, type=t)
def pole_at(p, *xys):
    for dx, dy in xys: p.add("small-electric-pole", *at(dx, dy))
p = part("sciin")                        # the two inputs and their splits
p.belt(22, -49, 22, -20, "N")
p.belt(22, -50, 24, -50, "E")
split(p, -4, 1)
run(p, -3, 0, 4, 0, "E")
run(p, -3, 1, -3, 4, "S"); under(p, -3, 5, "S", "input"); under(p, -3, 7, "S", "output"); run(p, -3, 8, -3, 13, "S")
run(p, -3, 14, 1, 14, "E")
split(p, -2, 7)
run(p, -1, 6, 1, 6, "E")
run(p, -1, 7, -1, 12, "S"); under(p, -1, 13, "S", "input"); under(p, -1, 15, "S", "output")
run(p, -1, 16, 2, 16, "E"); run(p, 3, 9, 3, 16, "N")
p = part("scigreen")
run(p, 5, 0, 17, 0, "E")
for dx, what in ((5, "inserter"), (9, "inserter"), (13, "fast-inserter"), (17, "inserter")):
    ins(p, dx, 1, "N", what)
for dx, recipe in ((1, "copper-cable"), (5, "electronic-circuit"), (9, "inserter"), (13, "iron-gear-wheel"), (17, "transport-belt")):
    am(p, dx, 3, recipe)
ins(p, 3, 3, "W", "fast-inserter"); ins(p, 7, 3, "W"); ins(p, 11, 3, "E"); ins(p, 15, 3, "W")
ins(p, 1, 5, "S"); ins(p, 9, 5, "N"); ins(p, 19, 3, "W")
run(p, 20, 3, 20, 5, "S")
run(p, 9, 6, 43, 6, "E")
for dx in (23, 27, 31, 35, 39, 43):
    am(p, dx, 3, "logistic-science-pack"); ins(p, dx, 5, "S"); ins(p, dx, 1, "S")
run(p, 23, 0, 44, 0, "E"); run(p, 45, 0, 45, 21, "S")
pole_at(p, (3, 2), (7, 2), (11, 2), (15, 2), (3, 4), (7, 4), (21, 2), (25, 3), (29, 3), (33, 3), (37, 3), (41, 3), (25, 7))
p = part("scired")
am(p, 1, 11, "iron-gear-wheel"); ins(p, 1, 13, "S", "fast-inserter"); ins(p, 1, 9, "S")
run(p, 1, 8, 22, 8, "E")
for dx in (6, 10, 14, 18, 22):
    am(p, dx, 11, "automation-science-pack"); ins(p, dx, 9, "N"); ins(p, dx, 13, "N")
run(p, 6, 14, 32, 14, "E"); run(p, 33, 14, 33, 21, "S")
pole_at(p, (2, 9), (2, 13), (8, 11), (12, 11), (16, 11), (20, 11), (20, 16))
p = part("scilabs")
run(p, 1, 22, 45, 22, "W")
for dx in range(1, 31, 4):
    p.add("lab", *at(dx, 19)); ins(p, dx, 21, "S")
    p.add("lab", *at(dx, 25)); ins(p, dx, 23, "N")
pole_at(p, *[(dx, y) for y in (21, 23) for dx in range(3, 28, 4)])


SCI = ("scicu", "scilabs", "scired", "scigreen", "sciin")

def cells_of(lay):
    return {tuple(c) for e in lay.entities.values() for c in lay.cells(CAT, e)}


def compile_all():
    src = ['import StarterPlant, OffshorePump from "power.fk"', "plant = StarterPlant @(-12, -14)",
           "pump = OffshorePump @(-33, -33, rot 0)", "net water: pump.out -> plant.water"]
    for n, p in parts.items():
        open(os.path.join(H, n + ".ent"), "w").write("\n".join(p.lines) + "\n")
        if n in TEMP or n in SCI:
            continue
        src.append(f'{n} = Literal<file="{n}.ent"> @(0, 0)')
    open(os.path.join(H, "home.fk"), "w").write("\n".join(src) + "\n")
    force(research="all")
    d = elaborate(os.path.join(H, "home.fk"))
    for f in d.findings:
        if not f.warning: print("design:", f.code, f.where, f.msg[:300])
    base = standing_layout(d)
    mine = cells_of(base)
    taken = cells_of(KIT.layout)
    # overlaps between my own entities, and with what stands or blocks
    seen = {}
    for k, e in base.entities.items():
        for c in base.cells(CAT, e):
            c = tuple(c)
            if c in seen: print("overlap", c, seen[c], k)
            seen[c] = k
    off = set(GROUND.blocking()) | set(GROUND.cliffs)
    for cs in GROUND.rocks.values(): off |= set(cs)
    print("on kit:", sorted(mine & taken)[:10], "blocked:", sorted(mine & off)[:10])
    print("trees/rocks under:", len(mine & set(GROUND.trees)))
    ore = set().union(*(set(GROUND.resources.get(k, {})) for k in ("iron-ore", "copper-ore", "coal", "stone", "crude-oil")))
    route_off = frozenset((off | set(GROUND.trees) | taken | ore) - mine) | frozenset((x, y) for x in range(-80, 80) for y in (range(-90, -60)))
    t = asks(d)
    r = route(d, base, t, options=Options(keep_off=route_off))
    lay = r.layout
    j = judge(d, lay, t, routed=r)
    for f in j.findings:
        if not f.warning: print("judge:", f.code, f.where, f.msg[:200])
    w = place_wires(d, lay, keep_off=frozenset((off | taken | set(GROUND.trees)) - mine), pole=POLE)
    lay = w.layout
    own = [k for k, e in lay.entities.items() if e.name.endswith("electric-pole")]
    lay, keys, _ = join_standing(lay, KIT)
    pole_off = frozenset((off | taken | set(GROUND.trees) | cells_of(lay)))
    c = place_poles(lay, pole=POLE, standing=list(keys) + own, keep_off=pole_off)
    for f in c.findings:
        if not f.warning: print("poles:", f.code, f.where, f.msg[:200])
    lay = merge(lay, c.layout)
    # the science's parts come in after the covers, with poles of their own: no cover may lean on a pole pasted half an hour later
    os.makedirs(os.path.join(H, "sci"), exist_ok=True)         # a second root of the same name, so that the two merge
    open(os.path.join(H, "sci", "home.fk"), "w").write("".join(f'{n} = Literal<file="../{n}.ent"> @(0, 0)\n' for n in SCI))
    sci = standing_layout(elaborate(os.path.join(H, "sci", "home.fk")))
    model = next(w for w in lay.wires if w.colour == "copper")
    print("science overlaps:", sorted(cells_of(sci) & (cells_of(lay) | taken))[:8])
    lay = merge(lay, sci)
    for f in check_ground(lay, GROUND)[:20]:
        if f.code != "nature": print("ground:", f.code, f.where, f.msg[:150])
    nat = set(GROUND.trees)
    for cs in GROUND.rocks.values(): nat |= set(cs)
    under = set().union(*(cells_of(standing_layout(elaborate(os.path.join(H, n + ".fk")))) for n in TEMP)) | mine
    open(os.path.join(H, "nature.txt"), "w").write("".join(f"decon {x},{y},{x},{y}\n" for x, y in sorted(under & nat)))
    print("nature cells", len(under & nat))
    open(os.path.join(H, "nature_sci.txt"), "w").write("".join(f"decon {x},{y},{x},{y}\n" for x, y in sorted(cells_of(sci) & nat)))
    print("science nature cells", len(cells_of(sci) & nat))
    return lay, set(keys)


def wire_up(lay, stood, rank, order):
    """Copper wires of our own: a shortest tree over every pole, the kit's poles joined already (a pasted pole has the wires listed)."""
    pos = {k: lay.xy(e) for k, e in lay.entities.items() if e.name.endswith("electric-pole")}
    reach = {k: 9 if lay.entities[k].name == POLE else 7.5 for k in pos}
    up = {k: k for k in pos}
    def top(k):
        while up[k] != k:
            up[k] = up[up[k]]; k = up[k]
        return k
    kit = [k for k in pos if k in stood]
    for k in kit[1:]: up[top(k)] = top(kit[0])
    model = next(w for w in lay.wires if w.colour == "copper")
    keep = [w for w in lay.wires if w.colour != "copper" or (w.a in stood and w.b in stood)]
    pairs = sorted((max(rank(a), rank(b)), (pos[a][0] - pos[b][0]) ** 2 + (pos[a][1] - pos[b][1]) ** 2, a, b) for a in pos for b in pos if a < b)
    last, late = None, []
    def check(r):
        out = [pos[k] for k in pos if rank(k) == r and top(k) != top(kit[0])]
        if out: late.append((order[r], out[:3]))
    for rk, d2, a, b in pairs:
        if last is not None and rk != last and last >= 0: check(last)
        last = rk
        if d2 <= min(reach[a], reach[b]) ** 2 and top(a) != top(b):
            up[top(a)] = top(b)
            keep.append(dataclasses.replace(model, a=a, b=b))
    if last >= 0: check(last)
    for w in late: print("not powered when pasted:", w)
    lone = {}
    for k in pos: lone.setdefault(top(k), []).append(pos[k])
    if len(lone) > 1: print("GRIDS:", [(len(v), v[0]) for v in lone.values()])
    return dataclasses.replace(lay, wires=tuple(keep))


def write_temp():
    """The parts that stand only for a while: written as they are (the ore furnaces need no power; the chest hand is by the ports' poles)."""
    force(research="all")
    for n in TEMP:
        open(os.path.join(H, n + ".ent"), "w").write("\n".join(parts[n].lines) + "\n")
        open(os.path.join(H, n + ".fk"), "w").write(f'{n} = Literal<file="{n}.ent"> @(0, 0)\n')
        d = elaborate(os.path.join(H, n + ".fk"))
        write_layout(standing_layout(d), os.path.join(OUT, n + ".fkp"))


def write(lay, stood):
    """Each part: its own entities, the poles and pipes nobody named that serve it, and the far end of each wire to an earlier part."""
    first = ("tie", "grid", "power", "gearasm", "gearout", "u1", "u1q", "port_mid", "port_coal", "coalpit", "port_ne", "labs1", "redasm", "redhand",
             "red2", "u2", "u2q", "u3", "u3q", "u5", "u5q", "u4", "u4q",
             "fe4", "trunkB4", "sinkB", "feed", "feed_u2", "feed_u3", "feed_u1", "feed_u4", "feed_u5", "bus0", "coaldrills", "coaldrills2", "fe3", "trunkB3", "stonepit", "bus0b", "bus1", "port_cu", "port_w", "cu1", "trunkC1", "sinkC",
             "fe2", "trunkA2", "cu0", "trunkC0", "fe1", "fe0", "fe5", "steelpoles", "steel0", "steel1", "steel2", "brick", "sinkA", "sinkF", "trunkA0", "trunkA1")
    order = [n for n in first if n in parts or n == "power"] + ["scicu", "scilabs", "scired", "scigreen", "sciin"]
    order += [n for n in parts if n not in TEMP and n not in order]
    keys = [k for k in lay.entities if k not in stood and not k.startswith("stands")]
    keys = [k for k in keys if not set(map(tuple, lay.cells(CAT, lay.entities[k]))) & cells_of(KIT.layout)]
    owner = {}
    for k in keys:
        top = k.split("/")[0]
        if top in order: owner[k] = top
    placed = [k for k in keys if k not in owner]
    extra = [k for k in placed if lay.entities[k].name == POLE]
    print("poles placed by the cover:", len(extra))
    for k in placed:
        e = lay.entities[k]
        if e.name != POLE:
            owner[k] = "power"
        else:       # a cover's pole goes with the earliest part near it
            x, y = lay.xy(e)
            near = [order.index(owner[q]) if owner[q] != "power" else -1 for q in owner
                    if max(abs(lay.xy(lay.entities[q])[0] - x), abs(lay.xy(lay.entities[q])[1] - y)) <= 5]
            owner[k] = "power" if not near or min(near) < 0 else order[min(near)]
    order = order if "power" in order else ["power"] + order
    idx = {k: order.index(v) for k, v in owner.items()}
    # join the poles in the order the parts are pasted, so that each part is powered as soon as it stands
    lay = wire_up(lay, stood, lambda k: idx.get(k, -1), order)
    poles = 0
    from scripts.bill import bill_of
    for i, name in enumerate(order):
        ks = {k for k in owner if owner[k] == name}
        wires, partners = [], set()
        for wr in lay.wires:
            a, b = idx.get(wr.a, -1), idx.get(wr.b, -1)
            if max(a, b) == i:
                wires.append(wr); partners |= {wr.a, wr.b}
        ks |= partners
        if not ks: continue
        s = lay.with_entities(remove=[k for k in lay.entities if k not in ks])
        s = dataclasses.replace(s, wires=tuple(wires))
        write_layout(s, os.path.join(OUT, name + ".fkp"))
        own = lay.with_entities(remove=[k for k in lay.entities if owner.get(k) != name])
        n = sum(1 for e in own.entities.values() if e.name == POLE); poles += n
        print(f"{name}: " + ", ".join(f"{l.item} {l.count:g}" for l in bill_of(own).lines))
    print("poles in all", poles)


if __name__ == "__main__":
    write_temp()
    write(*compile_all())
