"""The start on Vulcanus, generated: python3.12 keystone/bench/vulc_start_gen.py  (after vulc_site_make.py base)
-> .game/mod/vulc_s1.fkp (camp core: what the spider builds), vulc_s2.fkp (the starter works), vulc_s3.fkp (the base of
vulc_base.fk, the rest of it), keystone/bench/vulc_start_setup.lua (the first shipment in a hub), vulc_start.plan.
World cells: all paste at @0,0."""
import os, sys, collections, heapq, math
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
from scripts.bill import bill_of
MOD = os.path.join(ROOT, ".game", "mod"); H = os.path.join(ROOT, "keystone", "bench")
cat = Catalog.load()
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "vulc_base.ground"))
hard = set(g.blocking()) | g.cliffs | {(x, y) for x in range(141, 144) for y in range(68, 80)}
L = open(os.path.join(H, "vulc_terr.txt")).read().split("\n")
terr = {tuple(map(int, p.split(",")[:2])) for p in L[0].split(";")}
def ground_bad(c): return c in hard or (c[0] // 32, c[1] // 32) in terr
base_txt = open(os.path.join(MOD, "vulc_base.fkp")).read().rstrip("\n").split("\n")
base = read_layout(os.path.join(MOD, "vulc_base.fkp"))
used = {c for e in base.entities.values() for c in base.cells(cat, e)}

# -- the starter works, placed by hand: (name, centre or lower-right cell as the .fkp has it, direction, attrs)
S = []                                                  # (key, name, (x, y), dir)
def cells(name, p, d=None): return set(cat.cells(name, p, {"N": 0, "E": 4, "S": 8, "W": 12, None: 0}[d]))
def put(name, x, y, d=None, part="s2"):
    c = cells(name, (x, y), d)
    clash = c & used
    assert not clash, (name, x, y, "on", sorted(clash)[:3])
    assert not any(ground_bad(q) for q in c), (name, x, y, "ground", [q for q in c if ground_bad(q)][:3])
    used.update(c); S.append((f"+power/{part}_{len(S)}", name, (x, y), d, part))
    return S[-1][0]
# chemistry and assemblers: acid header row 17
for x in range(-12, 7): put("pipe", x, 17)
def column(x, y0, y1):
    for y in range(y0, y1 + 1): put("pipe", x, y)
column(-11, 18, 19); put("chemical-plant", -10, 21)                          # carbon
column(-4, 18, 19); put("assembling-machine-2", -4, 21)                      # carbide
column(2, 18, 19); put("assembling-machine-2", 2, 21)                        # carbide
for cx in (-10, -4, 2):
    put("fast-inserter", cx, 23, "S"); put("requester-chest", cx, 24)
    put("fast-inserter", cx + 2, 21, "W"); put("passive-provider-chest", cx + 3, 21)
# row 31: barrel emptying (its lubricant out north) -> foundry maker
put("assembling-machine-2", -10, 31, "S"); put("assembling-machine-2", -4, 31)
for x in range(-10, -3): put("pipe", x, 29)
for cx in (-10, -4):
    put("fast-inserter", cx, 33, "S"); put("requester-chest", cx, 34)
    put("fast-inserter", cx + 2, 31, "W"); put("passive-provider-chest", cx + 3, 31)
# iron melted from ore (the rocks give it), and big drills cast from it
put("foundry", 8, 31); put("foundry", 15, 31, "S")
for x in range(7, 15): put("pipe", x, 28)
for cx in (8, 15): put("fast-inserter", cx, 34, "S"); put("requester-chest", cx, 35)
put("fast-inserter", 18, 31, "W"); put("passive-provider-chest", 19, 31)
for x in (-13, -7, -1, 5, 11): put("medium-electric-pole", x, 24)
for x in (-13, -6, 1, 5, 12, 21): put("medium-electric-pole", x, 31)
# storage for what the rocks give
for x in range(-18, 30, 1):
    if not ({(x, 14), (x, 15)} & used):
        put("storage-chest", x, 14)
        put("storage-chest", x, 15)
        if sum(1 for s in S if s[1] == "storage-chest") >= 50: break
# starter sun: 48 panels, 30 accumulators
for row, y in enumerate((40, 44, 47, 51)):
    for i in range(12): put("solar-panel", -17 + i * 3, y)
for y in (42, 49):
    for x in (-16, -10, -4, 2, 8, 14): put("medium-electric-pole", x, y) if (x, y) not in used else None
for i in range(5):
    for j in range(6): put("accumulator", 21 + i * 2, 40 + j * 2)
for y in (42, 49): 
    for x in (20, 26): 
        if (x, y) not in used: put("medium-electric-pole", x, y)
# drills: coal and calcite, into provider chests
def drill(x, y, what):
    R = g.resources[what]
    assert any((x + i, y + j) in R for i in range(-2, 3) for j in range(-2, 3)), (what, x, y)
    put("electric-mining-drill", x, y); put("passive-provider-chest", x, y - 2)
for x in (-24, -21, -18, -15): drill(x, 72, "coal")
for x in (-24, -19): put("medium-electric-pole", x + 2, 74)
for x in (165, 168, 171, 174): drill(x, 92, "calcite")
for x in (165, 171): put("medium-electric-pole", x + 2, 94)
put("medium-electric-pole", 80, -25)                                     # the jack's
# the pumpjack on a geyser the base leaves, and its pipe to the header, on the surface
jack = put("pumpjack", 80, -28, "W")
start, goal = (78, -29), (7, 17)
others = {c for k, n, p, d, part in S if n == "pipe" for c in cells(n, p)} - {goal}
for e in base.entities.values():
    if e.name in ("pipe", "pipe-to-ground", "pumpjack", "chemical-plant", "foundry", "steam-turbine", "offshore-pump", "assembling-machine-2"):
        others |= set(base.cells(cat, e))
near = {(x + dx, y + dy) for x, y in others for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))}
def free(c): return c not in used and c not in near and not ground_bad(c)
lava = set(g.blocking())
ugs = {base.xy(e) for e in base.entities.values() if e.name == "pipe-to-ground"}
D = ((1, 0), (-1, 0), (0, 1), (0, -1))
def h(c): return abs(c[0] - goal[0]) + abs(c[1] - goal[1])
q = [(h(start), 0, start, None, ())]; par = {}
while q:
    _, n, c, p, pair = heapq.heappop(q)
    if c in par: continue
    par[c] = (p, pair)
    if c == goal: break
    for dx, dy in D:
        m = (c[0] + dx, c[1] + dy)
        if not (-60 < m[0] < 110 and -90 < m[1] < 70): continue
        if m not in par and (m == goal or free(m)): heapq.heappush(q, (n + 1 + h(m), n + 1, m, c, ()))
        if m in used or ground_bad(m): continue                    # an underground pair: its mouth at m
        for k in range(2, 10):
            x = (m[0] + dx * k, m[1] + dy * k); y = (x[0] + dx, x[1] + dy)
            between = [(m[0] + dx * i, m[1] + dy * i) for i in range(1, k)]
            if any(b in lava or b in ugs for b in between): break
            if x in used or ground_bad(x) or x in near or y in par or not (y == goal or free(y)): continue
            heapq.heappush(q, (n + k + 2 + h(y), n + k + 2, y, c, (m, x, (dx, dy))))
