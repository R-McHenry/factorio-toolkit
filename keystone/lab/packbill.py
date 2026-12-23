"""What all the research on the way to the edge takes in raw materials, and the rates that finish it in H hours.
    python3.12 keystone/lab/packbill.py [HOURS]"""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fk.api import ratio
from techs import T, closure
H = float(sys.argv[1]) if len(sys.argv) > 1 else 10
packs = Counter()
for n in closure([n for n in T if n.endswith("solar-system-edge")]):
    u = T[n].unit
    if u:
        for p, k in u["ingredients"].items(): packs[p] += k * u["count"]
raw = Counter()
for p, k in packs.most_common():
    try: r = ratio(p, 1, machines={"smelting": "electric-furnace"})
    except Exception as e: print(p, "not priced:", type(e).__name__, str(e)[:120]); continue
    one = getattr(r, "raw", None) or {}
    print(f"{p:32} {k:6}  {k/H/60:6.1f}/min for {H:g} h   each: " + ", ".join(f"{i} {v:.3g}" for i, v in sorted(dict(one).items())))
    for i, v in dict(one).items(): raw[i] += v * k
print("total:"); [print(f"  {i:24} {v:12,.0f}   {v/H/3600:8.2f}/s") for i, v in raw.most_common()]
