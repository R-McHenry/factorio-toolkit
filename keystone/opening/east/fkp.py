"""Small tools over .fkp files (entity and wire lines) for the eastern play's own parts."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OP = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(OP))
sys.path.insert(0, ROOT)
from fk.api import Catalog, read_terrain
CAT = Catalog.load()
GROUND = read_terrain(os.path.join(OP, "ground.txt"))
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)


class Ent:
    def __init__(s, key, name, x, y, d="", rest=""):
        s.key, s.name, s.x, s.y, s.d, s.rest = key, name, x, y, d, rest

    def size(s):
        w, h = CAT.size(s.name)
        return (h, w) if s.d in ("E", "W") else (w, h)

    def cells(s):
        if s.name.endswith("splitter"):     # a splitter's cell is the one at its right hand
            dx, dy = {"N": (-1, 0), "E": (0, -1), "S": (1, 0), "W": (0, 1)}[s.d or "N"]
            return [(s.x, s.y), (s.x + dx, s.y + dy)]
        w, h = s.size()
        x0, y0 = s.x - w // 2, s.y - h // 2
        return [(x0 + i, y0 + j) for i in range(w) for j in range(h)]

    def line(s):
        return " ".join(p for p in ("e", s.key, s.name, f"{s.x},{s.y}", s.d, s.rest) if p)


def read(path):
    ents, wires = {}, []
    for line in open(path):
        w = line.rstrip("\n").split(" ")
        if w[0] == "e":
            x, y = map(int, w[3].split(",")[:2])
            d, rest = "", w[4:]
            if rest and rest[0] in ("N", "E", "S", "W"):
                d, rest = rest[0], rest[1:]
            ents[w[1]] = Ent(w[1], w[2], x, y, d, " ".join(rest))
        elif w[0] == "w":
            wires.append((w[2], w[3], w[4]))
    return ents, wires


def write(name, ents, wires=(), folder=OUT):
    lines = [f"fkp 3 {name}"] + [e.line() for e in ents.values()] + [f"w 0 {c} {a} {b}" for c, a, b in wires]
    open(os.path.join(folder, name + ".fkp"), "w").write("\n".join(lines) + "\n")


def tree_wires(poles, seeds=()):
    """Copper wires: a shortest forest over `poles` (dict key -> Ent); `seeds` are taken as joined to one another."""
    reach = {"small-electric-pole": 7.5, "medium-electric-pole": 9, "big-electric-pole": 30}
    up = {k: k for k in poles}
    def top(k):
        while up[k] != k:
            up[k] = up[up[k]]; k = up[k]
        return k
    for k in seeds[1:]:
        up[top(k)] = top(seeds[0])
    pairs = sorted(((a.x - b.x) ** 2 + (a.y - b.y) ** 2, i, j) for i, a in poles.items() for j, b in poles.items() if i < j)
    out = []
    for d2, i, j in pairs:
        if d2 <= min(reach[poles[i].name], reach[poles[j].name]) ** 2 and top(i) != top(j):
            up[top(i)] = top(j)
            out.append(("copper", i, j))
    groups = {top(k) for k in poles}
    if len(groups) > 1:
        print("pole groups:", [(sum(top(k) == g for k in poles), poles[g].x, poles[g].y) for g in groups])
    return out


def nature(cells):
    nat = set(GROUND.trees)
    for cs in GROUND.rocks.values():
        nat |= set(cs)
    return sorted(set(cells) & nat)
