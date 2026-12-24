"""said.py WORDS [HOUR]: what the run's lines holding WORDS answered, from HOUR on"""
import json, sys
last = None
for l in open("C:/fk/.game/spine/plays/spine.jsonl", encoding="utf8", errors="replace"):
    if '"action"' not in l: continue
    r = json.loads(l)
    if r.get("row") != "action" or sys.argv[1] not in r.get("words", "") or (r.get("started") or 0) < float((sys.argv[2:] or [0])[0]) * 216000: continue
    c = r.get("changed") or {}
    a = " | ".join(str(x) for x in c.get("lines") or [])[:300]
    if (r.get("line"), a) != last: print(f"{(r.get('started') or 0) / 216000:.3f} [{r.get('line')}] {r['words'][:70]} -> {a}")
    last = (r.get("line"), a)
