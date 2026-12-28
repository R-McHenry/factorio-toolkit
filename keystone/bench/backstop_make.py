"""Compile a smelter row plain, with its backstop, or (plates) with the splitter sensor that was tried first:
python3.12 keystone/bench/backstop_make.py plates|steel N [back|split]   -> .game/bstop/mod/KIND-N[-back|-split].fkp"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
kind, n, var = sys.argv[1], int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else ""
force(research="logistics-2")
out = os.path.join(ROOT, ".game", "bstop", "mod"); os.makedirs(out, exist_ok=True)
name = kind.title() + ("Backstop" if var == "back" else "")
src = os.path.join(out, "top.fk")
text = f'import {name} from "../../../keystone/blocks/smelter.fk"\nc = {name}<n={n}> @(0, 0)\n'
if var == "split":
    text = f'''import Plates from "../../../keystone/blocks/smelter.fk"
import BackstopSensor, BackstopGate from "../../../keystone/blocks/backstop.fk"
module Split box (-3, 0) ({5 + 6 * n}, 12) {{
  row = Plates<n={n}> @(0, 0)
  end = BackstopSensor<item=iron-plate> @(-1, 6, rot 2)
  feed = BackstopGate<item=iron-plate> @(-1, 4)
  wire bs red: end.read -> feed.gate
  port ore: in iron-ore @(-3, 4, w) rate={3.75 * n}/s
  port coal: in coal @(-3, 8, w) rate={0.135 * n}/s
  port out: out iron-plate @(-3, 6, w) rate={3.75 * n}/s
  net o: ore -> feed.i
  net f: feed.o -> row.ore
  net c: coal -> row.coal
  net p: row.out -> end.i
  net e: end.o -> out
}}
c = Split @(0, 0)
'''
open(src, "w").write(text)
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))); j = judge(d, r.layout, t, routed=r)
w = place_wires(d, r.layout)
for x in (*d.findings, *j.findings, *w.findings):
    if not x.warning: print("  ERR", x.code, x.where, x.msg[:300])
for x in check_power_budget(w.layout, ids=power_ids(d, w.layout)):
    if x.code != "no-source": print("  ", x.code, x.msg[:300])
write_layout(w.layout, os.path.join(out, f"{kind}-{n}{'-' + var if var else ''}.fkp"))
print(kind, n, var or "plain", "complete" if j.verdict.complete else j.verdict, len(w.layout.entities), "pieces")
