"""The Fulgora base on its real ground: python3.12 keystone/bench/fulg_site_make.py [join|all] -> .game/mod/fulg_base.fkp
(paste at @0,0 on fulgora). Compile the blocks first: fulg_make.py scrap 2, packs 1, maker 1, accu 1, fuel 1, yard 2,
export 1..3, mine 1..3, rodpower 1 (bench/fulg_site_blocks.sh). `join` routes fields/fulg_base.fk only and keeps it."""
import os, sys, time, math, dataclasses
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
MOD = os.path.join(ROOT, ".game", "mod"); T0 = time.time()
def say(*a): print(f"[{time.time() - T0:6.1f}]", *a, flush=True)
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
BLOCKS = [("s", "fulg-scrap-2", -404, 13), ("k", "fulg-packs-seg", -418, -44), ("m", "fulg-maker-1", -273, -56), ("a", "fulg-accu-1", -422, -58),
          ("f", "fulg-fuel-1", -329, 95), ("y", "fulg-yard-2", -365, 86), ("xu", "fulg-export-1", -382, 89), ("xl", "fulg-export-2", -382, 94),
          ("xp", "fulg-export-3", -382, 84), ("oa", "fulg-mine-3", -402, 79), ("ob", "fulg-mine-3", -437, -39), ("oc", "fulg-mine-2", -433, 10), ("res", "fulg-reserve-1", -431, 27),
          ("g", "fulg-gate-1", 0, 0), ("od", "fulg-mine-3", -211, 127), ("sp", "fulg-split-1", -424, 56), ("ra", "fulg-reserve-1", -416, 70), ("r2", "fulg-reserve-1", -431, 40)]
SEGS = [(-259, -9), (-255, 9), (-241, -17), (-223, -17), (-223, -35), (-205, -17), (-250, 27), (-250, 45), (-223, -53), (-205, -35), (-187, -17), (-259, -77),
        (-241, -77), (-223, -71), (-205, -53), (-187, -35), (-169, -17), (-241, -95), (-223, -89), (-205, -71), (-187, -53), (-169, -35), (-151, -17), (-241, -113)]
BLOCKS += [(f"r{i}", "fulg-rodpower-1", x, y) for i, (x, y) in enumerate(SEGS)]
KEPT = {"sorter, second half": box(-332, 13, -261, 76), "packs, second": box(-332, -178, -289, -136)}
for i, (x, y) in enumerate([(-204, -237), (-186, -237), (-270, 82), (-288, 82), (-205, -89), (-187, -71), (-169, -53), (-151, -35), (-144, -237), (-225, 91), (-288, 100), (-187, -89),
                            (-169, -71), (-151, -53), (-168, -234), (-207, 91), (-225, 109), (-259, -132), (-259, -150), (-277, -132), (-241, -150), (-151, -71), (-171, 73), (-189, 91)]):
    KEPT[f"power {i}"] = box(x, y, x + 17, y + 17)
cat = Catalog.load()
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "fulg_base.ground"))
hard = set((c[0], c[1]) for c in g.blocking()) | set((c[0], c[1]) for c in g.cliffs)
kept = set().union(*KEPT.values())

# -- the gate on the scrap (fields/fulg_base_gate.fk), compiled here: its wires are laid by the toolkit
if "reuse" not in sys.argv[1:]:
    gd = elaborate(os.path.join(ROOT, "keystone", "fields", "fulg_base_gate.fk"))
    gr = route(gd, standing_layout(gd), asks(gd))
    write_layout(place_wires(gd, gr.layout).layout, os.path.join(MOD, "fulg-gate-1.fkp"))

# -- the blocks as compiled, moved to their places
ents, wires, cells = {}, [], {}
def stand(prefix, name, dx, dy):
    lay = read_layout(os.path.join(MOD, name + ".fkp"))
    text = open(os.path.join(MOD, name + ".fkp")).read().split("\n")
    ren = {}
    for line in text:
        if line.startswith("e "):
            f = line.split(" ")
            k = f[1]
            own = f"+power/{prefix}_{k.split('/', 1)[1]}" if k.startswith("+power/") else f"{prefix}/{k.replace('+', 'p').replace('~', 't')}"
            x, y = map(int, f[3].split(","))
            ren[k] = own
            ents[own] = " ".join(["e", own, f[2], f"{x + dx},{y + dy}"] + [a for a in f[4:] if not a.startswith("net=")])
            cells[own] = {(cx + dx, cy + dy) for cx, cy in (c[:2] for c in lay.cells(cat, lay.entities[k]))}
    for line in text:
        if line.startswith("w "):
            f = line.split(" ")
            wires.append(("w", f[1], f[2], ren[f[3].split(".")[0]] + f[3][len(f[3].split(".")[0]):], ren[f[4].split(".")[0]] + f[4][len(f[4].split(".")[0]):]))
