"""What a stretch cost a ship: pieces gone and spares spent, by kind. losses.py BENCH/RUN ... (compares the first reading with the last)"""
import json, sys
from collections import Counter
for a in sys.argv[1:]:
    b, r = a.split("/"); L = [json.loads(l) for l in open(f".game/rig-{b}/{r}.jsonl")]; G = [o for o in L if not o.get("lost")]; o, z = G[0], G[-1]; c = Counter()
    for k, v in (z["ghosts"].items() if isinstance(z["ghosts"], dict) else ()): c[k.split()[0]] += v
    for k in ("gun-turret", "railgun-turret", "fast-transport-belt", "space-platform-foundation"): c[k] += o["hold"][k] - z["hold"][k]
    c["bays"] = o["n"].get("cargo-bay", 0) - z["n"].get("cargo-bay", 0)
    print(a, "LOST" if L[-1].get("lost") else "ok", f"{o.get('d') or 0:.2f} to {z.get('d') or 1:.2f}", {k: v for k, v in c.items() if v}, "least hub", round(min(x["hub"] for x in G)))
