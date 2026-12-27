"""Compile the western copper district on its real ground.
    python3.12 keystone/bench/copper_west_make.py        -> .game/mod/copper-west.fkp
Nothing is laid on water, a cliff or a rock (keystone/fields/copper_west.ground, read with full rocks); trees are left to the
paste; every drill has ore under it (check_ground)."""
import os, sys, time
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research=["logistics", "advanced-material-processing-2"])
T = time.time()
def say(*a): print(f"[{time.time() - T:5.1f}]", *a, flush=True)
MOD = os.path.join(ROOT, ".game", "mod")
cat = Catalog.load()
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "copper_west.ground"))
ground = set(g.blocking()) | g.cliffs | {c for v in g.rocks.values() for c in v}
def cells_of(layout): return {c for e in layout.entities.values() for c in layout.cells(cat, e)}
others = cells_of(read_layout(os.path.join(MOD, "whole2.fkp"))) | cells_of(read_layout(os.path.join(MOD, "nuclear_new.fkp")))
off = frozenset(ground | others)
d = elaborate(os.path.join(ROOT, "keystone", "fields", "copper_west.fk")); t = asks(d)
say("elaborated", len(d.findings), "findings")
start = standing_layout(d)
both = [(k, c) for k, e in start.entities.items() for c in start.cells(cat, e) if c in off]
say("pieces of the design on ground or others:", both[:10] or "none")
r = route(d, start, t, options=Options(keep_off=off, effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt"))))
say("routed")
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if x.code != "unmated": print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
say("verdict", "complete" if j.verdict.complete else j.verdict)
layout = r.layout
poles = [k for k, e in layout.entities.items() if e.name.endswith("electric-pole")]
cover = place_poles(layout, pole="medium-electric-pole", standing=poles, keep_off=off)
for x in cover.findings[:20]: print("   cover", x.code, x.msg[:300])
layout = merge(layout, cover.layout)
say("poles added", len(cover.layout.entities))
for x in check_power_budget(layout, ids=power_ids(d, layout)): print("  ", x.code, x.msg[:200])
for b in power_budget(layout):
    print("  grid", b.grid, "draw %.2f MW" % (b.draw_w / 1e6), dict((n, (k, round(w / 1e6, 2))) for n, k, w in b.consumers))
found = check_ground(layout, g)
for f in found[:10]: print("  ground", f.where, f.msg[:250])
say("ground findings", len(found))
hit = [(k, c) for k, e in layout.entities.items() for c in layout.cells(cat, e) if c in off]
say("pieces on water, cliff, rock or another's cells:", hit[:8] or "none")
write_layout(layout, os.path.join(MOD, "copper-west.fkp"))
say("written", len(layout.entities), dict(Counter(e.name for e in layout.entities.values())))
