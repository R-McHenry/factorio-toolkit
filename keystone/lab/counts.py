"""Pieces the benches make to a number, against what the plan's layouts put down on Nauvis and the trips carry off: python3.12 keystone/lab/counts.py [ITEM ...]   A running balance, in the order of the plan's lines (stages side by side mix, so a small dip may be harmless)."""
import os, re, sys
from collections import Counter
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
items = sys.argv[1:] or ["requester-chest", "buffer-chest", "storage-chest", "solar-panel", "steam-turbine", "heat-exchanger", "roboport", "storage-tank", "oil-refinery", "offshore-pump", "boiler", "fast-splitter", "fast-underground-belt", "cargo-landing-pad", "substation", "bulk-inserter", "foundry", "electromagnetic-plant", "big-mining-drill", "chemical-plant"]
def bill(f):
    c = Counter()
    for l in open(f):
        if l.startswith("e "): c[l.split()[2]] += 1
    return c
trips = {}
for f in os.listdir(os.path.join(HERE, "out")):
    if f.startswith("cargo_") and f.endswith(".lua"):
        t = open(os.path.join(HERE, "out", f)).read(); trips[f] = {k: Counter({a: int(b) for a, b in re.findall(r'\["([\w-]+)"\] = (\d+)', v)}) for k, v in re.findall(r'\["(\w+)"\] = \{([^}]*)\}', t)}
for item in items:
    made, used, low, rows, seen = 0, 0, 0, [], set()
    for n, l in enumerate(open(os.path.join(HERE, "run.plan")), 1):
        code = l.split("      #")[0]
        for m in re.finditer(rf"made {re.escape(item)} >= (\d+)", code):
            if "when" in code and int(m[1]) > made: made = int(m[1]); rows.append(f"{n}: made {made}")
        m = re.search(r"paste (\S+) @\S+ .*?(?: on (\S+))?$", code.rstrip())
        if m and not m[2]:
            k = bill(os.path.join(HERE, m[1]))[item]
            if k and m[1] not in seen: seen.add(m[1]); used += k; rows.append(f"{n}: {os.path.basename(m[1])} -{k}")
        m = re.search(r"game --file out/(cargo_\w+\.lua) hub=swallow trip=(\w+)", code)
        if m and trips.get(m[1], {}).get(m[2], {}).get(item) and (m[1], m[2]) not in seen: seen.add((m[1], m[2])); used += trips[m[1]][m[2]][item]; rows.append(f"{n}: {m[1]} {m[2]} -{trips[m[1]][m[2]][item]}")
    print(f"{item}: marks up to {made}, used {used}"); 
    if len(sys.argv) > 1: print("   " + "; ".join(rows))
