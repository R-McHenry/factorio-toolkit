"""Compile the works: python3.12 keystone/bench/works_make.py [NAME [GOOD ...]]  -> .game/mod/NAME.fkp
NAME alone is the phase-one works; each GOOD is a bench module put at its east end, in order."""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
name, extra = (sys.argv[1] if len(sys.argv) > 1 else "works"), sys.argv[2:]
t0 = time.time()
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", name + ".fk")
lines = ['import Works, Bench from "../../keystone/blocks/works.fk"', "w = Works @(0, 0)"]
W = int(open(os.path.join(ROOT, "keystone", "blocks", "works.fk")).read().split("module Works box (0, 0) (")[1].split(",")[0]) + 1
prev = "w"
for k, good in enumerate(extra):
    lines.insert(0, f'import {good} from "../../keystone/blocks/works.fk"')
    lines.append(f"x{k} = Bench<good={good}> @({W + 10 * k}, 0)")
    lines += [f"net e{k}_{r}: {prev}.o{r} -> x{k}.i{r}" for r in range(9)]
    prev = f"x{k}"
open(src, "w").write("\n".join(lines) + "\n")
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))); j = judge(d, r.layout, t, routed=r)
print("verdict", "complete" if j.verdict.complete else j.verdict)
seen = 0
for x in (*d.findings, *j.findings):
    if not x.warning:
        seen += 1
        if seen <= 25: print("  ", x.code, x.where, x.msg[:250])
print("errors", seen)
is_pole = lambda e: e.name.endswith("electric-pole")
c = place_poles(r.layout, pole="medium-electric-pole", standing=[k for k, e in r.layout.entities.items() if is_pole(e)])
lay = merge(r.layout, c.layout)
for x in (*c.findings, *check_power_budget(lay, ids=power_ids(d, lay))):
    print("  ", x.code, x.msg[:250])
write_layout(lay, os.path.join(ROOT, ".game", "mod", name + ".fkp"))
print(len(lay.entities), "pieces, poles added", len(c.layout.entities), "secs", round(time.time() - t0))
print(power_budget(lay))
