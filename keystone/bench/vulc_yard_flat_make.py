"""python3.12 keystone/bench/vulc_yard_flat_make.py -> .game/mod/vulc_yard_flat.fkp (the half yard on flat ground)"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
d = elaborate(os.path.join(ROOT, "keystone", "bench", "vulc_yard_flat.fk")); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt"))))
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning and x.code != "unmated": print("  ", "ERR", x.code, x.where, x.msg[:200])
w = place_wires(d, r.layout, pole="medium-electric-pole")
lay = w.layout
c = place_poles(lay, pole="medium-electric-pole", standing=[k for k, e in lay.entities.items() if e.name.endswith("electric-pole")])
lay = merge(lay, c.layout)
for x in (*c.findings, *check_power_budget(lay, ids=power_ids(d, lay))): print("  ", x.code, x.msg[:300])
write_layout(lay, os.path.join(ROOT, ".game", "mod", "vulc_yard_flat.fkp"))
print("yard flat", "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces")
