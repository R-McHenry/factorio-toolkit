"""Draw the plain freighter's deck: python3.12 keystone/bench/freighter_gen.py
writes keystone/blocks/freighter.fk, ents/freighter.ent (every piece but the poles), ents/freighter_overboard.ent
and keystone/bench/freighter_deck.json. Design cells: x 0..29, y from the bow (0) to the stern."""
import json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
W, YS = 30, 87                                 # width; top row of the thrusters
H = YS + 5
HOLES = {(8, 22), (14, 22), (20, 22), (26, 81)}  # empty space the overboard hands throw into
N, E, S, Wd = "N", "E", "S", "W"

ents, used, wires, SKIPPED = [], {}, [], []


def cells(name, x, y, d=None):
    if name.endswith("splitter"):
        return [(x, y), (x + 1, y)] if d in (N, S) else [(x, y), (x, y + 1)] if d == Wd else [(x, y - 1), (x, y)]
    size = {"space-platform-hub": (8, 8), "cargo-bay": (4, 4), "asteroid-collector": (3, 3), "gun-turret": (2, 2),
            "crusher": (2, 3), "electric-furnace": (3, 3), "assembling-machine-2": (3, 3), "chemical-plant": (3, 3),
            "storage-tank": (3, 3), "solar-panel": (3, 3), "thruster": (4, 5)}.get(name, (1, 1))
    w, h = size
    x0, y0 = x - w // 2, y - h // 2
    return [(i, j) for i in range(x0, x0 + w) for j in range(y0, y0 + h)]


def put(name, x, y, d=None, label=None, **kv):
    for c in cells(name, x, y, d):
        if name not in ("asteroid-collector", "stone-wall"):
            assert 0 <= c[0] < W and 0 <= c[1] < H and c not in HOLES, (name, x, y, c)
        assert c not in used, (name, x, y, c, used[c])
        used[c] = name
    ents.append((label, name, x, y, d, kv))


def belt(x, y, d, kind="transport-belt", label=None, **kv):
    put(kind, x, y, d, label, **kv)


def run(path, kind="transport-belt", last=None):
    """A belt along corner points; `last` is the direction of the final cell (else the last leg's)."""
    pts = []
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        dx, dy = (bx > ax) - (bx < ax), (by > ay) - (by < ay)
        d = {(1, 0): E, (-1, 0): Wd, (0, 1): S, (0, -1): N}[(dx, dy)]
        x, y = ax, ay
        while (x, y) != (bx, by):
            pts.append((x, y, d))
            x, y = x + dx, y + dy
    bx, by = path[-1]
    pts.append((bx, by, last or pts[-1][2]))
    for x, y, d in pts:
        if (x, y) not in used:
            belt(x, y, d, kind)
        else:
            SKIPPED.append((x, y, used[(x, y)], path[0]))


def cond(sig, cmp, k, kind="item"):
    return json.dumps({"circuit_enabled": True, "circuit_condition": {
        "first_signal": {"type": kind, "name": sig}, "comparator": cmp, "constant": k}}, separators=(",", ":"))


READ = json.dumps({"circuit_read_hand_contents": True, "circuit_contents_read_mode": 2}, separators=(",", ":"))


def mods(n=2, what="efficiency-module"):
    return json.dumps([{"id": {"name": what}, "items": {"in_inventory": [{"inventory": 4, "stack": k} for k in range(n)]}}],
                      separators=(",", ":"))


def hand(x, y, d, kind="inserter", label=None, only=None, cb=None):
    kv = {}
    if only:
        kv["filter"] = only
    if cb:
        kv["control_behavior"] = cb
    put(kind, x, y, d, label, **kv)


CHUNK = {"m": "metallic-asteroid-chunk", "c": "carbonic-asteroid-chunk", "o": "oxide-asteroid-chunk"}
TURRETS_BOW = 10

# ---- the hold: hub and four cargo bays --------------------------------------------------------------
put("space-platform-hub", 12, 67)
for x in (18, 22):
    for y in (65, 69):
        put("cargo-bay", x, y)

