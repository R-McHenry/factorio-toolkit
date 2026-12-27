"""Compile the plain freighter: python3.12 keystone/bench/freighter_make.py  -> .game/freighter/freighter.fkp
(freighter_gen.py draws the deck first). Prints the verdict, the power and the bill."""
import json, os, sys
from collections import Counter
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)
from fk.api import *

force(research="efficiency-module,bulk-inserter,inserter-capacity-bonus-2,construction-robotics,stone-wall,planet-discovery-vulcanus,military,physical-projectile-damage-2,logistics-2")
D = json.load(open(os.path.join(ROOT, "keystone", "bench", "freighter_deck.json")))
d = elaborate(os.path.join(ROOT, "keystone", "blocks", "freighter.fk"))
t = asks(d)
r = route(d, standing_layout(d), t)
j = judge(d, r.layout, t, routed=r)
print(j.verdict)
for x in (*d.findings, *j.findings):
    if x.code != "no-rate": print("  ", x.code, x.where, x.msg[:200])
w = place_wires(d, r.layout)
for x in w.findings: print("   wire", x.code, x.msg[:200])
deck = {tuple(c) for c in D["deck"]}
off = {(x, y) for x in range(-3, D["w"] + 3) for y in range(-3, D["h"] + 3) if (x, y) not in deck}
cover = place_poles(w.layout, pole="medium-electric-pole", keep_off=frozenset(off))
for x in cover.findings: print("   pole", x.code, x.msg[:300])
lay = merge(w.layout, cover.layout)
for x in check_power_budget(lay, ids=power_ids(d, lay)): print("  ", x.code, x.msg[:300])
print(power_budget(lay))
os.makedirs(os.path.join(ROOT, ".game", "freighter"), exist_ok=True)
write_layout(lay, os.path.join(ROOT, ".game", "freighter", "freighter.fkp"))
n = Counter(e.name for e in lay.entities.values())
print("deck", len(deck), "pieces", len(lay.entities), dict(n))
