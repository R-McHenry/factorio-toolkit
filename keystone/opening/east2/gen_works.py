"""The iron works: eight assemblers in two rows off one belt of iron from the science's column, making gears, belt,
rounds, pipe and iron stick into three storage chests, each output hand stopping at its limit. No requester chest.
Writes out/works.fkp and the two sinks with fewer chests (their storage chests are the works').
    python3.12 keystone/opening/east2/gen_works.py"""
import glob, os
from fkp import *
from fk.api import read_reading

HOUT = os.path.join(OP, "home", "out")
ents = {}
def add(name, x, y, d="", rest=""):
    k = f"w/{name[:3]}{len(ents)}"
    ents[k] = Ent(k, name, x, y, d, rest)
def belt(x0, y0, x1, y1, d):
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            add("transport-belt", x, y, d)
def limit(item, n):
    return ("connect_to_logistic_network=true logistic_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"%s\"},"
            "\"comparator\":\"<\",\"constant\":%d}'" % (item, n))

add("splitter", 23, 25, "N")                    # off the column; (22,25) is one of its cells
belt(23, 24, 39, 24, "E"); belt(40, 24, 40, 36, "S"); belt(40, 37, 40, 37, "W"); belt(25, 37, 39, 37, "W")
belt(25, 30, 39, 30, "W"); belt(24, 30, 24, 35, "S")
add("underground-belt", 24, 36, "S", "type=input"); add("underground-belt", 24, 38, "S", "type=output")
belt(24, 39, 24, 49, "S"); belt(25, 43, 39, 43, "W")
ROW1 = [(26, "iron-gear-wheel", None), (30, "transport-belt", ("transport-belt", 900)), (34, "iron-gear-wheel", ("iron-gear-wheel", 1600)),
        (38, "firearm-magazine", ("firearm-magazine", 500))]
ROW2 = [(26, "firearm-magazine", ("firearm-magazine", 500)), (30, "pipe", ("pipe", 350)), (34, "", ("iron-stick", 400)),
        (38, "iron-gear-wheel", ("iron-gear-wheel", 1600))]
for y0, row in ((25, ROW1), (38, ROW2)):
    for x, recipe, out in row:
        add("inserter", x, y0, "N")
        add("assembling-machine-1", x, y0 + 2, "", f"recipe={recipe}" if recipe else "")
        if out:
            add("inserter", x, y0 + 4, "N", limit(*out))
add("inserter", 28, 27, "W")                     # the first gear maker feeds the belt maker
for y in (45, 47, 49):
    add("inserter", 25, y, "W"); add("storage-chest", 26, y)
for x, y in ((24, 25), (28, 25), (32, 25), (36, 25), (28, 29), (32, 29), (36, 29), (28, 38), (32, 38), (36, 38), (28, 42), (32, 42),
             (36, 42), (23, 19), (32, 33)):
    add("small-electric-pole", x, y)

poles = {k: e for k, e in ents.items() if e.name.endswith("electric-pole")}
link = Ent("stands/p4", "medium-electric-pole", 21, 17)
poles[link.key] = link
wires = tree_wires(poles)
write("works", {**ents, link.key: link}, wires)

# the sinks with fewer chests
def thin(part, drop):
    es, ws = read(os.path.join(HOUT, part + ".fkp"))
    for k in [k for k, e in es.items() if (e.x, e.y) in drop]:
        del es[k]
    write(part, es, ws)
sa, _ = read(os.path.join(HOUT, "sinkA.fkp"))
chests = sorted((e.x, e.y) for e in sa.values() if e.name == "storage-chest")
yy = min(y for _, y in chests)
drop = set()
for x, y in chests:
    if y == yy:
        drop |= {(x, y), (2 if x == 1 else 4, y)}
thin("sinkA", drop)
thin("sinkF", {(18, -21), (18, -20)})

# nothing on anything that stands later
taken = {}
st = read_reading(os.path.join(OP, "kit.json")).layout
for k, e in st.entities.items():
    for c in st.cells(CAT, e): taken[tuple(c)] = k
for f in glob.glob(os.path.join(HOUT, "*.fkp")) + [os.path.join(OUT, n + ".fkp") for n in ("sci2", "oil_a", "grid", "power")]:
    p = os.path.basename(f)[:-4]
    if p.startswith(("lim_", "pits", "ore")) and "out" + os.sep in f and HOUT in f: continue
    if not os.path.exists(f) or (HOUT in f and p in ("grid", "power")): continue
    es, _ = read(f)
    for k, e in es.items():
        for c in e.cells(): taken.setdefault(c, k)
off = set(GROUND.blocking()) | set(GROUND.cliffs) | {c for v in GROUND.rocks.values() for c in v}
mine, bad = {}, []
for k, e in ents.items():
    for c in e.cells():
        if c in taken and c != (22, 25): bad.append((e.name, c, taken[c]))
        if c in off: bad.append((e.name, c, "ground"))
        if c in mine: bad.append((e.name, c, mine[c]))
        mine[c] = k
print("clashes:", bad[:20])
from collections import Counter
print(dict(Counter(e.name for e in ents.values())))
nat = nature([c for e in ents.values() for c in e.cells()])
open(os.path.join(OUT, "works.nature"), "w").write("".join(f"decon {x},{y},{x},{y}\n" for x, y in nat))
print("nature", len(nat))
