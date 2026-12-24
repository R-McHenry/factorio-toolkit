"""The pieces of the ships a silo would leave lying: it flies a platform's own building pieces mixed while they fill a rocket, and the last kind only when the store holds a whole
rocket of it. For each kind in the ships' layouts: how many they take, how many a rocket lifts, and the most a store lets in. python lab/whole_rocket.py"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
ITEMS = json.load(open(os.path.join(HERE, "items.json")))
limit = {}
for p in glob.glob(os.path.join(OUT, "*.fkp")):
    if any(w in os.path.basename(p) for w in ("vulc", "fulg", "gleba", "aquilo", "swallow", "lantern", "albatross", "scrap", "mods_", "beacons", "starter")):
        continue
    for e in read_layout(p).entities.values():
        c = e.attr("logistic_condition")
        if "inserter" in e.name and c:
            c = json.loads(c) if isinstance(c, str) else c
            if c.get("comparator") == "<" and c.get("first_signal", {}).get("type") == "item":
                n = c["first_signal"]["name"]
                limit[n] = max(limit.get(n, 0), c.get("constant", 0))
take = {}
for ship in ("lantern", "swallow", "albatross"):
    for e in read_layout(os.path.join(OUT, ship + ".fkp")).entities.values():
        take.setdefault(e.name, {}).setdefault(ship, 0)
        take[e.name][ship] += 1
for n, by in sorted(take.items()):
    if limit.get(n, 0) < ITEMS[n][1]:
        print(f"{n:24} a rocket {ITEMS[n][1]:4}  store {limit.get(n, 0):4}  ", by)
