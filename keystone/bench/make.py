"""Compile the circuit supply: python3.12 keystone/bench/make.py N BELT  -> .game/mod/circuits-N-BELT.fkp"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
n, belt = int(sys.argv[1]), sys.argv[2]
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", "top.fk")
open(src, "w").write(f'import Circuits from "../../keystone/blocks/circuits.fk"\nc = Circuits<n={n}, belt={belt}> @(0, 0)\n')
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True)))); j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print("  ", x.code, x.where, x.msg[:300])
is_pole = lambda e: e.name.endswith("electric-pole")
c = place_poles(r.layout, pole="medium-electric-pole", standing=[k for k, e in r.layout.entities.items() if is_pole(e)])
lay = merge(r.layout, c.layout)
for x in (*c.findings, *check_power_budget(lay, ids=power_ids(d, lay))):
    print("  ", x.code, x.msg[:300])
write_layout(lay, os.path.join(ROOT, ".game", "mod", f"circuits-{n}-{belt}.fkp"))
print(n, belt, "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces")
print(power_budget(lay))
