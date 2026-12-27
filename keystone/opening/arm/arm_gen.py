"""The arm east as parts to paste: python3.12 arm_gen.py  -> out/*.fkp  (after link_make.py).
From power.fkp (the plant's cheap twin), the eastern iron district's first row and mine chain (.game/mod/iron-east-first.fkp),
link.fkp (its coal), a row of hands into iron chests for its plates, and a chain of poles from the plant to the district.
Wires: each layout's own, and ours for the new poles (the plant's two grids stay two)."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); sys.path.insert(0, ROOT)
from fk.api import *
from turrets import items
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
CAT = Catalog.load()
G = read_terrain(os.path.join(ROOT, "keystone", "fields", "east.ground"))
OFF = set(G.blocking()) | set(G.cliffs) | {c for v in G.rocks.values() for c in v}
ENT, WIRES = {}, []                        # key -> (name, x, y, rest of line); (colour, a, b)

def read(path, pre, keep=lambda k: True):
    for line in open(path):
        w = line.rstrip("\n").split(" ", 4)
        if w[0] == "e" and keep(w[1]):
            x, y = map(float, w[3].split(",")[:2])
            ENT[pre + w[1]] = (w[2], x, y, w[4] if len(w) > 4 else "")
        elif w[0] == "w":
            _, _, colour, rest = line.rstrip("\n").split(" ", 3)
            a, b = rest.split(" ")[:2]
            WIRES.append((colour, pre + a, pre + b))

top = lambda k: k.split("/")[0]
read(os.path.join(HERE, "power.fkp"), "P.")
read(os.path.join(ROOT, ".game", "mod", "iron-east-first.fkp"), "D.",
     lambda k: top(k) in ("pa", "a0", "a1", "a2", "~a1a0", "~pla", "~fuel", "+power"))
read(os.path.join(HERE, "link.fkp"), "L.")
WIRES[:] = [w for w in WIRES if w[1] in ENT and w[2] in ENT]

def add(key, name, x, y, rest=""):
    ENT[key] = (name, x, y, rest)

# the plates of the row: west along its own belt into iron chests
for x in range(432, 446):
    add(f"S.b{x}", "fast-transport-belt", x, -88, "W")
    add(f"S.h{x}", "fast-inserter", x, -89, "S")
    add(f"S.c{x}", "iron-chest", x, -90)
for x in (435, 442):
    add(f"S.p{x}", "medium-electric-pole", x, -87)

# guards: pairs of turrets with rounds, between the nests left standing and the pieces
from turrets import items as rounds
GUARDS = [(250, -199), (290, -199), (330, -199), (362, -213), (466, -103), (500, -103), (540, -103), (582, -82), (545, -33)]
for gi, (gx, gy) in enumerate(GUARDS):
    for j in range(2):
        add(f"G.{gi}_{j}", "gun-turret", gx + 2 * j, gy, "items=" + rounds(15))
# the plant starts on fifteen coal: five in each of the pilot's boilers, a piece in each of their hands
for k, (n, x, y, r) in list(ENT.items()):
    if k.startswith(("P.pilot", "P.third")) and n in ("boiler", "burner-inserter"):
        ENT[k] = (n, x, y, r + " items='[{\"id\":{\"name\":\"coal\"},\"items\":{\"in_inventory\":[{\"inventory\":1,\"stack\":0,\"count\":%d}]}}]'" % (5 if n == "boiler" else 1))

def cells(name, x, y):
    w, h = CAT.size(name)
    return {(int(x) - w // 2 + i, int(y) - h // 2 + j) for i in range(w) for j in range(h)}

taken = {}
for k, (n, x, y, r) in ENT.items():
    w, h = CAT.size(n)
    if n in ("boiler", "steam-engine", "offshore-pump") and ("E" in r.split(" ") or "W" in r.split(" ")):
        w, h = h, w
    for c in {(int(x) - w // 2 + i, int(y) - h // 2 + j) for i in range(w) for j in range(h)}:
        taken[c] = k

# the power chain: from the plant's poles to the district, then whatever is still apart by the nearest two
PILOT = ("P.m0", "P.m1", "P.m2", "P.pp", "P.pilot", "P.third")
def main_poles():
    return [k for k, e in ENT.items() if e[0].endswith("electric-pole") and not k.startswith(PILOT)]
def reach(k): return 9 if ENT[k][0] == "medium-electric-pole" else 7.5
def free(c): return c not in taken and c not in OFF
def spot(px, py):
    for d in range(0, 6):
        for dx in range(-d, d + 1):
            for dy in range(-d, d + 1):
                c = (round(px) + dx, round(py) + dy)
                if free(c): return c
    raise SystemExit(f"no free cell near {px},{py}")
def chain(name, pts):
    at = pts[0]; n = 0
    for tx, ty in pts[1:]:
        length = math.dist(at, (tx, ty)); m = math.ceil(length / 7.5)
        ax, ay = at
        for i in range(1, m + 1):
            c = spot(ax + (tx - ax) * i / m, ay + (ty - ay) * i / m)
            k = f"C.{name}{n}"; n += 1
            add(k, "medium-electric-pole", *c); taken[c] = k; at = c
chain("c", [(341, -180), (385, -148), (398, -133), (430, -108), (453, -92)])
def join():
    keys = main_poles()
    up = {k: k for k in keys}
    def root(k):
        while up[k] != k:
            up[k] = up[up[k]]; k = up[k]
        return k
    for c, a, b in WIRES:
        if c == "copper" and a in up and b in up: up[root(a)] = root(b)
    pairs = sorted((math.dist(ENT[a][1:3], ENT[b][1:3]), a, b) for a in keys for b in keys if a < b)
    for d, a, b in pairs:
        if d <= min(reach(a), reach(b)) and root(a) != root(b):
            up[root(a)] = root(b); WIRES.append(("copper", a, b))
    groups = {}
    for k in keys: groups.setdefault(root(k), []).append(k)
    return list(groups.values())
g = join()
for _ in range(20):
    if len(g) == 1: break
    big = max(g, key=len); rest = [k for x in g if x is not big for k in x]
    d, a, b = min((math.dist(ENT[a][1:3], ENT[b][1:3]), a, b) for a in big for b in rest)
    (ax, ay), (bx, by) = ENT[a][1:3], ENT[b][1:3]
    c = spot((ax + bx) / 2, (ay + by) / 2)
    k = f"C.j{_}"; add(k, "medium-electric-pole", *c); taken[c] = k
    g = join()
print("main grids:", len(g), [len(x) for x in g])
# the pilot grid's wires are the layout's own

PARTS = {
    "plantA": lambda k: k.startswith(("P.p0", "P.p1", "P.p2", "P.~water", "P.pilot", "P.third", "P.pp", "P.~coal", "P.m0", "P.s/head", "P.s/row/0/")),
    "chain": lambda k: k.startswith("C."),
    "coal": lambda k: k.startswith("L."),
    "row": lambda k: k.startswith(("D.pa", "D.~pla", "D.~fuel", "D.+power", "S.")),
    "minea": lambda k: k.startswith(("D.a0", "D.a1", "D.a2", "D.~a1a0")),
    "guard": lambda k: k.startswith("G."),
    "plantB": lambda k: k.startswith(("P.s/row/1/", "P.s/row/2/", "P.s/row/3/", "P.m1", "P.m2")),
}
part_of = {}
for k in ENT:
    hits = [n for n, f in PARTS.items() if f(k)]
    assert len(hits) == 1, (k, hits)
    part_of[k] = hits[0]

def write(name, keys, wires):
    lines = [f"fkp 3 {name}"]
    for k in sorted(keys):
        n, x, y, rest = ENT[k]
        lines.append(f"e {k} {n} {x:g},{y:g}{' ' + rest if rest else ''}")
    lines += [f"w 0 {c} {a} {b}" for c, a, b in wires]
    open(os.path.join(OUT, name + ".fkp"), "w").write("\n".join(lines) + "\n")

ORDER = list(PARTS)
for i, name in enumerate(ORDER):
    keys = {k for k in ENT if part_of[k] == name}
    wires = [w for w in WIRES if max(ORDER.index(part_of[w[1]]), ORDER.index(part_of[w[2]])) == i]
    write(name, keys | {k for w in wires for k in w[1:]}, wires)
    from collections import Counter
    print(name, len(keys), dict(Counter(ENT[k][0] for k in keys)))

# checks: nothing on anything, nothing on water, cliff or rock; and the bill
seen = {}
for k, (n, x, y, r) in ENT.items():
    w, h = CAT.size(n)
    if n in ("boiler", "steam-engine", "offshore-pump", "splitter", "fast-splitter"):
        d = next((t for t in r.split(" ") if t in ("N", "E", "S", "W")), "N")
        if d in "EW": w, h = h, w
    for i in range(w):
        for j in range(h):
            c = (int(x) - w // 2 + i, int(y) - h // 2 + j)
            if c in seen: print("overlap", c, seen[c], k)
            if c in OFF and n != "offshore-pump": print("on blocked", c, k)
            seen[c] = k
from collections import Counter
total = Counter(e[0] for e in ENT.values())
print("total", sum(total.values()), dict(total))
for c in ((482, -93), (549, -95), (563, -82), (567, -79)):
    print(c, "cliff" if c in G.cliffs else "water" if c in set(G.blocking()) else "rock" if any(c in v for v in G.rocks.values()) else "-")
nat = set(G.trees) | {c for v in G.rocks.values() for c in v}
hits = {}
for k, (n, x, y, r) in ENT.items():
    for c in cells(n, x, y) & nat:
        hits.setdefault(part_of[k], set()).add(c)
open(os.path.join(OUT, "nature.txt"), "w").write("".join(f"{p} {c[0]} {c[1]}\n" for p, v in hits.items() for c in sorted(v)))
print("nature under pieces", {p: len(v) for p, v in hits.items()}, len(set(G.trees)))
