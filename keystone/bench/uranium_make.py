"""Compile the uranium supply: python3.12 keystone/bench/uranium_make.py  -> .game/mod/uranium.fkp
The mine stands west of the plant (its ore port meets the plant's), two U-238 stores above the plant's belt end."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", "uranium-top.fk")
open(src, "w").write('''import UraniumMine4, UraniumPlant, UraniumStore from "../../keystone/blocks/uranium.fk"
m = UraniumMine4 @(0, 33)
p = UraniumPlant @(29, 36)
s1 = UraniumStore @(59, 22)
s2 = UraniumStore @(59, 2)
''')
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True))))
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
w = place_wires(d, r.layout)
for x in w.findings: print("  ", "wire", x.code, x.msg[:300])
lay = w.layout
for x in check_power_budget(lay, ids=power_ids(d, lay)): print("  ", x.code, x.msg[:300])
write_layout(lay, os.path.join(ROOT, ".game", "mod", "uranium.fkp"))
print("uranium", "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces")
print(power_budget(lay))