# ---- bow: collectors and the gathering lane ----------------------------------------------------------
for x in (6, 12, 18, 23):
    put("asteroid-collector", x, 0, N)
    hand(x, 2, N)
put("asteroid-collector", 0, 15, Wd)
hand(2, 15, Wd)
put("asteroid-collector", 29, 15, E)
hand(27, 15, E)

# ---- rounds: two ways from the assemblers, column 4 and column 25 -----------------------------------
# the west way comes up column 4 and runs east along row 4; the east way comes up column 25 and runs west along row 9.
# every bow gun takes from both, so a hole in either way starves no bow gun
belt(4, 13, N, "underground-belt", ug="in")
belt(4, 10, N, "underground-belt", ug="out")
run([(4, 9), (4, 4), (24, 4)])
for i in range(TURRETS_BOW):
    x = 5 + 2 * i
    put("gun-turret", x + 1, 7)
    hand(x + 1, 5, N)
    hand(x + 1, 8, S)
# chunk lane: the bow collectors drop on row 3, the east flank comes up column 26 into its head
run([(26, 15), (26, 3), (3, 3), (3, 11)], last=E)
run([(3, 15), (3, 12)])

# guns down each flank, each side from its own way
for y in (28, 38, 48):
    put("gun-turret", 2, y + 1)
    hand(3, y, E)
    put("gun-turret", 28, y + 1)
    hand(26, y, Wd)

# ---- the sorter on rows 11 and 12 --------------------------------------------------------------------
belt(4, 11, E)
put("splitter", 5, 12, E, "sm", filter=CHUNK["m"], output_priority="right")
belt(6, 12, S)
run([(6, 11), (10, 11)])
put("splitter", 11, 12, E, "sc", filter=CHUNK["c"], output_priority="right")
belt(12, 12, S)
run([(12, 11), (18, 11), (18, 20)])
run([(6, 13), (6, 20)])
run([(12, 13), (12, 20)])
for x in (6, 12, 18):                           # the lanes' ends are the module Overboard
    for y in (21, 22):
        used[(x, y)] = "overboard"
    used[(x + 1, 22)] = "overboard"

# ---- crushers: two for metal, one for carbon, one for ice; a returned chunk goes back on its own lane
for col, top, recipe, lane, product in ((6, 14, "metallic", "m", "iron-ore"), (6, 18, "metallic", "m", "iron-ore"),
                                        (12, 14, "carbonic", "c", "carbon"), (18, 14, "oxide", "o", "ice")):
    put("crusher", col + 3, top + 1, recipe=recipe + "-asteroid-crushing", items=mods())
    hand(col + 1, top, Wd)
    hand(col + 1, top + 2, E, only=CHUNK[lane])
    if product == "iron-ore":
        hand(col + 4, top, Wd, "bulk-inserter", only=product)
        hand(col + 4, top + 1, Wd, "bulk-inserter", only=product)
    else:
        hand(col + 4, top, Wd, only=product)
run([(11, 14), (11, 22)], "fast-transport-belt", last=S)                # ore
run([(23, 14), (23, 21), (24, 21), (24, 79)], last=S)                   # ice, on the east lane of column 24
run([(17, 14), (17, 24), (23, 24)], last=E)                             # carbon joins it on the west lane, a row under the lanes' ends

# ---- ore, then 21 furnaces in three columns ------------------------------------------------------------
put("fast-splitter", 10, 23, S)
run([(10, 24), (9, 24)], "fast-transport-belt", last=Wd)
# the oxidizer's ore comes off first, before any furnace: down column 2, under the flank guns, to the plant at the stern
put("fast-splitter", 8, 24, Wd, output_priority="left")
run([(7, 24), (5, 24), (5, 51)], "fast-transport-belt", last=S)
belt(7, 25, Wd)
belt(6, 25, Wd, "underground-belt", ug="in")
belt(3, 25, Wd, "underground-belt", ug="out")
belt(2, 25, S)
belt(2, 26, S)
for y in (27, 37, 47):                                           # under each gun
    belt(2, y, S, "underground-belt", ug="in")
    belt(2, y + 3, S, "underground-belt", ug="out")
