"""The last reading of each flight, short: last.py BENCH/RUN ..."""
import json, sys
for a in sys.argv[1:]:
    b, r = a.split("/"); L = [json.loads(l) for l in open(f".game/rig-{b}/{r}.jsonl")]; lost = L[-1].get("lost"); o = L[-2] if lost else L[-1]
    d = lambda k: o[k] if isinstance(o.get(k), dict) else {}
    print(a, "LOST after" if lost else "", f"{o['min']:.0f} min", o.get("at") or f"{o.get('d') or 0:.2f}", "floor", o["tiles"], " ".join(f"{k.split('-')[0]} {v}" for k, v in d("n").items()), "| dry", d("low"), "| used", {k[:12]: round(v) for k, v in d("used").items()}, "| gone", d("ghosts"), "| hold", {k[:12]: v for k, v in d("hold").items()})
