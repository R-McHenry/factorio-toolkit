"""Compile a steam block with its pumps: python3.12 keystone/bench/steam_make.py N PUMPS  -> .game/mod/steam-N-PUMPS.fkp
The block's origin is 0,0; the pumps stand on a shore five cells west of it, water to their west."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
n, p = int(sys.argv[1]), int(sys.argv[2])
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", "steam-top.fk")
top = 'import OffshorePump from "power.fk"\nimport Steam from "../../keystone/blocks/steam.fk"\n'
top += f's = Steam<n={n}> @(0, 0)\n'
for i in range(p): top += f'p{i} = OffshorePump @(-5, {11 - 2 * i}, rot 3)\n'
top += "net water: " + ", ".join(f"p{i}.out" for i in range(p)) + " -> s.water\n"
open(src, "w").write(top)
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(ground=True, tier="fast-transport-belt"))))
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if x.code not in ("unmated", "no-rate"): print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
for x in check_power_budget(r.layout, ids=power_ids(d, r.layout)):
    print("  ", x.code, x.msg[:200])
write_layout(r.layout, os.path.join(ROOT, ".game", "mod", f"steam-{n}-{p}.fkp"))
print("steam", n, p, "complete" if j.verdict.complete else j.verdict, len(r.layout.entities), "pieces")
print(power_budget(r.layout))
