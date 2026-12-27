"""Draw the Aquilo ship: python3.12 keystone/bench/aqship_gen.py [PARTS]
writes keystone/blocks/aquilo_ship.fk, blocks/ents/aqship_deck.ent (every piece but the poles), ents/aqship_overboard.ent
and bench/aqship_deck.json. Cells: x 0..33 (walls on 0 and 33), y from the bow (0) to the stern.
PARTS (for the parked chain tests) is a list of chains to draw: metal carbon power fluid guns; all of them by default."""
import json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
B = os.path.join(ROOT, "keystone", "blocks")
W, H = 34, 147
HOLES = {(9, 32), (15, 32), (23, 32), (22, 43), (24, 80)}            # empty space the overboard hands throw into
N, E, S, Wd = "N", "E", "S", "W"
STEP = {N: (0, -1), E: (1, 0), S: (0, 1), Wd: (-1, 0)}
BACK = {N: S, S: N, E: Wd, Wd: E}
ents, used = [], {}

SIZE = {"space-platform-hub": (8, 8), "cargo-bay": (4, 4), "asteroid-collector": (3, 3), "gun-turret": (2, 2),
        "rocket-turret": (3, 3), "crusher": (2, 3), "foundry": (5, 5), "assembling-machine-2": (3, 3),
        "chemical-plant": (3, 3), "storage-tank": (3, 3), "solar-panel": (3, 3), "thruster": (4, 5),
        "nuclear-reactor": (5, 5)}


def cells(name, x, y, d=None):
    if name.endswith("splitter"):
        return [(x, y), (x + 1, y)] if d in (N, S) else [(x, y), (x, y + 1)] if d == Wd else [(x, y - 1), (x, y)]
    if name == "heat-exchanger":
        w, h = 3, 2
    elif name == "steam-turbine":
        w, h = 3, 5
    elif name in ("pump", "decider-combinator"):
        w, h = 1, 2
    else:
        w, h = SIZE.get(name, (1, 1))
    x0, y0 = x - w // 2, y - h // 2
    if d == S and name in ("pump", "heat-exchanger", "decider-combinator"):            # turned about its origin cell, it reaches down
        y0 = y
    return [(i, j) for i in range(x0, x0 + w) for j in range(y0, y0 + h)]


def put(name, x, y, d=None, label=None, **kv):
    for c in cells(name, x, y, d):
        if name not in ("asteroid-collector", "stone-wall"):
            assert 0 <= c[0] < W and 0 <= c[1] < H and c not in HOLES, (name, x, y, c)
        assert c not in used, (name, x, y, c, used[c])
        used[c] = name
    ents.append((label, name, x, y, d, kv))


BELT, UG, GAP = "fast-transport-belt", "fast-underground-belt", 6


def run(path, last=None, pipe=False):
    """A belt (or a pipe) along corner points. Where the way is taken it goes underground; a corner must be free."""
    seq = []                                                      # (cell, direction of the leg that enters it)
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        d = E if bx > ax else Wd if bx < ax else S if by > ay else N
        dx, dy = STEP[d]
        x, y = ax, ay
        while (x, y) != (bx, by):
            seq.append(((x, y), d))
            x, y = x + dx, y + dy
    seq.append((path[-1], last or seq[-1][1]))
    i = 0
    while i < len(seq):
        (x, y), d = seq[i]
        j = i + 1
        while j < len(seq) and seq[j][0] in used:
            j += 1
        if (x, y) in used:
            raise AssertionError("run %s: %s is taken by %s" % (path, (x, y), used[(x, y)]))
        if j != i + 1 and i and seq[i - 1][1] != d:
            raise AssertionError(("a tunnel cannot open on a corner", path, (x, y)))
        if j == i + 1:
            put("pipe", x, y) if pipe else put(BELT, x, y, d)
            i += 1
            continue
        if j >= len(seq):
            raise AssertionError("run %s ends under %s" % (path, used[seq[i + 1][0]]))
        (ox, oy), od = seq[j]
        dx, dy = STEP[d]
        gap = abs(ox - x) + abs(oy - y) - 1
        assert (ox - x, oy - y) == (dx * (gap + 1), dy * (gap + 1)) and od == d, ("turn under something", path, (x, y))
        assert gap <= (10 if pipe else GAP), ("too long a tunnel", path, (x, y), gap)
        if pipe:
            put("pipe-to-ground", x, y, BACK[d])
            put("pipe-to-ground", ox, oy, d)
        else:
            put(UG, x, y, d, ug="in")
            put(UG, ox, oy, d, ug="out")
        i = j + 1


