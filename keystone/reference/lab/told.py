"""What each game line of a play answered, short: told.py BENCH/PLAN [WORD]"""
import json, sys
b, p = sys.argv[1].split("/")
for l in open(f".game/{b}/plays/{p}.jsonl"):
    o = json.loads(l); s = json.dumps(o)
    for v in (o.values() if isinstance(o, dict) else ()):
        def walk(x):
            if isinstance(x, str) and (len(sys.argv) < 3 or sys.argv[2] in x) and len(x) > 25: print(o.get("tick") or o.get("built"), x[:360].replace("\n", " "))
            elif isinstance(x, dict): [walk(y) for y in x.values()]
            elif isinstance(x, list) and len(x) < 60: [walk(y) for y in x]
        walk(v)
