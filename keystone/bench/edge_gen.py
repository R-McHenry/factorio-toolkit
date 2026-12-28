"""Draw the edge ship: the Aquilo ship (aqship_gen.py) with what is laid onto it for the way to the solar system edge.
    python3.12 keystone/bench/edge_gen.py
writes keystone/blocks/edge_ship.fk, blocks/ents/edge_deck.ent, ents/edge_overboard.ent and bench/edge_deck.json.

The Aquilo ship is taken as it is, moved down three rows from row 4 on, and given:
  five railguns on the bow, their muzzles level with the front, the four collectors between them
  a belt of their rounds behind them, fed from the hub
  eight gun turrets under the collectors, eight rows ahead of the old ones
  two more heat exchangers and turbines on the same reactor
  one more cargo bay"""
import json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
B = os.path.join(ROOT, "keystone", "blocks")
src = open(os.path.join(ROOT, "keystone", "bench", "aqship_gen.py")).read()
G = {"__file__": os.path.join(ROOT, "keystone", "bench", "aqship_gen.py")}
exec(compile(src[:src.index("# ---- walls down the flanks")], "aqship_gen", "exec"), G)   # everything that stands
tail = src[src.index('CHUNKS = ", ".join'):]                                             # and its ports and nets
W, D = G["W"], 3
H = G["H"] + D
RAILS = (2, 10, 17, 24, 31)                                      # middle column of each railgun, rows 0..4
FG = (6, 13, 20, 27)                                             # under each collector, two guns


def down(y):
    return y + D if y >= 4 else y


ents = [(l, n, x, down(y), d, kv) for l, n, x, y, d, kv in G["ents"]]
pieces = [(n, m, x, down(y), r) for n, m, x, y, r in G["PIECES"]]
used = {(x, down(y)): v for (x, y), v in G["used"].items()}
HOLES = {(x, down(y)) for x, y in G["HOLES"]}


def cells(name, x, y, d=None):
    if name == "railgun-turret":
        return [(i, j) for i in range(x - 1, x + 2) for j in range(y - 2, y + 3)]
    return G["cells"](name, x, y, d)


def put(name, x, y, d=None, label=None, **kv):
    for c in cells(name, x, y, d):
        assert 0 <= c[0] < W and 0 <= c[1] < H and c not in HOLES and c not in used, (name, x, y, c, used.get(c))
        used[c] = name
    ents.append((label, name, x, y, d, kv))


def at(x, y):
    return next(i for i, e in enumerate(ents) if (e[2], e[3]) == (x, y))


def drop(x, y):
    del ents[at(x, y)]
    del used[(x, y)]


def tunnel(a, b, d):
    """The belt that stands at a and at b goes underground between them, travelling d."""
    for c, way in ((a, "in"), (b, "out")):
        i = at(*c)
        assert ents[i][1] == "fast-transport-belt" and ents[i][4] == d, (c, ents[i])
        ents[i] = (None, "fast-underground-belt", c[0], c[1], d, {"ug": way})
    dx, dy = G["STEP"][d]
    x, y = a[0] + dx, a[1] + dy
    while (x, y) != b:
        drop(x, y)
        x, y = x + dx, y + dy


# the three rows let in: the trunk of chunks runs on through them
for y in (4, 5, 6):
    put("fast-transport-belt", 4, y, "S")
# the chunk trunk dives under the three middle railguns (the outer two stand beside it)
for x in (24, 17, 10):
    tunnel((x + 2, 3), (x - 2, 3), "W")
for x in RAILS:
    put("railgun-turret", x, 2, "N", "rail%d" % x)
    put("fast-inserter", x, 5, "S", "rh%d" % x, filter="railgun-ammo")
for c in FG:
    for x, hx in ((c, c), (c + 2, c + 1)):                       # the two hands side by side: one tunnel under them
        put("gun-turret", x, 5, label="fg%d" % x)
        put("fast-inserter", hx, 6, "S")                          # from the west way of the rounds, row 7
