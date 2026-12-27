"""Draw the shuttle's deck: python3.12 keystone/bench/shuttle_gen.py
writes keystone/blocks/ents/shuttle.ent (every piece but the poles) and keystone/bench/shuttle_deck.json
(the foundation cells, for the benches). Design cells: x 0..29, y from the bow (0) to the stern.
The layout is described in keystone/blocks/shuttle.fk."""
import json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
W, YS = 30, 105                                 # width; top row of the thrusters
H = YS + 5
HOLES = {(7, 32), (14, 32), (21, 32), (26, 77)}  # empty space the overboard hands throw into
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
LIMIT = {"m": 20, "c": 14, "o": 14}             # chunks a lane holds before its end throws overboard
WANT_OXIDE = 12                                 # reprocess metal and carbon while the oxide lane holds fewer
FUEL_AT = 1800                                  # the fuel and oxidizer tanks are filled up to this: the ship's speed

# ---- the hub and bays --------------------------------------------------------------------------
put("space-platform-hub", 15, 77)
put("cargo-bay", 9, 75)
put("cargo-bay", 9, 79)

# ---- bow: collectors, the gathering belts, turrets ----------------------------------------------
for x in (5, 12, 19, 26):
    put("asteroid-collector", x, 0, N)
    hand(x, 2, N)
for y in (17, 23, 29):
    put("asteroid-collector", 0, y, Wd)
    hand(2, y, Wd)
    put("asteroid-collector", 29, y, E)
    hand(27, y, E)

# magazines: from the assemblers up column 4 and east along row 7 between the two turret rows
# (laid first so the other belts find their cells taken)
belt(4, 15, N, "underground-belt", ug="in")
belt(4, 10, N, "underground-belt", ug="out")
run([(4, 9), (4, 7), (29, 7)])
for i in range(12):                               # front turrets, columns 5..28
    x = 5 + 2 * i
    put("gun-turret", x + 1, 5)
    hand(x + 1, 6, S)
for x in (6, 10, 14, 18, 22, 26):                 # back turrets
    put("gun-turret", x + 1, 10)
    hand(x + 1, 8, N)

# the west chunk lane: bow collectors drop on row 3, down column 3, the west flank hands drop on it too
run([(26, 3), (3, 3), (3, 5)])
belt(3, 6, S, "underground-belt", ug="in")          # row 7 is the magazine belt: jump it
belt(3, 8, S, "underground-belt", ug="out")
run([(3, 9), (3, 13)], last=E)
run([(3, 29), (3, 14)])                            # the west flank collectors drop on the same lane, running north
# the east flank lane, north up column 26, then west along row 11, the collecting row, into the west lane
run([(26, 29), (26, 11), (3, 11)], last=Wd)

# ---- the sorter on rows 13 and 14 ---------------------------------------------------------------
put("splitter", 4, 14, E, "sm", filter=CHUNK["m"], output_priority="right")
belt(5, 14, S)
run([(5, 13), (10, 13)])
put("splitter", 11, 14, E, "sc", filter=CHUNK["c"], output_priority="right")
belt(12, 14, S)
run([(12, 13), (19, 13), (19, 31)])
# lanes down: metal column 5, carbon column 12, oxide column 19
run([(5, 15), (5, 32)])
run([(12, 15), (12, 32)])

# returns up: column 11 (metal) and column 18 (carbon and oxide), under the sorter, onto row 11
run([(11, 31), (11, 16)])
belt(11, 15, N, "underground-belt", ug="in")
belt(11, 12, N, "underground-belt", ug="out")
run([(18, 29), (18, 15)])
belt(18, 14, N, "underground-belt", ug="in")
belt(18, 12, N, "underground-belt", ug="out")