boxes = set()
BLOCKS_AT = {p_: dx for p_, name, dx, dy in BLOCKS}
for prefix, name, dx, dy in BLOCKS:
    before = set(cells)
    stand(prefix, name, dx, dy)
    mine = set().union(*(cells[k] for k in set(cells) - before))
    if name.startswith("fulg-mine") or prefix == "g": boxes |= mine
    else:
        xs, ys = [c[0] for c in mine], [c[1] for c in mine]
        boxes |= box(min(xs), min(ys), max(xs), max(ys))
    over = [k for k in set(cells) - before if cells[k] & hard]
    if over: say("  ON HARD GROUND:", prefix, name, len(over), "pieces, e.g.", [(ents[k].split()[2:4]) for k in over[:3]])
occupied = set().union(*cells.values())
# -- yellow where yellow carries what flows (same cells; undergrounds of the blocks keep their length, so stay fast): the
# sorter's lanes (6 a second at most on a lane at two segments), the export stations and the yard (under 3), and the far end
# of a mine strip (10). The blocks routed by the toolkit are yellow already; the joins are bench/twin.py's (below).
def yellow(prefix, when):
    for k in ents:
        if k.startswith((prefix + "/", "+power/" + prefix + "_")):
            f = ents[k].split(" ")
            if f[2] in ("fast-transport-belt", "fast-splitter") and when(*map(int, f[3].split(","))):
                f[2] = f[2][5:]; ents[k] = " ".join(f)
yellow("s", lambda x, y: y - 13 >= 33)
for p_ in ("xu", "xl", "xp", "y"): yellow(p_, lambda x, y: True)
yellow("oa", lambda x, y: x - BLOCKS_AT["oa"] >= 12); yellow("ob", lambda x, y: x - BLOCKS_AT["ob"] >= 12)
yellow("od", lambda x, y: x - BLOCKS_AT["od"] >= 12); yellow("oc", lambda x, y: x - BLOCKS_AT["oc"] >= 6)
say("blocks stand:", len(ents), "pieces")

# -- the joins
src = os.path.join(ROOT, "keystone", "fields", "fulg_base.fk")
JOIN = os.path.join(MOD, "fulg_join.fkp")
d = elaborate(src); t = asks(d)
portcells = set()
import re
for m in re.finditer(r"@\((-?\d+), (-?\d+), [nesw]\)", open(src).read()): portcells.add((int(m.group(1)), int(m.group(2))))
PIPE = os.path.join(MOD, "fulg_pipe.fkp")
if "reuse" not in sys.argv[1:]:
    import re
    joinports = [(int(m.group(1)), int(m.group(2))) for m in re.finditer(r"@\((-?\d+), (-?\d+), [nesw]\)", open(os.path.join(ROOT, "keystone", "fields", "fulg_base.fk")).read())]
    psrc = os.path.join(ROOT, "keystone", "fields", "fulg_base_pipe.fk")
    pd = elaborate(psrc); pt = asks(pd)
    poff = frozenset((hard | boxes | occupied | kept | set(joinports)) - {(-363, -42), (-374, -11), (-405, 62), (-295, 95), (-419, -36), (-237, -48)})
    pr = route(pd, standing_layout(pd), pt, options=Options(keep_off=poff, effort=Scoped(default=Effort(ground=True, tier="fast-transport-belt"))))
    pj = judge(pd, pr.layout, pt, routed=pr)
    say("pack segment's pipe", "complete" if pj.verdict.complete else pj.verdict); [print("   ERR", x.code, x.msg[:200]) for x in pj.findings if not x.warning]
    write_layout(pr.layout, PIPE)