# the rounds' belt behind the railguns, from the east end to the west
run = G["run"]
G["used"].clear(); G["used"].update(used); G["ents"].clear(); G["ents"].extend(ents)
run([(9, 6), (31, 6)], last="E")
ents, used = list(G["ents"]), dict(G["used"])
# one tunnel under the two hands of the western guns and the chunk trunk together
put("fast-underground-belt", 8, 6, "E", ug="out")
put("fast-underground-belt", 3, 6, "E", ug="in")
put("fast-transport-belt", 2, 6, "E")
# the hub's hand for the rounds; the way from there to (31, 6) is the router's
HUBHAND = (12, 106)
put("fast-inserter", HUBHAND[0], HUBHAND[1], "S", "rounds_out", filter="railgun-ammo")
put("fast-transport-belt", HUBHAND[0], HUBHAND[1] - 1, "N")


def way(start, goal, goal_dir):
    """A fast belt from start (entered northward) to goal (leaving travelling goal_dir), undergrounds of 5 at most."""
    import heapq
    V = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
    ugs = [((e[2], e[3]), e[4]) for e in ents if e[1] == "fast-underground-belt"]

    def free(c):
        return 0 <= c[0] < W and 1 <= c[1] < H and c not in used and c not in HOLES
    q, seen, n = [(0, 0, start, "N", [])], set(), 0
    while q:
        cost, _, c, into, path = heapq.heappop(q)        # c is free and entered travelling `into`
        if (c, into) in seen:
            continue
        seen.add((c, into))
        mine = set()
        for d, (dx, dy) in V.items():
            if (dx, dy) == (-V[into][0], -V[into][1]):
                continue
            if c == goal and d == goal_dir:
                return path + [("belt", c, d)]
            nx = (c[0] + dx, c[1] + dy)
            if free(nx) and nx not in mine:
                n += 1
                heapq.heappush(q, (cost + 1 + (d != into) * 0.1, n, nx, d, path + [("belt", c, d)]))
            if d == into:                                 # a tunnel enters straight
                for gap in range(1, 6):
                    out = (c[0] + dx * (gap + 1), c[1] + dy * (gap + 1))
                    nx = (out[0] + dx, out[1] + dy)
                    span = [(c[0] + dx * k, c[1] + dy * k) for k in range(1, gap + 2)]
                    if any(u in span and (ud in (d, G["BACK"][d])) for u, ud in ugs):
                        break
                    if free(out) and (free(nx) or out == goal) and out not in mine and nx not in mine:
                        n += 1
                        if out == goal:
                            return path + [("in", c, d), ("out", out, d)]
                        heapq.heappush(q, (cost + gap + 3, n, nx, d, path + [("in", c, d), ("out", out, d)]))
    r = sorted({c[1] for c, _ in seen})
    raise AssertionError(("no way for the rounds", r[:5], len(seen), sorted(c for c, _ in seen if c[1] == r[0])[:6], start in used, used.get((start[0], start[1]))))


# one more bay under the one west of the hub
put("cargo-bay", 4, 113)
# two more exchangers and turbines on the reactor's heat
for x in (10, 11, 12, 18, 19, 20):
    put("heat-pipe", x, 126)


def piece(label, module, cs, x, y, rot=0):
    for c in cs:
        assert c not in used, (label, c, used[c])
        used[c] = module
    pieces.append((label, module, x, y, rot))


for x in (10, 20):
    piece("hx%d" % x, "HeatExchanger", [(i, j) for i in range(x - 1, x + 2) for j in (127, 128)], x, 127, 2)
    piece("tb%d" % x, "SteamTurbine", [(i, j) for i in range(x - 1, x + 2) for j in range(129, 134)], x, 131, 2)
# walls down the flanks, and solar panels where three by three is free
for y in range(1, H):
    for x in (0, W - 1):
        if (x, y) not in used:
            put("stone-wall", x, y)
placed = 0
for y in range(117, H - 3, 4):
    for x in range(2, W - 2):
        if placed >= 36:
            break
        cs = cells("solar-panel", x, y)
        if all(c not in used and 1 <= c[0] < W - 1 and c[1] < H and c not in HOLES for c in cs):
            put("solar-panel", x, y)
            placed += 1
