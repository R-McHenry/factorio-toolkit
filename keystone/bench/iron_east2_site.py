"""The second eastern iron district as one piece to paste over phase one: the district, its trunk, the roboports that let
robots build them out from the standing ports, and the poles that power them from the main grid.
    python3.12 keystone/bench/iron_east2_site.py [first]   -> .game/mod/iron-east2-site[-first].fkp  (paste at @0,0 over whole2)
after iron_east2_make.py and trunk_iron2_make.py (and twin.py, for `first`: the yellow twin). Phase one is not changed: the
file holds, besides the new pieces, the standing poles and their wires (a paste gives a pole only the wires its file lists).
Also checks: no cell shared with phase one, the nuclear piece, the western copper or the ground kept, and no underground
belt that pairs otherwise when the layouts are laid together."""
import os, sys, time
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
MOD = os.path.join(ROOT, ".game", "mod")
TW = "-first" if sys.argv[1:] == ["first"] else ""
T = time.time()
def say(*a): print(f"[{time.time() - T:5.1f}]", *a, flush=True)
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
cat = Catalog.load()
grounds = [read_terrain(os.path.join(ROOT, "keystone", "fields", n + ".ground")) for n in ("middle", "east")]
hard = set().union(*(set(g.blocking()) | g.cliffs for g in grounds))
rocks = {c for g in grounds for v in g.rocks.values() for c in v}
ore = {c for g in grounds for v in g.resources.values() for c in v}
whole = read_layout(os.path.join(MOD, "whole2.fkp"))
def cells_of(l): return {c for e in l.entities.values() for c in l.cells(cat, e)}
taken = cells_of(whole)
others = cells_of(read_layout(os.path.join(MOD, "nuclear_new.fkp"))) | cells_of(read_layout(os.path.join(MOD, "copper-west-new.fkp")))
room = [(-60, -24, 70, 92), (64, -255, 128, 480), (164, -214, 232, -193), (162, -134, 208, -123), (172, -69, 310, -52),
        (235, -171, 370, -151), (181, -149, 195, -137), (80, -290, 84, -290)]
kept = set().union(*(box(*b) for b in room))

def rows(path, ren):
    es, ws = [], []
    for line in open(path).read().split("\n"):
        f = line.split(" ")
        if f[0] == "e": f[1] = ren(f[1]); es.append(" ".join(f))
        elif f[0] == "w": f[3], f[4] = ren(f[3]), ren(f[4]); ws.append(" ".join(f))
    return es, ws
def write(path, title, es, ws): open(path, "w").write("\n".join([f"fkp 3 {title}", "area box -480,-360,640,512"] + es + ws) + "\n")
def pre(p): return lambda k: p + "/" + k.replace("/", "_")
we, ww = rows(os.path.join(MOD, "whole2.fkp"), lambda k: k)
de, dw = rows(os.path.join(MOD, "copper-west.fkp"), pre("cuw"))
te, tw = rows(os.path.join(MOD, "trunk-west.fkp"), pre("cut"))
all_path = os.path.join(MOD, "copper-west-all.fkp")
write(all_path, "all", we + de + te, ww + dw + tw)
merged = read_layout(all_path)
new_keys = [l.split(" ")[1] for l in de + te]

we, ww = rows(os.path.join(MOD, "whole2.fkp"), lambda k: k)
de, dw = rows(os.path.join(MOD, f"iron-east2{TW}.fkp"), pre("ie2"))
te, tw = rows(os.path.join(MOD, f"trunk-iron2{TW}.fkp"), pre("ti2"))
all_path = os.path.join(MOD, f"iron-east2-all{TW}.fkp")
write(all_path, "all", we + de + te, ww + dw + tw)
merged = read_layout(all_path)
new_keys = [l.split(" ")[1] for l in de + te]

# -- roboports, a chain out from the port that stands at (192, 13): centres at most 50 apart, so the network is one; up the
# clean ground west of the core, east along the north of the trunks, then down to the district.
CHAIN = [(150, -30), (140, -80), (132, -128), (131, -176), (131, -224), (130, -270), (178, -282), (226, -282), (274, -282),
         (322, -270), (336, -225), (372, -198), (420, -196), (452, -232), (498, -242), (545, -241),
         (150, -205), (196, -184), (244, -196), (290, -196), (324, -184)]    # the last four: along the coal belt