run([(2, 31), (2, 36)])
run([(2, 41), (2, 46)])
run([(2, 51), (2, 71), (7, 71)])
run([(11, 24), (11, 25), (17, 25), (17, 51)], "fast-transport-belt")

TOPS = (26, 29, 33, 36, 40, 43, 47, 50)
for top in TOPS:
    for cx in (8, 14, 20):
        put("electric-furnace", cx, top + 1, recipe="iron-plate", items=mods())
    for x, d in ((6, Wd), (10, Wd), (12, E), (16, E), (18, Wd), (22, Wd)):
        hand(x, top + 1, d)
run([(11, 27), (11, 54), (18, 54)], "fast-transport-belt", last=E)      # these join the plates far east, ahead of the assemblers
i = [j for j, e in enumerate(ents) if e[2] == 18 and e[3] == 54][0]
ents[i] = (None, "fast-underground-belt", 18, 54, E, {"ug": "in"})
belt(20, 54, E, "fast-underground-belt", ug="out")
belt(21, 54, S, "fast-transport-belt")                # plates
run([(23, 27), (23, 55), (7, 55)], "fast-transport-belt")
# column 5 ends under the west way of the rounds
# ---- four assemblers, and the two ways out --------------------------------------------------------------
for cx in (7, 10, 13, 16, 22):
    put("assembling-machine-2", cx, 58, recipe="firearm-magazine", items=mods())
    hand(cx, 56, N, "bulk-inserter")
    hand(cx, 60, N)
run([(7, 61), (17, 61)], last=E)
for x in (9, 10, 11, 12):                        # the hub's stock of magazines goes out before the ways part
    hand(x, 62, S, "fast-inserter", only="firearm-magazine")
put("splitter", 18, 61, E)
run([(19, 61), (22, 61)])
belt(23, 61, E, "underground-belt", ug="in")
belt(25, 61, E, "underground-belt", ug="out")
belt(26, 61, N)                                 # round the underground's exit and up column 25
belt(26, 60, Wd)
run([(25, 60), (25, 9), (5, 9)])
belt(19, 60, N)                                 # the west way, under the plates, along row 53
belt(19, 56, N, "underground-belt", ug="in")
belt(19, 54, N, "underground-belt", ug="out")
run([(19, 59), (19, 57)])
run([(19, 53), (12, 53)], last=Wd)
i = [j for j, e in enumerate(ents) if e[2] == 12 and e[3] == 53][0]        # it passes under the plates of column 11
ents[i] = (None, "underground-belt", 12, 53, Wd, {"ug": "in"})
belt(10, 53, Wd, "underground-belt", ug="out")
run([(9, 53), (4, 53), (4, 14)])

# ---- water, fuel, oxidizer; plain recipes. The hub's speed stops the two plants (a wire the bench sets) --
put("chemical-plant", 21, 74, label="melter", recipe="ice-melting", items=mods(3))
hand(23, 74, E, only="ice")
put("chemical-plant", 21, 79, label="fuelp", recipe="thruster-fuel", items=mods(3))
hand(23, 79, E, only="carbon")
put("chemical-plant", 7, 74, label="oxp", recipe="thruster-oxidizer", items=mods(3))
hand(7, 72, N)
for y in (80, 81):                              # the end of column 24 is an Overboard too
    ents[:] = [e for e in ents if not (e[2] == 24 and e[3] == y)]
    used[(24, y)] = "overboard"
used[(25, 81)] = "overboard"


def pipes(cells_):
    for x, y in cells_:
        put("pipe", x, y)


def line(a, b):
    (ax, ay), (bx, by) = a, b
    return [(x, y) for x in range(min(ax, bx), max(ax, bx) + 1) for y in range(min(ay, by), max(ay, by) + 1)]