print("panels placed", placed)

drop(2, 16)                                                      # the west way of the magazines stays under longer
drop(2, 15)
ents[at(2, 14)] = (None, "fast-underground-belt", 2, 14, "N", {"ug": "out"})
# north up column 29, then west along the row behind the rocket turrets' hands and north again up column 1
for kind, c, d in way((HUBHAND[0], HUBHAND[1] - 2), (29, 23), "N"):
    if c in used:
        raise AssertionError((kind, c, used[c]))
    put("fast-transport-belt", c[0], c[1], d) if kind == "belt" else put("fast-underground-belt", c[0], c[1], d, ug=kind)
tunnel((28, 17), (30, 17), "E")                                  # the rockets duck under them
G["used"].clear(); G["used"].update(used); G["ents"].clear(); G["ents"].extend(ents)
run([(29, 22), (29, 16), (8, 16)], last="W")
ents, used = list(G["ents"]), dict(G["used"])
put("fast-underground-belt", 7, 16, "W", ug="in")                # under a rocket hand and the chunk trunk at once
put("fast-underground-belt", 3, 16, "W", ug="out")
for x in (2,):
    put("fast-transport-belt", x, 16, "W")
for y in (16, 15, 14, 13):
    put("fast-transport-belt", 1, y, "N")
put("fast-underground-belt", 1, 12, "N", ug="in")
put("fast-underground-belt", 1, 7, "N", ug="out")
put("fast-transport-belt", 1, 6, "E")
print("rounds' way laid")


# ---- rounds made on deck: two assemblers against the hub's west side, steel and copper cable out of the hold,
# explosives off a splitter on the rockets' belt, the rounds back into the hold
def gone(x, y):
    i = at(x, y)
    for c in cells(ents[i][1], x, y, ents[i][4]):
        used.pop(c, None)
    del ents[i]


def ptunnel(x, y0, y1):
    """The pipe down column x goes under, from y0 to y1."""
    for y in range(y0, y1 + 1):
        if (x, y) in used:
            drop(x, y)
    put("pipe-to-ground", x, y0, "N")
    put("pipe-to-ground", x, y1, "S")


for c in ((7, 109), (4, 113)):                                   # the two western bays move east of the others
    gone(*c)
ptunnel(7, 106, 115)
ptunnel(28, 106, 115)
for y in (109, 113):
    put("cargo-bay", 27, y)
FAST = G["json"].dumps([{"id": {"name": "speed-module-3"}, "items": {"in_inventory": [{"inventory": 4, "stack": k} for k in range(4)]}}],
                       separators=(",", ":"))
for y in (108, 112):
    put("assembling-machine-3", 6, y, label="rounds%d" % y, recipe="railgun-ammo", items=FAST)
    put("bulk-inserter", 8, y - 1, "E", "rin%d" % y)             # steel and cable out of the hub
    put("fast-inserter", 8, y + 1, "W", "rout%d" % y)            # the rounds back into it
    put("fast-inserter", 4, y, "W", "rex%d" % y, filter="explosives")
G["used"].clear(); G["used"].update(used); G["ents"].clear(); G["ents"].extend(ents)
ents, used = G["ents"], G["used"]
gone_at = at(16, 79)
del ents[gone_at]; del used[(16, 79)]
G["put"]("splitter", 16, 79, "E", "sexp")
run([(17, 78), (17, 77), (3, 77), (3, 112)], last="S")
ents, used = list(G["ents"]), dict(G["used"])


# the magazine machines carry speed modules here: on efficiency modules they make 180 a minute and the edge takes
# 200, so the guns at the far end of the belt (the eastern bow) run dry late in the flight and the railguns are lost
MAGFAST = G["json"].dumps([{"id": {"name": "speed-module"}, "items": {"in_inventory": [{"inventory": 4, "stack": k} for k in range(2)]}}],
                          separators=(",", ":"))
