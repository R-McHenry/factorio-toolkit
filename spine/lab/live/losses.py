"""losses.py [HOURS A STEP]: what the wall lost, step by step, from the run's record; the last look names the places"""
import json, sys
step = float((sys.argv[1:] or [0.5])[0]); last = None; prev = {}
for l in open("C:/fk/.game/spine/plays/spine.jsonl", encoding="utf8", errors="replace"):
    if '"lost"' not in l: continue
    r = json.loads(l); a = (r.get("alerts") or {}).get("lost")
    if not a or "tick" not in r: continue
    h = r["tick"] / 216000
    if last is None or h - last >= step:
        print(f"{h:6.2f}", {k: v - prev.get(k, 0) for k, v in a.items() if v != prev.get(k, 0)}, "evolution", r.get("evolution")); last, prev = h, dict(a)
