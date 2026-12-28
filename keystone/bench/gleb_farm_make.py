"""Compile the Gleba farms on their ground: python3.12 keystone/bench/gleb_farm_make.py [2] -> .game/mod/gleb-farm.fkp
(2: the grown form, two towers of each fruit)"""
import heapq, math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
G = read_terrain(os.path.join(ROOT, "keystone", "fields", "gleb_base.ground"))
off = set(G.blocking()) | set(G.cliffs)
for v in G.resources.values(): off |= set(v)
off |= {(x, y) for x in range(8, 84) for y in range(-12, 34)}           # the two chain segments
off |= {(x, y) for x in range(-48, 3) for y in range(0, 46)}           # the yard's ground, west of the chain (a strip for the farm's belts)
off -= {(7, -12), (7, -3), (7, -10)}
off |= {(7, y) for y in range(3, 12)}                                      # the chain's pack and water ports
def ford(a, b):
    """The wet cells of the driest way from a to b (four-neighbours), widened by one: landfill goes there (stone lies by)."""
    wet, hard = set(G.blocking()), off - set(G.blocking())
    best = {a: 0}; q = [(0, a)]; prev = {}
    while q:
        w, c = heapq.heappop(q)
        if c == b: break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + dx, c[1] + dy)
            if not (-319 <= n[0] <= 318 and -319 <= n[1] <= 318) or n in hard: continue
            nw = w + (30 if n in wet else 1)
            if nw < best.get(n, 1e9): best[n] = nw; prev[n] = c; heapq.heappush(q, (nw, n))
    p = [b]
    while p[-1] != a: p.append(prev[p[-1]])
    return {(x + i, y + j) for x, y in p if (x, y) in wet for i in (-1, 0, 1) for j in (-1, 0, 1)} & wet
fords = ford((25, -207), (7, -10)) | ford((6, -7), (25, -206))
off -= fords | ({(x, y) for x in range(12, 21) for y in range(-208, -203)} & set(G.blocking()))
d = elaborate(os.path.join(ROOT, "keystone", "fields", "gleb_farm2.fk" if "2" in sys.argv[1:] else "gleb_farm.fk")); t = asks(d)
opts = Options(keep_off=frozenset(off), effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))
r = route(d, standing_layout(d), t, options=opts)
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print("   ERR", x.code, x.where, x.msg[:250])
w = place_wires(d, r.layout, keep_off=off)
cover = place_poles(w.layout, pole="medium-electric-pole", keep_off=off)
for f in cover.findings: print("   pole:", f.code, f.msg[:200])
lay = merge(w.layout, cover.layout)
for f in check_ground(lay, G): print("   ground:", f.where, f.msg[:150])
# power: a line of medium poles from each farm's pole to the chain's grid (the west end of its row of poles at 13,-8)
cat = Catalog.load()
occ = {c for e in lay.entities.values() for c in lay.cells(cat, e)} | {(x, y) for x in range(8, 84) for y in range(-12, 34)}
wet = set(G.blocking())
def line(a, b):
    """Pole cells from a to b, each within 8.5 of the last, on free dry ground, by breadth first over jumps."""
    jumps = sorted([(dx, dy) for dx in range(-8, 9) for dy in range(-8, 9) if 6 <= math.hypot(dx, dy) <= 8.5], key=lambda j: -math.hypot(*j))
    prev = {a: None}; frontier = [a]
    while frontier:
        nxt = []
        for c in frontier:
            for dx, dy in jumps:
                n = (c[0] + dx, c[1] + dy)
                if n in prev or n in occ or n in wet or n in G.cliffs or not (-319 <= n[0] <= 318 and -319 <= n[1] <= 318): continue
                prev[n] = c
                if math.dist(n, b) <= 8.5:
                    out = [n]
                    while prev[out[-1]]: out.append(prev[out[-1]])
                    return out[::-1][1:]
                nxt.append(n)
        frontier = sorted(nxt, key=lambda c: math.dist(c, b))[:400]
    raise SystemExit(f"no way for poles {a} {b}")
