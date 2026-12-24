"""The hours at which a play got each study, and what it made between: where a run stood still.
python lab/times.py RECORD.jsonl [HOURS a row, 1]"""
import json, sys
rec, step = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1
PACKS = ["automation-science-pack", "logistic-science-pack", "chemical-science-pack", "military-science-pack", "space-science-pack", "production-science-pack", "utility-science-pack", "metallurgic-science-pack"]
ints = [r for r in (json.loads(l) for l in open(rec, encoding="utf8", errors="replace") if '"interval"' in l) if r.get("row") == "interval"]
got, base, on = set(), None, {}
print("hour    " + " ".join(p.split("-")[0][:6].rjust(6) for p in PACKS) + "   made in it, the studies done, and what was under study how many times it was looked at")
h, new = step, []
for r in ints:
    t = r["tick"] / 216000
    for x in (r["research"] or [0, 0, []])[2]:
        if x not in got:
            got.add(x)
            new.append(x)
    now = (r["research"] or ["-"])[0] or "none"
    on[now] = on.get(now, 0) + 1
    if t >= h or r is ints[-1]:
        made = [r["made"].get(p, 0) for p in PACKS]
        print(f"{t:6.2f}  " + " ".join(str(int(a - b)).rjust(6) for a, b in zip(made, base or [0] * len(PACKS))) + "   " + " ".join(new) + "   | at " + ", ".join(f"{k} {v}" for k, v in sorted(on.items(), key=lambda q: -q[1])[:5]))
        base, new, on = made, [], {}
        while h <= t:
            h += step