def pipes(*path):
    run(list(path), pipe=True)


def cond(sig, cmp, k, kind="item"):
    return json.dumps({"circuit_enabled": True, "circuit_condition": {
        "first_signal": {"type": kind, "name": sig}, "comparator": cmp, "constant": k}}, separators=(",", ":"))


def mods(n):
    return json.dumps([{"id": {"name": "efficiency-module"},
                        "items": {"in_inventory": [{"inventory": 4, "stack": k} for k in range(n)]}}], separators=(",", ":"))


def hand(x, y, d, kind="fast-inserter", label=None, only=None):
    put(kind, x, y, d, label, **({"filter": only} if only else {}))


PIECES = []                                        # machines written into the .fk as pieces: (name, module, at, rot)


def piece(label, module, name, x, y, rot=0):
    for c in cells(name, x, y):
        assert c not in used, (label, c, used[c])
        used[c] = name
    PIECES.append((label, module, x, y, rot))


def piece_at(label, module, at, x, y, rot):
    for c in at:
        assert c not in used, (label, c, used[c])
        used[c] = module
    PIECES.append((label, module, x, y, rot))


def craft(name, x, y, recipe, d=None, label=None):
    if name in ("foundry", "chemical-plant"):
        label = label or "%s_%d_%d" % (name[:2], x, y)
        kind = {"iron-ore-melting": "Melt", "casting-iron": "Cast", "ice-melting": "ChemOut", "advanced-thruster-fuel": "ChemInOut",
                "advanced-thruster-oxidizer": "ChemInOut"}.get(recipe, "ChemIn")
        piece(label, kind + "<recipe=%s>" % recipe, name, x, y, 2 if d == S else 0)
        return
    put(name, x, y, d, label, recipe=recipe,
        items=mods({"foundry": 4, "chemical-plant": 3, "crusher": 2, "assembling-machine-2": 2}[name]))


CHUNK = {"m": "metallic-asteroid-chunk", "c": "carbonic-asteroid-chunk", "o": "oxide-asteroid-chunk"}
LANE = {"m": 7, "c": 13, "o": 21}

# ======================================= what stands: the machines and hands, before any belt ===================
# ---- bow collectors, flank collectors
for x in (6, 13, 20, 27):
    put("asteroid-collector", x, 0, N)
    hand(x, 2, N, "inserter")
for y in (24, 38):
    put("asteroid-collector", 0, y, Wd)
    hand(2, y, Wd, "inserter")
    put("asteroid-collector", 33, y, E)
    hand(31, y, E, "inserter")

# ---- bow guns: 12 gun turrets fed from both ways, 8 rocket turrets behind them (for the big rocks)
GUN = {}
for i in range(12):
    x = 6 + 2 * i
    put("gun-turret", x, 7, label="bg%d" % i)
    hand(x, 5, N)
    hand(x, 8, S)
for i in range(8):
    x = 6 + 3 * i
    put("rocket-turret", x, 11, label="br%d" % i)
    hand(x, 13, S)
# flank guns and rocket turrets
for y in (22, 36, 58):                             # the west way of the rounds ends at row 62
    put("gun-turret", 5, y, label="wg%d" % y)
    hand(3, y, Wd)
for y in (36, 58, 80):
    put("gun-turret", 29, y, label="eg%d" % y)
    hand(30, y, E)
for y in (30, 68):
    put("rocket-turret", 5, y, label="wr%d" % y)
    hand(3, y, Wd, "long-handed-inserter")
    put("rocket-turret", 28, y, label="er%d" % y)
    hand(30, y, E, "long-handed-inserter")

# ---- crushers. A column: lane, hands, the crusher, hands, product belt
def crusher(lane, top, recipe, outs, back=True):
    col = LANE[lane]
    craft("crusher", col + 3, top + 1, recipe + ("-asteroid-reprocessing" if "reprocess" in recipe else ""))
    hand(col + 1, top, Wd, "inserter", only=CHUNK[lane])
    if back:
        hand(col + 1, top + 2, E, only=CHUNK[lane])
    for row, kind, only in outs:
        hand(col + 4, top + row, Wd, kind, only=only)