# and so do the three carbon crushers: the rounds on deck doubled the explosives wanted, carbon is what runs short
# for the coal, and one of the three stands jammed at times on the chunk it cannot put back
for e in ents:
    if e[5].get("recipe") in ("firearm-magazine", "advanced-carbonic-asteroid-crushing"):
        e[5]["items"] = MAGFAST


def line_of(label, name, x, y, d, kv):
    s = (f"{label}: " if label else "") + f"{name} {x},{y}" + (f" {d}" if d else "")
    for k, v in kv.items():
        s += f" {k}='{v}'" if any(ch in str(v) for ch in ' {["') else f" {k}={v}"
    return s


open(os.path.join(B, "ents", "edge_deck.ent"), "w").write(
    "# the edge ship's deck, drawn by keystone/bench/edge_gen.py: see keystone/blocks/edge_ship.fk\n"
    + "".join(line_of(*e) + "\n" for e in ents))
open(os.path.join(B, "ents", "edge_overboard.ent"), "w").write(open(os.path.join(B, "ents", "aqship_overboard.ent")).read())


# ---- the .fk: the Aquilo ship's ports and nets at their new rows, and the new ones
T = dict(G)
T.update(ents=ents, PIECES=pieces, used=used, HOLES=HOLES, H=H, B=B, ROOT=ROOT)
tail = tail.replace("def port(name, way, items, cs):\n    ports.append(",
                    "def port(name, way, items, cs):\n    cs = [(x, down(y)) for x, y in cs]\n    ports.append(")
tail = tail.replace('os.path.join(B, "aquilo_ship.fk")', 'os.path.join(B, "edge_ship.fk")').replace("aqship_deck.json", "edge_deck.json")
tail = tail.replace("ents/aqship_deck.ent", "ents/edge_deck.ent").replace("ents/aqship_overboard.ent", "ents/edge_overboard.ent")
tail = tail.replace("module AquiloShip", "module EdgeShip").replace("s = AquiloShip", "s = EdgeShip").replace("@({LANE['m']}, 31)", "@({LANE['m']}, 34)")
tail = tail.replace("@({LANE['c']}, 31)", "@({LANE['c']}, 34)").replace("@({LANE['o']}, 31)", "@({LANE['o']}, 34)")
tail = tail.replace('"hub": [13, 108]', '"hub": [13, 111]')
tail = tail.replace('HEAD = """', 'OLDHEAD = """').replace("plines = ", '''HEAD = """# The edge ship: the Aquilo ship with railguns laid on it at Aquilo, for the way to the solar system edge.
# Written by keystone/bench/edge_gen.py: change it there. Compiled by edge_make.py, flown by edge_bench.py.
# Cells: x 0..33, y from the bow. rows 0..4 five railguns, the collectors between them; row 6 their rounds, from the
# hub. From row 7 on the Aquilo ship (blocks/aquilo_ship.fk), three rows further down.
"""
NETS_MORE()
plines = ''', 1)
tail = tail.replace('open(os.path.join(ENTS, "aqship', 'open(os.path.join(ENTS, "edge')


def NETS_MORE():
    T["ports"].append("  port raw0: in railgun-ammo @cells (%d, %d)" % (HUBHAND[0], HUBHAND[1] - 1))
    T["ports"].append("  port raw_0: out railgun-ammo @cells (31, 6)")
    T["nets"].append("  net rounds: raw0 -> raw_0")
    T["ports"].append("  port expl_deck: out explosives @cells (3, 112)")
    N = T["nets"]
    for i, n in enumerate(N):
        if n.startswith("  net expl"):
            N[i] = n + ", expl_deck"
    P = T["PNETS"]
    for i, p in enumerate(P):
        if p.startswith("  net water"):
            P[i] = p + ", hx10.water, hx20.water"
    for x in (10, 20):
        P.append("  net steam%d: hx%d.steam -> tb%d.steam" % (x, x, x))


T["down"] = down
T["NETS_MORE"] = NETS_MORE
exec(compile(tail, "edge_tail", "exec"), T)