# ---- crushers ------------------------------------------------------------------------------------
for k in range(4):
    top = 16 + 4 * k
    mtop = (16, 20, 25, 29)[k]                  # the metal column leaves row 24 free for the second crusher's ore
    # metal: two crush to ore, two reprocess
    crushing = k < 2
    put("crusher", 8, mtop + 1, recipe="metallic-asteroid-crushing" if crushing else "metallic-asteroid-reprocessing", items=mods())
    hand(6, mtop, Wd, label=None if crushing else f"rm{k}", cb=None if crushing else cond(CHUNK["o"], "<", WANT_OXIDE))
    if k == 0:                                  # the first crusher's ore goes on the far lane of column 10
        hand(9, mtop, Wd, "bulk-inserter", only="iron-ore")
        hand(9, mtop + 1, Wd, "bulk-inserter", only="iron-ore")
    elif k == 1:                                # the second's goes south onto row 24, which side-loads the near lane
        hand(7, mtop + 3, N, "bulk-inserter", only="iron-ore")
        hand(8, mtop + 3, N, "bulk-inserter", only="iron-ore")
    hand(9, mtop + 2, Wd, "long-handed-inserter", only=CHUNK["m"] if crushing else None)
    # carbon: one crushes, two reprocess
    if k < 3:
        crushing = k < 1
        put("crusher", 15, top + 1, recipe="carbonic-asteroid-crushing" if crushing else "carbonic-asteroid-reprocessing", items=mods())
        hand(13, top, Wd, label=None if crushing else f"rc{k}", cb=None if crushing else cond(CHUNK["o"], "<", WANT_OXIDE))
        if crushing:
            hand(16, top, Wd, only="carbon")
            hand(16, top + 2, Wd, "long-handed-inserter", only=CHUNK["c"])
        else:
            hand(16, top + 2, Wd, "long-handed-inserter")
    # oxide: four, to ice and calcite
    put("crusher", 22, top + 1, recipe="advanced-oxide-asteroid-crushing", items=mods())
    hand(20, top, Wd)
    hand(20, top + 2, E, "long-handed-inserter", only=CHUNK["o"])
    hand(23, top, Wd, only="calcite")
    hand(23, top + 2, Wd, "long-handed-inserter", only="ice")

# overboard: each lane's last two cells and the hand that throws what stands over into a hole in the deck are
# the module Overboard of shuttle.fk (ents/shuttle_overboard.ent); here they are only taken out of the deck
run([(7, 24), (9, 24)], "fast-transport-belt", last=E)
for x in (5, 12, 19):
    for y in (31, 32):
        ents[:] = [e for e in ents if not (e[2] == x and e[3] == y)]
        used[(x, y)] = "overboard"
    used[(x + 1, 32)] = "overboard"

# ---- products down and out of the way ------------------------------------------------------------
run([(10, 16), (10, 34)], "fast-transport-belt")                        # iron ore
run([(17, 16), (17, 34), (27, 34), (27, 70)])                            # carbon
run([(24, 16), (24, 33), (28, 33), (28, 70)])                            # calcite
run([(25, 16), (25, 32), (29, 32), (29, 71)])                            # ice

# ---- ore to the furnaces ---------------------------------------------------------------------------
put("fast-splitter", 9, 35, S)                  # half to column 13, which feeds two furnace columns
run([(10, 36), (13, 36), (13, 61)], "fast-transport-belt")
run([(9, 36), (8, 36)], "fast-transport-belt")
put("fast-splitter", 7, 36, Wd)                 # the other half: a quarter each to columns 1 and 25
run([(6, 36), (1, 36), (1, 61)], "fast-transport-belt")
run([(6, 37), (6, 38), (11, 38)], "fast-transport-belt", last=E)
belt(12, 38, E, "fast-underground-belt", ug="in")
belt(14, 38, E, "fast-underground-belt", ug="out")
run([(15, 38), (19, 38)], "fast-transport-belt", last=E)
put("fast-splitter", 20, 38, E, output_priority="left")     # the oxidizer's ore comes off first; its branch soon stands full
run([(21, 37), (26, 37), (26, 64), (20, 64), (20, 87)])
run([(21, 38), (25, 38), (25, 61)], "fast-transport-belt")
for i in range(7):                                                       # 28 furnaces in four columns
    top = 39 + 3 * i + i // 2
    for cx in (4, 10, 16, 22):
        put("electric-furnace", cx, top + 1, recipe="iron-plate", items=mods())
    for x, d in ((2, Wd), (12, E), (14, Wd), (24, E), (6, Wd), (8, E), (18, Wd), (20, E)):
        hand(x, top + 1, d)
