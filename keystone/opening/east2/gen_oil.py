"""The small oil block for the rockets: one pumpjack, one refinery, a sulfur and an explosives plant, six rocket
assemblers. Items (belts, hands, chests, poles, the assemblers) are placed here by hand; the pipes are routed.
Writes out/oil_a.fkp (all but the fluid machines), oil_ref.fkp, oil_su.fkp, oil_ex.fkp and out/oil.nature.
    python3.12 keystone/opening/east/gen_oil.py      (after gen_sci2.py)"""
import glob, os
from fkp import *
from fk.api import *

force(research="all")
HOUT = os.path.join(OP, "home", "out")
items = {}
def add(name, x, y, d="", rest=""):
    k = f"o/{name[:3]}{len(items)}"
    items[k] = Ent(k, name, x, y, d, rest)
def belt(x0, y0, x1, y1, d):
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            add("transport-belt", x, y, d)
def ug(x0, y0, x1, y1, d):
    add("underground-belt", x0, y0, d, "type=input"); add("underground-belt", x1, y1, d, "type=output")
def pole(x, y):
    add("small-electric-pole", x, y)
def req(x, y, **kw):
    fs = ",".join('{"comparator":"=","count":%d,"index":%d,"name":"%s","quality":"normal"}' % (n, i + 1, k.replace("_", "-"))
                  for i, (k, n) in enumerate(kw.items()))
    add("requester-chest", x, y, "", "request_filters='{\"sections\":[{\"filters\":[%s],\"index\":1}]}'" % fs)

# coal into the explosives plant, explosives out of it north and east on their own belt
req(0, -14, coal=150)
add("inserter", 0, -15, "S")
add("inserter", 2, -17, "E")                              # sulfur plant -> explosives plant
add("inserter", 0, -19, "S")
belt(0, -21, 0, -20, "N")
belt(0, -22, 20, -22, "E")
ug(21, -22, 23, -22, "E")                                 # under the riser
belt(24, -22, 35, -22, "E")
belt(36, -22, 36, 13, "S")
# iron off the riser, its own lane
add("splitter", 23, -19, "N")
belt(23, -20, 34, -20, "E")
belt(35, -20, 35, 15, "S")
belt(35, 16, 35, 16, "E")
belt(36, 16, 36, 15, "N")
belt(36, 14, 47, 14, "E")                                 # the mixed belt between the two rows of assemblers
for c in (39, 43, 47):
    add("inserter", c, 13, "S"); add("assembling-machine-1", c, 11); add("inserter", c, 9, "S")
    add("inserter", c, 15, "N"); add("assembling-machine-1", c, 17); add("inserter", c, 19, "N")
belt(39, 8, 48, 8, "E"); belt(49, 8, 49, 21, "S")
belt(39, 20, 48, 20, "E")
add("inserter", 49, 22, "N", "connect_to_logistic_network=true logistic_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"rocket\"},\"comparator\":\"<\",\"constant\":200}'"); add("passive-provider-chest", 49, 23)
pole(-6, -13); pole(34, 9)                              # the two links to the grid; the cover sets the rest
src = ['import Pumpjack, Refinery, ChemPlant from "machines.fk"', 'box (-12, -26) (52, 26)', 'net water: wat -> su.in1, ex.in1',
       'net crude: k.out -> r.in2', 'net gas: r.out3 -> su.in2',
       'port wat: in water @(-7, -18, w) rate=40/s',
       'k = Pumpjack @(11, -10)', 'r = Refinery<recipe=basic-oil-processing> @(10, -17)',
       'su = ChemPlant<recipe=sulfur> @(4, -17)', 'ex = ChemPlant<recipe=explosives> @(0, -17)',
       'hand = Literal<file="oil_items.ent"> @(0, 0)']
open(os.path.join(OUT, "oil_items.ent"), "w").write("".join(f"{k.split('/')[1]}: {e.name} {e.x},{e.y}{' ' + e.d if e.d else ''}{' ' + e.rest if e.rest else ''}\n" for k, e in items.items()))
open(os.path.join(OUT, "oil.fk"), "w").write("\n".join(src) + "\n")

