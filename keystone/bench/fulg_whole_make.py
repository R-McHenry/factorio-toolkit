"""The join from the sorter's lanes (west edge at X=1400) to the pack segments (east edge at 1373), and the four scrap
belts from the mine strips down into the sorter. python3.12 keystone/bench/fulg_whole_make.py -> .game/mod/fulg-join.fkp"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fulg_gen_info import GOODS, lane_row
S, P, PY = 1400, 1330, 20
PACK = {"iron-gear-wheel": 0, "copper-cable": 2, "ice": 4, "holmium-ore": 6, "stone": 8, "battery": 14, "electronic-circuit": 16, "plastic-bar": 24}
lanes = {item: lane_row(i) for i, (item, e) in enumerate(GOODS)}
force(research="logistics")
src = os.path.join(ROOT, ".game", "mod", "fulg-top-join.fk")
text = ""
for n, (item, y) in enumerate(PACK.items()):
    text += f"port a{n}: in {item} @({S - 1}, {lanes[item]}, e) rate=2/s\nport b{n}: out {item} @({P + 44}, {PY + y}, w) rate=2/s\nnet n{n}: a{n} -> b{n}\n"
open(src, "w").write(text)
d = elaborate(src); t = asks(d)
off = frozenset((x, y) for x in range(P - 10, S + 20) for y in range(-30, 100) if not (P + 44 <= x <= S - 1 and 0 <= y <= 80))
r = route(d, standing_layout(d), t, options=Options(keep_off=off, effort=Scoped(default=Effort(lanes=False, ground=True))))
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print("  ", "ERR", x.code, x.where, x.msg[:250])
write_layout(r.layout, os.path.join(ROOT, ".game", "mod", "fulg-join.fkp"))
print("join", "complete" if j.verdict.complete else j.verdict, len(r.layout.entities), "pieces")
