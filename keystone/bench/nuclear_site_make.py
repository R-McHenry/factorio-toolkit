"""The second power supply on the real ground: python3.12 keystone/bench/nuclear_site_make.py
-> .game/mod/nuclear_site.fkp (the piece: paste at @0,0 over phase one) and .game/mod/nuclear_all.fkp (phase one and the piece).
Phase one is .game/mod/whole2.fkp and is not changed: the router keeps off its cells, off the cells beside its pipes (a pipe
of ours there would join its fluid) and off the gaps of its underground pipes; its main grid's poles and roboports stand."""
import os, sys, time
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
from fk.api import *
import core_gen as G
force(research="logistics")
MOD = os.path.join(ROOT, ".game", "mod")
T = time.time()
def say(*a): print(f"[{time.time() - T:5.1f}]", *a, flush=True)
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
cat = Catalog.load()
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "nuclear.ground"))
ground = set(g.blocking()) | g.cliffs | {c for v in g.rocks.values() for c in v}
whole = read_layout(os.path.join(MOD, "whole2.fkp"))
taken = {c: k for k, e in whole.entities.items() for c in whole.cells(cat, e)}
FLUID = ("pipe", "pipe-to-ground", "pump", "offshore-pump", "storage-tank", "boiler", "steam-engine", "chemical-plant",
         "oil-refinery", "assembling-machine-2", "pumpjack")
ACID_TAP = (171, -44)
beside = {(x + dx, y + dy) for (x, y), k in taken.items() if whole.entities[k].name in FLUID
          for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - set(taken) - {ACID_TAP}
# the span between the two ends of each standing underground pipe: an end of ours inside it would take over the pairing
ug = {(whole.xy(e)): int(whole.dir(e) or 0) for e in whole.entities.values() if e.name == "pipe-to-ground"}
spans = set()
for (x, y), d in ug.items():
    dx, dy = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}[int(d)]
    for k in range(1, 11):
        if (x - dx * k, y - dy * k) in ug and int(ug[(x - dx * k, y - dy * k)]) == (int(d) + 8) % 16:
            spans |= {(x - dx * j, y - dy * j) for j in range(1, k)}; break
# the ground kept: the second cluster, the core's growth, the bus's way on, the power plant's second row
kept = box(231, -36, 277, 56) | set().union(*(box(*v) for v in G.ROOM.values())) | box(66, -255, 128, 480) | box(189, -207, 260, -192)
off = frozenset(ground | set(taken) | beside | spans | kept)

d = elaborate(os.path.join(ROOT, "keystone", "fields", "nuclear_site.fk")); t = asks(d)
say("elaborated", len(d.findings), "findings")
start = standing_layout(d)
for k, e in start.entities.items():
    both = set(start.cells(cat, e)) & off
    if both: say("  a piece stands on kept ground:", k, e.name, sorted(both)[:3], {taken.get(c) for c in both})
opts = Options(keep_off=off, effort=Scoped(default=Effort(lanes=True, ground=True, tier="transport-belt", inserters=("inserter", "fast-inserter"))))
r = route(d, start, t, options=opts)
say("routed")
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if x.code != "unmated": print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:400])
say("verdict", "complete" if j.verdict.complete else j.verdict)
w = place_wires(d, r.layout, keep_off=off)
for x in w.findings: print("  wire", x.code, x.msg[:300])
mine = w.layout

# -- the covers: poles and roboports, joined to what stands
write_layout(mine, os.path.join(MOD, "nuclear_routed.fkp"))      # write_layout wires the designs' own poles
mine = read_layout(os.path.join(MOD, "nuclear_routed.fkp"))
def find(layout, seed):                       # the copper grid of one pole
    par = {k: k for k, e in layout.entities.items() if e.name.endswith("electric-pole")}
    def top(k):
        while par[k] != k: par[k] = par[par[k]]; k = par[k]
        return k
    for w in layout.wires:
        if w.colour == "copper": par[top(w.a)] = top(w.b)
    return par, top
_, top = find(whole, None)
def pole_at(layout, c): return next(k for k, e in layout.entities.items() if e.name.endswith("electric-pole") and c in layout.cells(cat, e))
core = top(pole_at(whole, (163, -192)))
main = [k for k, e in whole.entities.items() if e.name.endswith("electric-pole") and top(k) == core]
ports = [k for k, e in whole.entities.items() if e.name == "roboport"]
say("phase one: main grid poles", len(main), "roboports", len(ports))

