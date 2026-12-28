"""The start on Fulgora, generated: python3.12 keystone/bench/fulg_start_gen.py
Reads .game/mod/fulg_base.fkp (never written) and writes .game/mod/fulg2_*.fkp (stages of it and the starter works),
bench/fulg_start_setup.lua (the first shipment in a ship's hub), bench/fulg_start.plan and .game/mod/fulg2_ship.txt.
World cells: all paste at @0,0 on fulgora."""
import os, sys, collections, math, re, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
from scripts.bill import bill_of
MOD = os.path.join(ROOT, ".game", "mod"); H = os.path.join(ROOT, "keystone", "bench")
cat = Catalog.load()
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "fulg_base.ground"))
hard = {(c[0], c[1]) for c in g.blocking()} | {(c[0], c[1]) for c in g.cliffs}

BASE = os.path.join(MOD, "fulg_base.fkp")
text = open(BASE).read().rstrip("\n").split("\n")
HEAD = [l for l in text if not l.startswith(("e ", "w "))]
E = {l.split(" ")[1]: l for l in text if l.startswith("e ")}
W = [l for l in text if l.startswith("w ")]
lay = read_layout(BASE)
C = {k: {(c[0], c[1]) for c in lay.cells(cat, lay.entities[k])} for k in E}
NAME = {k: l.split(" ")[2] for k, l in E.items()}
AT = {k: tuple(map(int, l.split(" ")[3].split(","))) for k, l in E.items()}
DIRS = {"N": 0, "E": 4, "S": 8, "W": 12}

def cells(name, x, y, d=None): return {(c[0], c[1]) for c in cat.cells(name, (x, y), DIRS.get(d, 0))}
def mid(c): return (sum(x for x, y in c) / len(c) + .5, sum(y for x, y in c) / len(c) + .5)

# -- which stage every piece of the base belongs to
def stage_of(k):
    name = NAME[k]
    if name == "roboport": return "F"
    if k.startswith("y/") and name == "cargo-landing-pad": return "F"
    p = k.split("/")[0]
    if re.match(r"r\d+$", p): return "F" if int(p[1:]) < 3 else "M2"
    if k.startswith("s/s0/") or p in ("oa", "ra"): return "M"
    if k.startswith(("s/s1/",)) or p in ("ob", "oc", "res", "r2"): return "M2"
    if p == "j":
        net = k.split("/")[1].lstrip("t~")
        if net in ("ore_a", "ore_a2"): return "M"
        if net in ("ore_b", "ore_c", "ore_bc", "ore_bcd"): return "M2"
        return "R"
    if p == "g": return "G"
    if k.startswith("k/") and "recipe=electromagnetic-science-pack" in E[k]: return "K"
    if p in ("rod", "+power"): return None                     # by need
    return "R"
ORDER = ["F", "M", "M2", "R", "K", "G"]
ST = {k: stage_of(k) for k in E}
missing_p = [k for k in ST if ST[k] == "M" and k.startswith("s/")]
assert missing_p, "no sorter segment 0"

# the gate's two belt cells: plain belts until the gate is built (without them the sorter gets no scrap)
EXTRA = {}
def extra(key, name, at, d=None, attrs="", stage="M"):
    EXTRA[key] = f"e {key} {name} {at[0]},{at[1]}" + (f" {d}" if d else "") + (f" {attrs}" if attrs else "")
    ST[key] = stage; NAME[key] = name; AT[key] = at; C[key] = cells(name, at[0], at[1], d); E[key] = EXTRA[key]
extra("t/head0", "fast-transport-belt", (-387, 12), "S")
extra("t/head1", "fast-transport-belt", (-351, 12), "S")
for k in [k for k in E if k.startswith("g/head")]:
    ST[k] = "G"

# -- all cells the base will ever use
base_used = set().union(*(C[k] for k in E))

# -- poles: the wire graph, a tree from the root, and which poles a set of pieces wants
SUPPLY = {"small-electric-pole": 2.5, "medium-electric-pole": 3.5, "substation": 9, "big-electric-pole": 2}
NEEDS = ("decider-combinator", "bulk-inserter", "assembling-machine-2", "chemical-plant", "electromagnetic-plant", "foundry", "recycler", "electric-furnace",
         "big-mining-drill", "bulk-inserter", "fast-inserter", "long-handed-inserter", "roboport", "rocket-silo", "cargo-landing-pad",
         "accumulator", "lightning-rod", "solar-panel")
poles = [k for k in E if NAME[k] in SUPPLY]
adj = collections.defaultdict(set)
for l in W:
    f = l.split(" ")
    if f[2] == "copper": adj[f[3]].add(f[4]); adj[f[4]].add(f[3])
def supplies(p, k):
    px, py = mid(C[p]); s = SUPPLY[NAME[p]]
    return any(abs(x + .5 - px) < s + .5 - .01 and abs(y + .5 - py) < s + .5 - .01 for x, y in C[k])