assert goal in par, "no way for the acid pipe"
c = goal
NAMES = {(1, 0): "E", (-1, 0): "W", (0, 1): "S", (0, -1): "N"}
while c:
    p, pair = par[c]
    if c not in used: put("pipe", *c)
    if pair:
        m, x, (dx, dy) = pair
        put("pipe-to-ground", *m, d=NAMES[(-dx, -dy)]); put("pipe-to-ground", *x, d=NAMES[(dx, dy)])
    c = p
# the camp's own roboport by the pad, on the island's grid
camp = put("roboport", -90, 24, part="s1")
# beside it: the chest that asks for robots and the hand that puts them in; storage for what the spider sheds
put("requester-chest", -94, 23, part="s1"); put("fast-inserter", -93, 23, "W", part="s1")
put("medium-electric-pole", -93, 21, part="s1"); put("medium-electric-pole", -93, 29, part="s1")
for x in range(-97, -91): put("storage-chest", x, 27, part="s1")
# the island's sun doubled twice over while robots swarm: two more copies of the island's panels on its own grid
extra_poles = []
def farm_spot():
    for d, ox, oy in sorted((abs(x + 105) + abs(y - 10), x, y) for x in range(-120, 40) for y in range(-34, 130)):
        c = {(ox + i, oy + j) for i in range(-1, 22) for j in range(-1, 20)}
        if not c & used and not any(ground_bad(q) for q in c): return ox, oy
    raise SystemExit("no place for a farm")