island_p = {k for k, e in mine.entities.items() if e.name == "medium-electric-pole" and e.attr("power") == "island"}
def supplied(layout, poles):
    s = set()
    for k in poles:
        e = layout.entities[k]; cells = layout.cells(cat, e); x, y = min(cells)
        r = {"small-electric-pole": 2, "medium-electric-pole": 3, "big-electric-pole": 1}[e.name]
        w = 2 if e.name == "big-electric-pole" else 1
        s |= box(x - r, y - r, x + r + w - 1, y + r + w - 1)
    return s
island_area = supplied(mine, island_p)
island_m = {k for k, e in mine.entities.items() if e.name in ("fast-inserter", "long-handed-inserter", "decider-combinator", "solar-panel", "accumulator")
            and set(mine.cells(cat, e)) & island_area}
say("the reactors' own grid:", len(island_p), "poles", dict(Counter(mine.entities[k].name for k in island_m)))
island_cells = {c for k in island_p | island_m for c in mine.cells(cat, mine.entities[k])}
guard = {(x + dx, y + dy) for k in island_m for x, y in mine.cells(cat, mine.entities[k]) for dx in range(-4, 5) for dy in range(-4, 5)}

# one flat layout of both, from their rows: a key of ours gets "nuc__" in front and no "/" (which would name an instance)
# (one "/" must stay: the toolkit reads ".in" and ".out" off a wire's end only where the key has one)
def nk(k): return "nuc/" + k.replace("/", "_")
def rows(path, ren):
    es, ws = [], []
    for line in open(path).read().split("\n"):
        f = line.split(" ")
        if f[0] == "e": f[1] = ren(f[1]); es.append(" ".join(f))
        elif f[0] == "w": f[3], f[4] = ren(f[3]), ren(f[4]); ws.append(" ".join(f))
    return es, ws
def write(path, title, es, ws): open(path, "w").write("\n".join([f"fkp 3 {title}", "area box -64,-512,640,512"] + es + ws) + "\n")
we, ww = rows(os.path.join(MOD, "whole2.fkp"), lambda k: k)
me, mw = rows(os.path.join(MOD, "nuclear_routed.fkp"), nk)
write(os.path.join(MOD, "nuclear_all.fkp"), "all", we + me, ww + mw)
merged = read_layout(os.path.join(MOD, "nuclear_all.fkp"))
mine_map = {nk(k): k for k in mine.entities}
mk = list(mine_map)
island_p = {nk(k) for k in island_p}; island_m = {nk(k) for k in island_m}
say("merged", len(merged.entities), "new", len(mk))
coff = frozenset(ground | set(taken) | {c for e in mine.entities.values() for c in mine.cells(cat, e)} | kept)
new_ids = {k: k for k in mk}
covers = []
rc = place_roboports(merged, "construction", targets=[k for k in mk if k not in island_p], standing=ports, keep_off=coff)
for x in rc.findings[:20]: print("  robots", x.code, x.msg[:250])
say("roboports", len(rc.layout.entities))
def flat(layout, pre):
    """the rows of a cover, keys flattened"""
    es = [f"e {pre}{k.replace('/', '_')} {e.name} {layout.xy(e)[0]},{layout.xy(e)[1]}" for k, e in layout.entities.items()]
    f = lambda k: k if k in merged.entities else pre + k.replace("/", "_")
    ws = [f"w 0 copper {f(w.a)} {f(w.b)}" for w in layout.wires if w.colour == "copper"]
    return es, ws