# what stands: the kit, the home parts that stay, the second science block
taken = {}
st = read_reading(os.path.join(OP, "kit.json")).layout
for k, e in st.entities.items():
    for c in st.cells(CAT, e): taken[tuple(c)] = k
for f in glob.glob(os.path.join(HOUT, "*.fkp")) + [os.path.join(OUT, "sci2.fkp")]:
    p = os.path.basename(f)[:-4]
    if p.startswith(("lim_", "pits", "ore")) or p in ("grid", "power"): continue
    es, _ = read(f)
    for k, e in es.items():
        for c in e.cells(): taken[c] = k
for p in ("grid", "power"):
    es, _ = read(os.path.join(OUT, p + ".fkp"))
    for k, e in es.items():
        for c in e.cells(): taken[c] = k
off = set(GROUND.blocking()) | set(GROUND.cliffs) | {c for v in GROUND.rocks.values() for c in v}
FREED = {(22, -19)}
bad = []
mine = {}
for k, e in items.items():
    for c in e.cells():
        if c in taken and c not in FREED and taken[c] != k: bad.append((e.name, c, taken[c]))
        if c in off: bad.append((e.name, c, "ground"))
        if c in mine: bad.append((e.name, c, mine[c]))
        mine[c] = k
print("clashes:", bad[:20])

d = elaborate(os.path.join(OUT, "oil.fk"))
for f in d.findings:
    if not f.warning: print("design", f.code, f.where, f.msg[:200])
t = asks(d)
base = standing_layout(d)
own = {tuple(c) for e in base.entities.values() for c in base.cells(CAT, e)}
r = route(d, base, t, options=Options(keep_off=frozenset((off | set(taken)) - own), effort=Scoped(default=Effort(lanes=False, ground=True))))
j = judge(d, r.layout, t, routed=r)
for x in j.findings:
    if not x.warning: print("judge", x.code, x.where, x.msg[:200])
manual = [k for k, e in r.layout.entities.items() if e.name.endswith("electric-pole")]
cov = place_poles(r.layout, pole="small-electric-pole", standing=manual, keep_off=frozenset(off | (set(taken) - own)))
for x in cov.findings:
    if not x.warning: print("poles", x.code, x.msg[:200])
write_layout(merge(r.layout, cov.layout), os.path.join(OUT, "oil_all.fkp"))
es, _ = read(os.path.join(OUT, "oil_all.fkp"))
FLUID = {"refinery": "oil-refinery"}
pipes = sum(1 for e in es.values() if "pipe" in e.name)
print("pipes", sum(1 for e in es.values() if e.name == "pipe"), "underground", sum(1 for e in es.values() if e.name == "pipe-to-ground"))
ref = {k: e for k, e in es.items() if e.name == "oil-refinery"}
su = {k: e for k, e in es.items() if e.name == "chemical-plant" and e.x == 4}
ex = {k: e for k, e in es.items() if e.name == "chemical-plant" and e.x == 0}
have = {(e.name, e.x, e.y) for e in items.values()}
rest = {k: e for k, e in es.items() if k not in ref and k not in su and k not in ex and (e.name, e.x, e.y) not in have}
# the hand-written items go out as written (their settings kept)
for e in items.values():
    rest[e.key] = e
# the poles' wires, joined to the plant's and the riser's side of the grid
poles = {k: e for k, e in rest.items() if e.name.endswith("electric-pole")}
print("small poles", len(poles))
link = [Ent("+power/p15", "medium-electric-pole", -12, -11), Ent("grid/e21", "medium-electric-pole", 31, 8)]
for e in link:
    poles[e.key] = e
    rest[e.key] = e
wires = tree_wires(poles, seeds=[e.key for e in link])
write("oil_a", rest, wires)
for name, es_ in (("oil_ref", ref), ("oil_su", su), ("oil_ex", ex)):
    write(name, es_)
cells = [c for e in es.values() for c in e.cells()]
nat = nature(cells)
open(os.path.join(OUT, "oil.nature"), "w").write("".join(f"decon {x},{y},{x},{y}\n" for x, y in nat))
print("nature", len(nat), {k: (e.x, e.y) for k, e in {**ref, **su, **ex}.items()})
