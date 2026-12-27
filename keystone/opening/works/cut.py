"""Cuts the works out of the core's cheap twin (.game/mod/core-first.fkp): the trunk, the shared makers (gears x3, sticks,
cable), ten benches, and the bus legs that feed it; assembler 1 for assembler 2; each bench's limit set to the bill.
Nothing stands otherwise.  -> works.fkp        python3.12 keystone/opening/works/cut.py"""
import os, re, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
L = open(os.path.join(ROOT, ".game", "mod", "core-first.fkp")).read().split("\n")

# the ten benches the ten provider chests allow (bN as in core.fk's GroundWorks)
BENCH = {"b2": ("electric-mining-drill", 120), "b3": ("gun-turret", 100), "b7": ("medium-electric-pole", 120), "b8": ("steel-furnace", 48),
         "b9": ("splitter", 19), "b10": ("underground-belt", 50), "b11": ("fast-inserter", 77), "b13": ("pipe", 100),
         "b14": ("fast-transport-belt", 307), "b15": ("transport-belt", 923)}
FULL = set(BENCH) | {"g1", "g2", "g3", "sticks", "cable"}
TRUNK_ONLY = {"mines", "g4", "g5", "g6", "b0", "b1", "b4", "b5", "b6", "b12"}
BUS = {"fe_works", "cu_works", "gc_works", "st_works", "br_works"}
LEGS = {"~fe0_end", "~cu0_end", "~gc0_end", "~st0_end", "~br0_end"}
TRUNK_ROWS = {140 + 3 * r for r in range(9)}

def trunk_piece(name, y, attrs):
    """a belt of the trunk itself: eastward along a trunk row, or a splitter on it (its branch is left unbuilt)"""
    d = attrs.split()[0] if attrs else "N"
    if "splitter" in name:
        return d == "E" and y <= 165
    if "belt" in name:
        return d == "E" and y in TRUNK_ROWS
    return "pole" in name

keep = []
for l in L:
    if not l.startswith("e "):
        continue
    w = l.split(" ", 4)
    key, name, pos = w[1], w[2], w[3]
    attrs = w[4] if len(w) > 4 else ""
    x, y = map(float, pos.split(",")[:2])
    top = key.split("/")[0]
    if top == "works":
        mod = key.split("/")[1]
        ok = mod in FULL or (mod in TRUNK_ONLY and trunk_piece(name, y, attrs))
    elif top in BUS:
        ok = True
    elif top.startswith("~") and 164 <= x <= 414 and y in TRUNK_ROWS:
        ok = True                       # the trunk between two modules, which the core's router laid
    elif top in LEGS:
        ok = 40 <= y <= 168 and x <= 163
    elif top == "~works":
        ok = x <= 414
    elif top == "+power":
        ok = 68 <= x <= 420 and 38 <= y <= 182
    else:
        ok = False
    if not ok:
        continue
    name = name.replace("assembling-machine-2", "assembling-machine-1")
    if top == "works" and key.endswith("/o/h") and key.split("/")[1] in BENCH:
        good, n = BENCH[key.split("/")[1]]
        attrs = re.sub(r'"constant":\d+', '"constant":%d' % n, attrs)
    keep.append(" ".join([w[0], key, name, pos] + ([attrs] if attrs else [])))
# of the bus keep only what lies on a way from a lane's head (y 40) to the works' inputs
VEC = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
cells, info = {}, {}
for l in keep:
    w = l.split(" ", 4); a = w[4] if len(w) > 4 else ""
    d = a.split()[0] if a and a.split()[0] in VEC else "N"
    x, y = (int(float(v)) for v in w[3].split(",")[:2])
    if "splitter" in w[2]:
        ox, oy = {"E": (0, -1), "S": (1, 0), "W": (0, 1), "N": (-1, 0)}[d]
        cs = [(x, y), (x + ox, y + oy)]
    elif "belt" in w[2]:
        cs = [(x, y)]
    else:
        continue
    info[w[1]] = (w[2], d, a, cs)
    for c in cs:
        cells[c] = w[1]
def outs(k):
    name, d, a, cs = info[k]
    dx, dy = VEC[d]
    if "underground" in name and "ug=in" in a:
        x, y = cs[0]
        for i in range(1, 9):
            t = cells.get((x + dx * i, y + dy * i))
            if t and "underground" in info[t][0] and "ug=out" in info[t][2] and info[t][1] == d:
                return [t]
        return []
    res = []
    for x, y in cs:
        t = cells.get((x + dx, y + dy))
        if t and t != k:
            tx, ty = VEC[info[t][1]]
            if (tx, ty) != (-dx, -dy):
                res.append(t)
    return res
succ = {k: outs(k) for k in info}
pred = {k: [] for k in info}
for k, v in succ.items():
    for t in v:
        pred[t].append(k)
def reach(start, g):
    seen = set(start); todo = list(start)
    while todo:
        for t in g[todo.pop()]:
            if t not in seen:
                seen.add(t); todo.append(t)
    return seen
HEADS = [(72, 40), (73, 40), (74, 40), (75, 40), (78, 40), (79, 40), (84, 40), (90, 40), (108, 40)]
TAKEN = [(164, 140), (164, 146), (164, 149), (164, 152), (164, 158)]
fwd = reach([cells[c] for c in HEADS], succ)
back = reach([cells[c] for c in TAKEN if c in cells], pred)
print("works inputs fed:", [c for c in TAKEN if c in cells and cells[c] in fwd])
bus = BUS | LEGS
keep = [l for l in keep if l.split()[1].split("/")[0] not in bus or float(l.split()[3].split(",")[0]) >= 164 or "pole" in l.split()[2] or (l.split()[1] in fwd and l.split()[1] in back)]
keys = {l.split()[1] for l in keep}
wires = [l for l in L if l.startswith("w ") and l.split()[3] in keys and l.split()[4] in keys]
open(os.path.join(HERE, "works.fkp"), "w").write("\n".join(["fkp 3 works"] + keep + wires) + "\n")
print(len(keep), "pieces,", len(wires), "wires")