poles = [(k, e) for k, e in lay.entities.items() if e.name == "medium-electric-pole"]
extra, n = [], 0
for ya in (True, False):
    start = min(((k, e, next(iter(lay.cells(cat, e)))) for k, e in poles if (next(iter(lay.cells(cat, e)))[1] > 0) == ya), key=lambda p: abs(p[2][1]))
    keys = [start[0]]
    at = start[2]
    for c in line(at, (13, -8)):
        n += 1; k = f"+line/{n}"; extra.append(f"e {k} medium-electric-pole {c[0]},{c[1]}"); occ.add(c); keys.append(k)
    extra += [f"w 0 copper {a} {b}" for a, b in zip(keys, keys[1:])]
# guard posts: one by each farm's tower and one north of the chain, on ground that is no soil, each on the pole lines
soil = set(); 
for l in open(os.path.join(ROOT, "keystone", "fields", "gleb_soil.txt")):
    x, y = l.split(); soil.add((int(x), int(y)))
post = [l.split() for l in open(os.path.join(ROOT, "keystone", "blocks", "ents", "gleb_post.ent")).read().split("\n") if l and l[0] != "#"]
def cells_of(name, x, y): 
    w, h = cat.size(name)
    return {(x + i, y + j) for i in range(-(w // 2), w - w // 2) for j in range(-(h // 2), h - h // 2)}
def place(near):
    best = None
    for X in range(near[0] - 50, near[0] + 34):
        for Y in range(near[1] - 40, near[1] + 30):
            area = {(X + i, Y + j) for i in range(-1, 18) for j in range(-1, 7)}
            if area & (occ | soil | wet | G.cliffs) or area & off_hard: continue
            d = math.dist((X + 6, Y + 2), near)
            if best is None or d < best[0]: best = (d, X, Y)
    return best[1], best[2]
off_hard = set()
for v in G.resources.values(): off_hard |= set(v)
towers_at = [min(lay.cells(cat, e)) for e in lay.entities.values() if e.name == "agricultural-tower"]
posts = [(t[0] + 1, t[1] + 1) for t in towers_at] + [(30, -16)]
keys_of = {}
for k, at in enumerate(posts):
    X, Y = place(at); mine = []
    for i, w in enumerate(post):
        x, y = map(int, w[1].split(",")); key = f"+post/{k}/{i}"
        extra.append(f"e {key} {w[0]} {X + x},{Y + y}" + (" " + w[2] if len(w) > 2 else "")); occ |= cells_of(w[0], X + x, Y + y)
        if w[0] == "medium-electric-pole": mine.append((key, (X + x, Y + y)))
    extra += [f"w 0 copper {a_[0]} {b_[0]}" for a_, b_ in zip(mine, mine[1:])]
    print("post", k, "at", X, Y, "for", at, "dist", round(math.dist((X + 6, Y + 2), at)))
    if at != (30, -16):
        start = min((p for p in poles), key=lambda p: math.dist(next(iter(lay.cells(cat, p[1]))), at))
        a = next(iter(lay.cells(cat, start[1])))
        way = line(a, mine[0][1]) if math.dist(a, mine[0][1]) > 8.5 else []
        keys = [start[0]]
        for c in way:
            n += 1; extra.append(f"e +line/{n} medium-electric-pole {c[0]},{c[1]}"); occ.add(c); keys.append(f"+line/{n}")
        keys.append(mine[0][0]); extra += [f"w 0 copper {a_} {b_}" for a_, b_ in zip(keys, keys[1:])]
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
out = os.path.join(ROOT, ".game", "mod", "gleb-farm2.fkp" if "2" in sys.argv[1:] else "gleb-farm.fkp")
write_layout(lay, out)
text = open(out).read().rstrip("\n").split("\n")
open(out, "w").write("\n".join(text + extra) + "\n")
lay = read_layout(out)
import collections
names = collections.Counter(e.name for e in lay.entities.values())
wet = set(G.blocking())
cat = Catalog.load()
fill = sum(c in wet for e in lay.entities.values() for c in lay.cells(cat, e))
print("landfill under pieces:", fill)
print("complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces", dict(names))
