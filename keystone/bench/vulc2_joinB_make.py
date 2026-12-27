"""python3.12 keystone/bench/vulc2_joinA_make.py  -> .game/mod/vulc2-joinB.fkp"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
d = elaborate(os.path.join(ROOT, "keystone", "bench", "vulc2_joinB.fk")); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt"))))
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print("  ", "ERR", x.code, x.where, x.msg[:300])
w = place_wires(d, r.layout, pole="medium-electric-pole")
lay = w.layout
c = place_poles(lay, pole="medium-electric-pole", standing=[k for k, e in lay.entities.items() if e.name.endswith("electric-pole")])
lay = merge(lay, c.layout)
for x in (*c.findings, *check_power_budget(lay, ids=power_ids(d, lay))): print("  ", x.code, x.msg[:300])
write_layout(lay, os.path.join(ROOT, ".game", "mod", "vulc2-joinB.fkp"))
print("joinB", "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces")