def lay_belt(start, sdir, goal, gdir, off, under):
    """one fast belt by hand (the router leaves the reserve mine's way across the island unfound): a turn-shy search,
    hops of up to five cells under what stands; `under` are the cells whose underground belts a hop must not pass"""
    import heapq
    D = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
    first = (start, sdir, "belt")
    q, seen, n = [(0, 0, first, None)], {}, 0
    while q:
        cost, _, s, prev = heapq.heappop(q)
        if s in seen: continue
        seen[s] = prev
        (c, d, how) = s
        if c == goal and d == gdir: break
        x, y = c
        nx = (x + D[d][0], y + D[d][1])                      # where this piece gives to
        if nx in off or not (-446 <= nx[0] <= -140 and -250 <= nx[1] <= 232): continue
        moves = []
        for nd in D:                                        # the next piece: a belt, straight or turned
            if D[nd] != (-D[d][0], -D[d][1]): moves.append((1 if nd == d else 4, (nx, nd, "belt")))
        for k in range(1, 6):                                # or a pair: entrance here, exit k cells on
            ex = (nx[0] + D[d][0] * k, nx[1] + D[d][1] * k)
            if ex in off: continue
            if any((nx[0] + D[d][0] * i, nx[1] + D[d][1] * i) in under for i in range(1, k)): continue
            moves.append((k + 3, (ex, d, ("out", nx))))
        for w, t2 in moves:
            if t2 not in seen: n += 1; heapq.heappush(q, (cost + w, n, t2, s))
    else:
        raise SystemExit("no way for the reserve mine's belt")
    out = []
    while s:
        c, d, how = s
        if how == "belt": out.append(f"fast-transport-belt {c[0]},{c[1]} {d}")
        else: out += [f"fast-underground-belt {c[0]},{c[1]} {d} ug=out", f"fast-underground-belt {how[1][0]},{how[1][1]} {d} ug=in"]
        s = seen[s]
    return out[::-1]
ugs = {(int(l.split()[3].split(",")[0]), int(l.split()[3].split(",")[1])) for l in ents.values() if "underground" in l.split()[2]}
DPORT = {(-212, 132), (-424, 55)}
dlay = lay_belt((-212, 132), "W", (-424, 55), "S", frozenset((hard | boxes | occupied | kept | set(joinports) | {tuple(map(int, l.split()[3].split(","))) for l in open(PIPE).read().split("\n") if l.startswith("e ")}) - DPORT), ugs)
for i, l in enumerate(dlay):
    name, at, *rest = l.split()
    x, y = map(int, at.split(","))
    ents[f"d/{i}"] = " ".join(["e", f"d/{i}", name, at] + rest); cells[f"d/{i}"] = {(x, y)}; occupied.add((x, y))
