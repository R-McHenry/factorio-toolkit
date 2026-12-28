"""Compile the Gleba pack chain: python3.12 keystone/bench/gleb_make.py chain N -> .game/mod/gleb-chain-N.fkp
N segments side by side, their copper wires and the join between neighbours added."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
kind, n = sys.argv[1], int(sys.argv[2])
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", f"gleb-top-{kind}-{n}.fk")
open(src, "w").write('import ChainSeg from "../../keystone/blocks/gleb_chain.fk"\n' + "".join(f"s{k} = ChainSeg @({38 * k}, 0)\n" for k in range(n)))
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t)
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print("   ERR", x.code, x.where, x.msg[:250])
w = place_wires(d, r.layout)
for x in w.findings: print("   wire", x.code, x.msg[:200])
out = os.path.join(ROOT, ".game", "mod", f"gleb-{kind}-{n}.fkp")
write_layout(w.layout, out)
# copper: the segment's own trees, and one wire from the last pole of the upper row to the neighbour's first
text = open(out).read().rstrip("\n").split("\n")
keys = {l.split()[1] for l in text if l.startswith("e ")}
def key(k, lab):
    found = [x for x in keys if x == f"s{k}/b/{lab}" or (x.startswith(f"s{k}/") and x.endswith("/" + lab))]
    assert len(found) == 1, (k, lab, found, sorted(keys)[:5]); return found[0]
pairs = [l.split() for l in open(os.path.join(ROOT, "keystone", "blocks", "ents", "gleb_chain.wires")).read().split("\n") if l]
for k in range(n):
    text += [f"w 0 copper {key(k, a)} {key(k, b)}" for a, b in pairs]
    if k: text.append(f"w 0 copper {key(k - 1, 'm5')} {key(k, 'm0')}")
open(out, "w").write("\n".join(text) + "\n")
print(kind, n, "complete" if j.verdict.complete else j.verdict, len(w.layout.entities), "pieces,", sum(1 for x in w.layout.wires), "circuit wires")
for f in check_power_budget(read_layout(out), ids=power_ids(d, w.layout)): print("   power:", f.code, f.msg[:200])
