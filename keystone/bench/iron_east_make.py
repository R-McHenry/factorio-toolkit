"""Compile the eastern iron district on its real ground.
    python3.12 keystone/bench/iron_east_make.py [OLD.fkp]   -> .game/mod/iron-east.fkp  (OLD: what stands, to change over with fewest cells)
Nothing is laid on water, a cliff or a rock; trees are left to the paste."""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
T = time.time()
def say(*a): print(f"[{time.time() - T:5.1f}]", *a, flush=True)
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "east.ground"))
off = frozenset(set(g.blocking()) | g.cliffs | {c for cells in g.rocks.values() for c in cells})
d = elaborate(os.path.join(ROOT, "keystone", "fields", "iron_east.fk")); t = asks(d)
say("elaborated")
opts = Options(keep_off=off, effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))
start = standing_layout(d)
old = sys.argv[1] if len(sys.argv) > 1 else None      # a layout that stands: grow from it, moving as little as can be
plan = None
if old:
    cat0 = Catalog.load()
    mine = {c for e in start.entities.values() for c in start.cells(cat0, e)}       # the design's own pieces
    stood = standing_layout(d, old)
    under = [k for k, e in stood.entities.items() if k not in start.entities and set(stood.cells(cat0, e)) & mine]
    stood = stood.with_entities(remove=under)      # routes of the old file that now lie under a piece of the design
    plan = plan_routes(d, stood, t, options=opts); start = plan.layout
r = route(d, start, t, options=opts, plan=plan)
say("routed")
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
say("verdict", "complete" if j.verdict.complete else j.verdict)
wired = place_wires(d, r.layout, keep_off=off)      # the steel row's backstop: sensor to gate
for x in wired.findings: print("   wire", x.code, x.msg[:300])
layout = wired.layout
cat = Catalog.load()
hit = [(k, c) for k, e in layout.entities.items() for c in layout.cells(cat, e) if c in off]
say("pieces on water, cliff or rock:", hit[:8] or "none")
poles = [k for k, e in layout.entities.items() if e.name.endswith("electric-pole")]
cover = place_poles(layout, pole="medium-electric-pole", standing=poles, keep_off=off)
for x in cover.findings: print("   cover", x.code, x.msg[:300])
layout = merge(layout, cover.layout)
say("poles added", len(cover.layout.entities))
for x in check_power_budget(layout, ids=power_ids(d, layout)):
    print("  ", x.code, x.msg[:200])
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
dry = [f for f in check_ground(layout, g) if "dry-drill" in f.msg]; print("  drills over no ore, which the game will refuse:", len(dry))
write_layout(layout, os.path.join(ROOT, ".game", "mod", "iron-east.fkp"))
from collections import Counter
say("written", len(layout.entities), dict(Counter(e.name for e in layout.entities.values())))