new_cells = {c for k in new_keys for c in merged.cells(cat, merged.entities[k])}
off = frozenset(hard | rocks | ore | taken | others | new_cells | kept - box(129, -480, 128, 0))
rce, rcw, got = [], [], [(192, 13)]
used = set()
for i, (wx, wy) in enumerate(CHAIN):
    spots = sorted(((x, y) for x in range(wx - 24, wx + 25) for y in range(wy - 24, wy + 25)),
                   key=lambda s: (s[0] - wx) ** 2 + (s[1] - wy) ** 2)
    x, y = next(s for s in spots if not box(s[0] - 2, s[1] - 2, s[0] + 1, s[1] + 1) & (off | used)
                and min(max(abs(s[0] - a), abs(s[1] - b)) for a, b in got) <= 50)
    used |= box(x - 2, y - 2, x + 1, y + 1)
    got.append((x, y))
    rce.append(f"e cur/port{i} roboport {x},{y}")
say("roboports", len(rce), got[1:])
def flat(layout, p):
    es = [f"e {p}/{k.replace('/', '_')} {e.name} {layout.xy(e)[0]},{layout.xy(e)[1]}" for k, e in layout.entities.items()]
    f = lambda k: k if k in merged.entities else p + "/" + k.replace("/", "_")
    return es, [f"w 0 copper {f(w.a)} {f(w.b)}" for w in layout.wires if w.colour == "copper"]
write(all_path, "all", we + de + te + rce, ww + dw + tw + rcw)
merged = read_layout(all_path)
rkeys = [l.split(" ")[1] for l in rce]
off = off | used

# -- the pole line and the ports' power. Phase one's main grid is the one of the core's pole at (163,-192).
par = {k: k for k, e in whole.entities.items() if e.name.endswith("electric-pole")}
def top(k):
    while par[k] != k: par[k] = par[par[k]]; k = par[k]
    return k
for w in whole.wires:
    if w.colour == "copper": par[top(w.a)] = top(w.b)
core = top(next(k for k in par if (163, -192) in whole.cells(cat, whole.entities[k])))
main = [k for k in par if top(k) == core]
own = [k for k in new_keys if merged.entities[k].name.endswith("electric-pole")]
pc = place_poles(merged, targets=[k for k in new_keys if k.startswith("ie2/")] + rkeys, pole=["big-electric-pole", "medium-electric-pole"],
                 standing=main + own, keep_off=off)
for x in pc.findings[:20]: print("  pole", x.code, x.msg[:300])
say("new poles", dict(Counter(e.name for e in pc.layout.entities.values())))
pe, pw = flat(pc.layout, "cup")
# grids that still stand apart are joined: the shortest wire in reach between them, else a chain of big poles
reach = {"small-electric-pole": 7.5, "medium-electric-pole": 9, "big-electric-pole": 32}
def middle(line):
    f = line.split(" "); x, y = map(int, f[3].split(",")); h = 1 if f[2] == "big-electric-pole" else .5
    return (x + h, y + h, reach[f[2]])
at = {l.split(" ")[1]: middle(l) for l in we + de + rce + pe if l.split(" ")[2].endswith("electric-pole")}
par = {k: k for k in at}
for w in ww + dw + rcw + pw:
    f = w.split(" ")
    if f[2] == "copper": par[top(f[3])] = top(f[4])
mine = [k for k in at if k.split("/")[0] in ("ie2", "cur", "cup")]
joined, chain = [], []
def near(a_keys, b_keys):
    return min(((at[p][0] - at[q][0]) ** 2 + (at[p][1] - at[q][1]) ** 2, p, q) for p in a_keys for q in b_keys)
while any(top(k) != top(main[0]) for k in mine):
    a_keys = [k for k in at if top(k) == top(main[0])]
    b_keys = [k for k in mine if top(k) != top(main[0])]
    d2, p, q = near(a_keys, b_keys)
    r = min(at[p][2], at[q][2])
    if d2 <= r * r:
        joined.append(f"w 0 copper {p} {q}"); par[top(p)] = top(q); continue
    # a big pole 30 from p toward q, on the nearest free 2x2
    (px, py, _), (qx, qy, _) = at[p], at[q]
    n = ((qx - px) ** 2 + (qy - py) ** 2) ** .5
    for step in (30, 27, 24, 21, 18, 14, 10, 8):
        cx, cy = px + (qx - px) / n * min(step, n), py + (qy - py) / n * min(step, n)
        spots = [(int(cx) + i, int(cy) + j) for i in range(-6, 7) for j in range(-6, 7)]
        spots = [(x, y) for x, y in spots if not box(x, y, x + 1, y + 1) & off and (x + 1 - px) ** 2 + (y + 1 - py) ** 2 <= r * r
                 and (x + 1 - qx) ** 2 + (y + 1 - qy) ** 2 < n * n - 25]
        if spots: break
    else:
        print("NO SPOT for the line at", (px, py), "toward", (qx, qy)); break
    x, y = min(spots, key=lambda s: (s[0] + 1 - qx) ** 2 + (s[1] + 1 - qy) ** 2)
    k = f"cul/pole{len(chain)}"
    chain.append(f"e {k} big-electric-pole {x},{y}")
    off = off | box(x, y, x + 1, y + 1)
    at[k] = (x + 1, y + 1, 32); par[k] = k
    joined.append(f"w 0 copper {p} {k}"); par[top(p)] = top(k)
