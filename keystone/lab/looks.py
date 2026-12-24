"""The one-line looks of a bench play, a line for each that changed: python3.12 keystone/lab/looks.py FOLDER PLAN [MOST]"""
import json, sys
last = t0 = None; out = []
for l in open(f"{sys.argv[1]}/plays/{sys.argv[2]}.jsonl"):
    if "turrets " not in l: continue
    d = json.loads(l); c = d.get("changed") or {}; s = " | ".join(c.get("lines") or [])
    if not s.startswith("turrets") or s == last: continue
    t0 = t0 or c["tick"]; out.append(f'{(c["tick"] - t0) / 60:6.0f} s  {s[:210]}'); last = s
print("\n".join(out[-int(sys.argv[3]) if len(sys.argv) > 3 else 0:]))