for top in (20, 24):
    craft("crusher", LANE["m"] + 3, top + 1, "metallic-asteroid-crushing")
    hand(8, top, Wd, "inserter", only=CHUNK["m"])
    hand(8, top + 2, E, "inserter", only=CHUNK["m"])
    hand(11, top, Wd, "bulk-inserter", only="iron-ore")
    hand(11, top + 1, Wd, "bulk-inserter", only="iron-ore")
for top in (20, 24, 28):
    craft("crusher", 16, top + 1, "advanced-carbonic-asteroid-crushing")
    hand(14, top, Wd, "inserter", only=CHUNK["c"])
    hand(14, top + 2, E, "inserter", only=CHUNK["c"])
    hand(17, top, Wd, only="carbon")
    hand(17, top + 1, Wd, "long-handed-inserter", only="sulfur")
# oxide: calcite first on the lane (advanced), then ice (plain), and last what is left over is reprocessed
craft("crusher", 24, 21, "advanced-oxide-asteroid-crushing")
hand(22, 20, Wd, "inserter", only=CHUNK["o"])
hand(22, 22, E, "inserter", only=CHUNK["o"])
hand(25, 20, Wd, "inserter", only="ice")
hand(25, 21, Wd, "long-handed-inserter", only="calcite")
craft("crusher", 24, 25, "oxide-asteroid-crushing")
hand(22, 24, Wd, "inserter", only=CHUNK["o"])
hand(22, 26, E, "inserter", only=CHUNK["o"])
hand(25, 24, Wd, "bulk-inserter", only="ice")
hand(25, 25, Wd, "inserter", only="ice")
craft("crusher", 24, 29, "oxide-asteroid-reprocessing")
hand(22, 28, Wd, "inserter", "repro", only=CHUNK["o"])
hand(25, 28, Wd, "long-handed-inserter")

# ---- foundries: one melts, four cast
craft("foundry", 15, 38, "iron-ore-melting", d=S, label="melt")
hand(12, 38, Wd, "bulk-inserter")                  # ore
hand(15, 35, N, "inserter")                                    # calcite
CASTS = (8, 13, 18, 23)
for x in CASTS:
    craft("foundry", x, 51, "casting-iron")
    hand(x, 48, S, "bulk-inserter")

# ---- magazines (4) and rockets (5)
for x in (9, 13, 17, 21):
    craft("assembling-machine-2", x, 58, "firearm-magazine")
    hand(x, 56, N, "bulk-inserter")
    hand(x, 60, N, "inserter")
ROCKET = (8, 11, 14, 17, 20)
for x in ROCKET:
    craft("assembling-machine-2", x, 68, "rocket")
    hand(x - 1, 66, N, "inserter")                             # plates from row 65
    hand(x + 1, 66, N, "long-handed-inserter")     # explosives from row 64
    hand(x, 70, N, "inserter")

# ---- the chemical row: coal of carbon and sulfur, explosives of coal and sulfur
# the coal plant stands first on the carbon-and-sulfur belt: sulfur the explosives took first would leave the carbon
# with no taker and stop the crushers that make both
craft("chemical-plant", 17, 79, "coal-synthesis")
for x in (9, 13):
    craft("chemical-plant", x, 79, "explosives")
    hand(x + 1, 77, S)
    hand(x - 1, 81, S, "inserter", only="sulfur")
    hand(x, 81, S, "long-handed-inserter", only="coal")
hand(16, 81, S, "bulk-inserter", only="carbon")
hand(17, 81, S, "inserter", only="sulfur")
hand(18, 81, N, "long-handed-inserter")
# ---- fuel and oxidizer, advanced
craft("chemical-plant", 19, 88, "advanced-thruster-fuel", label="fuelp")
craft("chemical-plant", 23, 88, "advanced-thruster-oxidizer", label="oxp")
hand(19, 90, S, "inserter", only="calcite")
hand(20, 90, S, "long-handed-inserter", only="carbon")
hand(23, 90, S, "inserter", only="calcite")
hand(24, 90, S, "long-handed-inserter", only="iron-ore")
# ---- ice melters
for x in (9, 13):
    craft("chemical-plant", x, 98, "ice-melting")
    hand(x + 1, 96, N, "inserter")

