"""Compile a reactor block: python3.12 keystone/bench/nuclear_make.py N [HOT=700]  -> .game/mod/nuclear-N.fkp
The block's origin is 0,0; offshore pumps are left to the bench's infinity pipe."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
n = int(sys.argv[1]); hot = int(sys.argv[2]) if len(sys.argv) > 2 else 700
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", "nuclear-top.fk")
open(src, "w").write(f'import Reactor from "../../keystone/blocks/nuclear.fk"\nr = Reactor<n={n}, hot={hot}> @(0, 0)\n')
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True))))
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
w = place_wires(d, r.layout)
for x in w.findings: print("  ", "wire", x.code, x.msg[:300])
lay = w.layout
for x in check_power_budget(lay, ids=power_ids(d, lay)): print("  ", x.code, x.msg[:300])
write_layout(lay, os.path.join(ROOT, ".game", "mod", f"nuclear-{n}.fkp"))
print("nuclear", n, "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces")
print(power_budget(lay))
