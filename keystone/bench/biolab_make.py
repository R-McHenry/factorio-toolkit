"""Compile the biolabs: python3.12 keystone/bench/biolab_make.py N [plain|productivity-module[-2|-3]]
-> .game/mod/biolab-N[-mK].fkp (the copper wires between the segments added)."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
n = int(sys.argv[1]); module = sys.argv[2] if len(sys.argv) > 2 else "plain"
force(research="logistics,biolab,logistic-robotics,construction-robotics,logistic-system")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
tag = "" if module == "plain" else "-m" + (module[-1] if module[-1].isdigit() else "1")
src = os.path.join(ROOT, ".game", "mod", f"biolab-top-{n}{tag}.fk")
body = f"b = Biolabs<n={n}> @(0, 0)\n" if module == "plain" else f"b = BiolabsModules<n={n}, mod={module}> @(0, 0)\n"
name = "Biolabs" if module == "plain" else "BiolabsModules"
open(src, "w").write(f'import {name} from "../../keystone/blocks/biolabs.fk"\n' + body)
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t)
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print("   ERR", x.code, x.where, x.msg[:250])
w = place_wires(d, r.layout)
out = os.path.join(ROOT, ".game", "mod", f"biolab-{n}{tag}.fkp")
write_layout(w.layout, out)
text = open(out).read().rstrip("\n").split("\n")
keys = {l.split()[1] for l in text if l.startswith("e ")}
def key(k, lab):
    found = [x for x in keys if x.startswith(f"b/row/{k}/") and x.endswith("/" + lab)]
    assert len(found) == 1, (k, lab, found, sorted(keys)[:5]); return found[0]
for k in range(n):
    text.append(f"w 0 copper {key(k, 'pn')} {key(k, 'ps')}")
    if k: text += [f"w 0 copper {key(k - 1, p)} {key(k, p)}" for p in ("pn", "ps")]
open(out, "w").write("\n".join(text) + "\n")
print(n, module, "complete" if j.verdict.complete else j.verdict, len(w.layout.entities), "pieces")
for f in check_power_budget(read_layout(out), ids=power_ids(d, w.layout)): print("   power:", f.code, f.msg[:150])