# ---- the hold: hub and five cargo bays
put("space-platform-hub", 13, 108)
for x in (19, 23):
    for y in (106, 110):
        put("cargo-bay", x, y)
put("cargo-bay", 7, 106)

# ---- power: one reactor, two exchangers, two turbines (the kit's plant's own shape)
put("nuclear-reactor", 15, 118, label="reactor", control_behavior=json.dumps(
    {"read_temperature": True, "temperature_signal": {"type": "virtual", "name": "signal-T"}, "read_fuel": True}, separators=(",", ":")))
for x, y in ((13, 121), (13, 122), (13, 123), (14, 123), (15, 123), (16, 123), (17, 121), (17, 122), (17, 123)):
    put("heat-pipe", x, y)
for x in (13, 17):
    piece_at("hx%d" % x, "HeatExchanger", [(i, j) for i in range(x - 1, x + 2) for j in (124, 125)], x, 124, 2)
    piece("tb%d" % x, "SteamTurbine", "steam-turbine", x, 128, 2)
put("inserter", 12, 118, Wd, "feed", override_stack_size=1,
    control_behavior=cond("signal-F", ">", 0, "virtual"))
put("decider-combinator", 10, 117, S, "dec", control_behavior=json.dumps({"decider_conditions": {"conditions": [
    {"first_signal": {"type": "virtual", "name": "signal-T"}, "comparator": "<", "constant": 600},
    {"first_signal": {"type": "item", "name": "uranium-fuel-cell"}, "comparator": "=", "constant": 0, "compare_type": "and"}],
    "outputs": [{"signal": {"type": "virtual", "name": "signal-F"}, "copy_count_from_input": False}]}}, separators=(",", ":")))
hand(18, 118, Wd, "inserter")                                   # the used cell back out
hand(12, 112, N, "inserter", only="uranium-fuel-cell")          # out of the hub
hand(14, 112, S, "inserter")                                    # and into it

# ---- tanks, pumps and engines at the stern
YS = 142
piece("tfuel", "Tank<fluid=thruster-fuel>", "storage-tank", 22, 133)
piece("tox", "Tank<fluid=thruster-oxidizer>", "storage-tank", 28, 133)
for name, x in (("pfuel", 20), ("pfuel2", 19)):                  # two pumps to each fluid: one alone is enough
    piece_at(name, "Pump<fluid=thruster-fuel>", [(x, 134), (x, 135)], x, 134, 2)
for name, x in (("pox", 29), ("pox2", 28)):
    piece_at(name, "Pump<fluid=thruster-oxidizer>", [(x, 136), (x, 137)], x, 136, 2)
for x in (10, 17, 24):
    piece("th%d" % x, "Thruster", "thruster", x, YS + 2)

# carbon and sulfur come of one crusher: what one has too much of goes overboard, or it stops the other's supply
put("fast-inserter", 24, 81, S, "cdump", filter="carbon", control_behavior=cond("carbon", ">", 100))
put("fast-inserter", 21, 43, Wd, "sdump", filter="sulfur", control_behavior=cond("sulfur", ">", 100))
for h in ((22, 43), (24, 80)):
    used[h] = "overboard"

# ======================================= the belts ===============================================================
# ---- the chunks: from the bow collectors and the flanks to the sorter, and a lane for each kind
run([(27, 3), (4, 3), (4, 15)], last=S)
run([(30, 38), (30, 15), (5, 15)], last=Wd)                     # the east flank into the head of it
run([(3, 38), (3, 16)], last=E)                                 # the west flank up to the sorter
run([(4, 16), (5, 16)], last=E)
put("splitter", 6, 17, E, "sm", filter=CHUNK["m"], output_priority="right")
run([(7, 16), (11, 16)], last=E)
put("splitter", 12, 17, E, "sc", filter=CHUNK["c"], output_priority="right")
run([(13, 16), (21, 16), (21, 30)], last=S)                     # oxide
run([(7, 17), (7, 30)], last=S)
run([(13, 17), (13, 30)], last=S)
for c in LANE.values():                                         # the lanes' ends are the module Overboard
    for y in (31, 32):
        used[(c, y)] = "overboard"
    used[(c + 1, 32)] = "overboard"
