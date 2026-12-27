"""The whole base in one layout: the five standing layouts and the links, joined by poles.
    python3.12 keystone/bench/links_make.py && python3.12 keystone/bench/whole_make.py
-> .game/mod/links.fkp (the links and the poles they add) and .game/mod/whole.fkp (everything, one paste, with the wires
between the new poles and the standing ones). Every standing piece keeps its cell; its key gets its layout's name in front.
The plant's own grid (its pilot boilers, engines and drills) is left out of the cover, and no new pole's supply reaches it."""
import os, sys
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
MOD = os.path.join(ROOT, ".game", "mod")
PARTS = ("core", "iron-east", "copper-east", "trunks-east", "power-4-4", "links.routed")
cat = Catalog.load()
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "links.ground"))
ground = set(g.blocking()) | g.cliffs | {c for cells in g.rocks.values() for c in cells}

def key(n, k): return (n.split(".")[0] + "__" + k).replace("/", "_")     # no "/": it names an instance
def lines_of(name):
    """the e and w rows of a layout, keys prefixed with the layout's name"""
    es, ws = [], []
    for line in open(os.path.join(MOD, name + ".fkp")).read().split("\n"):
        f = line.split(" ")
        if f[0] == "e": f[1] = key(name, f[1]); es.append(" ".join(f))
        elif f[0] == "w": f[3], f[4] = key(name, f[3]), key(name, f[4]); ws.append(" ".join(f))
    return es, ws

parts = {n: lines_of(n) for n in PARTS}
def write(path, title, es, ws):
    open(path, "w").write("\n".join([f"fkp 3 {title}", "area box -64,-512,640,512"] + es + ws) + "\n")

# the plant's own grid: the poles copper joins to the pole at 372,-160, and what their supply reaches
plant = read_layout(os.path.join(MOD, "power-4-4.fkp"))
poles = {k for k, e in plant.entities.items() if e.name.endswith("electric-pole")}
pilot = {k for k in poles if plant.entities[k].name == "medium-electric-pole"}
def reach(k):     # a pole's supply area
    cells = plant.cells(cat, plant.entities[k]); x, y = min(cells)
    r = 3 if plant.entities[k].name == "medium-electric-pole" else 2
    return box(x - r, y - r, x + r, y + r)
pilot_area = set().union(*(reach(k) for k in pilot))
pilot_machines = {k for k, e in plant.entities.items() if e.name in ("boiler", "steam-engine", "electric-mining-drill", "burner-inserter")
                  and set(plant.cells(cat, e)) & pilot_area}
pilot_cells = {c for k in pilot | pilot_machines for c in plant.cells(cat, plant.entities[k])}
print("the plant's own grid:", len(pilot), "poles", dict(Counter(plant.entities[k].name for k in pilot_machines)))

es, ws = [], []
for n, (e, w) in parts.items():
    drop = {key(n, k) for k in pilot | pilot_machines} if n == "power-4-4" else set()
    es += [l for l in e if l.split(" ")[1] not in drop]
    ws += [l for l in w if l.split(" ")[3] not in drop and l.split(" ")[4] not in drop]
os.makedirs(os.path.join(ROOT, ".game", "whole"), exist_ok=True)
tmp = os.path.join(ROOT, ".game", "whole", "standing.fkp")
write(tmp, "standing", es, ws)
lay = read_layout(tmp)
taken = {c for e in lay.entities.values() for c in lay.cells(cat, e)} | pilot_cells
# no new pole where its supply would reach a machine of the plant's own grid (medium supply is 3 cells round the pole)
guard = {(x + dx, y + dy) for x, y in (c for k in pilot_machines for c in plant.cells(cat, plant.entities[k]))
         for dx in range(-3, 4) for dy in range(-3, 4)}
off = frozenset(ground | taken | guard)
standing = [k for k, e in lay.entities.items() if e.name.endswith("electric-pole")]
c = place_poles(lay, pole="medium-electric-pole", standing=standing, keep_off=off)
for x in c.findings[:30]: print("  pole", x.code, x.msg[:300])
new = merge(lay, c.layout)
hit = [(k, p) for k, e in c.layout.entities.items() for p in c.layout.cells(cat, e) if p in off]
print("new poles", len(c.layout.entities), "on taken ground:", hit[:5] or "none")

# the rows are written here: write_layout wants keys that name instances, which a base of six designs has not
def nk(k): return k if k in lay.entities else "links__" + k.replace("/", "_")
pe_new = []
for k, e in c.layout.entities.items():
    x, y = c.layout.xy(e); pe_new.append(f"e {nk(k)} {e.name} {x},{y}")
pw_new = [f"w 0 copper {nk(w.a)} {nk(w.b)}" for w in c.layout.wires if w.colour == "copper"]
pe, pw = parts["power-4-4"]
back = [l for l in pe if l.split(" ")[1] in {key("power-4-4", k) for k in pilot | pilot_machines}]
backw = [l for l in pw if l.split(" ")[3] in {key("power-4-4", k) for k in pilot}]
write(os.path.join(MOD, "whole.fkp"), "whole", es + pe_new + back, ws + pw_new + backw)
le = [l for l in es if l.split(" ")[1].startswith("links__")] + pe_new
keys = {l.split(" ")[1] for l in le}
write(os.path.join(MOD, "links.fkp"), "links", le, [l for l in ws + pw_new if l.split(" ")[3] in keys and l.split(" ")[4] in keys])
print("wires from new poles to standing ones:", sum((l.split(" ")[3] in keys) != (l.split(" ")[4] in keys) for l in pw_new))
whole = read_layout(os.path.join(MOD, "whole.fkp"))
pos = [p for e in whole.entities.values() for p in whole.cells(cat, e)]
print("whole:", len(whole.entities), "entities, cells twice:", len(pos) - len(set(pos)))
for b in check_power_budget(whole): print("  ", b.code, b.msg[:200])
for b in power_budget(whole):
    print("  grid", b.grid, "draw %.1f MW make %.1f MW" % (b.draw_w / 1e6, b.make_w / 1e6), dict((n, k) for n, k, w in b.consumers))
