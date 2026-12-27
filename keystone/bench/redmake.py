"""Compile the red circuit supply: python3.12 keystone/bench/redmake.py N BELT  -> .game/mod/red-N-BELT.fkp"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
n, belt = int(sys.argv[1]), sys.argv[2]
pre = belt.replace("transport-belt", ""); under, split = pre + "underground-belt", pre + "splitter"
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", "red-top.fk")
open(src, "w").write(f'import RedCircuits from "../../keystone/blocks/red.fk"\nc = RedCircuits<n={n}, belt={belt}, under={under}, split={split}> @(0, 0)\n')
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier=belt)))); j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print("  ", x.code, x.where, x.msg[:300])
is_pole = lambda e: e.name.endswith("electric-pole")
c = place_poles(r.layout, pole="medium-electric-pole", standing=[k for k, e in r.layout.entities.items() if is_pole(e)])
lay = merge(r.layout, c.layout)
for x in (*c.findings, *check_power_budget(lay, ids=power_ids(d, lay))):
    print("  ", x.code, x.msg[:300])
write_layout(lay, os.path.join(ROOT, ".game", "mod", f"red-{n}-{belt}.fkp"))
print(n, belt, "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces")
print(power_budget(lay))