# the verticals down the east, west to east: ore 25, ice 26, calcite 28, carbon 30. Sulfur first: the others pass
# under it, and it side-loads onto the carbon's west lane
run([(19, 21), (19, 30), (20, 30), (20, 45), (29, 45)], last=E)
# ore down column 12, then east to column 25
run([(12, 20), (12, 33), (12, 34), (11, 34), (11, 40), (12, 40), (12, 42), (25, 42), (25, 92), (24, 92)], last=Wd)
# calcite: down column 28, a splitter taking a part west to the melting foundry
run([(27, 21), (28, 21), (28, 32)], last=S)
put("splitter", 27, 33, S, "scal")
run([(27, 34), (15, 34)], last=Wd)
run([(28, 34), (28, 91), (19, 91)], last=Wd)
# carbon: down 18, east, down 30
run([(18, 20), (18, 44), (30, 44), (30, 82), (24, 82)], last=Wd)
# ice: column 26 to the melters
run([(26, 20), (26, 95), (10, 95)], last=Wd)
put("splitter", 23, 82, Wd, "scarbon")                          # half to the fuel plant
run([(22, 82), (8, 82)], last=Wd)
run([(22, 83), (21, 83), (21, 93), (20, 93), (20, 92)], last=Wd)
run([(18, 83), (9, 83)], last=Wd)                               # coal
# the reprocessor's chunks back to the head of the lanes
run([(27, 28), (27, 16)], last=N)
# ---- rockets: one way, along the west flank, across behind the bow turrets and down the east flank
run([(22, 71), (1, 71), (1, 14), (32, 14), (32, 68)], last=S)
# ---- magazines: up the west flank, across the bow and down the east flank; there a splitter turns a part back west
run([(9, 61), (22, 61), (22, 62), (2, 62), (2, 4), (31, 4), (31, 7)], last=S)
put("splitter", 30, 8, S, "smag")
run([(30, 9), (5, 9)], last=N)
run([(31, 9), (31, 80)], last=S)
# ---- explosives from the chemical row up to the rocket assemblers
run([(10, 76), (22, 76), (22, 64), (9, 64)], last=Wd)
# ---- plates: from the casting foundries west, down column 5, to the magazines; on to the rockets
run([(23, 47), (3, 47), (3, 55), (24, 55), (24, 65), (7, 65)], last=Wd)
# ---- fuel cells out of the hub to the reactor, used cells back
run([(12, 113), (11, 113), (11, 118)], last=S)
run([(19, 118), (19, 113), (14, 113)], last=Wd)

for i, e in enumerate(ents):                                    # the belt the two dumping hands read
    if (e[2], e[3]) == (30, 70) and e[1] == BELT:
        ents[i] = ("cread",) + e[1:5] + ({"control_behavior": json.dumps({"circuit_read_hand_contents": True, "circuit_contents_read_mode": 2}, separators=(",", ":"))},)

for i, e in enumerate(ents):
    if (e[2], e[3]) == (20, 36) and e[1] == BELT:
        ents[i] = ("sread",) + e[1:5] + ({"control_behavior": json.dumps({"circuit_read_hand_contents": True, "circuit_contents_read_mode": 2}, separators=(",", ":"))},)

# ======================================= the pipes ================================================================
# molten iron: out of the melting foundry's south, round the west side to the casters' south
pipes((16, 41), (4, 41), (4, 54), (22, 54))
# water: from the melters' south up column 7; to the chemical rows; and down to the exchangers
pipes((8, 100), (12, 100))
pipes((7, 100), (7, 77), (16, 77))
for x in (8, 12, 16):
    pass
pipes((8, 86), (24, 86))
pipes((7, 101), (7, 132), (15, 132), (15, 124))
# fuel and oxidizer down to the tanks, pumps and the engines
pipes((18, 90), (18, 101), (24, 101), (24, 134))
pipes((22, 90), (22, 103), (28, 103), (28, 131), (27, 131))
pipes((19, 132), (20, 132))                                     # out of the fuel tank to its two pumps
pipes((19, 133), (20, 133))
for x in (19, 20):
    pipes((x, 136), (x, 137))
pipes((7, 138), (21, 138))
pipes((28, 135), (29, 135))                                     # out of the oxidizer tank to its two
pipes((28, 138), (28, 139))
pipes((29, 138), (29, 139))
pipes((29, 140), (12, 140))
for c in (7, 14, 21):
    if c != 22:
        put("pipe-to-ground", c, YS - 3, N)
        put("pipe-to-ground", c, YS - 1, S)
        put("pipe", c, YS)