say("reserve mine's belt laid by hand:", len(dlay), "pieces")
pipe_lay = read_layout(PIPE)
pipe_cells = {c[:2] for e in pipe_lay.entities.values() for c in pipe_lay.cells(cat, e)}
if "reuse" not in sys.argv[1:]:
    off = frozenset((hard | boxes | occupied | kept | pipe_cells) - portcells)
    if os.environ.get('DUMP'): __import__('pickle').dump(off, open(os.environ['DUMP'], 'wb'))
    start = standing_layout(d)
    opts = Options(keep_off=off, effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt", inserters=("fast-inserter", "long-handed-inserter"))))
    r = route(d, start, t, options=opts)
    say("routed", len(r.layout.entities))
    j = judge(d, r.layout, t, routed=r)
    for x in (*d.findings, *j.findings):
        if not x.warning: print("   ERR", x.code, x.where, x.msg[:200])
    say("join judged", "complete" if j.verdict.complete else j.verdict)
    write_layout(r.layout, JOIN)
if sys.argv[1:2] == ["join"]: sys.exit()
# the joins as their cheap twin (bench/twin.py): yellow wherever every net is still met with a fifth of a lane spare
import subprocess
tw = subprocess.run([sys.executable, os.path.join(ROOT, "keystone", "bench", "twin.py"), src, JOIN, "-o", os.path.join(MOD, "fulg_join_y.fkp"), "--margin", "0.2", "--prune", "90"],
                    capture_output=True, text=True, env={**os.environ, "FK_HINDSIGHT": "off"})
say("twin of the joins:", " | ".join(l.split("] ")[-1] for l in tw.stdout.split("\n") if "fast" in l or "nets met as drawn and not" in l), tw.returncode)
stand("p", "fulg_pipe", 0, 0)
before = set(cells); stand("j", "fulg_join_y", 0, 0)
join = set(cells) - before
bad = [k for k in join if cells[k] & (hard | boxes)]
say("join pieces", len(join), "on hard ground or a block:", len(bad), [ents[k].split()[2:4] for k in bad[:5]])
occupied = set().union(*cells.values())

def add(kind, x, y, key, size=1):
    ents[key] = f"e {key} {kind} {x},{y}"
    four = {(x, y)} if size == 1 else {(x - 1, y - 1), (x, y - 1), (x - 1, y), (x, y)}
    cells[key] = four; occupied.update(four); return four
def free(four): return not (four & (occupied | hard | kept))
def nearest(x, y, size, r=8, ok=lambda x, y: True):
    for dx, dy in sorted(((i, j) for i in range(-r, r + 1) for j in range(-r, r + 1)), key=lambda c: c[0] ** 2 + c[1] ** 2):
        a, b = x + dx, y + dy
        four = {(a, b)} if size == 1 else {(a - 1, b - 1), (a, b - 1), (a - 1, b), (a, b)}
        if free(four) and ok(a, b): return a, b
    return None

# -- ports: logistic cover for every provider and storage chest, joined to the yard's
def write(path, extra=()):
    open(path, "w").write("\n".join(["fkp 3 fulg-base", "cover +power"] + list(ents.values()) + list(extra)) + "\n")
tmp = os.path.join(MOD, "fulg_merge.fkp"); write(tmp)
lay = read_layout(tmp)
ports = [k for k, e in lay.entities.items() if e.name == "roboport"]
rc = place_roboports(lay, "logistic", standing=ports, keep_off=frozenset(hard | occupied | kept))
for x in rc.findings[:8]: print("   roboport", x.code, x.msg[:200])
n = 0
for k, e in rc.layout.entities.items():
    if k not in lay.entities:
        x, y = rc.layout.xy(e); four = set(c[:2] for c in rc.layout.cells(cat, e))
        ents[f"port/{n}"] = f"e port/{n} {e.name} {x},{y}"; cells[f"port/{n}"] = four; occupied |= four; n += 1
# one robots' network (the plants must reach the silos): where the cover left parts, a chain of ports on free ground between them
def pcentre(k): c = cells[k]; return (sum(x for x, y in c) / len(c) + .5, sum(y for x, y in c) / len(c) + .5)
def linked(a, b): return max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= 50
def parts():
    ps = [pcentre(k) for k, l in ents.items() if l.split()[2] == "roboport"]
    out = []
    for p in ps:
        hit = [q for q in out if any(linked(p, r) for r in q)]
        out = [q for q in out if q not in hit] + [[p] + [r for q in hit for r in q]]
    return out
spots = [(x, y) for x in range(-436, -200, 2) for y in range(-60, 130, 2) if free({(x + i, y + j) for i in range(-2, 2) for j in range(-2, 2)})]
while len(parts()) > 1:
    ps = parts(); main = max(ps, key=len)
    prev = {p: None for p in main}; queue = list(main); found = None
    for a in queue:
        if found: break
        for q in ps:
            if q is not main and any(linked(a, r) for r in q): found = a; break
        for s in spots:
            if s not in prev and linked(a, s): prev[s] = a; queue.append(s)
    if not found: print("   roboports: no chain joins the parts", len(ps)); break
    if found in main: print("   roboports: parts already touch"); break
    while found not in main:
        x, y = int(found[0]), int(found[1])
        add("roboport", x, y, f"port/{n}", size=1); cells[f"port/{n}"] = {(x + i, y + j) for i in range(-2, 2) for j in range(-2, 2)}; occupied |= cells[f"port/{n}"]; n += 1
        found = prev[found]
    spots = [s for s in spots if free({(int(s[0]) + i, int(s[1]) + j) for i in range(-2, 2) for j in range(-2, 2)})]
say("roboports added", n, "with the yard's", len(ports), "| networks", len(parts()))

# -- rods: every piece within 10 of a rod (so rods stand no more than some 14 apart where anything is)
rods = [next(iter(cells[k])) for k, l in ents.items() if l.split()[2] == "lightning-rod"]
def near(p, q, r): return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 <= r * r
grid = {}
def gk(p): return (p[0] // 12, p[1] // 12)
for q in rods: grid.setdefault(gk(q), []).append(q)
def covered(p, r=10): return any(near(p, q, r) for i in (-1, 0, 1) for j in (-1, 0, 1) for q in grid.get((gk(p)[0] + i, gk(p)[1] + j), ()))
n = 0; bare = 0
for p in sorted(occupied):
    if covered(p): continue
    at = nearest(p[0], p[1], 1, r=9)
    if not at: bare += 1; continue
    add("lightning-rod", at[0], at[1], f"rod/{n}"); grid.setdefault(gk(at), []).append(at); n += 1
say("rods added", n, "in all", len(rods) + n, "| pieces' cells left beyond 10 of a rod:", sum(1 for p in occupied if not covered(p)))

# -- poles: every consumer supplied, then every pole in one grid
SUPPLY = {"small-electric-pole": 2.5, "medium-electric-pole": 3.5, "substation": 9, "big-electric-pole": 2}
REACH = {"small-electric-pole": 7.5, "medium-electric-pole": 9, "substation": 18, "big-electric-pole": 32}
NEEDS = ("decider-combinator", "assembling-machine-2", "chemical-plant", "electromagnetic-plant", "foundry", "recycler", "electric-furnace", "big-mining-drill", "bulk-inserter",
         "fast-inserter", "long-handed-inserter", "roboport", "rocket-silo", "cargo-landing-pad", "accumulator", "lightning-rod")
def mid(k):
    c = cells[k]; return (sum(x for x, y in c) / len(c) + .5, sum(y for x, y in c) / len(c) + .5)
def poles(): return [(k, ents[k].split()[2]) for k in ents if ents[k].split()[2] in REACH]
def supplied(k, ps):
    for p, kind in ps:
        px, py = mid(p); s = SUPPLY[kind]
        if any(abs(x + .5 - px) < s + .5 - .01 and abs(y + .5 - py) < s + .5 - .01 for x, y in cells[k]): return True
    return False
ps = poles(); n = 0
for k in list(ents):
    kind = ents[k].split()[2]
    if kind not in NEEDS or kind == "lightning-rod" or supplied(k, ps): continue
    x, y = min(cells[k])
    at = nearest(x, y, 1, r=6, ok=lambda a, b: any(abs(cx - a) <= 3 and abs(cy - b) <= 3 for cx, cy in cells[k]))
    if not at: say("   no pole place for", k, kind, (x, y)); continue
    add("medium-electric-pole", at[0], at[1], f"+power/c{n}"); ps.append((f"+power/c{n}", "medium-electric-pole")); n += 1
say("poles added for consumers", n)
# rods under a pole's supply are on the grid and feed it; the rest only shield
parent = {k: k for k, _ in ps}
def find(a):
    while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
    return a
degree = {}
copper = []
def join_(a, b):
    ra, rb = find(a), find(b)
    if ra == rb or degree.get(a, 0) >= 5 or degree.get(b, 0) >= 5: return False
    parent[ra] = rb; copper.append((a, b)); degree[a] = degree.get(a, 0) + 1; degree[b] = degree.get(b, 0) + 1; return True
for w in wires:
    if w[2] == "copper" and w[3] in parent and w[4] in parent: join_(w[3], w[4])
kind_of = dict(ps)
def dist(a, b): return math.dist(mid(a), mid(b))
pairs = sorted((dist(a, b), a, b) for i, (a, ka) in enumerate(ps) for b, kb in ps[i + 1:] if abs(mid(a)[0] - mid(b)[0]) <= 32 and dist(a, b) <= min(REACH[ka], REACH[kb]) + 1e-6)
for dd, a, b in pairs: join_(a, b)
say("grids before bridging", len({find(k) for k in parent}))
m = 0
for _ in range(400):
    comps = {}
    for k in parent: comps.setdefault(find(k), []).append(k)
    if len(comps) == 1: break
    main = max(comps.values(), key=len); rest = [c for c in comps.values() if c is not main]
    small = min(rest, key=len)
    others = [k for c in comps.values() if c is not small for k in c]
    dd, a, b = min((dist(a, b), a, b) for a in small for b in others)
    ka, kb = kind_of[a], kind_of[b]
    if dd <= min(REACH[ka], REACH[kb]) + 1e-6 and join_(a, b): continue
    p, q = mid(a), mid(b)
    reach = min(REACH[ka], 30) - 1
    aim = (p[0] + (q[0] - p[0]) * min(reach, dd / 2) / dd, p[1] + (q[1] - p[1]) * min(reach, dd / 2) / dd)
    at = nearest(int(aim[0]), int(aim[1]), 2, r=10, ok=lambda x, y: math.dist((x, y), p) <= min(REACH[ka], 32) - .1)
    if not at: say("   cannot bridge", ents[a].split()[2:4], ents[b].split()[2:4]); break
    key = f"+power/big{m}"; add("big-electric-pole", at[0], at[1], key, size=2); kind_of[key] = "big-electric-pole"; parent[key] = key; ps.append((key, "big-electric-pole")); m += 1
    join_(a, key)
    for dd2, o in sorted((dist(key, o), o) for o in parent if o != key and find(o) != find(key)):
        if dd2 <= min(32, REACH[kind_of[o]]) + 1e-6 and join_(key, o): break
say("big poles for bridging", m, "grids", len({find(k) for k in parent}))
# the poles that bridge came after the rods: they want their own (two such poles without one were struck down in a run)
n = 0
for p in sorted(occupied):
    if covered(p): continue
    at = nearest(p[0], p[1], 1, r=9)
    if not at: continue
    add("lightning-rod", at[0], at[1], f"rod/b{n}"); grid.setdefault(gk(at), []).append(at); n += 1
say("rods added for the bridge", n, "| cells left beyond 10 of a rod:", sum(1 for p in occupied if not covered(p)))
# a second way round: further wires between poles in reach, so that one pole struck does not part the grid
have = {frozenset(c) for c in copper}
for dd, a, b in sorted((dist(a, b), a, b) for i, (a, ka) in enumerate(ps) for b, kb in ps[i + 1:] if abs(mid(a)[0] - mid(b)[0]) <= 32 and dist(a, b) <= min(REACH[ka], REACH[kb]) + 1e-6):
    if frozenset((a, b)) not in have and degree.get(a, 0) < 4 and degree.get(b, 0) < 4:
        copper.append((a, b)); degree[a] = degree.get(a, 0) + 1; degree[b] = degree.get(b, 0) + 1
say("copper wires", len(copper), "for", len(ps), "poles")
others = [w for w in wires if w[2] != "copper"]
final_path = os.path.join(MOD, "fulg_base.fkp")
write(final_path, [f"w 0 copper {a} {b}" for a, b in copper] + [" ".join(w) for w in others])
final = read_layout(final_path)
say("pieces", len(final.entities))
ps = poles()
dark = [k for k in ents if ents[k].split()[2] in NEEDS and ents[k].split()[2] != "lightning-rod" and not supplied(k, ps)]
say("consumers under no pole:", len(dark), [ents[k].split()[2:4] for k in dark[:5]])
on_hard = [k for k in ents if cells[k] & hard and ents[k].split()[2] != "offshore-pump"]
say("pieces on oil or cliff:", len(on_hard), [ents[k].split()[2:4] for k in on_hard[:5]])
on_kept = [k for k in ents if cells[k] & kept]
say("pieces in kept room:", len(on_kept))
seen = {}
for k, c in cells.items():
    for cell in c: seen.setdefault(cell, []).append(k)
over = [v for v in seen.values() if len(v) > 1]
say("cells with two pieces:", len(over), [[ents[k].split()[2:4] for k in v] for v in over[:4]])
f = check_ground(final, g)
for x in f[:10]: print("   ground", x.where, x.msg[:200])
say("check_ground findings", len(f))
for x in check_power_budget(final): print("   budget", x.code, x.msg[:200])
for b in power_budget(final): print("   grid draw at full work %.1f MW" % (b.draw_w / 1e6), dict((s[0], s[1]) for s in b.sources))
