"""The Vulcanus base on its real ground: python3.12 keystone/bench/vulc_site_make.py base|tungsten
-> .game/mod/vulc_base.fkp (paste at @0,0) or .game/mod/vulc_tungsten.fkp. Needs keystone/bench/vulc_terr.txt
(the demolishers' chunks, written by vulc_site_bench.py terr)."""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
what = sys.argv[1]
MOD = os.path.join(ROOT, ".game", "mod"); os.makedirs(MOD, exist_ok=True)
T0 = time.time()
def say(*a): print(f"[{time.time() - T0:6.1f}]", *a, flush=True)
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
cat = Catalog.load()
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "vulc_base.ground"))
L = open(os.path.join(ROOT, "keystone", "bench", "vulc_terr.txt")).read().split("\n")
terr = {tuple(map(int, p.split(",")[:2])): int(p.split(",")[2]) for p in L[0].split(";")}
OWN = 3                                   # the one demolisher taken away for the tungsten line
def grounds(skip=()):
    return {(cx * 32 + i, cy * 32 + j) for (cx, cy), n in terr.items() if n not in skip for i in range(32) for j in range(32)}
# rocks and chimneys are cleared by robots, so they block nothing: taken out of the ground the checks read
rocks = {c for v in g.rocks.values() for c in v}
g = __import__("dataclasses").replace(g, rocks={})
hard = set(g.blocking()) | g.cliffs
# a crater cliff at (136.8, 73.9) refuses x 142, y 71..75 in the game; neither the terrain file nor check_ground has these
# cells (found by pasting: see vulc_site_bench.py missing)
hard |= box(141, 68, 143, 79)
KEPT = {"works": box(-18, 14, 29, 53), "yardA": box(-112, 56, -57, 95), "yardB": box(-52, 124, 11, 171)}
kept = set().union(*KEPT.values())
if what == "base":
    # 16 tiles clear of the ground of every demolisher that lives: a belt 4 tiles off territory 8 was torn up in an hour's run
    alive = grounds(skip=(OWN,))
    margin = {(x + dx, y + dy) for x, y in alive if (x % 32 in (0, 31) or y % 32 in (0, 31)) for dx in range(-16, 17) for dy in range(-16, 17)}
    off = frozenset(hard | grounds() | margin | kept)
    src = "vulc_base.fk"
else:
    off = frozenset(hard | grounds(skip=(OWN,)))
    src = "vulc_tungsten.fk"
d = elaborate(os.path.join(ROOT, "keystone", "fields", src)); t = asks(d)
say("elaborated", len(d.findings), "findings")
start = standing_layout(d)
for k, e in start.entities.items():
    bad = set(start.cells(cat, e)) & off
    if bad and e.name != "offshore-pump": say("  stands on kept ground:", k, e.name, sorted(bad)[:3])