pipes([(20, 76), (20, 77), (22, 76), (22, 77)])                        # water down into the fuel plant
pipes(line((10, 77), (19, 77)))                                        # and west and up into the oxidizer plant
pipes(line((10, 72), (10, 76)) + [(9, 72), (8, 72)])
pipes(line((20, 81), (20, YS - 4)))                                    # fuel to its manifold on row YS-4
pipes(line((5, YS - 4), (19, YS - 4)))
pipes(line((6, 76), (6, YS - 6)))                                      # oxidizer under the fuel to row YS-2
put("pipe-to-ground", 6, YS - 5, N)
put("pipe-to-ground", 6, YS - 3, S)
pipes(line((6, YS - 2), (24, YS - 2)))
for c in (5, 12, 19):
    put("pipe-to-ground", c, YS - 3, N)
    put("pipe-to-ground", c, YS - 1, S)
    pipes([(c, YS)])
for c in (10, 17, 24):
    pipes([(c, YS - 1), (c, YS)])
for x in (8, 15, 22):
    put("thruster", x, YS + 2)

# ---- a wall down each flank --------------------------------------------------------------------------------
for y in range(1, H):
    if not 14 <= y <= 16:
        put("stone-wall", 0, y)
        put("stone-wall", W - 1, y)

# ---- solar panels wherever three by three is free -----------------------------------------------------------
PANELS = int(os.environ.get("PANELS", "24"))
placed = 0
for y in range(17, H - 1):
    for x in range(2, W - 2):
        if placed >= PANELS:
            break
        if (x, y) == (15, 72):                 # no pole can stand beside this one
            continue
        cs = cells("solar-panel", x, y)
        if all(c not in used and 1 <= c[0] < W - 1 and c[1] < H and c not in HOLES for c in cs):
            put("solar-panel", x, y)
            placed += 1
print("panels placed", placed)


def line_of(label, name, x, y, d, kv):
    s = (f"{label}: " if label else "") + f"{name} {x},{y}" + (f" {d}" if d else "")
    for k, v in kv.items():
        s += f" {k}='{v}'" if any(ch in str(v) for ch in ' {["') else f" {k}={v}"
    return s


ENTS = os.path.join(ROOT, "keystone", "blocks", "ents")
open(os.path.join(ENTS, "freighter.ent"), "w").write(
    "# the plain freighter's deck, drawn by keystone/bench/freighter_gen.py: see keystone/blocks/freighter.fk\n"
    + "".join(line_of(*e) + "\n" for e in ents))
open(os.path.join(ENTS, "freighter_overboard.ent"), "w").write(
    "# the last two tiles of a chunk lane, running south, and the hand that throws into the hole beside them\n"
    'lane: transport-belt 0,0 S control_behavior=\'{"circuit_read_hand_contents":true,"circuit_contents_read_mode":2}\'\n'
    "transport-belt 0,1 S\nover: fast-inserter 1,1 W\n")

CHUNKS = ", ".join(CHUNK.values())
ports, nets = [], []


def port(name, way, items, cs):
    ports.append(f"  port {name}: {way} {items} @cells " + " ".join(f"({x}, {y})" for x, y in cs))


drops = [(6, 3), (12, 3), (18, 3), (23, 3), (3, 15), (26, 15), (7, 14), (13, 14), (19, 14)][:6]
for i, c in enumerate(drops):
    port(f"c{i}", "in", CHUNKS, [c])
nets.append('  net chunks limited "the lanes end in overboard hands": '
            + ", ".join(f"c{i}" for i in range(len(drops))) + " -> om.fill, oc.fill, oo.fill")
port("carbon0", "in", "carbon", [(17, 14)])
port("ice0", "in", "ice", [(23, 14)])
nets.append('  net column24 limited "crushers stop on a full lane; surplus ice goes overboard": carbon0, ice0 -> oi.fill')
for net, item, src, dst in (
        ("ore", "iron-ore", [(11, 14)], [(17, 51), (5, 51), (7, 71)]),
        ("plate", "iron-plate", [(11, 27), (23, 27)], [(7, 55)]),
        ("mags", "firearm-magazine", [(7, 61)], [(24, 4), (5, 9)])):
    for i, c in enumerate(src):
        port(f"{net}{i}", "in", item, [c])
    for i, c in enumerate(dst):
        port(f"{net}_{i}", "out", item, [c])
    nets.append(f"  net {net}: " + ", ".join(f"{net}{i}" for i in range(len(src))) + " -> "
                + ", ".join(f"{net}_{i}" for i in range(len(dst))))