# plates: down columns 7 and 19, along row 63 and back east on row 65 under the assemblers
run([(19, 39), (19, 63), (2, 63), (2, 65), (18, 65)], "fast-transport-belt")
run([(7, 39), (7, 62)], "fast-transport-belt", last=S)

# ---- six assemblers: magazines ---------------------------------------------------------------------
for i in range(6):
    cx = 3 + 3 * i
    put("assembling-machine-2", cx, 68, recipe="firearm-magazine", items=mods())
    hand(cx, 66, N, "bulk-inserter")
    hand(cx, 70, N)
# magazines: west along row 71, up column 0, east along row 33, then column 4 (laid above)
run([(18, 71), (0, 71), (0, 33), (4, 33), (4, 16)])
for x in (12, 13, 15, 16):                  # the hub's magazines (the stock at the start) go onto the belt while there is room
    hand(x, 72, S, "fast-inserter", only="firearm-magazine")

# ---- ice, carbon, calcite to the chemical plants ---------------------------------------------------
for c in (27, 28):                                                       # carbon and calcite jump the ice's row
    i = [j for j, e in enumerate(ents) if e[2] == c and e[3] == 70][0]
    belt(c, 71, S, "underground-belt", ug="in")
    belt(c, 73, S, "underground-belt", ug="out")
# ice: column 29 to row 72, west to column 26, down past the melter's hand, the rest overboard
run([(29, 72), (26, 72), (26, 75)], last=S)
hand(26, 76, N, "fast-inserter", "over_ice")
run([(27, 74), (27, 80)])                                                # carbon to the fuel plant
run([(28, 74), (28, 83), (22, 83)])                                      # calcite to both plants
belt(21, 83, Wd, "underground-belt", ug="in")
belt(19, 83, Wd, "underground-belt", ug="out")
run([(18, 83), (10, 83)])

put("chemical-plant", 23, 74, label="melter", recipe="ice-melting", items=mods(3))
hand(25, 74, E)
put("chemical-plant", 23, 80, label="fuelp", recipe="advanced-thruster-fuel", items=mods(3),
    control_behavior=cond("thruster-fuel", "<", FUEL_AT, "fluid"))
hand(25, 80, E, "long-handed-inserter")                                  # carbon
hand(23, 82, S)                                                          # calcite
put("chemical-plant", 23, 87, label="oxp", recipe="advanced-thruster-oxidizer", items=mods(3),
    control_behavior=cond("thruster-oxidizer", "<", FUEL_AT, "fluid"))
hand(23, 85, N, "long-handed-inserter")                                  # calcite
hand(21, 87, Wd)                                                         # ore
hand(14, 81, S, "long-handed-inserter", only="calcite")                  # calcite into the hub
hand(13, 81, S, "long-handed-inserter", only="calcite")


def pipes(cells_):
    for x, y in cells_:
        put("pipe", x, y)


def line(a, b):
    (ax, ay), (bx, by) = a, b
    return [(x, y) for x in range(min(ax, bx), max(ax, bx) + 1) for y in range(min(ay, by), max(ay, by) + 1)]


# water
pipes([(22, 76), (22, 77), (22, 78), (21, 78), (21, 79), (21, 80), (21, 81)])
put("pipe-to-ground", 21, 82, N)
put("pipe-to-ground", 21, 84, S)
pipes([(21, 85), (22, 85)])
# fuel: east of the fuel plant, down column 26 to the fuel manifold on row YS-4
pipes([(24, 82), (25, 82), (25, 81), (26, 81)])
put("pipe-to-ground", 26, 82, N)
put("pipe-to-ground", 26, 84, S)
pipes(line((26, 85), (26, YS - 4)))
pipes(line((3, YS - 4), (25, YS - 4)))
# oxidizer: west along row 89, down column 1 to the manifold on row YS-2
pipes([(22, 89), (24, 89)])
pipes([(x, 89) for x in range(1, 25) if x not in (22, 24)])
pipes(line((1, 90), (1, YS - 2)))

