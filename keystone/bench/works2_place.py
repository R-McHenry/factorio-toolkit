"""The second works on its real ground: python3.12 keystone/bench/works2_place.py  (after works2_make.py)
-> .game/mod/works2-site.fkp: the compiled block at AT, its accumulator bench at ACCU, its six taps on the bus, in world cells.
Checks: check_ground on keystone/fields/middle.ground, no cell of .game/mod/whole2.fkp, nuclear_new.fkp or the core's kept
ground (core_gen.ROOM); the corridor west of the block that the taken belts come down is read too. Nothing is routed."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
from fk.api import *
import core_gen as G
MOD = os.path.join(ROOT, ".game", "mod")
AT, ACCU = (157, 356), None
# tap: group west column, north row. The taken belt leaves east from (x + 4 or 5, y + 4); the block's port is at (AT x, AT y + row)
TAPS = {"fe": (72, 282, "TapE4", "iron-plate", 0), "br": (108, 298, "TapE1", "stone-brick", 9), "cu": (78, 314, "TapE2", "copper-plate", 15),
        "gc": (84, 330, "TapE1", "electronic-circuit", 21), "rc": (102, 346, "TapE1", "advanced-circuit", 27), "st": (90, 362, "TapE1", "steel-plate", 30)}
OLD_END = {g: G.end_row(g) for g in ("fe", "br", "cu", "gc", "rc", "st")}
cat = Catalog.load()
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "middle.ground"))
bad = set(g.blocking()) | g.cliffs | {c for v in g.rocks.values() for c in v}
ore = {c for v in g.resources.values() for c in v}
taken = {}
for n in ("whole2", "nuclear_new"):
    l = read_layout(os.path.join(MOD, n + ".fkp"))
    for e in l.entities.values():
        for c in l.cells(cat, e): taken[c] = n
kept = {c: n for n, b in G.ROOM.items() for c in box(*b)}
kept.update({c: "second cluster" for c in box(231, -36, 277, 56)})
def shifted(name, at, prefix):
    rows = []
    for line in open(os.path.join(MOD, name + ".fkp")).read().split("\n"):
        f = line.split(" ")
        if f[0] == "e":
            x, y = map(int, f[3].split(",")); f[1] = prefix + f[1].replace("/", "_"); f[3] = f"{x + at[0]},{y + at[1]}"; rows.append(" ".join(f))
    return rows
def report(label, cells):
    hit = {n: sum(taken.get(c) == n for c in cells) for n in ("whole2", "nuclear_new")}
    print(f"{label:14} x {min(x for x, y in cells)}..{max(x for x, y in cells)} y {min(y for x, y in cells)}..{max(y for x, y in cells)}: "
          f"water/cliff/rock {len(cells & bad)}, ore {len(cells & ore)}, trees {sum(c in g.trees for c in cells)}, standing {hit}, kept {sorted({kept[c] for c in cells if c in kept})}")
if ACCU is None:     # the accumulator bench: the free place (a tile clear all round) nearest the robot works' battery belt
    w, h = 8, 10
    free = lambda x, y: not any(c in bad or c in taken or c in kept or c in ore for c in box(x - 2, y - 1, x + w - 1, y + h - 1))
    ACCU = min(((abs(x - 190) + abs(y + 40), x, y) for x in range(160, 300) for y in range(-100, 40) if free(x, y)))[1:]
rows = shifted("works2", AT, "w_") + shifted("works2-accu", ACCU, "a_")
src = os.path.join(MOD, "works2-taps.fk")
open(src, "w").write("import TapE1, TapE2, TapE4 from \"../../keystone/blocks/lanes.fk\"\n" +
                     "".join(f"{n} = {t}<item={item}> @({x}, {y})\n" for n, (x, y, t, item, _) in TAPS.items()))
d = elaborate(src); taps = standing_layout(d)
for k, e in taps.entities.items():
    x, y = taps.xy(e); d_ = taps.dir(e)
for n in TAPS:
    report("tap " + n, {c for k, e in taps.entities.items() if k.startswith(n + "/") for c in taps.cells(cat, e)})
path = os.path.join(MOD, "works2-site.fkp")
open(path, "w").write("\n".join(["fkp 3 works2-site", "area box -64,-512,640,512"] + rows) + "\n")
site = read_layout(path)
for pre, label in (("w_", "works2"), ("a_", "accumulators")):
    report(label, {c for k, e in site.entities.items() if k.startswith(pre) for c in site.cells(cat, e)})
# the corridor: each taken belt goes east on its tap's row y+4, down a column of its own, and east into its port
col = {"fe": 155, "br": 153, "cu": 151, "gc": 149, "rc": 147, "st": 145}
for n, (x, y, t, item, row) in TAPS.items():
    a, b = y + 4, AT[1] + row
    report("way " + n, box(col[n], a, col[n], b) | box(col[n], b, AT[0] - 1, b))
# roboports: the hands at the stock chests read the network, so the block's chests must lie in it: five along the block's south
# side and a chain from the works' bench ports down to them, each moved to the nearest free 4 x 4
used = set(taken) | set(bad) | set(kept) | {c for k, e in site.entities.items() for c in site.cells(cat, e)}
ports = []
for wx, wy in [(184, 228), (184, 276), (184, 324), (184, 372)] + [(AT[0] + 10 + 40 * k, AT[1] + 58) for k in range(5)]:
    x, y = min(((abs(x - wx) + abs(y - wy), x, y) for x in range(wx - 8, wx + 9) for y in range(wy - 6, wy + 3) if not box(x, y, x + 3, y + 3) & used))[1:]
    used |= box(x, y, x + 3, y + 3); ports.append((x, y))
print("roboports (north-west cells):", ports)
findings = check_ground(site, g)
print("check_ground on middle.ground:", len(findings), [f.msg[:150] for f in findings[:5]])
print("block at", AT, "accumulators at", ACCU)
for n, (x, y, t, item, row) in TAPS.items():
    print(f"lane {item}: now ends row {OLD_END[n]}, laid on to {y + 15} (+{y + 15 - OLD_END[n]} rows); port ({AT[0]}, {AT[1] + row})")
for n, row in (("iron-ore", 12), ("processing-unit", 24), ("water", 33), ("lubricant", 36)): print(f"port {n}: ({AT[0]}, {AT[1] + row})")
