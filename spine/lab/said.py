"""python lab/said.py BENCH:PLAN [FROM] [WIDTH]: what each line of a bench's play answered, from its record"""
import json, sys
b, p = sys.argv[1].split(":"); a = int((sys.argv[2:] or [0])[0]); w = int((sys.argv[3:] or [300])[0])
for l in open(f"C:/fk/.game/spine{'-' + b if b else ''}/plays/{p}.jsonl", encoding="utf8", errors="replace"):
    try: d = json.loads(l)
    except Exception: continue
    if d.get("row") == "action" and (d.get("line") or 0) >= a:
        c = d.get("changed") or {}
        print(d["line"], d["words"][:90], "|", (" / ".join([f["msg"] for f in c.get("findings", [])] + c.get("lines", [])))[:w])
