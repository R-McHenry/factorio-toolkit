"""The arm's goods in the network's chests at given minutes:  python3.12 keystone/opening/east2/count.py RECORD 95 105"""
import json, sys
from collections import Counter
NEED = {"boiler": 13, "burner-inserter": 13, "electric-mining-drill": 88, "fast-inserter": 62, "fast-splitter": 5, "fast-transport-belt": 307,
        "fast-underground-belt": 2, "firearm-magazine": 400, "gun-turret": 42, "inserter": 48, "iron-chest": 14, "medium-electric-pole": 79,
        "offshore-pump": 3, "pipe": 22, "pipe-to-ground": 8, "small-electric-pole": 12, "splitter": 4, "steam-engine": 26, "steel-furnace": 48,
        "transport-belt": 416, "underground-belt": 10}
cap = {}
for line in open(sys.argv[1]):
    r = json.loads(line)
    if r.get("row") == "capital":
        h = Counter()
        for kind, items in r["items"].get("chests", {}).items():
            if kind != "requester-chest":
                h.update(items)
        cap[round(r["tick"] / 3600)] = h
ms = [int(a) for a in sys.argv[2:]]
print(f"{'good':24s} need " + " ".join(f"{m:>5d}m miss" for m in ms))
for k, n in NEED.items():
    print(f"{k:24s} {n:4d} " + " ".join(f"{cap[m][k]:6d} {max(0, n - cap[m][k]):4d}" for m in ms))
for k in ("iron-plate", "copper-plate", "steel-plate", "iron-gear-wheel", "rocket", "coal", "stone-brick"):
    print(f"{k:24s}      " + " ".join(f"{cap[m][k]:6d}     " for m in ms))
