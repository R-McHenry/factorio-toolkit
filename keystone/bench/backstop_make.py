"""Compile a smelter row plain or with its backstop: python3.12 keystone/bench/backstop_make.py plates|steel N [back]
-> .game/bstop/mod/KIND-N[-back].fkp"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
kind, n, back = sys.argv[1], int(sys.argv[2]), len(sys.argv) > 3
force(research="logistics-2")
out = os.path.join(ROOT, ".game", "bstop", "mod"); os.makedirs(out, exist_ok=True)
name = kind.title() + ("Backstop" if back else "")
src = os.path.join(out, "top.fk")
open(src, "w").write(f'import {name} from "../../../keystone/blocks/smelter.fk"\nc = {name}<n={n}> @(0, 0)\n')
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))); j = judge(d, r.layout, t, routed=r)
w = place_wires(d, r.layout)
for x in (*d.findings, *j.findings, *w.findings):
    if not x.warning: print("  ERR", x.code, x.where, x.msg[:300])
for x in check_power_budget(w.layout, ids=power_ids(d, w.layout)):
    if x.code != "no-source": print("  ", x.code, x.msg[:300])
write_layout(w.layout, os.path.join(out, f"{kind}-{n}{'-back' if back else ''}.fkp"))
print(kind, n, "back" if back else "plain", "complete" if j.verdict.complete else j.verdict, len(w.layout.entities), "pieces")