pipes([(x, YS - 2) for x in range(2, 27)])
# the thrusters take fuel at their top left and oxidizer at their top right; the fuel drops jump the oxidizer row
for c in (3, 12, 21):
    put("pipe-to-ground", c, YS - 3, N)
    put("pipe-to-ground", c, YS - 1, S)
    pipes([(c, YS)])
for c in (8, 17, 26):
    pipes([(c, YS - 1), (c, YS)])
put("storage-tank", 24, YS - 8, label="fueltank")          # its lower right corner meets the fuel column
put("storage-tank", 3, YS - 9, label="oxtank")             # its upper left corner meets the oxidizer column
for x in (6, 15, 24):
    put("thruster", x, YS + 2)
wires.append(("fuel", "red", ["fueltank"], ["fuelp"]))
wires.append(("ox", "green", ["oxtank"], ["oxp"]))

# ---- a wall down each flank, outside the guns' reach: a rock takes a wall tile, not a belt ---------------
for y in range(12, H):
    if not any(cy - 1 <= y <= cy + 1 for cy in (17, 23, 29)):       # the flank collectors' mouths stay open
        put("stone-wall", -1, y)
        put("stone-wall", W, y)

# ---- solar panels wherever three by three is free, a free row between pairs for poles -------------------
PANELS = 52
placed = 0
rows_ = [y for y in range(1, H - 2)]
for y in rows_:
    for x in range(1, W - 1):
        if placed >= PANELS:
            break
        cs = cells("solar-panel", x, y)
        ring = [(i, j) for i in range(x - 1, x + 2) for j in range(y - 1, y + 2)]
        if all(c not in used and 0 <= c[0] < W and 0 <= c[1] < H and c not in HOLES for c in cs) and y >= 64 and y % 7 != 3:
            put("solar-panel", x, y)
            placed += 1
print("panels placed", placed)


def line_of(label, name, x, y, d, kv):
    head = f"{label}: " if label else ""
    s = f"{head}{name} {x},{y}" + (f" {d}" if d else "")
    for k, v in kv.items():
        s += f" {k}='{v}'" if any(ch in str(v) for ch in ' {["') else f" {k}={v}"
    return s


CHUNKS = "metallic-asteroid-chunk, carbonic-asteroid-chunk, oxide-asteroid-chunk"
drops = [(5, 3), (12, 3), (19, 3), (26, 3), (3, 17), (3, 23), (3, 29), (26, 17), (26, 23), (26, 29),
         (11, 31), (18, 29), (10, 0)][:-1]
ports, nets = [], []


def port(name, way, items, cs, extra=""):
    ports.append(f"  port {name}: {way} {items}{extra} @cells " + " ".join(f"({x}, {y})" for x, y in cs))


for i, c in enumerate(drops):
    port(f"c{i}", "in", CHUNKS, [c])
nets.append('  net chunks limited "the lanes end in overboard hands": ' + ", ".join(f"c{i}" for i in range(len(drops))) + " -> om.fill, oc.fill, oo.fill")
for net, item, src, dst in (
        ("ore", "iron-ore", [(10, 16), (7, 24)], [(1, 61), (13, 61), (20, 87)]),
        ("carbon", "carbon", [(17, 16)], [(27, 80)]),
        ("calcite", "calcite", [(24, 16)], [(10, 83)]),
        ("ice", "ice", [(25, 16)], [(26, 75)]),
        ("plate", "iron-plate", [(19, 39), (7, 39)], [(18, 65)]),
        ("mags", "firearm-magazine", [(18, 71)], [(29, 7)])):
    for i, c in enumerate(src):
        port(f"{net}{i}", "in", item, [c])
    for i, c in enumerate(dst):
        port(f"{net}_{i}", "out", item, [c])
    nets.append(f"  net {net}: " + ", ".join(f"{net}{i}" for i in range(len(src))) + " -> "
                + ", ".join(f"{net}_{i}" for i in range(len(dst))))
