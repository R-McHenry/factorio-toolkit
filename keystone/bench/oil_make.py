"""Compile the oil and plastic supplies: python3.12 keystone/bench/oil_make.py refinery|plastic N  -> .game/mod/oil-KIND-N.fkp"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
kind, n = sys.argv[1], int(sys.argv[2])
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", f"oil-top-{kind}.fk")
file, mod = ("oil", "Refinery") if kind == "refinery" else ("plastic", "Plastic")
open(src, "w").write(f'import {mod} from "../../keystone/blocks/{file}.fk"\nc = {mod}<n={n}> @(0, 0)\n')
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True))))
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print("  ", "ERR", x.code, x.where, x.msg[:300])
w = place_wires(d, r.layout)
for x in (*w.findings,): print("  ", "wire", x.code, x.msg[:300])
lay = w.layout
for x in check_power_budget(lay, ids=power_ids(d, lay)): print("  ", x.code, x.msg[:300])
write_layout(lay, os.path.join(ROOT, ".game", "mod", f"oil-{kind}-{n}.fkp"))
print(kind, n, "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces")
print(power_budget(lay))