HEAD = """# The plain freighter: the first ship to build. Nauvis to Vulcanus and back; it carries calcite, carbide and packs, and
# lives off the chunks it catches by plain crushing alone. Written by keystone/bench/freighter_gen.py: change it there.
# Compiled by freighter_make.py, measured by freighter_bench.py. Cells: x 0..29 (walls on 0 and 29), y from the bow.
#   rows 0..10   4 collectors on the bow; 10 gun turrets, each fed from both ways of the rounds (rows 4 and 9)
#   rows 11..23  the sorter, the chunk lanes (metal 6, carbon 12, ice 18; surplus overboard), 2 + 1 + 1 crushers,
#                one collector on each flank
#   rows 23..54  24 electric furnaces in three columns; three guns down each flank. The ore for the oxidizer comes off
#                first, down column 2 under the guns, to the plant at the stern.
#   rows 55..61  5 assemblers: firearm magazines; the splitter at column 18 sends them both ways
#   rows 63..70  the hub and four cargo bays: 139 slots
#   rows 72..91  ice melter, fuel and oxidizer plants (plain recipes), 3 thrusters; 24 solar panels where room is
# It cruises at 30 km/s. Measured (freighter_bench.py): two such ships flew 20 round trips each, 4,500 calcite a trip
# of 17.5 min, and lost one wall tile apiece; magazines made 210 a minute at most, asked 140 on average, 250 at most.
# One wire the toolkit cannot draw (the hub has no circuit connector in its catalog): the hub's "read speed", signal V,
# to the fuel and oxidizer plants, each enabled while V < the cruising speed. Set by freighter_bench.py, or by hand.
# Research: space platform thrusters, Vulcanus, military and physical projectile damage 1 and 2 (300 red, 200 green
# beyond military), bulk inserter, inserter capacity bonus 2, efficiency modules, construction robotics, stone walls.
"""
open(os.path.join(ROOT, "keystone", "blocks", "freighter.fk"), "w").write(
    HEAD + '''# the end of a chunk lane: what reaches it waits on the last two tiles, and a hand throws it into space once the lane holds more
module Overboard<chunk, limit> buffer box (0, 0) (2, 1) {
  b = Literal<file="ents/freighter_overboard.ent"> @(0, 0)
  set over: circuit_enabled = true
  set over: circuit_condition = {first_signal: {type: item, name: $chunk}, comparator: ">", constant: $limit}
  wire lim red: lane -> over
  port fill: in all @cells (0, 0)
  port read: wire lane.circuit
}

''' + f"module Freighter box (-1, -1) (30, {H - 1}) {{\n  b = Literal<file=\"ents/freighter.ent\"> @(0, 0)\n"
    "  om = Overboard<chunk=metallic-asteroid-chunk, limit=8> @(6, 21)\n"
    "  oc = Overboard<chunk=carbonic-asteroid-chunk, limit=6> @(12, 21)\n"
    "  oo = Overboard<chunk=oxide-asteroid-chunk, limit=6> @(18, 21)\n"
    "  oi = Overboard<chunk=ice, limit=12> @(24, 80)\n"
    + "\n".join(ports) + "\n" + "\n".join(nets) + "\n}\ns = Freighter @(0, 0)\n")
deck = [(x, y) for x in range(W) for y in range(H) if (x, y) not in HOLES]
json.dump({"deck": deck, "w": W, "h": H, "hub": [12, 67]},
          open(os.path.join(ROOT, "keystone", "bench", "freighter_deck.json"), "w"))
for k in SKIPPED:
    print("skipped", k)
print("pieces", len(ents), "H", H)