for c in (12, 19, 26):
    put("pipe", c, YS - 1)
    put("pipe", c, YS)

# ---- walls down the flanks, and solar panels where three by three is free
for y in range(1, H):
    for x in (0, W - 1):
        if not any((x, y) == c for c in used):
            put("stone-wall", x, y)
PANELS = int(os.environ.get("PANELS", "36"))
placed = 0
for y in range(114, H - 3, 4):
    for x in range(2, W - 2):
        if placed >= PANELS:
            break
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


ENTS = os.path.join(B, "ents")
open(os.path.join(ENTS, "aqship_deck.ent"), "w").write(
    "# the Aquilo ship's deck, drawn by keystone/bench/aqship_gen.py: see keystone/blocks/aquilo_ship.fk\n"
    + "".join(line_of(*e) + "\n" for e in ents))
open(os.path.join(ENTS, "aqship_overboard.ent"), "w").write(
    "# the last two tiles of a chunk lane, running south, and the hand that throws into the hole beside them\n"
    'lane: fast-transport-belt 0,0 S control_behavior=\'{"circuit_read_hand_contents":true,"circuit_contents_read_mode":2}\'\n'
    "fast-transport-belt 0,1 S\nover: fast-inserter 1,1 W\n")

CHUNKS = ", ".join(CHUNK.values())
ports, nets = [], []


LIM = {"carbon": ' limited "carbon and sulfur keep a lane each"'}


def port(name, way, items, cs):
    ports.append(f"  port {name}: {way} {items} @cells " + " ".join(f"({x}, {y})" for x, y in cs))


def net(label, item, srcs, dsts):
    a, b = [], []
    for i, c in enumerate(srcs):
        port(f"{label}{i}", "in", item, [c])
        a.append(f"{label}{i}")
    for i, c in enumerate(dsts):
        port(f"{label}_{i}", "out", item, [c])
        b.append(f"{label}_{i}")
    nets.append(f"  net {label}{LIM.get(label, '')}: {', '.join(a)} -> {', '.join(b)}")


DROPS = [(6, 3), (13, 3), (20, 3), (27, 3), (3, 24), (3, 38), (30, 24), (30, 38), (27, 28)]
for i, c in enumerate(DROPS):
    port(f"c{i}", "in", CHUNKS, [c])
nets.append('  net chunks limited "the lanes end in overboard hands": ' + ", ".join("c%d" % i for i in range(len(DROPS))) + " -> om.fill, oc.fill, oo.fill")
net("ore", "iron-ore", [(12, 20)], [(12, 38), (24, 92)])
net("calcite", "calcite", [(27, 21)], [(15, 34), (19, 91)])
net("ice", "ice", [(26, 20)], [(10, 95)])
net("carbon", "carbon, sulfur", [(18, 20), (19, 21)], [(8, 82), (20, 92)])
net("cell", "uranium-fuel-cell", [(12, 113)], [(11, 118)])
net("used", "depleted-uranium-fuel-cell", [(19, 118)], [(14, 113)])
net("coal", "coal", [(18, 83)], [(9, 83)])
net("plate", "iron-plate", [(23, 47)], [(7, 65)])
net("mag", "firearm-magazine", [(9, 61)], [(31, 80), (5, 9)])
net("rkt", "rocket", [(22, 71)], [(32, 68)])
net("expl", "explosives", [(10, 76)], [(9, 64)])

PNETS = ["  wire heat red: reactor -> dec.in", "  wire go red: dec.out -> feed", "  wire dump green: cread -> cdump, sdump"]
melt = "melt"
CAST_L = ["fo_%d_51" % x for x in CASTS]
PNETS.append("  net molten: melt.out1 -> " + ", ".join(c + ".in1" for c in CAST_L))
PNETS.append("  net water: ch_9_98.out1, ch_13_98.out1 -> ch_9_79.in1, ch_13_79.in1, ch_17_79.in1, fuelp.in1, oxp.in1, hx13.water, hx17.water")
for x in (13, 17):
    PNETS.append("  net steam%d: hx%d.steam -> tb%d.steam" % (x, x, x))
