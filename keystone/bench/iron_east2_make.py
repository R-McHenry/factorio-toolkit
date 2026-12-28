"""Compile the second eastern iron district on its real ground.
    python3.12 keystone/bench/iron_east2_make.py [OLD.fkp]   -> .game/mod/iron-east2.fkp  (OLD: what stands, to change over with fewest cells)
Nothing is laid on water or a cliff, or on another's cells (phase one, the nuclear piece, the western copper); belts and
furnaces keep off rocks too (the robots clear the rocks under the drills). Every drill has ore under it (check_ground)."""
import os, sys, time
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
T = time.time()
def say(*a): print(f"[{time.time() - T:5.1f}]", *a, flush=True)
MOD = os.path.join(ROOT, ".game", "mod")
cat = Catalog.load()
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "east.ground"))
def cells_of(layout): return {c for e in layout.entities.values() for c in layout.cells(cat, e)}
others = set()
for name in ("whole2", "nuclear_new", "copper-west-new"):
    others |= cells_of(read_layout(os.path.join(MOD, name + ".fkp")))
hard = set(g.blocking()) | g.cliffs
rocks = {c for v in g.rocks.values() for c in v}
off = frozenset(hard | rocks | others)
d = elaborate(os.path.join(ROOT, "keystone", "fields", "iron_east2.fk")); t = asks(d)
say("elaborated", len(d.findings), "findings")
start = standing_layout(d)
both = [(k, c) for k, e in start.entities.items() for c in start.cells(cat, e) if c in hard | others]
say("pieces of the design on water, cliffs or others:", both[:10] or "none")
opts = Options(keep_off=off, effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))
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
    if x.code != "unmated": print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
say("verdict", "complete" if j.verdict.complete else j.verdict)
wired = place_wires(d, r.layout, keep_off=off)      # the steel row's backstop: sensor to gate
for x in wired.findings: print("   wire", x.code, x.msg[:300])
layout = wired.layout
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
hit = [(k, c, e.name) for k, e in layout.entities.items() for c in layout.cells(cat, e) if c in hard | others]
say("pieces on water, cliff or another's cells:", hit[:8] or "none")
say("pieces other than drills on a rock:", [(k, c) for k, e in layout.entities.items() if e.name != "electric-mining-drill"
                                           for c in layout.cells(cat, e) if c in rocks][:8] or "none")
write_layout(layout, os.path.join(MOD, "iron-east2.fkp"))
c = [c for e in layout.entities.values() for c in layout.cells(cat, e)]
say("x", min(x for x, y in c), max(x for x, y in c), "y", min(y for x, y in c), max(y for x, y in c))
say("written", len(layout.entities), dict(Counter(e.name for e in layout.entities.values())))