for _ in range(2):
    ox, oy = farm_spot(); print("solar farm at", ox, oy)
    for raw in open(os.path.join(ROOT, "keystone", "fields", "vulc_island.ent")):
        f = raw.split()
        if not f or f[0] == "#": continue
        x, y = map(int, f[1].split(","))
        k = put(f[0], ox + x, oy + y, part="s1x")
        if f[0] == "medium-electric-pole": extra_poles.append((k, (ox + x, oy + y)))
for want in ((-46, 96), (46, 96)):
    p_ = min(((x, y) for x in range(want[0] - 16, want[0] + 17) for y in range(want[1] - 12, want[1] + 13)
              if not (cells("roboport", (x, y)) & used) and not any(ground_bad(q) for q in cells("roboport", (x, y)))), key=lambda c: abs(c[0] - want[0]) + abs(c[1] - want[1]))
    put("roboport", *p_, part="s2p")
print("starter pieces", len(S), "pipe to the jack", sum(1 for s in S if s[1] == "pipe"))

# -- one text: the base and the starter; then roboports for the starter's chests and poles for its machines
def write(path, title, es, ws, covers):
    head = [f"fkp 3 {title}", "area box -512,-320,255,223"] + [f"cover {c}" for c in covers]
    open(path, "w").write("\n".join(head + es + ws) + "\n")
def line(k, n, p, d): return f"e {k} {n} {p[0]},{p[1]}" + (f" {d}" if d else "")
base_es = [l for l in base_txt if l.startswith("e ")]; base_ws = [l for l in base_txt if l.startswith("w ")]
covers = sorted({l.split(" ")[1].split("/")[0] for l in base_es if l.startswith("e +")} | {"+power", "+robots"})
# the base's entity lines name instances: the merged file keeps the base's head
head = [l for l in base_txt if not l.startswith(("e ", "w "))]
if "cover +power" not in head: head.insert(2, "cover +power")
if "cover +robots" not in head: head.insert(2, "cover +robots")
def whole(es, ws): 
    p = os.path.join(MOD, "vulc_start_all.fkp")
    open(p, "w").write("\n".join(head + base_es + es + base_ws + ws) + "\n"); return read_layout(p)
es = [line(k, n, p, d) for k, n, p, d, part in S]; ws = []
all_ = whole(es, ws)
# robots: every chest of the starter and the pad under some roboport's logistic area (25 from its middle)
ports = [all_.xy(e) for e in all_.entities.values() if e.name == "roboport"]
chests = [p for k, n, p, d, part in S if n.endswith("chest")] + [(-99, 22)]
def covered(c, ps): return any(-25 <= c[0] - x < 25 and -25 <= c[1] - y < 25 for x, y in ps)
while True:
    left = [c for c in chests if not covered(c, ports)]
    if not left: break
    best = max(((sum(covered(c, [(x, y)]) for c in left), -abs(x) - abs(y), (x, y)) for x in range(-100, 200, 2) for y in range(-20, 110, 2)
                if not (cells("roboport", (x, y)) & used) and not any(ground_bad(q) for q in cells("roboport", (x, y)))
                and any(max(abs(x - a), abs(y - b)) <= 48 for a, b in ports)), default=None)
    assert best and best[0], ("chests no roboport reaches", left[:4])
    put("roboport", *best[2], part="s2p"); ports.append(best[2]); es.append(line(*S[-1][:4]))
    print("starter roboport at", best[2], "for", best[0], "chests")

# poles and wires of the starter: copper between its poles and the base's working poles, a chain where they are apart
def mids(layout):
    par = {}
    for w in layout.wires:
        if w.colour == "copper":
            par.setdefault(w.a, w.a); par.setdefault(w.b, w.b)
    def top(k):
        par.setdefault(k, k)
        while par[k] != k: par[k] = par[par[k]]; k = par[k]
        return k
    for w in layout.wires:
        if w.colour == "copper": par[top(w.a)] = top(w.b)
    return top
