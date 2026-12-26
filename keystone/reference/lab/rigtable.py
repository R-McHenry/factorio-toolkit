"""The rig flights as a table: rigtable.py BENCH/RUN ..."""
import json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".game")
for a in sys.argv[1:]:
    b, r = a.split("/"); L = [json.loads(l) for l in open(f"{R}/rig-{b}/{r}.jsonl")]; print("==", a)
    for o in L[-6:] if len(L) > 7 else L:
        if o.get("lost"): print("LOST"); continue
        d = lambda k: o[k] if isinstance(o.get(k), dict) else {}
        print(f"{o['min']:5.1f} min {o.get('at') or o.get('way') and 'way'} {o.get('d') or 0:.3f} v{o['v']:.0f} floor {o['tiles']}", "guns", " ".join(f"{k.split('-')[0]} {v}" for k, v in d("n").items()), "| used", " ".join(f"{k.replace('MJ railgun-turret','railMJ').split('-')[0]} {v:.0f}" for k, v in d("used").items() if "bulk" not in k), "| near", d("near"), "| dry", d("low"))
