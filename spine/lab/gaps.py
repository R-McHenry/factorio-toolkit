"""The stretches in which no study was under way, with what the plan started meanwhile.   python lab/gaps.py RECORD.jsonl [MINUTES at least, 4]"""
import json, sys
least = float(sys.argv[2]) if len(sys.argv) > 2 else 4
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf8", errors="replace") if '"interval"' in l or '"action"' in l]
ints = [r for r in rows if r.get("row") == "interval"]
acts = [r for r in rows if r.get("row") == "action"]
start, got, last = None, set(), ""
for r in ints:
    now = (r["research"] or [None])[0]
    done = set((r["research"] or [0, 0, []])[2])
    if done - got and got:
        last = " ".join(sorted(done - got))
    got = done
    if not now and start is None:
        start = (r["tick"], last)
    if (now or r is ints[-1]) and start:
        if r["tick"] - start[0] >= least * 3600:
            print(f"{start[0] / 216000:.2f} to {r['tick'] / 216000:.2f} h, after {start[1][:70]}, then {now}")
            for a in acts:
                if start[0] <= (a.get("started") or 0) <= r["tick"] and not a["words"].startswith("game"):
                    print(f"      {a['started'] / 216000:.2f} {a['words'][:110]}")
        start = None