all_ = whole(es, ws); top = mids(all_)
turb = next(k for k, e in all_.entities.items() if e.name == "steam-turbine")
mp = [k for k, e in all_.entities.items() if e.name == "medium-electric-pole"]
pos = {k: all_.xy(all_.entities[k]) for k in mp}
def near_turbine(k): return max(abs(pos[k][0] - all_.xy(all_.entities[turb])[0]), abs(pos[k][1] - all_.xy(all_.entities[turb])[1]))
main_root = top(min(mp, key=near_turbine))
mine = [k for k, n, p, d, part in S if n == "medium-electric-pole" and part not in ("s1", "s1x")]
def d2(a, b): return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
# the starter's poles make one grid of their own first (it must stand on its sun alone, before the base's poles exist),
# and that grid is then tied to the base's
def chain(a, b, grid):
    """wire starter pole a to pole b of the grid, with more starter poles where they are apart"""
    pa, pb = pos.get(a) or all_.xy(all_.entities[a]), pos[b]
    while d2(pa, pb) > 81:
        d = math.dist(pa, pb); aim = (pb[0] + (pa[0] - pb[0]) * 8 / d, pb[1] + (pa[1] - pb[1]) * 8 / d)
        spot = min(((x, y) for x in range(int(aim[0]) - 6, int(aim[0]) + 7) for y in range(int(aim[1]) - 6, int(aim[1]) + 7)
                    if (x, y) not in used and not ground_bad((x, y)) and d2((x, y), pb) <= 81 and math.dist((x, y), pa) < d - 1.5), key=lambda c: d2(c, aim))
        k = put("medium-electric-pole", *spot, part="s2"); es.append(line(*S[-1][:4])); pos[k] = spot
        ws.append(f"w 0 copper {b} {k}"); grid.add(k); b, pb = k, spot
    ws.append(f"w 0 copper {b} {a}"); grid.add(a)
for k in mine: pos[k] = all_.xy(all_.entities[k])
first = min(mine, key=lambda k: d2(pos[k], (2, 42)))
grid, rest = {first}, set(mine) - {first}
while rest:
    a, b = min(((a, b) for a in rest for b in grid), key=lambda t: d2(pos[t[0]], pos[t[1]]))
    chain(a, b, grid); rest.discard(a)
base_poles = [k for k in mp if top(k) == main_root and k not in mine]
a, b = min(((a, b) for a in grid for b in base_poles), key=lambda t: d2(pos[t[0]], pos[t[1]]))
chain(a, b, set(grid))
# the island's grid: a big pole beside every roboport that has none yet, chained from the island's poles
isl = [k for k, e in all_.entities.items() if k.startswith("island") and e.name == "medium-electric-pole"]
bigs = [(k, all_.xy(e)) for k, e in all_.entities.items() if e.name == "big-electric-pole" and "seam" not in k]
net = [(all_.xy(all_.entities[k]), k, 9.0) for k in isl]
for k, p in bigs: net.append((p, k, 32.0))
camp21, camp29 = [next(k for k, n, p, d, part in S if n == "medium-electric-pole" and p == c) for c in ((-93, 21), (-93, 29))]
isl35 = next(k for k in isl if math.dist(all_.xy(all_.entities[k]), (-93, 29)) <= 9)
ws.append(f"w 0 copper {isl35} {camp29}"); ws.append(f"w 0 copper {camp29} {camp21}")
net += [((-93, 29), camp29, 9.0), ((-93, 21), camp21, 9.0)]
def bigpole(c):
    four = cells("big-electric-pole", c)
    return not four & used and not any(ground_bad(q) for q in four)
def add_big(c):
    k = put("big-electric-pole", *c, part="s1"); es.append(line(*S[-1][:4])); return k
