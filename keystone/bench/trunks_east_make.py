"""Compile the eastern trunks on their real ground.
    python3.12 keystone/bench/trunks_east_make.py      -> .game/mod/trunks-east.fkp
The router keeps off water, cliffs, rocks, ore, the core's ground, the two districts and the power plant; the districts'
and the power plant's cells are read from their layouts (.game/mod/iron-east.fkp, copper-east.fkp, power-4-4.fkp)."""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
T = time.time()
def say(*a): print(f"[{time.time() - T:6.1f}]", *a, flush=True)
MOD = os.path.join(ROOT, ".game", "mod")
def box(x0, y0, x1, y1): return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
def rock(name, x, y):  # a margin round each rock, more than read_terrain now needs; kept so the layout stays as measured
    rx, ry = (2, 1) if name == "huge-rock" else (1, 1)
    return box(x - rx, y - ry, x + rx, y + ry)
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "middle.ground"))
ground = set(g.blocking()) | g.cliffs | {c for n, cells in g.rocks.items() for x, y in cells for c in rock(n, x, y)}
cat = Catalog.load()
def cells_of(layout): return {c for e in layout.entities.values() for c in layout.cells(cat, e)}
others = set()
for name in ("iron-east", "copper-east", "power-4-4"):
    others |= cells_of(read_layout(os.path.join(MOD, name + ".fkp")))
ore = {c for name, cells in g.resources.items() if name != "coal" for c in cells}
# the core's footprint and its room to grow (core.fk's modules; core_gen.py ROOM): nothing east of x 312 above y 130.
# The lake at x 344..426, y -400..-224 leaves no way north of the core, so the trunks pass between x 312 and 342.
core = box(66, -255, 312, 130) | box(66, 130, 410, 285)
# The way in from the east to the makers not fed stays free: iron a0 (row -299) and a3 (row -290), copper a2 and a3
# (rows -271, -268). The router chooses which of a join's ports a net takes, and these cells are what it was found to bear.
later = {(80, -296), (80, -290), (86, -271), (86, -268)}
off = frozenset(ground | others | ore | core | later)
d = elaborate(os.path.join(ROOT, "keystone", "fields", "trunks_east.fk")); t = asks(d)
say("elaborated")
opts = Options(keep_off=off, effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))
# Routed all at once the router finds no way for one trunk (steel, or iron), so: the ore trunks and steel first, with the
# cells of coal's ports held free for it, then coal with those kept (the toolkit's own plan).
held = {(x + dx, y + dy) for x, y in ((114, -256), (445, -84), (445, -166)) for dx, dy in ((0, 0), (0, -1) if y == -256 else (-1, 0))}
first = route(d, standing_layout(d), t, options=Options(keep_off=off | held, only=("fe1", "clane0", "steel"), effort=opts.effort))
say("iron, copper and steel routed")
r = route(d, first.layout, t, options=opts, plan=plan_routes(d, first.layout, t, options=opts))
say("routed")
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if x.code != "unmated": print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
say("verdict", "complete" if j.verdict.complete else j.verdict)
layout = r.layout
hit = [(k, c) for k, e in layout.entities.items() for c in layout.cells(cat, e) if c in ground | others]
say("pieces on water, cliff, rock or another's cells:", len(hit), hit[:8])
poles = [k for k, e in layout.entities.items() if e.name.endswith("electric-pole")]
cover = place_poles(layout, pole="medium-electric-pole", standing=poles, keep_off=off)
for x in cover.findings: print("   cover", x.code, x.msg[:300])
layout = merge(layout, cover.layout)
say("poles added", len(cover.layout.entities))
for x in check_power_budget(layout, ids=power_ids(d, layout)):
    print("  ", x.code, x.msg[:200])
write_layout(layout, os.path.join(MOD, "trunks-east.fkp"))
from collections import Counter
say("written", len(layout.entities), dict(Counter(e.name for e in layout.entities.values())))