say("line:", len(chain), "big poles,", len(joined), "wires more")
piece_e, piece_w = de + te + rce + pe + chain, dw + tw + rcw + pw + joined
new = {l.split(" ")[1] for l in piece_e}
# a pasted pole gets exactly the wires its file lists (a paste with only the new wires cut one of the standing line's): the
# file holds every standing pole with every wire between two of them
stand = [l for l in we if l.split(" ")[2].endswith("electric-pole")]
stand_keys = {l.split(" ")[1] for l in stand}
site = os.path.join(MOD, f"iron-east2-site{TW}.fkp")
write(site, "iron_east2", piece_e + stand, piece_w + [w for w in ww if set(w.split(" ")[3:5]) <= stand_keys])
write(all_path, "all", we + piece_e, ww + piece_w)

# -- checks
allw = read_layout(all_path)
pos = Counter(p for e in allw.entities.values() for p in allw.cells(cat, e))
say("all:", len(allw.entities), "cells taken twice:", [p for p, n in pos.items() if n > 1][:8] or "none")
mine_path = os.path.join(MOD, f"iron-east2-new{TW}.fkp")
write(mine_path, "new", piece_e, [w for w in piece_w if set(w.split(" ")[3:5]) <= new])
piece = read_layout(mine_path)
found = [f for g in grounds for f in check_ground(piece, g)]
for f in found[:10]: print("  ground", f.where, f.msg[:250])
say("ground findings", len(found))
pc_ = [(k, p) for k, e in piece.entities.items() for p in piece.cells(cat, e)]
say("on water/cliff:", [c for c in pc_ if c[1] in hard][:5] or "none")
say("on rock, not the mine's:", [c for c in pc_ if c[1] in rocks and not c[0].startswith("ie2/")][:5] or "none")
say("on phase one, nuclear, western copper or kept ground:", [c for c in pc_ if c[1] in taken | others | kept][:5] or "none")
def ugs(*paths):
    out = {}
    for p in paths:
        for l in open(p).read().split("\n"):
            f = l.split(" ")
            if f[0] == "e" and "underground" in f[2] or f[0] == "e" and f[2] == "pipe-to-ground":
                x, y = map(int, f[3].split(","))
                d = {"N": 0, "E": 4, "S": 8, "W": 12}.get(next((t for t in f[4:] if t in "NESW"), "N"))
                out[x, y] = (f[2], d, next((t[3:] for t in f[4:] if t.startswith("ug=")), None))
    return out
STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
def pairs(cells):
    got = {}
    for (x, y), (n, d, u) in cells.items():
        if u == "in":
            dx, dy = STEP[d]
            for j in range(1, {"underground-belt": 5, "fast-underground-belt": 7, "express-underground-belt": 9}[n] + 1):
                o = cells.get((x + dx * j, y + dy * j))
                if o and o[0] == n and o[1] % 8 == d % 8: got[x, y] = (x + dx * j, y + dy * j); break
    return got
base = [os.path.join(MOD, n + ".fkp") for n in ("whole2", "nuclear_new", "copper-west-new")]
alone = {**pairs(ugs(*base)), **pairs(ugs(mine_path))}; both = pairs(ugs(*base, mine_path))
bad = {k: (alone.get(k), both.get(k)) for k in set(alone) | set(both) if alone.get(k) != both.get(k)}
say("underground belts that pair otherwise laid together:", len(bad), list(bad.items())[:5])
for b in power_budget(allw):
    if any(n == "roboport" for n, k, w in b.consumers):
        say("grid", b.grid, "draw %.1f MW make %.1f MW" % (b.draw_w / 1e6, b.make_w / 1e6))
far = [p for _, p in pc_ if not any(max(abs(p[0] - x), abs(p[1] - y)) <= 55 for x, y in got)]
say("new cells out of every port's building area:", len(far), far[:5])
x = [p for _, p in pc_]
say("piece:", len(piece.entities), "x", min(a for a, b in x), max(a for a, b in x), "y", min(b for a, b in x), max(b for a, b in x))
say("drawn:", dict(Counter(e.name for e in piece.entities.values())))