def body_near(p, big): return bool({(x + i, y + j) for x, y in cells("big-electric-pole", big) for i in (-1, 0, 1) for j in (-1, 0, 1)} & cells("roboport", p))
for k, n, p, d, part in [s for s in S if s[1] == "roboport" and s[4] != "s1"]:
    spot = min(((x, y) for x in range(p[0] - 4, p[0] + 5) for y in range(p[1] - 4, p[1] + 5) if bigpole((x, y)) and body_near(p, (x, y))), key=lambda c: d2(c, p))
    key = add_big(spot)
    while True:
        q, qk, qr = min(net, key=lambda gg: math.dist(gg[0], spot) - gg[2])
        if math.dist(q, spot) <= min(qr, 32) - .1: ws.append(f"w 0 copper {qk} {key}"); break
        step = min(qr, 30) - 1; dd = math.dist(q, spot); aim = (q[0] + (spot[0] - q[0]) * step / dd, q[1] + (spot[1] - q[1]) * step / dd)
        c = min(((x, y) for x in range(int(aim[0]) - 6, int(aim[0]) + 7) for y in range(int(aim[1]) - 6, int(aim[1]) + 7)
                 if bigpole((x, y)) and math.dist((x, y), q) <= min(qr, 32) - .1 and math.dist((x, y), spot) < dd - 2), key=lambda c: d2(c, aim))
        k2 = add_big(c); ws.append(f"w 0 copper {qk} {k2}"); net.append((c, k2, 32.0))
    net.append((spot, key, 32.0))
grid_x = [(all_.xy(all_.entities[k]), k) for k in isl] if False else []
al = whole(es, ws)
grid_x = [(al.xy(al.entities[k]), k) for k in isl]
todo = list(extra_poles)
while todo:
    (k, p), (q, qk) = min(((t, g_) for t in todo for g_ in grid_x), key=lambda m: math.dist(m[0][1], m[1][0]))
    while math.dist(p, q) > 9:
        d = math.dist(p, q); aim = (q[0] + (p[0] - q[0]) * 8 / d, q[1] + (p[1] - q[1]) * 8 / d)
        c = min(((x, y) for x in range(int(aim[0]) - 6, int(aim[0]) + 7) for y in range(int(aim[1]) - 6, int(aim[1]) + 7)
                 if (x, y) not in used and not ground_bad((x, y)) and math.dist((x, y), q) <= 9 and math.dist((x, y), p) < d - 1.5), key=lambda c: d2(c, aim))
        kk = put("medium-electric-pole", *c, part="s1x"); es.append(line(*S[-1][:4])); ws.append(f"w 0 copper {qk} {kk}"); grid_x.append((c, kk)); q, qk = c, kk
    ws.append(f"w 0 copper {qk} {k}"); grid_x.append((p, k)); todo.remove((k, p))
all_ = whole(es, ws)
print("all", len(all_.entities))
for f in check_ground(all_, __import__("dataclasses").replace(g, rocks={}))[:6]: print("  ground", f.where, f.msg[:200])
for b in power_budget(all_): print("  grid draw %.1f make %.1f" % (b.draw_w / 1e6, b.make_w / 1e6), dict((n, k) for n, k, w in b.consumers))

# -- the three stages
sk = {k: part for k, n, p, d, part in S}
def is_core(k, e):
    if k.startswith(("island/", "pad/")) or e.name == "roboport" or e.name == "big-electric-pole": return sk.get(k, "s1") != "s2p" and True
    return sk.get(k) in ("s1", "s1x")
stage = {}
for k, e in all_.entities.items():
    stage[k] = 0 if sk.get(k) == "s1" and e.name in ("requester-chest", "fast-inserter") else 1 if is_core(k, e) else (4 if k in sk and e.name == "foundry" else 2 if k in sk else 3)
text = open(os.path.join(MOD, "vulc_start_all.fkp")).read().rstrip("\n").split("\n")
for n in (0, 1, 2, 3, 4):
    mine = {k for k in stage if stage[k] == n}
    # a stage's file: its pieces, and every wire that ends on one of them, with the standing pole at the other end
    wl = [l for l in text if l.startswith("w ") and ({l.split(" ")[3], l.split(" ")[4]} & mine) and all(stage[k] <= n for k in l.split(" ")[3:5])]
    ends = {k for l in wl for k in l.split(" ")[3:5]} - mine
    el = [l for l in text if l.startswith("e ") and l.split(" ")[1] in mine | ends]
    open(os.path.join(MOD, f"vulc_s{n}.fkp"), "w").write("\n".join([l for l in text if not l.startswith(("e ", "w "))] + el + wl) + "\n")
    lay = read_layout(os.path.join(MOD, f"vulc_s{n}.fkp"))
    print(f"stage {n}", len(mine), "pieces", dict(sorted(collections.Counter(all_.entities[k].name for k in mine).items())))

