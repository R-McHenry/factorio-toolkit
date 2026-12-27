"""Compile the science block: python3.12 keystone/bench/science_make.py N [PREV.fkp]  -> .game/mod/science-N.fkp (-grown with PREV)"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
n = int(sys.argv[1]); prev = sys.argv[2] if len(sys.argv) > 2 else None   # prev: the .fkp that stands, to grow from
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", "science-top.fk")
open(src, "w").write(f'import Science from "../../keystone/blocks/science.fk"\nc = Science<n={n}> @(0, 0)\n')
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d, prev) if prev else standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))); j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print("  ", x.code, x.where, x.msg[:300])
added = len(r.layout.entities)
if prev:   # the standing poles keep their wires (fk help compile: "keep the standing poles and their wires in the file you paste")
    import dataclasses
    r = dataclasses.replace(r, layout=dataclasses.replace(r.layout, wires=(*r.layout.wires, *read_layout(prev).wires)))
c = place_poles(r.layout, pole="medium-electric-pole", standing=[k for k, e in r.layout.entities.items() if e.name.endswith("electric-pole")])
lay = merge(r.layout, c.layout)
for x in (*c.findings, *check_power_budget(lay, ids=power_ids(d, lay))):
    print("  ", x.code, x.msg[:300])
write_layout(lay, os.path.join(ROOT, ".game", "mod", f"science-{n}{"-grown" if prev else ""}.fkp"))
print(n, "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces; poles added by the cover:", len(lay.entities) - added)
print(power_budget(lay))
