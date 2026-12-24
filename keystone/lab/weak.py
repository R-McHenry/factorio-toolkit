"""How often a flight's railguns lacked the energy for a shot, and how it ended: weak.py BENCH/RUN ..."""
import json, sys
for a in sys.argv[1:]:
    b, r = a.split("/"); L = [json.loads(l) for l in open(f".game/rig-{b}/{r}.jsonl")]; W = [o.get("weak", 0) for o in L if not o.get("lost")]; o = [x for x in L if not x.get("lost")][-1]
    print(a, "LOST" if L[-1].get("lost") else "", f"at {o.get('at') or round(o.get('d') or 0, 3)}", "min", round(o["min"], 1), "| weak railguns, mean", round(sum(W) / len(W), 1), "most", max(W), "| guns", o["n"], "floor", o["tiles"], "hub", round(o["hub"]), "| least hub", round(min(x["hub"] for x in L if not x.get("lost"))))