# -- the first shipment: what the ship's hub holds when it arrives
need = collections.Counter()
for n in (0, 1, 2, 3, 4): need.update(bill_of(read_layout(os.path.join(MOD, f"vulc_s{n}.fkp"))).counts)
made = {"foundry": need.pop("foundry"), "big-mining-drill": need.pop("big-mining-drill")}
F, D = made["foundry"], made["big-mining-drill"]
need.update({"steel-plate": 50 * F, "electronic-circuit": 30 * F, "refined-concrete": 20 * F, "lubricant-barrel": math.ceil(20 * F / 50),
             "advanced-circuit": 60, "electric-engine-unit": 60, "electric-mining-drill": 6,   # 6 crafts make 9 big drills (foundry +50%)
              "construction-robot": 150, "logistic-robot": 30, "requester-chest": 1, "fast-inserter": 1})   # the last two: what the spider asks for
POD = {"spidertron": 1, "construction-robot": 50, "logistic-robot": 10, "cargo-landing-pad": 1, "roboport": need["roboport"] and 9,
       "solar-panel": 24, "accumulator": 18, "big-electric-pole": 22, "medium-electric-pole": 20, "storage-chest": 6}
hub = collections.Counter(need)
G = lambda i: i
weights = {}
TECHS = technologies()
unlock = {r: t for t, T in TECHS.items() for r in T.unlocks}
TRIGGERED = {"calcite-processing", "tungsten-carbide", "foundry", "big-mining-drill", "tungsten-steel", "metallurgic-science-pack"}
want = set()
def research(t):
    if t in want: return
    for p in TECHS[t].prerequisites: research(p)
    want.add(t)
for i in list(need) + ["empty-lubricant-barrel", "lubricant", "chemical-plant", "pumpjack"]:
    if i in unlock and unlock[i] not in TRIGGERED: research(unlock[i])
