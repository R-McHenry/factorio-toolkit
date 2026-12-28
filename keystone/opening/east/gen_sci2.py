"""The second science block: red and green science and sixteen labs again, the home's own sci parts mirrored and set west
of the kit's plant, with iron off the riser at column 22 and copper off the column at -2.
Writes out/sci2.fkp, out/grid.fkp and out/power.fkp (two grid poles moved out of the block's way) and out/sci2.nature.
    python3.12 keystone/opening/east/gen_sci2.py      (after gen.py has written home/out)"""
import glob, os
from fkp import *
from fk.api import read_reading

HOUT = os.path.join(OP, "home", "out")
M, DY = 9, 21
FLIP = {"E": "W", "W": "E"}

def mirror(e):
    w, h = e.size()
    e.x = M - e.x + (1 if w == 2 else 0)
    e.y += DY
    if e.name.endswith("splitter") and e.d in ("E", "W"):     # the right-hand cell is the other one after the mirroring
        e.y += -1 if e.d == "E" else 1
    e.d = FLIP.get(e.d, e.d)
    if "output_priority=left" in e.rest: e.rest = e.rest.replace("output_priority=left", "output_priority=right")
    elif "output_priority=right" in e.rest: e.rest = e.rest.replace("output_priority=right", "output_priority=left")
    return e

ents = {}
for part in ("sciin", "scigreen", "scired", "scilabs"):
    es, _ = read(os.path.join(HOUT, part + ".fkp"))
    for k, e in es.items():
        if not k.startswith(part + "/") or (part == "sciin" and e.x <= 24):
            continue
        e.key = "s2/" + k.replace("/", "_")
        ents[e.key] = mirror(e)

# two labs of the lower row would stand on the copper cells' trunk: they and their hands are left out
for k in [k for k, e in ents.items() if e.name == "lab" and e.y == -4 and e.x in (-45, -41)]:
    lab = ents.pop(k)
    for h in [h for h, e in ents.items() if e.name == "inserter" and e.x == lab.x and e.y == lab.y - 2]:
        del ents[h]

n = [0]
def add(name, x, y, d="", rest=""):
    n[0] += 1
    k = f"s2/r{n[0]}"
    ents[k] = Ent(k, name, x, y, d, rest)

def west(x0, x1, y, hops):
    """A belt west from x0 to x1 at row y, going under the column x of each hop."""
    skip = set()
    for h in hops:
        add("underground-belt", h + 1, y, "W", "type=input"); add("underground-belt", h - 1, y, "W", "type=output")
        skip |= {h - 1, h, h + 1}
    for x in range(x1, x0 + 1):
        if x not in skip:
            add("transport-belt", x, y, "W")

# iron: off the riser; copper: off the column that feeds the first block
add("splitter", 22, -28, "N")
west(21, -15, -29, (-2, -8))
add("splitter", -2, -22, "N")
west(-3, -17, -23, (-8,))

# poles: a tree over the block's own, and one link to the plant's pole south of it
poles = {k: e for k, e in ents.items() if e.name.endswith("electric-pole")}
link = Ent("grid/e10", "medium-electric-pole", -20, -1)
add("small-electric-pole", -18, -2)
poles = {k: e for k, e in ents.items() if e.name.endswith("electric-pole")}
poles[link.key] = link
wires = tree_wires(poles)
ents_out = dict(ents); ents_out[link.key] = link
write("sci2", ents_out, wires)

# the two grid poles moved down out of the block's way
MOVE = {"grid/e10": (-20, -1), "grid/e11": (-28, 0)}
for part in ("grid", "power"):
    es, ws = read(os.path.join(HOUT, part + ".fkp"))
    for k, (x, y) in MOVE.items():
        if k in es: es[k].x, es[k].y = x, y
    write(part, es, ws)

# check: nothing of the block on anything that stands, on water or on another part
taken = {}
st = read_reading(os.path.join(OP, "kit.json")).layout
for k, e in st.entities.items():
    for c in st.cells(CAT, e): taken[tuple(c)] = k
TEMP = ("lim_", "pits", "ore")
for f in glob.glob(os.path.join(HOUT, "*.fkp")):
    p = os.path.basename(f)[:-4]
    if p.startswith(TEMP): continue
    es, _ = read(os.path.join(OUT, p + ".fkp") if p in ("grid", "power") else f)
    for k, e in es.items():
        for c in e.cells(): taken[c] = k
off = set(GROUND.blocking()) | set(GROUND.cliffs)
bad = []
for k, e in ents.items():
    for c in e.cells():
        if c in taken and taken[c] != k and c not in ((22, -28), (-2, -22)): bad.append((e.name, c, taken[c]))
        if c in off: bad.append((e.name, c, "water"))
        taken[c] = k
print("clashes:", bad[:20])
xs = [c for e in ents.values() for c in e.cells()]
print("block", min(x for x, _ in xs), max(x for x, _ in xs), min(y for _, y in xs), max(y for _, y in xs), len(ents))
nat = nature(xs)
open(os.path.join(OUT, "sci2.nature"), "w").write("".join(f"decon {x},{y},{x},{y}\n" for x, y in nat))
print("nature cells", len(nat))