rce, rcw = flat(rc.layout, "nucr__")
write(os.path.join(MOD, "nuclear_all.fkp"), "all", we + me + rce, ww + mw + rcw)
merged = read_layout(os.path.join(MOD, "nuclear_all.fkp"))
rkeys = [l.split(" ")[1] for l in rce]
coff = coff | {c for e in rc.layout.entities.values() for c in rc.layout.cells(cat, e)} | guard
own_poles = [k for k in mk if merged.entities[k].name.endswith("electric-pole") and k not in island_p]
targets = [k for k in mk if k not in island_p | island_m] + rkeys
c = place_poles(merged, targets=targets, pole=["medium-electric-pole", "big-electric-pole"], standing=main + own_poles, keep_off=coff)
for x in c.findings[:30]: print("  pole", x.code, x.msg[:300])
say("new poles", dict(Counter(e.name for e in c.layout.entities.values())))
pe, pw = flat(c.layout, "nucp__")
# grids that stand apart by wire are joined here: a wire at the closest pair of poles in reach
reach_w = {"small-electric-pole": 7.5, "medium-electric-pole": 9, "big-electric-pole": 32}
def middle(line):
    f = line.split(" "); x, y = map(int, f[3].split(",")); h = 1 if f[2] == "big-electric-pole" else .5
    return (x + h, y + h, reach_w[f[2]])
island_new = {l.split(" ")[1] for l in me if l.split(" ")[1] in island_p}
at = {l.split(" ")[1]: middle(l) for l in we + me + rce + pe if l.split(" ")[2].endswith("electric-pole")}
par = {k: k for k in at}
def top(k):
    while par[k] != k: par[k] = par[par[k]]; k = par[k]
    return k
for w in ww + mw + rcw + pw:
    f = w.split(" ")
    if f[2] == "copper": par[top(f[3])] = top(f[4])
mainroot = main[0]
mineroots = {top(k) for k in at if k.startswith("nuc") and k not in island_p}
joined = []
while any(top(k) != top(mainroot) for k in mineroots):
    other = {top(k) for k in mineroots} - {top(mainroot)}
    a_keys = [k for k in at if top(k) == top(mainroot)]
    b_keys = [k for k in at if top(k) in other]
    best = min((((at[p][0] - at[q][0]) ** 2 + (at[p][1] - at[q][1]) ** 2, p, q) for p in a_keys for q in b_keys
                if (at[p][0] - at[q][0]) ** 2 + (at[p][1] - at[q][1]) ** 2 <= min(at[p][2], at[q][2]) ** 2), default=None)
    if best is None: print("NOT JOINED", [(top(k), at[k]) for k in other][:6]); break
    d2, p, q = best; joined.append(f"w 0 copper {p} {q}"); par[top(p)] = top(q)
say("grids joined by", len(joined), "more wires")
piece_e, piece_w = me + rce + pe, mw + rcw + pw + joined
# the file pasted over phase one holds, besides the new pieces, the standing poles the new wires end on (where they stand:
# pasted over, nothing is built there, and the wire is made)
new = {l.split(" ")[1] for l in piece_e}
ends = {k for w in piece_w for k in w.split(" ")[3:5]} - new
write(os.path.join(MOD, "nuclear_site.fkp"), "nuclear", piece_e + [l for l in we if l.split(" ")[1] in ends], piece_w)
write(os.path.join(MOD, "nuclear_all.fkp"), "all", we + piece_e, ww + piece_w)
allw = read_layout(os.path.join(MOD, "nuclear_all.fkp"))
keys = {l.split(" ")[1] for l in piece_e}
say("piece", len(keys), "wires to standing poles", sum((w.split(" ")[3] in keys) != (w.split(" ")[4] in keys) for w in piece_w))
pos = Counter(p for e in allw.entities.values() for p in allw.cells(cat, e))
say("all:", len(allw.entities), "cells taken twice:", [p for p, n in pos.items() if n > 1][:8] or "none")
write(os.path.join(MOD, "nuclear_new.fkp"), "new", piece_e, [w for w in piece_w if set(w.split(" ")[3:5]) <= new])
piece = read_layout(os.path.join(MOD, "nuclear_new.fkp"))
for f in check_ground(piece, g)[:10]: print("  ground", f.where, f.msg[:250])
say("ground findings", len(check_ground(piece, g)))
hit = [(k, p) for k, e in piece.entities.items() for p in piece.cells(cat, e) if p in ground]
say("on water/cliff/rock:", hit[:5] or "none")
say("on kept ground:", [(k, p) for k, e in piece.entities.items() for p in piece.cells(cat, e) if p in kept][:5] or "none")
for b in check_power_budget(allw): print("  budget", b.code, b.msg[:200])
for b in power_budget(allw):
    print("  grid", b.grid, "draw %.1f MW make %.1f MW" % (b.draw_w / 1e6, b.make_w / 1e6), dict((n, k) for n, k, w in b.consumers))
say("done")
