"""Writes keystone/blocks/ents/fulg_power_rod.ent and fulg_power.ent: one 18 x 18 power segment (substation, lightning
rod or collector, accumulators on the rest)."""
import os
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for name, att in (("fulg_power_rod", "lightning-rod"), ("fulg_power", "lightning-collector")):
    used = {(x, y) for x in (8, 9) for y in (8, 9)}; L = ["substation 9,9"]
    cells = [(x, y) for x in (8, 9) for y in (2, 3, 14, 15)]
    if att == "lightning-collector": L += ["lightning-collector 9,3", "lightning-collector 9,15"]; used |= set(cells)
    else:
        L += [f"lightning-rod {x},{y}" for x, y in ((3, 3), (14, 3), (3, 14), (14, 14))]; used |= {(x + i, y + j) for x in (2, 14) for y in (2, 14) for i in (0, 1) for j in (0, 1)}
    n = 0
    for y in range(0, 18, 2):
        for x in range(0, 18, 2):
            c = {(x + i, y + j) for i in (0, 1) for j in (0, 1)}
            if not c & used: L.append(f"accumulator {x + 1},{y + 1}"); used |= c; n += 1
    open(os.path.join(K, "blocks", "ents", name + ".ent"), "w").write("# written by bench/fulg_power_gen.py\n" + "\n".join(L) + "\n")
    print(name, n, "accumulators")