# MEASURED: in the game no underground, belt or pipe, pairs across lava; the router and check_ground do not know it
lava = frozenset(g.blocking())
from fk.router.options import Obstacles
opts = Options(keep_off=off, obstacles=Obstacles(no_underground=lava), effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt", inserters=("fast-inserter", "long-handed-inserter"))))
r = route(d, start, t, options=opts)

say("routed")
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if x.code != "unmated": print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
say("verdict", "complete" if j.verdict.complete else j.verdict)
w = place_wires(d, r.layout, keep_off=off)
mine = w.layout
write_layout(mine, os.path.join(MOD, f"vulc_{what}_routed.fkp"))
mine = read_layout(os.path.join(MOD, f"vulc_{what}_routed.fkp"))
say("routed layout", len(mine.entities))

# -- covers. Roboports and their sun on one grid, everything that works on the other; no pole of one supplies the other.
def cells(layout, k): return set(layout.cells(cat, layout.entities[k]))
def dilate(s, n): return {(x + dx, y + dy) for x, y in s for dx in range(-n, n + 1) for dy in range(-n, n + 1)}
occupied = {c for e in mine.entities.values() for c in mine.cells(cat, e)}
chests = [k for k, e in mine.entities.items() if e.name == "passive-provider-chest"]
island = [k for k, e in mine.entities.items() if e.name in ("solar-panel", "accumulator", "medium-electric-pole") and k.startswith("island")]
others = [k for k, e in mine.entities.items() if e.name not in ("transport-belt", "fast-transport-belt", "underground-belt", "fast-underground-belt", "splitter", "fast-splitter", "pipe", "pipe-to-ground") and k not in island]
ck = frozenset(off | occupied)
def added(layout, cover, pre, name="vulc_merge.fkp"):
    """layout with a cover's entities and copper wires written after it, the cover's keys made its own; -> (layout, keys)"""
    write_layout(cover, os.path.join(MOD, "vulc_cover.fkp"))
    write_layout(layout, os.path.join(MOD, name))
    es, ws, ren = [], [], {}
    for line in open(os.path.join(MOD, "vulc_cover.fkp")).read().split("\n"):
        f = line.split(" ")
        if f[0] == "e":
            if f[1] in layout.entities: continue
            own, loc = f[1].split("/", 1); ren[f[1]] = f"{own}/{loc}_{pre}"; f[1] = ren[f[1]]; es.append(" ".join(f))
        elif f[0] == "w":
            f[3], f[4] = ren.get(f[3], f[3]), ren.get(f[4], f[4]); ws.append(" ".join(f))
    base = open(os.path.join(MOD, name)).read().rstrip("\n").split("\n")
    covs = [l for l in open(os.path.join(MOD, "vulc_cover.fkp")).read().split("\n") if l.startswith("cover ") and l not in base]
    open(os.path.join(MOD, name), "w").write("\n".join(base[:2] + covs + base[2:] + es + ws) + "\n")
    return read_layout(os.path.join(MOD, name)), set(ren.values())
own_island = [k for k, e in mine.entities.items() if e.name == "medium-electric-pole" and k.startswith("island")]
near_poles = dilate({c for k, e in mine.entities.items() if e.name == "medium-electric-pole" and k not in own_island for c in cells(mine, k)}, 4)
layout, ports = mine, set()
for i, kind in enumerate(("logistic", "construction")):
    if kind == "logistic" and not chests: continue
    rc = place_roboports(layout, kind, standing=list(ports), keep_off=ck | near_poles | {c for k in ports for c in cells(layout, k)})
    for x in rc.findings[:8]: print("  ", kind, x.code, x.msg[:250])
    layout, new = added(layout, rc.layout, f"rp{i}_")
    say(kind, "roboports", len(new)); ports |= new
port_cells = {c for k in ports for c in cells(layout, k)}
# the working grid: every machine but the roboports and the island; its poles stay 3 cells clear of them
quiet = dilate(port_cells | {c for k in island for c in cells(layout, k)}, 3)
work = [k for k in others if k not in chests]
c1 = place_poles(layout, pole="medium-electric-pole", targets=work, keep_off=frozenset(ck | port_cells | quiet))
for x in c1.findings[:12]: print("  pole", x.code, x.msg[:300])
say("working grid poles", len(c1.layout.entities))
layout2, p1 = added(layout, c1.layout, "pw_")
p1_cells = {c for k in p1 for c in cells(layout2, k)}
mcells = {c for k in work if layout2.entities[k].name not in ("steam-turbine", "solar-panel") for c in cells(layout2, k)}
# the roboports' grid by hand: a big pole beside each roboport and a chain of them from the island's own poles
def centre(k):
    c = cells(layout2, k); return (sum(x for x, y in c) / len(c) + .5, sum(y for x, y in c) / len(c) + .5)
used = {c for e in layout2.entities.values() for c in layout2.cells(cat, e)} | off
def spot(near, ok):
    """the free 2x2 (its origin cell) nearest the point `near` that ok() takes"""
    bx, by = int(near[0]), int(near[1])
    for r in range(0, 14):
        for x, y in sorted(((bx + i, by + j) for i in range(-r, r + 1) for j in range(-r, r + 1) if max(abs(i), abs(j)) == r),
                           key=lambda c: (c[0] - near[0]) ** 2 + (c[1] - near[1]) ** 2):
            four = {(x - 1, y - 1), (x, y - 1), (x - 1, y), (x, y)}
            if not four & used and ok(x, y, four): return (x, y), four
    raise SystemExit(f"no place for a big pole near {near}")
grid = [(centre(k), k, 9.0) for k in own_island]                     # (middle, key, wire reach)
bigs, wires = [], []
def dist(a, b): return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5
def stand(cell, four):
    k = f"+power/b{len(bigs)}"; bigs.append((k, cell)); used.update(four); return k
def link(p, key, reach, grid):
    """wire the pole at p into the grid, with big poles on the way where it is too far"""
    while True:
        q, qk, qr = min(grid, key=lambda g: dist(g[0], p) - g[2])
        lim = min(reach, qr) - .1
        if dist(p, q) <= lim: wires.append((qk, key)); return
        step = min(qr - .5, 29.0); d = dist(p, q)
        aim = (q[0] + (p[0] - q[0]) * step / d, q[1] + (p[1] - q[1]) * step / d)
        cell, four = spot(aim, lambda x, y, f: dist((x, y), q) <= min(qr, 32) - .1 and dist((x, y), p) < d - 2)
        k = stand(cell, four); wires.append((qk, k)); grid.append(((cell[0], cell[1]), k, 32.0))
def beside(k, grid):
    """a big pole touching roboport k, wired into the grid"""
    body = cells(layout2, k)
    cell, four = spot(centre(k), lambda x, y, f: bool(dilate(f, 1) & body))
    key = stand(cell, four); link((cell[0], cell[1]), key, 32.0, grid); grid.append(((cell[0], cell[1]), key, 32.0))
working = [(centre(k), k, 9.0) for k in p1 if layout2.entities[k].name == "medium-electric-pole"]
working += [(centre(k), k, 9.0) for k, e in layout2.entities.items() if e.name == "medium-electric-pole" and k not in own_island and k not in p1]
SEAM = (-118, 9)                       # where the tungsten layout's power meets the base's: one big pole, in both files
def seam_pole():
    four = {(SEAM[0] + i - 1, SEAM[1] + j - 1) for i in range(2) for j in range(2)}
    assert not four & used, ("the seam pole's place is taken", SEAM)
    used.update(four); bigs.append(("+power/seam", SEAM)); return "+power/seam"
if what == "base":
    for k in sorted(ports, key=lambda k: dist(centre(k), grid[0][0])): beside(k, grid)
    k = seam_pole(); link(SEAM, k, 32.0, list(working))
else:
    line = [(SEAM, seam_pole(), 32.0)]
    for k in sorted(ports, key=lambda k: dist(centre(k), SEAM)): beside(k, line)
    mine_poles = [(centre(k), k) for k, e in layout2.entities.items() if e.name == "medium-electric-pole" and e is not None]
    near = min(mine_poles, key=lambda m: min(dist(m[0], g[0]) for g in line))
    link(near[0], near[1], 9.0, line)
path = os.path.join(MOD, "vulc_merge.fkp"); write_layout(layout2, path)
lines = open(path).read().rstrip("\n").split("\n")
if "cover +power" not in lines: lines.insert(2, "cover +power")
lines += [f"e {k} big-electric-pole {c[0]},{c[1]}" for k, c in bigs] + [f"w 0 copper {a} {b}" for a, b in wires]
open(path, "w").write("\n".join(lines) + "\n")
final = read_layout(path)
say("island big poles", len(bigs))
for k in ports:
    near = [n for n, e in final.entities.items() if e.name == "medium-electric-pole" and n not in own_island and cells(final, n) & dilate(cells(final, k), 3)]
    if near: say("  roboport also under a working pole:", k, near[:3])
# the text as it is: written again by write_layout, poles within reach of each other would get wired across the two grids
__import__("shutil").copy(path, os.path.join(MOD, f"vulc_{what}.fkp"))
allc = {c for e in final.entities.values() for c in final.cells(cat, e)}
def spans(layout):
    """underground pairs of the layout that pass over lava"""
    at = {layout.xy(e): (k, e) for k, e in layout.entities.items() if "underground" in e.name or e.name == "pipe-to-ground"}
    bad = []
    step = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
    for (x, y), (k, e) in at.items():
        d = int(layout.dir(e) or 0)
        if e.name == "pipe-to-ground": dx, dy = step[(d + 8) % 16]     # the pipe goes under away from its mouth
        elif str(e.attr("ug") or "") == "in": dx, dy = step[d]
        else: continue
        for i in range(1, 11):
            o = at.get((x + dx * i, y + dy * i))
            if o and o[1].name == e.name:
                c = [(x + dx * j, y + dy * j) for j in range(1, i)]
                if set(c) & lava: bad.append((k, (x, y)))
                break
    return bad
say("undergrounds over lava:", len(spans(final)), spans(final)[:4])
off_k = sorted({k.split("/")[0] for k, e in final.entities.items() if set(final.cells(cat, e)) & off})
if off_k: print("  on kept ground:", off_k[:12])
say("pieces", len(final.entities), "on kept/hard ground:", len(allc & off), "rock cells robots must clear:", len(allc & rocks))
f = check_ground(final, g)
for x in f[:10]: print("  ground", x.where, x.msg[:250])
say("check_ground findings", len(f))
for x in check_power_budget(final): print("  budget", x.code, x.msg[:250])
for b in power_budget(final):
    print("  grid draw %.1f MW make %.1f MW" % (b.draw_w / 1e6, b.make_w / 1e6), dict((n, k) for n, k, w in b.consumers), dict((s[0], s[1]) for s in b.sources) if b.sources else "")
