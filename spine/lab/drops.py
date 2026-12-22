"""python lab/drops.py: what each planet's pods hold against its first trip, and against ten slots a pod."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from collections import Counter
from make_cargo import *
plan = open(os.path.join(HERE, "spine.plan"), encoding="utf8").read()
for planet, (trips, made) in TRIPS.items():
    block = plan[plan.index(f"# {planet} {{"):plan.index(f"# {planet} }}")]
    got = Counter()
    for l in re.findall(r"spider.lua drop .*", block):
        words = {}
        for w in l.split("#")[0].split()[2:]:
            k, _, v = w.partition("=")
            if k in ITEMS:
                words[k] = int(v or 1)
        slots = sum(-(-n // ITEMS[k][0]) for k, n in words.items())
        print(planet, "pod of", slots, "slots" + (" OVER 10" if slots + ("spiders=0" not in l) > 10 else ""))
        got.update(words)
    want = load(trips[0][0], trips[0][1], made)
    print("  aboard and not dropped:", {k: n - got[k] for k, n in want.items() if n > got[k]}, "\n  dropped and not aboard:", {k: n - want[k] for k, n in got.items() if n > want[k]})
