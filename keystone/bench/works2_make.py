"""Compile the second works and its accumulator bench: python3.12 keystone/bench/works2_make.py  -> .game/mod/works2.fkp, works2-accu.fkp"""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
MOD = os.path.join(ROOT, ".game", "mod"); os.makedirs(MOD, exist_ok=True)
for name, module in (("works2", "Works2"), ("works2-accu", "Accumulators")):
    t0 = time.time()
    src = os.path.join(MOD, name + ".fk")
    open(src, "w").write(f'import {module} from "../../keystone/blocks/works2.fk"\nw = {module} @(0, 0)\n')
    d = elaborate(src); t = asks(d)
    r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))); j = judge(d, r.layout, t, routed=r)
    print(name, "verdict", "complete" if j.verdict.complete else j.verdict)
    seen = 0
    for x in (*d.findings, *j.findings):
        if not x.warning:
            seen += 1
            if seen <= 25: print("  ", x.code, x.where, x.msg[:300])
    print("errors", seen)
    w = place_wires(d, r.layout)
    for x in w.findings: print("  wire", x.code, x.msg[:200])
    lay = w.layout
    c = place_poles(lay, pole="medium-electric-pole", standing=[k for k, e in lay.entities.items() if e.name.endswith("electric-pole")])
    lay = merge(lay, c.layout)
    for x in (*c.findings, *check_power_budget(lay, ids=power_ids(d, lay))): print("  ", x.code, x.msg[:250])
    write_layout(lay, os.path.join(MOD, name + ".fkp"))
    print(len(lay.entities), "pieces, poles added", len(c.layout.entities), "secs", round(time.time() - t0))
    print(power_budget(lay))
