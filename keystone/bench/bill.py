"""What layouts cost to build, down to what the base makes in bulk: iron, copper, steel, plates of
both kinds, plastic, circuits, stone brick (nothing under these is unfolded).
    python3.12 keystone/bench/bill.py LAYOUT.fkp [...]"""
import os, sys
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *

STOP = ("iron-plate", "copper-plate", "steel-plate", "plastic-bar", "electronic-circuit", "advanced-circuit",
        "processing-unit", "stone-brick", "stone", "coal", "wood", "water", "steam", "lubricant", "sulfuric-acid", "molten-iron", "molten-copper")

def _recipes():
    """{item: recipe}: the recipe of the item's own name where there is one."""
    out = {}
    for r in Catalog.load().recipes():
        for p in r.get("products") or ():
            if p["name"] == r["name"] or p["name"] not in out:
                out[p["name"]] = r
    return out

def unfold(item, n, out, rec, above=()):
    # a thing made of itself further down (water out of barrels, barrels filled with water) is taken as it is
    r = None if item in STOP or item in above else rec.get(item)
    if r is None:
        out[item] += n
        return
    made = sum(p.get("amount", 1) for p in r["products"] if p["name"] == item) or 1
    for i in r["ingredients"]:
        unfold(i["name"], n * i["amount"] / made, out, rec, above + (item,))

def bill(layout):
    rec = _recipes()
    out = Counter()
    for e in layout.entities.values():
        unfold("rail" if e.name.endswith("-rail") else e.name, 1, out, rec)
    return out

def line(b):
    keys = ("iron-plate", "copper-plate", "steel-plate", "electronic-circuit", "advanced-circuit", "stone-brick")
    return "  ".join(f"{k} {b[k]:,.0f}" for k in keys if b[k]) + "".join(
        f"  {k} {v:,.0f}" for k, v in sorted(b.items()) if k not in keys and v)

if __name__ == "__main__":
    total = Counter()
    for p in sys.argv[1:]:
        b = bill(read_layout(p)); total += b
        print(f"{os.path.basename(p)}: {line(b)}")
    if len(sys.argv) > 2:
        print("all:", line(total))
