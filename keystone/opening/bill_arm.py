"""The arm's bill of finished pieces and what it costs: python3.12 keystone/opening/bill_arm.py
Power plant and iron district (opening/arm/out, its guard left out), ten ports with 100 new building robots, 100 gun
turrets, 200 rockets. Raw totals, and seconds of one machine of speed 1 for each thing made."""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from fk.facts.catalog import Catalog
C = Catalog.load()
want = collections.Counter()
for p in ("plantA", "plantB", "chain", "coal", "row", "minea"):
    seen = set()
    for line in open(os.path.join(HERE, "arm", "out", p + ".fkp")):
        w = line.split()
        if w and w[0] == "e" and w[1] not in seen:
            seen.add(w[1]); want[w[2]] += 1
want.update({"roboport": 10, "construction-robot": 100, "gun-turret": 100, "rocket": 200})
RAW = {"iron-plate", "copper-plate", "steel-plate", "stone-brick", "stone", "coal", "plastic-bar", "sulfur", "water", "wood", "petroleum-gas", "heavy-oil", "sulfuric-acid", "lubricant"}
raw, secs = collections.Counter(), collections.Counter()
def make(item, n):
    if item in RAW or C.recipe(item) is None:
        raw[item] += n; return
    r = C.recipe(item)
    out = next(p["amount"] for p in r["products"] if p["name"] == item)
    secs[item] += n / out * r.get("energy_required", r.get("energy"))
    for i in r["ingredients"]:
        make(i["name"], n / out * i["amount"])
for k, v in want.items():
    make(k, v)
print("finished pieces:", ", ".join(f"{k} {v}" for k, v in want.most_common()))
print("raw:", ", ".join(f"{k} {v:,.0f}" for k, v in raw.most_common()))
print("machine-minutes at speed 1:", ", ".join(f"{k} {v / 60:.1f}" for k, v in secs.most_common()))

# machines for each good to be done in MINUTES, on assembling machine 1 (chemistry: chemical plants, speed 1)
MINUTES = float(sys.argv[1]) if len(sys.argv) > 1 else 35.0
CHEM = {"battery", "explosives"}
print(f"\ngood | made | seconds at speed 1 | machines to be done in {MINUTES:.0f} min")
made = collections.Counter()
def count(item, n):
    if item in RAW or C.recipe(item) is None:
        return
    r = C.recipe(item)
    made[item] += n
    out = next(p["amount"] for p in r["products"] if p["name"] == item)
    for i in r["ingredients"]:
        count(i["name"], n / out * i["amount"])
for k, v in want.items():
    count(k, v)
for item, s in secs.most_common():
    speed = 1.0 if item in CHEM else 0.5
    print(f"{item} | {made[item]:,.0f} | {s:,.0f} | {s / speed / (MINUTES * 60):.2f}")
