"""Half the launch yard on the real ground: python3.12 keystone/bench/vulc_yard_make.py
-> .game/mod/vulc_yard.fkp (paste at @0,0 over the running base). Like vulc_site_make.py: off lava, cliffs, every living
demolisher's ground by 16 tiles, and everything that stands (the base, the start's works, the tungsten line)."""
import os, sys, time, math, collections
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(H)); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
MOD = os.path.join(ROOT, ".game", "mod"); T0 = time.time()
def say(*a): print(f"[{time.time() - T0:6.1f}]", *a, flush=True)
cat = Catalog.load()
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "vulc_base.ground"))
rocks = {c for v in g.rocks.values() for c in v}
g = __import__("dataclasses").replace(g, rocks={})
hard = set(g.blocking()) | g.cliffs | {(x, y) for x in range(141, 144) for y in range(68, 80)}
# crater cliffs, which the terrain reading does not have (read from the game once: the game refuses what lies on one)
for l_ in open(os.path.join(H, "vulc_yard_cliffs.txt")).read().split():
    _, a_, b_, c_, d_ = l_.split(",")
    hard |= {(x, y) for x in range(int(a_), int(c_) + 1) for y in range(int(b_), int(d_) + 1)}
L = open(os.path.join(H, "vulc_terr.txt")).read().split("\n")
terr = {tuple(map(int, p.split(",")[:2])): int(p.split(",")[2]) for p in L[0].split(";")}
alive = {(cx * 32 + i, cy * 32 + j) for (cx, cy), n in terr.items() if n != 3 for i in range(32) for j in range(32)}
margin = {(x + dx, y + dy) for x, y in alive if (x % 32 in (0, 31) or y % 32 in (0, 31)) for dx in range(-16, 17) for dy in range(-16, 17)}
BASE = [os.path.join(MOD, "vulc_start_all.fkp"), os.path.join(H, "vulc_tung_line.fkp"), os.path.join(MOD, "vulc_works.fkp")]
stand = {}                              # key -> (file, line)
btext = [open(p).read().rstrip("\n").split("\n") for p in BASE]
lays = [read_layout(p) for p in BASE]
occ = {c for l in lays for e in l.entities.values() for c in l.cells(cat, e)}
off = frozenset(hard | alive | margin | occ)
d = elaborate(os.path.join(ROOT, "keystone", "fields", "vulc_yard.fk")); t = asks(d)
say("elaborated", len(d.findings), "findings")
for x in d.findings: print("  ", x.code, x.where, x.msg[:200])
start = standing_layout(d)
for k, e in start.entities.items():
    bad = set(start.cells(cat, e)) & off
    if bad: say("  stands on kept ground:", k, e.name, sorted(bad)[:3])
