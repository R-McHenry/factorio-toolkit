"""Does the store of each thing a ship asks for hold the least that a rocket goes with? A silo sends an item when its network has the slot's minimum (lua/cargo.lua: half
a rocket, or the odd few of the count), and a maker's hand stops at its limit: a limit below that and the ship waits for ever.
python lab/lifts.py"""
import glob, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
ITEMS = json.load(open(os.path.join(HERE, "items.json")))
AWAY = ("vulc", "fulg", "gleba", "aquilo", "swallow", "lantern", "albatross", "scrap", "mods_", "beacons", "starter")
limit = {}
for p in glob.glob(os.path.join(OUT, "*.fkp")):
    if any(w in os.path.basename(p) for w in AWAY):
        continue
    for e in read_layout(p).entities.values():
        c = e.attr("logistic_condition")
        if "inserter" in e.name and c:
            c = json.loads(c) if isinstance(c, str) else c
            if c.get("comparator") == "<" and c.get("first_signal", {}).get("type") == "item":
                n = c["first_signal"]["name"]
                limit[n] = max(limit.get(n, 0), c.get("constant", 0))
bad = 0
for p in sorted(glob.glob(os.path.join(OUT, "cargo_*.lua"))):
    planet = os.path.basename(p)[6:-4]
    if planet == "nauvis":
        continue
    text = open(p, encoding="utf8").read()
    away = set(re.findall(r'\["([\w-]+)"\] = "', text))
    for trip, body in re.findall(r'^ *\["?(\w+)"?\] = \{(.*?)\},?$', text, re.M):
        if trip == "left":               # what comes down, not what goes up
            continue
        for item, count in re.findall(r'\["([\w-]+)"\] = (\d+)', body):
            if item in away or item not in ITEMS:
                continue
            whole, count = ITEMS[item][1], int(count)
            least = min(count % whole or whole, math.ceil(whole / 2))
            if item in limit and limit[item] < least:
                bad += 1
                print(f"   {planet} trip {trip}: {item} goes {least} at a time, its store stops at {limit[item]}")
            if item not in limit:
                print(f"   {planet} trip {trip}: {item} x{count}: no hand with a limit puts it in store")
print("  ", bad, "never sent")