pole_grid = collections.defaultdict(list)
for p in poles: pole_grid[(AT[p][0] // 20, AT[p][1] // 20)].append(p)
def poles_near(at):
    return [p for i in (-1, 0, 1) for j in (-1, 0, 1) for p in pole_grid.get((at[0] // 20 + i, at[1] // 20 + j), ())]

ports = [k for k in E if NAME[k] == "roboport"]
root = min((p for p in poles if adj[p]), key=lambda p: math.dist(mid(C[p]), (-265, -33)))
parent = {root: None}; q = [root]
for a in q:
    for b in sorted(adj[a]):
        if b not in parent: parent[b] = a; q.append(b)
assert all(p in parent for p in poles), ("poles off the grid", [p for p in poles if p not in parent][:5])
def path(p):
    out = []
    while p: out.append(p); p = parent[p]
    return out

# -- rods within 10 of a cell
rods = [k for k in E if NAME[k] == "lightning-rod"]
rod_grid = collections.defaultdict(list)
for k in rods: rod_grid[(AT[k][0] // 12, AT[k][1] // 12)].append(k)
def rods_for(cs):
    out = set()
    for x, y in cs:
        near = [k for i in (-1, 0, 1) for j in (-1, 0, 1) for k in rod_grid.get((x // 12 + i, y // 12 + j), ())
                if (AT[k][0] - x) ** 2 + (AT[k][1] - y) ** 2 <= 100]
        if near: out.add(min(near, key=lambda k: (AT[k][0] - x) ** 2 + (AT[k][1] - y) ** 2))
    return out

# -- extra ports: every piece of the base within some port's building area (55 about it), the ports one network
def port_cells(x, y): return cells("roboport", x, y)
def cmid(x, y): return mid(port_cells(x, y))
have = [mid(C[k]) for k in ports]
left = [mid(C[k]) for k in E if not any(abs(mid(C[k])[0] - a) <= 54 and abs(mid(C[k])[1] - b) <= 54 for a, b in have)]
kept_new = []
spot_bad = lambda cs: cs & base_used or cs & hard
while left:
    best = None
    for x in range(-440, -144, 4):
        for y in range(-132, 150, 4):
            c = cmid(x, y)
            if not any(max(abs(c[0] - a), abs(c[1] - b)) <= 46 for a, b in have): continue
            n = sum(1 for p in left if abs(p[0] - c[0]) <= 54 and abs(p[1] - c[1]) <= 54)
            if n and (best is None or n > best[0]) and not spot_bad(port_cells(x, y)): best = (n, x, y, c)
    assert best, ("pieces no port reaches", left[:4])
    n, x, y, c = best
    k = f"x/port{len(kept_new)}"; extra(k, "roboport", (x, y), stage="M2" if y < 60 or x < -300 else "R"); kept_new.append(k)
    base_used |= C[k]; have.append(c); ports.append(k)
    left = [p for p in left if not (abs(p[0] - c[0]) <= 54 and abs(p[1] - c[1]) <= 54)]
print("extra ports", [(AT[k], ST[k]) for k in kept_new])

# -- own poles and rods for the things added here (ports): a chain of big poles to the nearest base pole
def free(cs, more=()): return not (cs & base_used) and not (cs & hard) and not (cs & set(more))
def near_free(x, y, name, r=12, ok=lambda a, b: True):
    for dx, dy in sorted(((i, j) for i in range(-r, r + 1) for j in range(-r, r + 1)), key=lambda c: c[0] ** 2 + c[1] ** 2):
        if free(cells(name, x + dx, y + dy)) and ok(x + dx, y + dy): return (x + dx, y + dy)
    raise SystemExit(f"no room for {name} near {x},{y}")
ADDW = []
def wire(a, b): ADDW.append(f"w 0 copper {a} {b}"); adj[a].add(b); adj[b].add(a)
REACH = {"small-electric-pole": 7.5, "medium-electric-pole": 9, "substation": 18, "big-electric-pole": 30}
n_own = 0
def own_pole(name, at, stage, to):
    global n_own
    k = f"t/pole{n_own}"; n_own += 1
    extra(k, name, at, stage=stage); base_used.update(C[k]); poles.append(k); pole_grid[(at[0] // 20, at[1] // 20)].append(k)
    wire(to, k); parent[k] = to
    return k
def chain_to(target, stage, name="big-electric-pole", start=None):
    """poles from the grid to within supply of the cell `target`; returns the last one"""
    best = start or min((p for p in poles if not p.startswith("t/sunpole")), key=lambda p: math.dist(mid(C[p]), target))
    for _ in range(40):
        p = mid(C[best]); d = math.dist(p, target)
        if d <= SUPPLY[name] + 1: return best
        step = min(d - 1, min(REACH[name], REACH[NAME[best]]) - 1)
        aim = (p[0] + (target[0] - p[0]) * step / d, p[1] + (target[1] - p[1]) * step / d)
        at = near_free(int(aim[0]), int(aim[1]), name, ok=lambda a, b: math.dist(mid(cells(name, a, b)), p) <= min(REACH[name], REACH[NAME[best]]) - .2)
        best = own_pole(name, at, stage, best)
    raise SystemExit("chain too long")
for k in kept_new:
    x, y = AT[k]
    if any(supplies(p, k) for p in poles_near(AT[k])): continue
    at = near_free(x + 2, y, "medium-electric-pole", r=5, ok=lambda a, b: any(abs(a - cx) <= 3 and abs(b - cy) <= 3 for cx, cy in C[k]))
    best = min(poles, key=lambda p: math.dist(mid(C[p]), at))
    if math.dist(mid(C[best]), at) > 8.5:
        hold = cells("medium-electric-pole", *at); base_used.update(hold)
        best = chain_to((at[0] + .5, at[1] + .5), ST[k], "big-electric-pole")
        if math.dist(mid(C[best]), (at[0] + .5, at[1] + .5)) > 8.9:
            best = own_pole("medium-electric-pole", near_free(int((mid(C[best])[0] + at[0]) / 2), int((mid(C[best])[1] + at[1]) / 2), "medium-electric-pole"), ST[k], best)
    own_pole("medium-electric-pole", at, ST[k], best)
assert not [a for a in (k for k in E if k.startswith("t/pole")) for b in E if a != b and C[a] & C[b]], "poles on each other"

# -- the camp by the pad: what the spider stands from the first pod. A port of its own with a ring of storage chests, each with
# a hand that puts only construction robots into the port (robots cannot carry their own kind into a port: tried), its sun
# and the pad. The pad then calls the rest down
PAD = next(k for k in E if NAME[k] == "cargo-landing-pad")
pm = mid(C[PAD])
def ring(x, y):
    port = cells("roboport", x, y)
    xs = sorted({a for a, b in port}); ys = sorted({b for a, b in port})
    out = []
    for cx in xs:
        out.append((("N", (cx, ys[0] - 1)), (cx, ys[0] - 2))); out.append((("S", (cx, ys[-1] + 1)), (cx, ys[-1] + 2)))
    for cy in ys:
        out.append((("W", (xs[0] - 1, cy)), (xs[0] - 2, cy))); out.append((("E", (xs[-1] + 1, cy)), (xs[-1] + 2, cy)))
    corners = [(xs[0] - 1, ys[0] - 1), (xs[-1] + 1, ys[0] - 1), (xs[0] - 1, ys[-1] + 1), (xs[-1] + 1, ys[-1] + 1)]
    return port, out, corners
spot = None
for d, x, y in sorted((math.dist((x, y), (pm[0], pm[1] - 18)), x, y) for x in range(int(pm[0]) - 22, int(pm[0]) + 22) for y in range(int(pm[1]) - 24, int(pm[1]) + 20)):
    port, out, corners = ring(x, y)
    need_ = set(port) | {c for (_, a), b_ in out for c in (a, b_)} | set(corners)
    c = mid(port)
    if not need_ & base_used and not need_ & hard and abs(c[0] - pm[0]) <= 20 and abs(c[1] - pm[1]) <= 20: spot = (x, y); break
assert spot, "no room for the camp"
extra("t/camp", "roboport", spot, stage="F"); base_used.update(C["t/camp"]); ports.append("t/camp")
_, out, corners = ring(*spot)
for i, ((d, a), c) in enumerate(out):
    extra(f"t/cin{i}", "fast-inserter", a, d, "filter=construction-robot", stage="F"); base_used.update(C[f"t/cin{i}"])
    # one place of the ring is kept for the chest that asks the pad for more robots, when the pad stands
    key = "t/feed" if i == 1 else f"t/store{i}"
    extra(key, "requester-chest" if i == 1 else "storage-chest", c, stage="F"); base_used.update(C[key])
camppoles = []
for i, c in enumerate(corners):
    k = f"t/cpole{i}"; extra(k, "medium-electric-pole", c, stage="F"); base_used.update(C[k]); camppoles.append(k)
    poles.append(k); pole_grid[(c[0] // 20, c[1] // 20)].append(k)
for a_, b_ in ((0, 1), (0, 2), (1, 3)): wire(camppoles[a_], camppoles[b_])
# the sun: four columns of six panels, a column of medium poles after the first and before the last
def farm(hint):
    for _, x, y in sorted(((abs(x + 7 - hint[0]) + abs(y + 9 - hint[1]), x, y) for x in range(hint[0] - 50, hint[0] + 40) for y in range(hint[1] - 50, hint[1] + 40))):
        area = {(x + i, y + j) for i in range(14) for j in range(20)}
        if not area & base_used and not area & hard: return x, y, area
    raise SystemExit("no room for the sun")
fx, fy, area = farm((spot[0], spot[1] - 14))
print("camp at", spot, "sun at", fx, fy)
for i, cx in enumerate((1, 5, 8, 12)):
    for j in range(6):
        extra(f"t/sun{i}_{j}", "solar-panel", (fx + cx, fy + 2 + 3 * j), stage="F"); base_used.update(C[f"t/sun{i}_{j}"])
sunpoles = []
for cx in (3, 10):
    col = []
    for j, cy in enumerate((2, 9, 16)):
        k = f"t/sunpole{cx}_{j}"; extra(k, "medium-electric-pole", (fx + cx, fy + cy), stage="F"); base_used.update(C[k]); col.append(k)
        poles.append(k); pole_grid[((fx + cx) // 20, (fy + cy) // 20)].append(k)
        if j: wire(col[-2], k)
    sunpoles.append(col)
wire(sunpoles[0][0], sunpoles[1][0])
base_used |= area
# wires from the camp's poles to the sun's, with more poles between where they are apart
def link(a, b, stage="F"):
    """medium poles from pole a to pole b"""
    n = 0
    while math.dist(mid(C[a]), mid(C[b])) > 8.9:
        p, q = mid(C[a]), mid(C[b]); d = math.dist(p, q)
        aim = (p[0] + (q[0] - p[0]) * 7 / d, p[1] + (q[1] - p[1]) * 7 / d)
        at = near_free(int(aim[0]), int(aim[1]), "medium-electric-pole", ok=lambda u, v: math.dist((u + .5, v + .5), p) <= 8.8 and math.dist((u + .5, v + .5), q) < d - 2)
        k = f"t/link{len([x for x in E if x.startswith('t/link')])}"; extra(k, "medium-electric-pole", at, stage=stage); base_used.update(C[k])
        poles.append(k); pole_grid[(at[0] // 20, at[1] // 20)].append(k); wire(a, k); camppoles.append(k); a = k
    wire(a, b)
a_, b_ = min(((a_, b_) for a_ in camppoles[:4] for col in sunpoles for b_ in col), key=lambda m: math.dist(mid(C[m[0]]), mid(C[m[1]])))
link(a_, b_)
dark = [k for k in E if NAME[k] == "solar-panel" and not any(supplies(p, k) for col in sunpoles for p in col)]
assert not dark, ("sun not supplied", len(dark))
# the camp's poles into the base's grid: a wire to the nearest pole of the base (standing when the frame is)
mine_ = [p for p in camppoles + sunpoles[0] + sunpoles[1]]
a_, b_ = min(((a_, b_) for a_ in mine_ for b_ in poles if not b_.startswith("t/")), key=lambda m: math.dist(mid(C[m[0]]), mid(C[m[1]])))
while math.dist(mid(C[a_]), mid(C[b_])) > min(REACH[NAME[a_]], REACH[NAME[b_]]):
    link(a_, b_); break
if math.dist(mid(C[a_]), mid(C[b_])) <= 9: wire(a_, b_)
parent.update({p: None for p in mine_})
parent[root] = None
def tree():
    parent.clear(); parent[root] = None; q = [root]
    for a in q:
        for b in sorted(adj[a]):
            if b not in parent: parent[b] = a; q.append(b)
tree()
assert all(p in parent for p in mine_), "camp off the grid"
# rods over the camp
def rod_at(x, y, stage="F"):
    at = near_free(x, y, "lightning-rod")
    k = f"t/rod{len([x for x in E if x.startswith('t/rod')])}"; extra(k, "lightning-rod", at, stage=stage); base_used.update(C[k]); rods.append(k); rod_grid[(at[0] // 12, at[1] // 12)].append(k)
CAMP = ["t/camp", PAD] + [k for k in E if k.startswith(("t/cin", "t/store", "t/cpole", "t/sun", "t/sunpole", "t/link"))]
for k in CAMP:
    for c in sorted(C[k]):
        # only the camp's own rods count: the base's are not standing yet (the first late start lost the whole camp to this)
        if not any((AT[r][0] - c[0]) ** 2 + (AT[r][1] - c[1]) ** 2 <= 100 for r in rods if r.startswith("t/rod")): rod_at(*c)
CAMP += [k for k in E if k.startswith("t/rod")]
for k in [p for p in poles_near(AT["t/camp"])]: pass
# the hand that fills the port from a requester, for the robots the pad calls down
# -- the starter works: requester-fed makers, the holmium chain and the taps on the first segment's lanes
S, SW = [], []                  # entity lines, wires
def sput(key, name, at, d=None, attrs=""):
    c = cells(name, at[0], at[1], d)
    assert not c & base_used and not c & hard, (key, name, at, sorted(c & base_used)[:3], sorted(c & hard)[:3])
    base_used.update(c)
    S.append((key, name, at, d, attrs)); NAME[key] = name; AT[key] = at; C[key] = c
    return key

def stage_sets():
    sets = {}
    cum = set()
    for s in ORDER:
        mine = {k for k in E if ST.get(k) == s}
        cum |= mine
        ps = set()
        for k in mine:
            if NAME[k] in SUPPLY: ps.update(path(k))
            if NAME[k] in NEEDS:
                sup = [p for p in poles_near(AT[k]) if supplies(p, k)]
                if sup:
                    # one already chosen, else the nearest to the root
                    if not any(p in ps or p in cum for p in sup): ps.update(path(min(sup, key=lambda p: len(path(p)))))
        cum |= ps
        cum |= rods_for(set().union(*(C[k] for k in mine | ps)) if mine | ps else set())
        sets[s] = set(cum)
    rest = set(E) - cum
    rest = {k for k in rest if not k.startswith("g/")}
    assert not rest - {k for k in E if NAME[k] in ("lightning-rod", "medium-electric-pole", "big-electric-pole")}, list(rest)[:6]
    sets["G"] |= set(E)
    return sets
# the starter stands only until the joins are laid, so it keeps clear of what stands before that, not of the joins
keep_used = set(base_used)
base_used = set().union(*(C[k] for k in stage_sets()["M2"]))
# taps on the lanes where they leave segment 0: a hand and a provider chest (taken away before the joins are laid)
TAPS = {"gear": 48, "ice": 50, "stone": 52, "holm": 57, "concrete": 64, "steel": 66, "battery": 69, "pu": 71}
tapcells = {(-405, y) for y in TAPS.values()} | {(-406, y) for y in TAPS.values()}
for n, y in TAPS.items():
    sput(f"t/tapi_{n}", "bulk-inserter" if n in ("gear", "concrete", "steel") else "fast-inserter", (-405, y), "E")
    sput(f"t/tapc_{n}", "passive-provider-chest", (-406, y))
# a second hand on the gear lane, from the north: one hand takes less than the lane carries
sput("t/tapi_gear2", "bulk-inserter", (-404, 47), "S"); sput("t/tapc_gear2", "passive-provider-chest", (-404, 46))
for y in (49, 54, 61, 68):
    sput(f"t/tpole{y}", "medium-electric-pole", (-406, y))
# the lowest taps lie past the port there: one more beside them, gone with the works
_at = near_free(-413, 66, "roboport", r=10, ok=lambda x, y: max(abs(x - (-406)), abs(y - 71)) <= 22)
sput("t/tport", "roboport", _at)

# the works' template: cells relative to its origin, two widths of it
MAKERS = [("rec0", "recycler"), ("rec1", "recycler"), ("emp", None), ("belt", None), ("fbelt", None), ("acc0", None), ("acc1", None), ("acc2", None)]
def template(columns):
    T = []
    def t(key, name, x, y, d=None, attrs=""): T.append((key, name, x, y, d, attrs))
    for i, (key, _) in enumerate(MAKERS):
        cx = 1 + (i % columns) * 7; cy = 1 + (i // columns) * 8
        t(key, "assembling-machine-2", cx, cy)
        t(key + "_in", "fast-inserter", cx, cy + 2, "S"); t(key + "_req", "requester-chest", cx, cy + 3)
        t(key + "_out", "fast-inserter", cx + 2, cy, "W"); t(key + "_chest", "passive-provider-chest", cx + 3, cy)
        t(key + "_pole", "medium-electric-pole", cx + 2, cy + 3)
    rows = -(-len(MAKERS) // columns)
    # holmium column: foundry over a solution plant over an ice plant; fluids meet cell to cell; then iron plate from gears
    ox, oy = (columns * 7, 0) if columns >= 2 else (0, rows * 8)
    if columns == 1: ox = 0
    t("cast", "foundry", ox + 4, oy + 2, None, "recipe=holmium-plate")
    t("cast_out", "fast-inserter", ox + 1, oy + 2, "E"); t("cast_chest", "passive-provider-chest", ox + 0, oy + 2)
    t("sol", "chemical-plant", ox + 4, oy + 6, "S", "recipe=holmium-solution")
    t("sol_in", "fast-inserter", ox + 2, oy + 6, "W"); t("sol_req", "requester-chest", ox + 1, oy + 6)
    t("ice", "chemical-plant", ox + 4, oy + 9, "S", "recipe=ice-melting")
    t("ice_in", "fast-inserter", ox + 2, oy + 9, "W"); t("ice_req", "requester-chest", ox + 1, oy + 9)
    for n, y in enumerate((0, 4, 8, 11)): t(f"hp{n}", "medium-electric-pole", ox + 7, oy + y)
    for n, y in enumerate((0, 4, 11)): t(f"hw{n}", "medium-electric-pole", ox + 1, oy + y)
    gx, gy = ox + 2, oy + 16
    t("gr", "recycler", gx, gy)
    t("gr_in", "fast-inserter", gx, gy + 2, "S"); t("gr_req", "requester-chest", gx, gy + 3)
    t("gr_chest", "passive-provider-chest", gx - 1, gy - 3)
    t("gr_pole", "medium-electric-pole", gx + 1, gy + 3); t("gr_pole2", "medium-electric-pole", gx + 2, gy - 1)
    return T
def tcells_of(T):
    out = set()
    for key, name, x, y, d, attrs in T:
        c = cells(name, x, y, d); assert not c & out, (key, sorted(c & out)); out |= c
    return out
tapused = set(base_used); base_used = set(keep_used)
_sp = near_free(-318, 40, "roboport", r=14)
sput("t/sport", "roboport", _sp)
_sp2 = near_free(-366, 45, "roboport", r=30) if False else None
at_ = near_free(_sp[0] + 3, _sp[1], "medium-electric-pole", r=4, ok=lambda x, y: abs(x - _sp[0]) <= 4 and abs(y - _sp[1]) <= 4)
sput("t/spole", "medium-electric-pole", at_)
best = None
for columns in (4, 3, 2, 1):
    T = template(columns); tc = tcells_of(T)
    xs = [a for a, b in tc]; ys = [b for a, b in tc]
    pm = [mid(C["t/sport"])]
    def reached(c): return any(abs(c[0] + .5 - a) <= 24 and abs(c[1] + .5 - b) <= 24 for a, b in pm)
    def fits(x0, y0): return all(reached((x0 + x, y0 + y)) for x, y in ((min(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys)), (max(xs), min(ys)))) and not any((x0 + x, y0 + y) in base_used or (x0 + x, y0 + y) in hard for x, y in tc)
    for x0 in range(_sp[0] - 44, _sp[0] + 30):
        for y0 in range(_sp[1] - 30, _sp[1] + 30):
            d = math.dist((x0 + (min(xs) + max(xs)) / 2, y0 + (min(ys) + max(ys)) / 2), mid(C["t/sport"]))
            if (best is None or d < best[0]) and fits(x0, y0): best = (d, columns, x0, y0, T)
assert best, "no room for the starter works"
_, columns, x0, y0, T = best
print("starter works", columns, "columns at", x0, y0, "off the taps", round(best[0]))
RECIPE = {"rec0": "recycler", "rec1": "recycler", "belt": "transport-belt", "fbelt": "transport-belt", "acc0": "accumulator", "acc1": "accumulator", "acc2": "accumulator"}
BAR = {"rec0_chest": 1, "rec1_chest": 1, "emp_chest": 1, "belt_chest": 56, "fbelt_chest": 40, "acc0_chest": 2, "acc1_chest": 2, "acc2_chest": 2, "gr_chest": 5, "cast_chest": 4}
BULK = {"gr_in", "belt_in", "fbelt_in"}
for key, name, x, y, d, attrs in T:
    if key in RECIPE: attrs = f"recipe={RECIPE[key]}"
    if key in BAR: attrs = f"bar={BAR[key]}"
    if key in BULK: name = "bulk-inserter"
    sput("t/" + key, name, (x0 + x, y0 + y), d, attrs)

# the starter's wires and rods
# two groups, each wired to the base by itself: the taps' poles (taken down with them) and the works'
allpoles = [k for k, n, a, d, _ in S if n == "medium-electric-pole"]
grid = sorted(set(stage_sets()["M2"]) & set(poles))
done = []
for kind, group in (("tpole", [k for k in allpoles if k.startswith("t/tpole")]), ("wpole", [k for k in allpoles if not k.startswith("t/tpole")])):
    spoles, mine_ = list(group), []
    while spoles:
        a, b = min(((a, b) for a in spoles for b in (mine_ or grid)), key=lambda m: math.dist(mid(C[m[0]]), mid(C[m[1]])))
        d = math.dist(mid(C[a]), mid(C[b]))
        reach = min(9, REACH.get(NAME[b], 9))
        while d > reach:
            p, qq = mid(C[b]), mid(C[a]); aim = (p[0] + (qq[0] - p[0]) * 7 / d, p[1] + (qq[1] - p[1]) * 7 / d)
            at = near_free(int(aim[0]), int(aim[1]), "medium-electric-pole", ok=lambda u, v: math.dist((u + .5, v + .5), p) <= reach - .1)
            kk = sput(f"t/{kind}_b{len(S)}", "medium-electric-pole", at); SW.append(f"w 0 copper {b} {kk}"); b = kk; mine_.append(kk); done.append(kk); d = math.dist(mid(C[a]), mid(C[b])); reach = 9
        SW.append(f"w 0 copper {b} {a}"); mine_.append(a); done.append(a); spoles.remove(a)
# every starter machine under a pole
for k, n, a, d, _ in list(S):
    if n in NEEDS and n != "lightning-rod":
        if not any(supplies(p, k) for p in done + grid):
            raise SystemExit(f"starter piece under no pole: {k} {n} {a}")
# rods: every starter cell within 10 of a rod (the base's or a new one)
srod = []
def covered(c, ks): return any((AT[k][0] - c[0]) ** 2 + (AT[k][1] - c[1]) ** 2 <= 100 for k in ks)
base_rods = [r for r in rods if r in stage_sets()["F"]]
for k, n, a, d, _ in list(S):
    for c in sorted(C[k]):
        if covered(c, base_rods + srod): continue
        at = near_free(c[0], c[1], "lightning-rod", r=9)
        srod.append(sput(f"t/srod{len(srod)}", "lightning-rod", at))
print("starter pieces", len(S), "rods", len(srod))

base_used |= keep_used
# a port far out belongs to the first stage that has a piece only it reaches
for _ in range(3):
    sets = stage_sets()
    for i, s_ in enumerate(ORDER):
        near = [mid(C[k]) for k in ports if ORDER.index(ST[k]) <= i]
        def reached(k, ps): c = mid(C[k]); return any(abs(c[0] - a) <= 54 and abs(c[1] - b) <= 54 for a, b in ps)
        for k in sorted(sets[s_]):
            if k in E and not reached(k, near):
                cand = [p_ for p_ in kept_new if reached(k, [mid(C[p_])])]
                if not cand: print("   no port reaches", k, AT[k]); continue
                ST[cand[0]] = s_; near.append(mid(C[cand[0]]))
sets = stage_sets()
print("extra ports now", [(AT[k], ST[k]) for k in kept_new])
allw = W + ADDW

def write_file(path_, ents, wires):
    keys = set(ents)
    wl = [l for l in wires if l.split(" ")[3].split(".")[0] in keys and l.split(" ")[4].split(".")[0] in keys]
    head = HEAD
    open(path_, "w").write("\n".join(head + [E[k] for k in sorted(keys, key=lambda k: list(E).index(k) if False else k)] + wl) + "\n")
def starter_line(k, n, a, d, attrs): return f"e {k} {n} {a[0]},{a[1]}" + (f" {d}" if d else "") + (f" {attrs}" if attrs else "")
for s in ORDER:
    # a paste over a standing piece sets it anew: the pad's requests and the feeder's would be lost, so neither is pasted twice
    write_file(os.path.join(MOD, f"fulg2_{s}.fkp"), sets[s] - ({PAD} if s != "F" else {PAD}) - ({"t/feed"} if s != "F" else set()), allw)
    print("stage", s, len(sets[s]), "new", len(sets[s] - sets.get(ORDER[ORDER.index(s) - 1] if s != "F" else "none", set())))
campfile = set(CAMP)
write_file(os.path.join(MOD, "fulg2_C.fkp"), campfile, allw)
TAPS_ = [k for k, n, a, d, _ in S if k.startswith(("t/tap", "t/tpole", "t/tport"))]
tcell = set().union(*(C[k] for k in TAPS_))
late = {k for k in sets["R"] - sets["M2"] if C[k] & tcell}
assert not any(C[k] & set().union(*(C[t_] for t_, *_ in S)) for k in sets["R"] if k not in late), "the works stand on the base"
write_file(os.path.join(MOD, "fulg2_R1.fkp"), sets["R"] - late - {PAD, "t/feed"}, allw)
print("late pieces of R, under the taps:", len(late))
em3 = {k for k in sets["R"] if NAME[k] == "electromagnetic-plant" and k.split("/")[0] in ("m", "a")}
assert len(em3) == 3, em3
write_file(os.path.join(MOD, "fulg2_R0.fkp"), em3, allw)
# the frame's rods go first, by themselves: no pole stands without one
frods = {k for k in sets["F"] if NAME[k] == "lightning-rod"}
write_file(os.path.join(MOD, "fulg2_F0.fkp"), frods, allw)
# the starter: its pieces, and the base poles its wires run to
sends = {l.split(" ")[i] for l in SW for i in (3, 4)} - {k for k, *_ in S}
sl = [starter_line(*p) for p in S] + [E[k] for k in sends]
swl = SW + [l for l in allw if l.split(" ")[3] in sends and l.split(" ")[4] in sends]
open(os.path.join(MOD, "fulg2_S.fkp"), "w").write("\n".join(HEAD + sl + swl) + "\n")
CHEM = ("t/cast", "t/sol", "t/ice", "t/sol_in", "t/ice_in", "t/cast_out")
# the chain alone for later: a paste over a standing requester would lose its request
open(os.path.join(MOD, "fulg2_S2.fkp"), "w").write("\n".join(HEAD + [l for l in sl if l.split(" ")[1] in CHEM]) + "\n")
open(os.path.join(MOD, "fulg2_S1.fkp"), "w").write("\n".join(HEAD + [l for l in sl if l.split(" ")[1] not in CHEM] + swl) + "\n")
for k, n, a, d, attrs in S: E[k] = starter_line(k, n, a, d, attrs)

json.dump({"x0": x0, "y0": y0, "farm": [fx, fy], "ports": {k: AT[k] for k in ports}, "taps": TAPS,
           "starter": {k: [n, *a] for k, n, a, d, _ in S},
           "stages": {s: sorted(sets[s]) for s in ORDER}}, open(os.path.join(MOD, "fulg2_meta.json"), "w"))

# ---------------------------------------------------------------- the shipment, the clearing lists, the setup and the plan
def bill(path_): return collections.Counter(bill_of(read_layout(path_)).counts)
B = {s: bill(os.path.join(MOD, f"fulg2_{s}.fkp")) for s in ORDER}
NEW, prev = {}, collections.Counter()
for s in ORDER: NEW[s] = B[s] - prev; prev = B[s]
starter = bill(os.path.join(MOD, "fulg2_S.fkp")) - bill_of_wires if False else collections.Counter(n for _, n, *_ in S)
need = collections.Counter(B["G"]); need.update(starter)
need.pop("iron-plate", None)
made = collections.Counter()
made["recycler"] = need.pop("recycler", 0)
made["electromagnetic-plant"] = need.pop("electromagnetic-plant", 0)
for i, stages in (("transport-belt", ("M2", "R")), ("accumulator", ("M2", "R"))):
    made[i] = sum(NEW[s].get(i, 0) for s in stages); need[i] -= made[i]
# what the first makers are fed from the pad: the recyclers of the first segment and their own, three plants' goods
first = NEW["M"]["recycler"] + starter["recycler"]
need.update({"processing-unit": 6 * first, "steel-plate": 20 * first, "iron-gear-wheel": 40 * first, "concrete": 20 * first,
             "refined-concrete": 750, "iron-plate": 0})
robots = {"construction-robot": 320, "logistic-robot": 450}
need.update(robots)
# spares: lightning takes rods and poles
need.update({"lightning-rod": 30, "medium-electric-pole": 15, "big-electric-pole": 6, "accumulator": 10})
# the first pod is ten stacks: the spider itself is one of them. What it takes to stand a port, its sun, the storage and the
# way to the pad; everything else is asked of the ship by the pad
pod = collections.Counter({"cargo-landing-pad": 1, "construction-robot": 50, "logistic-robot": 40, "roboport": 1, "solar-panel": 24,
                           "medium-electric-pole": 50, "lightning-rod": 50, "storage-chest": 15, "fast-inserter": 16})
assert all(bill(os.path.join(MOD, "fulg2_C.fkp"))[k] <= pod[k] for k in bill(os.path.join(MOD, "fulg2_C.fkp"))), bill(os.path.join(MOD, "fulg2_C.fkp"))
rest = need - pod
# spares for the works: what lightning takes
SPARE_R = {"accumulator": 20, "lightning-rod": 25, "pipe": 8, "underground-belt": 14, "offshore-pump": 1, "big-electric-pole": 6, "fast-underground-belt": 6, "splitter": 2, "fast-splitter": 2, "pipe-to-ground": 4, "inserter": 0}
SPARE_S = {"requester-chest": 2, "passive-provider-chest": 2, "fast-inserter": 3, "bulk-inserter": 2, "assembling-machine-2": 1, "chemical-plant": 1, "medium-electric-pole": 10}
need.update(SPARE_S); rest.update(SPARE_S)
# what each stage asks the pad for: its flown share (the pad has 80 slots, so the ship is asked stage by stage)
share = {}
def flown(c): return collections.Counter({k: v for k, v in c.items() if v > 0})
f_ = NEW["F"] - pod; f_.update(robots); f_["logistic-robot"] = 200; f_.update({"accumulator": 10, "lightning-rod": 30, "medium-electric-pole": 15, "big-electric-pole": 6})
share["F"] = flown(f_)
s_ = collections.Counter(starter)
s_.pop("recycler", None)
for k in ("processing-unit", "steel-plate", "iron-gear-wheel", "concrete"): s_[k] = need[k]
s_.update(SPARE_S)
s_["logistic-robot"] = 250
share["S"] = flown(s_)
for st_, mk in (("M", ("recycler",)), ("M2", ("recycler", "transport-belt", "accumulator")),
                ("R", ("recycler", "electromagnetic-plant", "transport-belt", "accumulator")),
                ("G", ())):
    share[st_] = flown(NEW[st_] - collections.Counter({k: NEW[st_].get(k, 0) for k in mk}))
# the plants' concrete lies in the pad only when the plants are asked for: the pad has 80 slots and what waits there blocks the rest
share["M2"]["refined-concrete"] = need["refined-concrete"]
share["R"].update({k: v for k, v in SPARE_R.items() if v}); need.update(+collections.Counter(SPARE_R)); rest.update(+collections.Counter(SPARE_R))
STACK = {"construction-robot": 50, "logistic-robot": 50, "transport-belt": 100, "fast-transport-belt": 100, "underground-belt": 50, "fast-underground-belt": 50, "roboport": 10,
         "splitter": 50, "fast-splitter": 50, "pipe": 100, "iron-gear-wheel": 100, "concrete": 100, "refined-concrete": 100, "steel-plate": 100, "processing-unit": 100,
         "big-mining-drill": 20, "foundry": 20, "assembling-machine-2": 50, "rocket-silo": 1, "offshore-pump": 20, "chemical-plant": 10, "recycler": 20}
for k, v in share.items(): print("asked for", k, "slots", sum(-(-n // STACK.get(i, 50)) for i, n in v.items()), dict(v))
json.dump({"pod": pod, "rest": rest, "made": made}, open(os.path.join(MOD, "fulg2_ship.json"), "w"), indent=1)
open(os.path.join(MOD, "fulg2_ship.txt"), "w").write("\n".join(f"{k} {v}" for k, v in sorted((need).items())) + "\n")
print("pod", dict(pod)); print("in the hub", dict(sorted(rest.items()))); print("made there", dict(made))

# rocks and ruins on each stage's cells: one cell of each blob, ordered out as a decon planner would
rk = set().union(*[{(c[0], c[1]) for c in v} for k, v in g.rocks.items() if "vault" not in k])
def clearing(used):
    hit = used & rk
    for x, y in list(used):
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + d[0], y + d[1]) in rk: hit.add((x + d[0], y + d[1]))
    seen, out = set(), []
    for c in sorted(hit):
        if c in seen: continue
        out.append(c)
        for i in range(-1, 2):
            for j in range(-1, 2): seen.add((c[0] + i, c[1] + j))
    return out
prevk = set(); CL = {}
for s in ["C", "F", "S", "M", "M2", "R"]:
    ks = [k for k, *_ in S] if s == "S" else CAMP if s == "C" else sets[s]
    cs = set().union(*[C[k] for k in ks if k not in prevk])
    CL[s] = clearing(cs); prevk |= (set(ks) if s != "S" else set())
open(os.path.join(H, "fulg_start_clear.lua"), "w").write(
    "-- written by fulg_start_gen.py: what a decon planner over a stage's ground does: rocks and ruins there ordered out. ARGS: stage\n"
    "local P = {\n" + "".join(f"  {s} = {{{','.join('{%d,%d}' % c for c in CL[s])}}},\n" for s in CL) + "}\n"
    "local s, F, n = game.planets.fulgora.surface, game.forces.player, 0\n"
    "for _, c in pairs(P[ARGS.words[1]]) do for _, e in pairs(s.find_entities_filtered{area = {{c[1] + 0.05, c[2] + 0.05}, {c[1] + 0.95, c[2] + 0.95}}, type = {\"simple-entity\", \"lightning-attractor\", \"tree\"}, force = \"neutral\"}) do\n"
    "  if e.name ~= \"fulgoran-ruin-vault\" and not e.to_be_deconstructed() and e.order_deconstruction(F) then n = n + 1 end end end\n"
    "rcon.print(\"ordered out: \" .. n)\n")
# the things taken down again: the starter and the taps, and the two belt cells the gate takes
def lua_list(es): return ",".join('{"%s",%s,%s}' % (n, a[0] + (0 if n in ("medium-electric-pole", "transport-belt") else 0), a[1]) for n, a in es)
def exact(k): c = C[k]; return (sum(x for x, y in c) / len(c) + .5, sum(y for x, y in c) / len(c) + .5)
starter_pos = [(n, exact(k)) for k, n, a, d, _ in S if k in TAPS_ and n != "lightning-rod"]
heads = [(NAME[k], exact(k)) for k in ("t/head0", "t/head1")]
open(os.path.join(H, "fulg_start_take.lua"), "w").write(
    "-- written by fulg_start_gen.py: a decon planner over exactly these: the starter works (ARGS starter) or the two plain belts at the sorter's heads (ARGS heads)\n"
    "local P = {starter = {" + ",".join('{"%s",%g,%g}' % (n, *p) for n, p in starter_pos) + "}, heads = {" + ",".join('{"%s",%g,%g}' % (n, *p) for n, p in heads) + "}}\n"
    "local s, F, n = game.planets.fulgora.surface, game.forces.player, 0\n"
    "for _, q in pairs(P[ARGS.words[1]]) do local e = s.find_entities_filtered{name = q[1], position = {q[2], q[3]}, radius = 0.4}[1]\n"
    "  if e and e.order_deconstruction(F) then n = n + 1 end end\n"
    "rcon.print(\"ordered out: \" .. n .. \" of \" .. #P[ARGS.words[1]])\n")

# -- the setup: what is given
TECHS = technologies()
unlock = {r: t for t, T in TECHS.items() for r in T.unlocks}
GIVEN_V = ["calcite-processing", "tungsten-carbide", "foundry", "big-mining-drill", "tungsten-steel", "metallurgic-science-pack"]
FULG = {"recycling", "holmium-processing", "electromagnetic-plant", "electromagnetic-science-pack", "lightning-collector"}
want = set()
def research(t):
    if t in want: return
    assert t not in FULG, ("needs a study of Fulgora", t)
    for p in TECHS[t].prerequisites: research(p)
    want.add(t)
for t in ["advanced-circuit", "advanced-material-processing-2", "advanced-oil-processing", "automation-2", "battery", "chemical-science-pack",
          "concrete", "construction-robotics", "electric-energy-accumulators", "electric-energy-distribution-2", "electric-engine", "fast-inserter",
          "bulk-inserter", "logistic-robotics", "logistic-system", "logistics-2", "low-density-structure", "lubricant", "processing-unit", "robotics",
          "rocket-fuel", "rocket-silo", "solar-energy", "space-platform-thruster", "space-science-pack", "steel-processing", "sulfur-processing",
          "planet-discovery-vulcanus", "planet-discovery-fulgora", "nuclear-power", "uranium-mining"] + GIVEN_V: research(t)
for i in list(need) + ["holmium-solution"]:
    if i in unlock and unlock[i] not in FULG: research(unlock[i])
SPIDER_EQ = ("fission-reactor-equipment", "personal-roboport-equipment", "personal-roboport-equipment")
for i in SPIDER_EQ + ("spidertron",):
    if i in unlock: research(unlock[i])
def lt(c): return "{" + ", ".join(f'["{k}"] = {v}' for k, v in sorted(c.items()) if v > 0) + "}"
open(os.path.join(H, "fulg_start_setup.lua"), "w").write(f"""-- written by fulg_start_gen.py. THE ONLY THINGS GIVEN: home's studies and Vulcanus's (none of Fulgora's), a ship over Fulgora
-- whose hub holds the shipment (it was flown there; its hub is not to be broken by asteroids), and the spider with its grid
-- filled at home. Then what a hand at the screen does: the first goods laid into the hub's trash slots, which drop to the planet.
local F = game.forces.player
for _, t in pairs({{{", ".join(f'"{t}"' for t in sorted(want))}}}) do F.technologies[t].researched = true end
local s = game.planets.fulgora.surface or game.planets.fulgora.create_surface()
for _, c in pairs({{{{-260, 0}}, {{-380, 0}}, {{-200, -100}}, {{-380, 80}}, {{-200, 100}}, {{0, 0}}, {{-50, -100}}}}) do s.request_to_generate_chunks(c, 5) end s.force_generate_chunk_requests()
local p = F.create_space_platform{{name = "fulg", planet = "fulgora", starter_pack = "space-platform-starter-pack"}}
p.apply_starter_pack()
local hub = p.hub
hub.destructible = false
-- cargo bays, so that the whole shipment lies in one hold (a real run brings it in several loads)
local ps = p.surface
local t = {{}} for x = -30, 30 do for y = -14, 14 do t[#t + 1] = {{name = "space-platform-foundation", position = {{x, y}}}} end end ps.set_tiles(t)
local bays = 0
for _, at in pairs({{{{-6, 0}}, {{6, 0}}, {{0, -6}}, {{-10, 0}}, {{10, 0}}, {{0, -10}}, {{-14, 0}}, {{14, 0}}, {{-18, 0}}, {{18, 0}}, {{-22, 0}}, {{22, 0}}, {{-26, 0}}, {{26, 0}}}}) do
  if ps.create_entity{{name = "cargo-bay", position = {{hub.position.x + at[1], hub.position.y + at[2]}}, force = F}} then bays = bays + 1 end end
rcon.print("cargo bays " .. bays .. ", hold " .. #hub.get_inventory(defines.inventory.hub_main) .. " stacks")
-- what the player asks of the ship to take home: its requests, a button. Nothing that the pad asks of it in the shipment
-- (a ship keeps what it asks for itself: processing units asked for here never came down)
local sec = hub.get_requester_point().add_section()
for i, q in ipairs{{{{"electromagnetic-science-pack", 2000}}, {{"low-density-structure", 400}}}} do
  sec.set_slot(i, {{value = {{type = "item", name = q[1], quality = "normal", comparator = "="}}, min = q[2], max = q[2], import_from = "fulgora"}}) end
local main, trash = hub.get_inventory(defines.inventory.hub_main), hub.get_inventory(defines.inventory.hub_trash)
for n, k in pairs({lt(rest)}) do local got = main.insert{{name = n, count = k}} if got < k then rcon.print("HUB SHORT " .. n .. " " .. (k - got)) end end
local e = s.create_entity{{name = "spidertron", position = {{0, 0}}, force = F}}
for _, n in pairs({{{", ".join(f'"{n}"' for n in SPIDER_EQ)}}}) do e.grid.put{{name = n}} end
e.mine{{inventory = trash, force = true}}
for n, k in pairs({lt(pod)}) do local got = trash.insert{{name = n, count = k}} if got < k then rcon.print("TRASH SHORT " .. n .. " " .. (k - got)) end end
rcon.print("shipment in the hub; " .. #trash.get_contents() .. " kinds in the trash slots")
""")
print("techs", len(want))

# -- the plan
at = lambda k: "@%d,%d" % AT[k]
pad = next(k for k in E if NAME[k] == "cargo-landing-pad")
campat = at("t/camp")
_yard = [k for k in ports if k.startswith("y/")]
def at_port(i): return at(_yard[i - 1])
def skey(n): return "@%d,%d" % AT["t/" + n]
def recipe_line(n, r): return f"recipe {skey(n)} {NAME['t/' + n]} {r} on fulgora"
req = {"rec0": "processing-unit=30 steel-plate=100 iron-gear-wheel=200 concrete=100", "rec1": "processing-unit=30 steel-plate=100 iron-gear-wheel=200 concrete=100",
       "belt": "iron-plate=200 iron-gear-wheel=200", "fbelt": "iron-plate=200 iron-gear-wheel=200", "gr": "iron-gear-wheel=400",
       "acc0": "iron-plate=40 battery=100", "acc1": "iron-plate=40 battery=100", "acc2": "iron-plate=40 battery=100",
       "emp": "holmium-plate=300 processing-unit=100 steel-plate=100 refined-concrete=100", "sol": "holmium-ore=20 stone=20", "ice": "ice=30"}
def request_line(n): return f"request {skey(n + '_req')} requester-chest {req[n]} on fulgora"
def ask(*stages):
    c = collections.Counter()
    for st_ in stages: c.update(share[st_])
    return "request %s cargo-landing-pad " % at(PAD) + " ".join(f"{k}={v}" for k, v in sorted(c.items(), key=lambda t: (t[0] not in ("construction-robot", "logistic-robot", "roboport", "storage-chest"), t[0])) if v > 0) + " on fulgora"

mine_req = lambda s: ", ".join(f"{v} {k}" for k, v in NEW[s].items())
POD_TRASH = " ".join(sorted(k for k in pod))
G_ = "game --file"
wp = []
for j in range(1, 6):
    a_ = (spot[0], spot[1] + 8); b_ = (fx + 7, fy + 9)
    wp.append((round(a_[0] + (b_[0] - a_[0]) * j / 5), round(a_[1] + (b_[1] - a_[1]) * j / 5)))
walk = "\n".join(f"  game --file spider.lua go {x},{y} unit=fspider\n  when arrived fspider\n  at +25s" for x, y in wp)
walk += "\n" + "\n".join(f"  game --file spider.lua go {x},{y} unit=fspider\n  when arrived fspider\n  at +15s" for x, y in (wp[2], (spot[0], spot[1] + 8)))
plan = f"""# written by fulg_start_gen.py: Fulgora's half-size base from the first dropped pod; ghosts, robots, the spider and the hub.
from start
on probe repeat 30s when time >= 1s do game --file fulg_start_probe.lua
[
{('  at +%sm' % os.environ['FULG_LATE']) if os.environ.get('FULG_LATE') else ''}
  {G_} fulg_start_setup.lua
  at +90s
  {G_} spider.lua deploy surface=fulgora x=0 y=0 radius=80 label=fspider
  at +10s
  {G_} spider.lua empty unit=fspider radius=10
  at +15s
  {G_} spider.lua go -40,-90 unit=fspider
  when arrived fspider
  {G_} fulg_start_vault.lua
  when research recycling
  warn "RECYCLING STUDY (vault mined)"
  {G_} spider.lua go %d,%d unit=fspider
  when arrived fspider
  {G_} fulg_start_clear.lua C
  c: paste ../../.game/mod/fulg2_C.fkp @0,0 ghosts on fulgora
  when stands roboport >= 1 on fulgora
  warn "FIRST PORT"
  when stands cargo-landing-pad >= 1 on fulgora
  warn "PAD STANDS"
  at +30s
{walk}
  when stands solar-panel >= 24 on fulgora
  warn "FIRST POWER (the sun whole)"
  carry logistic-robot 40 in {campat} on fulgora
  at +30s
  {G_} spider.lua trash construction-robot unit=fspider
  at +1m
  {G_} spider.lua trash {POD_TRASH} unit=fspider
  {ask("F")}
  save pad
  {G_} fulg_start_clear.lua F
  r0: paste ../../.game/mod/fulg2_F0.fkp @0,0 ghosts on fulgora
  f: paste ../../.game/mod/fulg2_F.fkp @0,0 ghosts on fulgora
  when stands requester-chest >= 1 on fulgora
  request @%d,%d requester-chest construction-robot=270 on fulgora
  (
  [
    when built f
    warn "FRAME stands"
    carry logistic-robot 160 in {campat} on fulgora
    {ask("S")}
    {G_} fulg_start_clear.lua S
    s1: paste ../../.game/mod/fulg2_S1.fkp @0,0 ghosts on fulgora
    when stands assembling-machine-2 >= 8 on fulgora
    at +2m
    warn "STARTER WORKS stands"
    carry logistic-robot 90 in {at_port(1)} on fulgora
    carry logistic-robot 90 in {at_port(2)} on fulgora
    carry logistic-robot 70 in {at_port(3)} on fulgora
    {request_line("rec0")}
    {request_line("rec1")}
    at +1m

    {ask("S", "M")}
    {G_} fulg_start_clear.lua M
    m: paste ../../.game/mod/fulg2_M.fkp @0,0 ghosts on fulgora
    when made iron-gear-wheel >= 100 on fulgora
    warn "FIRST SCRAP SORTED"
    save scrap
    {request_line("gr")}
    {request_line("belt")}
    {ask("M", "M2")}
    {G_} fulg_start_clear.lua M2
    m2: paste ../../.game/mod/fulg2_M2.fkp @0,0 ghosts on fulgora
    {request_line("fbelt")}
    {request_line("acc0")}
    {request_line("acc1")}
    {request_line("acc2")}
  ]
  [
    when research holmium-processing
    warn "HOLMIUM STUDY"
    s2: paste ../../.game/mod/fulg2_S2.fkp @0,0 ghosts on fulgora
    when built s2
    {request_line("sol")}
    {request_line("ice")}
    when research electromagnetic-plant
    warn "PLANT STUDY (50 holmium plate)"
    {recipe_line("emp", "electromagnetic-plant")}
    {request_line("emp")}
    when made electromagnetic-plant >= 1 on fulgora
    warn "FIRST PLANT"
    when have electromagnetic-plant >= 3 on fulgora
    when stands recycler >= 72 on fulgora
    {ask("M2", "R")}
    {G_} fulg_start_clear.lua R
    r0e: paste ../../.game/mod/fulg2_R0.fkp @0,0 ghosts on fulgora
    when stands electromagnetic-plant >= 3 on fulgora
    r: paste ../../.game/mod/fulg2_R1.fkp @0,0 ghosts on fulgora
    warn "THE REST is ghosted"
    save rest
    when free transport-belt >= 30 on fulgora
    at +3m
    when free transport-belt >= 30 on fulgora
    warn "BELTS FOR THE REST: taps come down"
    {G_} fulg_start_take.lua starter
    at +1m
    r2: paste ../../.game/mod/fulg2_R.fkp @0,0 ghosts on fulgora
    when research electromagnetic-science-pack
    warn "PACK STUDY (first supercapacitor)"
    k: paste ../../.game/mod/fulg2_K.fkp @0,0 ghosts on fulgora
    when made electromagnetic-science-pack >= 1 on fulgora
    warn "FIRST PACK"
    when built r2 and built m2
    warn "WHOLE BASE STANDS"
    {G_} fulg_start_take.lua heads
    at +1m
    {ask("R", "G")}
    g: paste ../../.game/mod/fulg2_G.fkp @0,0 ghosts on fulgora
    when built g
    warn "GATE STANDS"
  ]
  [
    when flow electromagnetic-science-pack >= 0.5/s on fulgora
    warn "THIRTY PACKS A MINUTE"
  ]
  )
]
end +{os.environ.get("FULG_END", "3h")}
"""
rq = AT["t/feed"]
plan = plan.replace("%d,%d", "%d,%d" % (spot[0], spot[1] + 8), 1).replace("@%d,%d requester-chest construction", "@%d,%d requester-chest construction" % rq, 1)
open(os.path.join(H, "fulg_start.plan"), "w").write(plan)
open(os.path.join(H, "fulg_start_vault.lua"), "w").write("""-- what a hand's deconstruction planner over the vault does: the spider's robots, standing in reach, mine it
local s, F = game.planets.fulgora.surface, game.forces.player
local v = s.find_entities_filtered{name = "fulgoran-ruin-vault", position = {-40.5, -99.5}, radius = 6}[1]
rcon.print("vault " .. tostring(v ~= nil) .. " ordered " .. tostring(v and v.order_deconstruction(F)))
""")
open(os.path.join(H, "fulg_start_probe.lua"), "w").write("""-- reading only: one line of where the start stands
local s, F = game.planets.fulgora.surface, game.forces.player
if not s then rcon.print("-") return end
local ist = F.get_item_production_statistics(s)
local function made(n) return ist.get_input_count(n) end
local gh, gn = {}, 0 for _, e in pairs(s.find_entities_filtered{name = "entity-ghost"}) do gn = gn + 1 gh[e.ghost_name] = (gh[e.ghost_name] or 0) + 1 end
local top = {} for k, v in pairs(gh) do top[#top + 1] = {v, k} end table.sort(top, function(a, b) return a[1] > b[1] end)
local t = {} for i = 1, math.min(4, #top) do t[#t + 1] = top[i][2] .. " " .. top[i][1] end
local ports = s.find_entities_filtered{name = "roboport", force = F}
local c, ci, l, li, nets, pwr = 0, 0, 0, 0, {}, 0
for _, p in pairs(ports) do local n = p.logistic_network if n and not nets[n.network_id] then nets[n.network_id] = true
  c, ci, l, li = c + n.all_construction_robots, ci + n.available_construction_robots, l + n.all_logistic_robots, li + n.available_logistic_robots end
  if p.energy > 0 then pwr = pwr + 1 end end
local acc, e = 0, 0 for _, a in pairs(s.find_entities_filtered{name = "accumulator", force = F}) do acc = acc + 1 e = e + a.energy end
local sp = s.find_entities_filtered{name = "spidertron"}[1]
local st = {} for _, n in pairs({"iron-gear-wheel", "transport-belt", "holmium-ore", "holmium-plate", "recycler", "electromagnetic-plant", "electromagnetic-science-pack", "accumulator", "lightning-rod"}) do st[#st + 1] = n:sub(1, 6) .. "=" .. made(n) end
rcon.print(string.format("t=%.1f ports=%d/%d nets=%d bots c=%d/%d l=%d/%d ghosts=%d [%s] acc=%d %dMJ %s sp=%s", game.tick / 3600, pwr, #ports, table_size(nets), ci, c, li, l, gn, table.concat(t, ", "), acc, math.floor(e / 1e6), table.concat(st, " "), sp and (math.floor(sp.position.x) .. "," .. math.floor(sp.position.y)) or "-"))
""")