PNETS.append("  net fuel: fuelp.out1 -> tfuel.fill, pfuel.back, pfuel2.back rate=18/s")
PNETS.append("  net ox: oxp.out1 -> tox.fill, pox.back, pox2.back rate=18/s")
PNETS.append("  net engfuel: pfuel.front, pfuel2.front -> th10.fuel, th17.fuel, th24.fuel")
PNETS.append("  net engox: pox.front, pox2.front -> th10.ox, th17.ox, th24.ox")
HEAD = """# The Aquilo ship: Nauvis - Gleba - Aquilo and back on what it makes itself. Written by keystone/bench/aqship_gen.py:
# change it there. Compiled by aqship_make.py, measured by aqship_bench.py. Cells: x 0..33 (walls on 0 and 33).
#   rows 0..14    4 collectors on the bow; 12 gun turrets fed from both ways of the rounds; 8 rocket turrets behind
#   rows 15..32   sorter, a lane to each kind of chunk (surplus overboard); 2 metal, 3 carbon, 1 calcite, 1 ice and
#                 1 reprocessing crusher
#   rows 36..53   1 foundry melting, 4 casting
#   rows 56..70   4 assemblers of magazines, 5 of rockets
#   rows 76..100  coal and explosives, fuel and oxidizer (advanced), 2 ice melters
#   rows 104..113 hub and five cargo bays: 159 slots
#   rows 116..130 1 reactor, 2 heat exchangers, 2 turbines
#   rows 132..146 fuel and oxidizer tanks, two pumps to each, 3 thrusters; 36 solar panels (which start it from dark)
#   flanks        2 collectors, 3 gun turrets and 2 rocket turrets a side
# The deck is solid (34 x 147 but five holes): the hub lays a lost tile only where the foundation round it, the eight
# cells, is one piece (aqship_tiles_rule.lua). A thin way of tiles between two empty stretches is never laid again, and
# neither a fresh paste nor another ghost mends it. Spares and the hub's requests: aqship_spares.json.
# Wires the toolkit does not draw, set by aqship_wire.lua as a player would (the hub has no circuit connector in its
# catalog): the hub's speed V to the two pumps behind the tanks (V < 33); four belts of rounds and rockets and the
# two tanks to the hub: it leaves no port until magazines >= 600, rockets >= 200 and both fluids >= 20000.
"""
plines = "".join("  %s = %s @(%d, %d%s)\n" % (n, mod, x, y, ", rot %d" % r if r else "") for n, mod, x, y, r in PIECES)
body = [HEAD, '''import Melt, Cast, ChemOut, ChemIn, ChemInOut, Thruster from "aqship_parts.fk"
import HeatExchanger, SteamTurbine, Tank, Pump from "power.fk"

''', '''# the end of a chunk lane: what reaches it waits on the last two tiles, and a hand throws it into space once the lane holds more
module Overboard<chunk, limit> buffer box (0, 0) (2, 1) {
  b = Literal<file="ents/aqship_overboard.ent"> @(0, 0)
  set over: circuit_enabled = true
  set over: circuit_condition = {first_signal: {type: item, name: $chunk}, comparator: ">", constant: $limit}
  wire lim red: lane -> over
  port fill: in all @cells (0, 0)
  port read: wire lane.circuit
}

''', f"module AquiloShip box (-1, -1) ({W}, {H - 1}) {{\n  b = Literal<file=\"ents/aqship_deck.ent\"> @(0, 0)\n"
    f"  om = Overboard<chunk=metallic-asteroid-chunk, limit=12> @({LANE['m']}, 31)\n"
    f"  oc = Overboard<chunk=carbonic-asteroid-chunk, limit=20> @({LANE['c']}, 31)\n"
    f"  oo = Overboard<chunk=oxide-asteroid-chunk, limit=20> @({LANE['o']}, 31)\n"
    + plines + "\n".join(ports) + "\n" + "\n".join(nets + PNETS) + "\n}\ns = AquiloShip @(0, 0)\n"]
open(os.path.join(B, "aquilo_ship.fk"), "w").write("".join(body))
deck = [(x, y) for x in range(W) for y in range(H) if (x, y) not in HOLES]
json.dump({"deck": deck, "w": W, "h": H, "hub": [13, 108]},
          open(os.path.join(ROOT, "keystone", "bench", "aqship_deck.json"), "w"))
print("pieces", len(ents), "H", H)