wires = [w for w in wires if not w[0].startswith("lim_") and w[0] != "oxwant"]
wires.append(("oxwant", "green", ["oo.read"], ["rm2", "rm3", "rc1", "rc2"]))
wl = "".join(f"  wire {n} {c}: {', '.join(d)} -> {', '.join(r)}\n" for n, c, d, r in wires)
HEAD = """# The shuttle: a freighter 30 wide (32 with its wall), 110 long, between Nauvis and Vulcanus, that lives off the asteroid
# chunks it catches and lands calcite at home. Written by keystone/bench/shuttle_gen.py: change it there. Compiled by
# shuttle_make.py, measured by shuttle_bench.py. The entity list's cells: x 0..29, y from the bow (0) to the stern.
#   rows 0..10   4 collectors on the bow; 18 gun turrets (12 and 6) either side of one magazine belt (row 7)
#   rows 11..32  the chunk lanes, sorted by two splitters into metal (column 5), carbon (12) and oxide (19); 11 crushers:
#                metal 2 to ore and 2 reprocessing, carbon 1 to carbon and 2 reprocessing, oxide 4 to ice and calcite
#                (advanced). 3 collectors on each flank. Each lane's end throws what stands over into space (Overboard).
#   rows 35..62  28 electric furnaces, four columns;  rows 66..70  6 assemblers: firearm magazines, to the turrets
#   rows 72..89  the hub and 2 cargo bays (99 slots); ice melter, fuel and oxidizer plants; solar panels (49 in all)
#   rows 96..109 two tanks and 3 thrusters. A wire from each tank stops its plant above 1,800: THAT IS THE SPEED.
# Turrets are filled first: the one magazine belt feeds them and nothing else takes from it; the belt is the store (about 450).
# The hub holds the starting stock and the spares it rebuilds from. No bullet damage research.
# Research: advanced-asteroid-processing (calcite; needs agricultural, production and utility science), asteroid-
# reprocessing (needs metallurgic science), space platform thrusters, Vulcanus, efficiency modules, bulk inserter,
# inserter capacity bonus 4, construction robotics (ghosts, so the hub rebuilds), stone walls.
"""
open(os.path.join(ROOT, "keystone", "blocks", "shuttle.fk"), "w").write(
    HEAD + '''# the end of a chunk lane: what reaches it waits on the last two tiles, and a hand throws it into space once the lane holds more
module Overboard<chunk, limit> buffer box (0, 0) (2, 1) {
  b = Literal<file="ents/shuttle_overboard.ent"> @(0, 0)
  set over: circuit_enabled = true
  set over: circuit_condition = {first_signal: {type: item, name: $chunk}, comparator: ">", constant: $limit}
  wire lim red: lane -> over
  port fill: in all @cells (0, 0)
  port read: wire lane.circuit
}

''' + f"module Shuttle box (-1, -1) (30, {H - 1}) {{\n  b = Literal<file=\"ents/shuttle.ent\"> @(0, 0)\n" + "  om = Overboard<chunk=metallic-asteroid-chunk, limit=20> @(5, 31)\n  oc = Overboard<chunk=carbonic-asteroid-chunk, limit=14> @(12, 31)\n  oo = Overboard<chunk=oxide-asteroid-chunk, limit=14> @(19, 31)\n" + wl
    + "\n".join(ports) + "\n" + "\n".join(nets) + "\n}\ns = Shuttle @(0, 0)\n")

os.makedirs(os.path.join(ROOT, "keystone", "blocks", "ents"), exist_ok=True)
open(os.path.join(ROOT, "keystone", "blocks", "ents", "shuttle.ent"), "w").write(
    "# the shuttle's deck, drawn by keystone/bench/shuttle_gen.py: see keystone/blocks/shuttle.fk\n"
    + "".join(line_of(*e) + "\n" for e in ents))
deck = [(x, y) for x in range(W) for y in range(H) if (x, y) not in HOLES] + [c for c, n in used.items() if n == "stone-wall"]
json.dump({"deck": deck, "w": W, "h": H, "hub": [15, 77], "wires": wires},
          open(os.path.join(ROOT, "keystone", "bench", "shuttle_deck.json"), "w"))
for k in SKIPPED: print("skipped", k)
print("pieces", len(ents), "deck", len(deck), "H", H)
