"""What the game refused of a play's pastes, by paste and piece: a refused piece is no ghost, so nothing waits for it. python3.12 keystone/lab/refused.py BENCH/PLAN"""
import json, re, sys
from collections import Counter
b, p = sys.argv[1].split("/"); C, where = Counter(), {}
for l in open(f".game/{b}/plays/{p}.jsonl"):
    o = json.loads(l); c = o.get("changed")
    for f in (c.get("findings", []) if isinstance(c, dict) else []):
        if "refus" in f.get("code", "") or "not pasted" in f["msg"] or "not generated" in f["msg"]:
            why = re.search(r"\((.*)\); not pasted", f["msg"]); k = (re.sub(r"^game --file |@0,0.*", "", o["words"])[:46], f["msg"].split(" of paste")[0][:40], re.sub(r"-?\d+(\.\d+)?", "#", why[1])[:70] if why else f["msg"][:90]); C[k] += 1; where[k] = re.findall(r"at (-?\d+[.\d]*,-?\d+[.\d]*)", f["msg"])[:1]
for k, n in C.most_common(60): print(n, *k, *where[k], sep=" | ")