for t in ("planet-discovery-vulcanus", "logistic-system", "space-platform-thruster"): research(t)
assert not want & TRIGGERED, want & TRIGGERED
stacks = lambda c: c
ORDER = ["requester-chest", "fast-inserter", "construction-robot", "logistic-robot", "storage-chest", "solar-panel", "accumulator", "medium-electric-pole", "roboport", "passive-provider-chest", "pipe", "pipe-to-ground", "pumpjack", "electric-mining-drill", "assembling-machine-2", "chemical-plant"]
def lua_table(c): return "{" + ", ".join(f'["{k}"] = {v}' for k, v in sorted(c.items()) if v > 0) + "}"
open(os.path.join(H, "vulc_start_setup.lua"), "w").write(f"""-- written by vulc_start_gen.py. THE ONLY THINGS GIVEN: home's studies (none of Vulcanus), a ship over Vulcanus whose hub
-- holds the shipment (it was flown there), and the spider with its grid filled at home. Then what a hand at the screen does:
-- the first pod's goods laid into the hub's trash slots, which drop to the planet.
local F = game.forces.player
for _, t in pairs({{{", ".join(f'"{t}"' for t in sorted(want))}}}) do F.technologies[t].researched = true end
local s = game.planets.vulcanus.surface or game.planets.vulcanus.create_surface()
s.request_to_generate_chunks({{0, 0}}, 8) s.force_generate_chunk_requests()
local p = F.create_space_platform{{name = "vulc", planet = "vulcanus", starter_pack = "space-platform-starter-pack"}}
p.apply_starter_pack()
local hub = p.hub
-- cargo bays, so that the whole shipment lies in one hold (a real run brings it in several loads)
local ps = p.surface
local t = {{}} for x = -14, 14 do for y = -14, 14 do t[#t + 1] = {{name = "space-platform-foundation", position = {{x, y}}}} end end ps.set_tiles(t)
local bays = 0
for _, at in pairs({{{{-6, 0}}, {{6, 0}}, {{0, -6}}, {{-10, 0}}, {{10, 0}}, {{0, -10}}}}) do
  if ps.create_entity{{name = "cargo-bay", position = {{hub.position.x + at[1], hub.position.y + at[2]}}, force = F}} then bays = bays + 1 end end
rcon.print("cargo bays " .. bays .. ", hold " .. #hub.get_inventory(defines.inventory.hub_main) .. " stacks")

local main, trash = hub.get_inventory(defines.inventory.hub_main), hub.get_inventory(defines.inventory.hub_trash)
for n, k in pairs({lua_table(hub)}) do local got = main.insert{{name = n, count = k}} if got < k then rcon.print("HUB SHORT " .. n .. " " .. (k - got)) end end
local e = s.create_entity{{name = "spidertron", position = {{60, 60}}, force = F}}
for _, n in pairs({{"fission-reactor-equipment", "personal-roboport-equipment", "personal-roboport-equipment"}}) do e.grid.put{{name = n}} end
e.mine{{inventory = trash, force = true}}
for n, k in pairs({lua_table({k: v for k, v in POD.items() if k != "spidertron"})}) do trash.insert{{name = n, count = k}} end
rcon.print("shipment in the hub; " .. #trash.get_contents() .. " kinds in the trash slots")
""")
print("techs", len(want), sorted(want))
print("first pod", dict(POD))
print("in the hub", dict(sorted(hub.items())))
rest = ",".join(f"{k}={v}" for k, v in sorted(hub.items()) if v > 0)
allships = collections.Counter(hub) + collections.Counter(POD)
open(os.path.join(MOD, "vulc_ship.txt"), "w").write("\n".join(f"{k} {v}" for k, v in sorted(allships.items())))
open(os.path.join(H, "vulc_start.plan"), "w").write(f"""# written by vulc_start_gen.py: the start on Vulcanus from the first shipment; ghosts, robots, the spider and the hub's drops
from start
on probe repeat 30s when time >= 1s do game --file vulc_start_probe.lua
[
  game --file vulc_start_setup.lua
  at +45s
  drop_land: game --file spider.lua deploy surface=vulcanus x=0 y=0 radius=60 label=vspider
  at +20s
  game --file spider.lua empty unit=vspider radius=12
  at +30s
  game --file spider.lua go -96,34 unit=vspider
  at +60s
  s1: paste ../../.game/mod/vulc_s1.fkp @0,0 ghosts on vulcanus
  c: paste ../../.game/mod/vulc_s0.fkp @0,0 ghosts on vulcanus
  at +60s
  carry logistic-robot 10 in @-90,24 on vulcanus
  request @-99,22 cargo-landing-pad {" ".join(f"{k}={v}" for k, v in sorted(hub.items(), key=lambda t: (ORDER.index(t[0]) if t[0] in ORDER else len(ORDER), t[0])) if v > 0)} on vulcanus
  game --file spider.lua requests requester-chest=1 fast-inserter=1 unit=vspider
  when built c
  request @-94,23 requester-chest construction-robot=150 logistic-robot=30 on vulcanus
  at +60s
  s2: paste ../../.game/mod/vulc_s2.fkp @0,0 ghosts on vulcanus
  when built s2
  game --file vulc_start_rocks.lua
  request @-10,24 requester-chest coal=100 on vulcanus
  request @-4,24 requester-chest tungsten-ore=100 carbon=60 on vulcanus
  request @2,24 requester-chest tungsten-ore=100 carbon=60 on vulcanus
  request @-10,34 requester-chest lubricant-barrel=5 on vulcanus
  request @-4,34 requester-chest steel-plate=100 electronic-circuit=60 tungsten-carbide=100 refined-concrete=40 on vulcanus
  request @8,35 requester-chest iron-ore=200 calcite=10 on vulcanus
  game --file spider.lua trash big-electric-pole roboport medium-electric-pole storage-chest solar-panel accumulator cargo-landing-pad unit=vspider
  recipe @-10,31 assembling-machine-2 empty-lubricant-barrel on vulcanus
  turn @-10,31 assembling-machine-2 S on vulcanus
  (
  [
    when research tungsten-carbide
    recipe @-10,21 chemical-plant carbon on vulcanus
    recipe @-4,21 assembling-machine-2 tungsten-carbide on vulcanus
    recipe @2,21 assembling-machine-2 tungsten-carbide on vulcanus
  ]
  [
    when research foundry
    first_carbide: warn "FIRST CARBIDE crafted"
    game --file vulc_start_rocks.lua cover=1
    recipe @-4,31 assembling-machine-2 foundry on vulcanus
    s2b: paste ../../.game/mod/vulc_s4.fkp @0,0 ghosts on vulcanus
    s3: paste ../../.game/mod/vulc_s3.fkp @0,0 ghosts on vulcanus
  ]
  [
    when research big-mining-drill
    warn "FIRST FOUNDRY crafted"
    request @15,35 requester-chest advanced-circuit=20 electric-engine-unit=20 tungsten-carbide=60 electric-mining-drill=2 on vulcanus
    when built s2b
    recipe @8,31 foundry iron-ore-melting on vulcanus
    recipe @15,31 foundry big-mining-drill on vulcanus
    turn @15,31 foundry S on vulcanus
  ]
  [
    when research tungsten-steel
    warn "FIRST BIG DRILL crafted"
  ]
  )
  when built s3
  warn "BASE COMPLETE without tungsten"
]
end +60m
""")
open(os.path.join(H, "vulc_start_rocks.lua"), "w").write("""-- what a decon planner filtered to rocks does: volcanic rocks ordered out, on ground no demolisher owns. ARGS:
-- radius=R (round the camp) or cover=1 (everything inside some standing roboport's building area)
local s = game.planets.vulcanus.surface local n = 0
local names = {"big-volcanic-rock", "huge-volcanic-rock", "big-volcanic-rock-hot", "huge-volcanic-rock-hot"}
local function order(filter) filter.name = names
  for _, e in pairs(s.find_entities_filtered(filter)) do
    if not s.get_territory_for_chunk({math.floor(e.position.x / 32), math.floor(e.position.y / 32)}) and not e.to_be_deconstructed() and e.order_deconstruction(game.forces.player) then n = n + 1 end end end
if ARGS.kv.cover then
  for _, r in pairs(s.find_entities_filtered{name = "roboport"}) do local p = r.position order{area = {{p.x - 54, p.y - 54}, {p.x + 54, p.y + 54}}} end
else order{position = {0, 20}, radius = tonumber(ARGS.kv.radius or 120)} end
rcon.print("rocks ordered out: " .. n)
""")
open(os.path.join(H, "vulc_start_probe.lua"), "w").write("""-- reading only: one line of where the start stands
local s, F = game.planets.vulcanus.surface, game.forces.player
if not s then rcon.print("-") return end
local ist = F.get_item_production_statistics(s)
local function made(n) return ist.get_input_count(n) end
local gh, gn = {}, 0 for _, e in pairs(s.find_entities_filtered{name = "entity-ghost"}) do gn = gn + 1 gh[e.ghost_name] = (gh[e.ghost_name] or 0) + 1 end
local top = {} for k, v in pairs(gh) do top[#top + 1] = {v, k} end table.sort(top, function(a, b) return a[1] > b[1] end)
local t = {} for i = 1, math.min(4, #top) do t[#t + 1] = top[i][2] .. " " .. top[i][1] end
local cons, idle = 0, 0 local rp = s.find_entities_filtered{name = "roboport", position = {-90, 24}, radius = 2}[1]
if rp and rp.logistic_network then cons, idle = rp.logistic_network.all_construction_robots, rp.logistic_network.available_construction_robots end
local solar, gen = s.count_entities_filtered{name = "solar-panel"}, s.count_entities_filtered{name = "steam-turbine", status = defines.entity_status.working}
rcon.print(string.format("t=%.1f solar=%d turbines=%d ghosts=%d [%s] bots=%d/%d ore=%d carbide=%d foundry=%d bigdrill=%d molten=%d calcite=%d coal=%d", game.tick / 3600, solar, gen, gn, table.concat(t, ", "), idle, cons,
  made("tungsten-ore"), made("tungsten-carbide"), made("foundry"), made("big-mining-drill"), F.get_fluid_production_statistics(s).get_input_count("molten-iron"), made("calcite"), made("coal")))
""")
