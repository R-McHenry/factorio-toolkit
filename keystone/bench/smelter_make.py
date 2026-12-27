"""Compile a smelter row: python3.12 keystone/bench/smelter_make.py plates|steel N [ore plate]  -> .game/mod/smelter-KIND-N.fkp"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
kind, n = sys.argv[1], int(sys.argv[2])
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", "smelter-top.fk")
top = f'Plates<n={n}>' if kind == "plates" else f'Steel<n={n}>'
if len(sys.argv) > 4: top = f'Plates<ore={sys.argv[3]}, plate={sys.argv[4]}, n={n}>'
open(src, "w").write(f'import {kind.title()} from "../../keystone/blocks/smelter.fk"\nc = {top} @(0, 0)\n')
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True)))); j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
for x in check_power_budget(r.layout, ids=power_ids(d, r.layout)):
    print("  ", x.code, x.msg[:300])
write_layout(r.layout, os.path.join(ROOT, ".game", "mod", f"smelter-{kind}-{n}.fkp"))
print(kind, n, "complete" if j.verdict.complete else j.verdict, len(r.layout.entities), "pieces")
print(power_budget(r.layout))
