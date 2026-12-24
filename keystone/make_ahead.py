"""Order ahead: the mall's hands for a coming stage's goods, pasted over themselves with higher limits (what a player does by copying a hand's settings). python3.12 keystone/make_ahead.py -> out/ahead_m3.fkp"""
import re
from base import *
def ahead(name, limits, ring={}):
    head, out, seen = None, [], set()
    for line in open(os.path.join(OUT, "mall.fkp")):
        if head is None: head = line
        m = re.search(r'logistic_condition=.*"constant":(\d+).*"name":"([a-z0-9-]+)"', line)
        r = re.search(r' circuit_condition=.*"constant":(\d+).*"name":"([a-z0-9-]+)"', line)
        if r and r[2] in ring: out.append(line[:r.start(1)] + str(ring[r[2]]) + line[r.end(1):])
        if m and m[2] in limits: out.append(line[:m.start(1)] + str(limits[m[2]]) + line[m.end(1):]); seen.add(m[2])
    assert seen == set(limits), set(limits) - seen
    open(os.path.join(OUT, name + ".fkp"), "w").write(re.sub(r"\S+\s*$", name + "\n", head) + "".join(out)); print(name, len(out), "hands", limits)
ahead("ahead_r1", {"transport-belt": 850, "assembling-machine-2": 40, "underground-belt": 60, "inserter": 200, "pipe-to-ground": 130, "pipe": 260})      # R1 first: with 1,800 belts asked for at once it waited half an hour for pipes
ahead("ahead_m3", {"assembling-machine-2": 80, "transport-belt": 1800, "electric-mining-drill": 85, "steel-furnace": 160, "underground-belt": 60, "inserter": 260, "pipe-to-ground": 130, "pipe": 260})      # furnaces for M8b too: brick comes at 18 a minute
ahead("ahead_m4", {"transport-belt": 1800, "pipe": 320, "pipe-to-ground": 260, "underground-belt": 170, "fast-inserter": 110, "assembling-machine-2": 80, "long-handed-inserter": 70, "medium-electric-pole": 220, "chemical-plant": 14, "pumpjack": 8, "oil-refinery": 3, "electric-mining-drill": 78, "steel-furnace": 115, "inserter": 260})
ahead("ring", {}, ring={"iron-plate": 130, "pipe": 40})      # the ring was half empty, and the benches at its end starved; at 200 iron took every gap of the lane, and steel, which comes last, found none