lava = frozenset(g.blocking())
from fk.router.options import Obstacles
opts = Options(cross=Scoped(default=("*",)), keep_off=off, obstacles=Obstacles(no_underground=lava), effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt", inserters=("fast-inserter", "long-handed-inserter"))))
ROUTED = os.path.join(MOD, "vulc_yard_routed.fkp")
if "--covers" not in sys.argv:
    r = route(d, start, t, options=opts)
    say("routed")
    j = judge(d, r.layout, t, routed=r)
    for x in (*d.findings, *j.findings):
        if x.code != "unmated": print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
    say("verdict", "complete" if j.verdict.complete else j.verdict)
    w = place_wires(d, r.layout, keep_off=off)
    write_layout(w.layout, os.path.join(MOD, "vulc_yard_routed.fkp"))
    say("routed layout", len(w.layout.entities))


# ---- covers: one text of what stands and what is new; roboports (island grid: sun), poles (steam grid)
new_text = open(os.path.join(MOD, "vulc_yard_routed.fkp")).read().rstrip("\n").split("\n")
def pre(k): return ("+power/y_" + k[7:]) if k.startswith("+power/") else "y_" + k
new_e, new_w = [], []
for l in new_text:
    f = l.split(" ")
    if f[0] == "e": f[1] = pre(f[1]); new_e.append(" ".join(f))
    elif f[0] == "w": f[3], f[4] = pre(f[3]), pre(f[4]); new_w.append(" ".join(f))
base_e = [l for t_ in btext for l in t_ if l.startswith("e ")]; base_w = [l for t_ in btext for l in t_ if l.startswith("w ")]
seen = set(); base_e = [l for l in base_e if not (l.split(" ")[1] in seen or seen.add(l.split(" ")[1]))]   # (only the seam pole is in both)
covers = sorted({l.split(" ")[1].split("/")[0] for l in base_e + new_e if l.startswith("e +")} | {"+power", "+robots"})
head = ["fkp 3 vulc_merge", "area box -512,-320,255,223"] + [f"cover {c}" for c in covers]
P = os.path.join(MOD, "vulc_yard_all.fkp")
def whole(es, ws):
    open(P, "w").write("\n".join(head + base_e + es + base_w + ws) + "\n"); return read_layout(P)
es, ws = list(new_e), list(new_w)
all_ = whole(es, ws)
base_keys = {l.split(" ")[1] for l in base_e}
used = {c for e in all_.entities.values() for c in all_.cells(cat, e)}
def cells(name, p): return set(cat.cells(name, p, 0))
def bad(c): return c in hard or c in alive or c in margin
def put(name, p, key):
    used.update(cells(name, p)); es.append(f"e {key} {name} {p[0]},{p[1]}"); return key
def free(name, p): c = cells(name, p); return not c & used and not any(bad(q) for q in c)
def d2(a, b): return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
new_keys = [l.split(" ")[1] for l in new_e]
# roboports: by hand, greedily: every new chest inside a logistic area (25), every new piece inside a construction area (55),
# each new port linked to the standing network (areas touching: 48 apart at most)
ports = [all_.xy(e) for e in all_.entities.values() if e.name == "roboport"]
chests = [all_.xy(all_.entities[k]) for k in new_keys if all_.entities[k].name.endswith("-chest")]
pieces = [all_.xy(all_.entities[k]) for k in new_keys]
def inside(c, ps, r): return any(-r <= c[0] - x < r and -r <= c[1] - y < r for x, y in ps)
nrp = []
for left, r, what in ((chests, 25, "chest"), (pieces, 52, "piece")):
    while True:
        rest = [c for c in left if not inside(c, ports, r)]
        if not rest: break
        # candidates near the standing ports' reach
        cand = [(x, y) for x in range(-110, 214, 3) for y in range(-105, 218, 3) if any(max(abs(x - a), abs(y - b)) <= 48 for a, b in ports) and free("roboport", (x, y))]
        best = max(cand, key=lambda p: (sum(inside(c, [p], r) for c in rest), -min(d2(p, c) for c in rest)))
        if not any(inside(c, [best], r) for c in rest):   # a stepping stone toward them
            best = min(cand, key=lambda p: min(d2(p, c) for c in rest))
        k = put("roboport", best, f"+robots/y_rp{len(nrp)}"); ports.append(best); nrp.append((k, best))
# every port in one network with the start's: stepping stones where a group of them stands apart (areas touch at 50)
def near_(a, b): return abs(a[0] - b[0]) <= 50 and abs(a[1] - b[1]) <= 50
while True:
    main = {(-90, 24)}
    grown = True
    while grown:
        grown = False
        for q in ports:
            if q not in main and any(near_(q, m) for m in main): main.add(q); grown = True
    apart = [q for q in ports if q not in main]
    if not apart: break
    if len(nrp) > 25 or len(main) < 3: raise SystemExit(f'ports apart {apart} main {sorted(main)} all {ports}')
    cand = [(x, y) for x in range(-110, 214, 3) for y in range(-105, 218, 3) if any(near_((x, y), m) for m in main) and free("roboport", (x, y))]
    best = min(cand, key=lambda c: min(d2(c, q) for q in apart))
    k = put("roboport", best, f"+robots/y_rp{len(nrp)}"); ports.append(best); nrp.append((k, best))
say("new roboports", len(nrp), [p for _, p in nrp])
# their big poles, chained from the standing island grid (sun): a port robots reach first hangs on a pole that stands
all_ = whole(es, ws)
def comp(lay):
    par = {}
    def top(k):
        par.setdefault(k, k)
        while par[k] != k: par[k] = par[par[k]]; k = par[k]
        return k
    for w_ in lay.wires:
        if w_.colour == "copper": par[top(w_.a)] = top(w_.b)
    return top
top = comp(all_)
isl0 = next(k for k in base_keys if k.startswith("island/") and all_.entities[k].name == "medium-electric-pole")
island_root = top(isl0)
net = [(all_.xy(all_.entities[k]), k, 32.0 if all_.entities[k].name == "big-electric-pole" else 9.0) for k in base_keys
       if all_.entities[k].name in ("big-electric-pole", "medium-electric-pole") and top(k) == island_root]
say("standing island poles", len(net))
def chain_to(target, reach, key, grid, name="big-electric-pole", step=29.0, pre_="+power/y_B"):
    """wire the pole `key` at `target` to the grid, with poles on the way (a search over free places)"""
    import heapq
    near = [(q, qk, min(qr, reach)) for q, qk, qr in grid]
    for q, qk, lim in sorted(near, key=lambda g_: math.dist(g_[0], target)):
        if math.dist(q, target) <= lim - .1: ws.append(f"w 0 copper {qk} {key}"); grid.append((target, key, reach)); return
    start = [(math.dist(q, target), 0, q, None, qk) for q, qk, lim in sorted(near, key=lambda g_: math.dist(g_[0], target))[:12]]
    heap = list(start); heapq.heapify(heap); seen = {}; L = reach - .1
    goal = None
    while heap:
        _, n, c, par, k0 = heapq.heappop(heap)
        if c in seen: continue
        seen[c] = (par, k0)
        if math.dist(c, target) <= L and par is not None: goal = c; break
        R = int(L)
        opts_ = [(c[0] + i, c[1] + j) for i in range(-R, R + 1) for j in range(-R, R + 1) if (R - 3) ** 2 <= i * i + j * j <= L * L]
        for m in sorted(opts_, key=lambda m: math.dist(m, target))[:14]:
            if m not in seen and free(name, m): heapq.heappush(heap, ((n + 1) * L + math.dist(m, target), n + 1, m, c, k0))
    assert goal is not None, ("no way for poles to", target)
    path = []; c = goal
    while seen[c][0] is not None: path.append(c); c = seen[c][0]
    prev = seen[goal][1]
    for c in reversed(path):
        k2 = put(name, c, f"{pre_}{len(es)}"); ws.append(f"w 0 copper {prev} {k2}"); grid.append((c, k2, reach)); prev = k2
    ws.append(f"w 0 copper {prev} {key}"); grid.append((target, key, reach))
for k, p in sorted(nrp, key=lambda t_: min(d2(t_[1], g_[0]) for g_ in net)):
    body = cells("roboport", p)
    spot = min(((x, y) for x in range(p[0] - 4, p[0] + 5) for y in range(p[1] - 4, p[1] + 5) if free("big-electric-pole", (x, y))
                and {(a + i, b + j) for a, b in cells("big-electric-pole", (x, y)) for i in (-1, 0, 1) for j in (-1, 0, 1)} & body), key=lambda c: d2(c, p))
    bk = put("big-electric-pole", spot, f"+power/y_B{len(es)}")
    chain_to(spot, 32.0, bk, net)
# the works' own island of sun onto that grid
for k in [k for k in new_keys if k.startswith("y_isl/") and all_.entities[k].name == "medium-electric-pole"][:1]:   # (the works need no sun of their own: the start's island carries their two ports)
    chain_to(all_.xy(all_.entities[k]), 9.0, k, net)
# the steam grid: every other new machine under a pole that is wired to it
all_ = whole(es, ws); top = comp(all_)
turb = next(k for k in base_keys if all_.entities[k].name == "steam-turbine")
tp = all_.xy(all_.entities[turb])
main0 = min((k for k in base_keys if all_.entities[k].name == "medium-electric-pole"), key=lambda k: d2(all_.xy(all_.entities[k]), tp))
main_root = top(main0)
main_poles = [k for k in base_keys if all_.entities[k].name in ("medium-electric-pole", "big-electric-pole") and top(k) == main_root and all_.xy(all_.entities[k])[0] > -130]
work = [k for k in new_keys if not k.startswith("y_isl/") and all_.entities[k].name not in ("roboport",)]
quiet = frozenset((x + i, y + j) for _, p in nrp for x, y in cells("roboport", p) for i in range(-3, 4) for j in range(-3, 4))
own = [k for k in new_keys if all_.entities[k].name == "medium-electric-pole" and not k.startswith("y_isl/")]
c1 = place_poles(all_, pole="medium-electric-pole", targets=work, standing=own + [k for k in main_poles if all_.entities[k].name == "medium-electric-pole"], keep_off=frozenset(hard | alive | margin | used | quiet))
for x in c1.findings[:8]: print("  pole", x.code, x.msg[:300])
for k, e in c1.layout.entities.items():
    if k in all_.entities: continue
    p = c1.layout.xy(e); put(e.name, p, "+power/y_P" + str(len(es)))
all_ = whole(es, ws)
# wire the works' poles into one with the steam grid: nearest first, chains where they are apart
pos = {k: all_.xy(e) for k, e in all_.entities.items() if e.name in ("medium-electric-pole", "big-electric-pole")}
top = comp(all_)
todo = [k for k in pos if k not in base_keys and not k.startswith("y_isl/") and not k.startswith("+power/y_B")]
own_root = None
grid = [(pos[k], k, 9.0) for k in main_poles if all_.entities[k].name == "medium-electric-pole"]
grid += [(pos[k], k, 32.0) for k in main_poles if all_.entities[k].name == "big-electric-pole"]
while todo:
    k, g_ = min(((k, g_) for k in todo for g_ in grid), key=lambda m: math.dist(pos[m[0]], m[1][0]))
    chain_to(pos[k], 9.0, k, grid, name="medium-electric-pole", step=9.0, pre_="+power/y_M")
    mates = [m for m in todo if top(m) == top(k)]
    for m in mates: todo.remove(m); grid.append((pos[m], m, 9.0))
final = whole(es, ws)
allc = [c for k in final.entities if k not in base_keys for c in final.cells(cat, final.entities[k])]
say("new pieces", len(es), "on bad ground", sum(bad(c) for c in allc), "overlaps", len(allc) - len(set(allc)), "rock cells", len(set(allc) & rocks))
f = check_ground(final, g)
for x in f[:6]: print("  ground", x.where, x.msg[:200])
for b in power_budget(final):
    print("  grid draw %.1f make %.1f MW" % (b.draw_w / 1e6, b.make_w / 1e6), dict((n, k) for n, k, w_ in b.consumers if n in ("roboport", "steam-turbine", "solar-panel", "foundry", "pumpjack")))
# the file to paste: the new pieces, the standing poles their wires end on, and the standing wires among those
ends = {k for l in ws for k in l.split(" ")[3:5]} & base_keys
keep_w = [l for l in base_w if set(l.split(" ")[3:5]) <= ends]
el = [l for l in base_e if l.split(" ")[1] in ends] + es
open(os.path.join(MOD, "vulc_yard.fkp"), "w").write("\n".join(head + el + keep_w + ws) + "\n")
lay = read_layout(os.path.join(MOD, "vulc_yard.fkp"))
say("written", len(lay.entities), "of them standing poles", len(ends))
print(dict(sorted(collections.Counter(final.entities[l.split(" ")[1]].name for l in es).items())))
