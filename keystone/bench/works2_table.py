# python3.12 keystone/bench/works2_table.py LOG TAGPREFIX: minute each stock was first full; drawn a minute at work and at idle; MW
import re, sys
lim = {"concrete": 100, "engine-unit": 10, "electric-engine-unit": 10, "rocket-silo": 1, "nuclear-reactor": 4, "centrifuge": 4, "heat-pipe": 500, "heat-exchanger": 50,
       "pump": 10, "steel-chest": 50, "steam-turbine": 90, "pipe-to-ground": 150, "offshore-pump": 4, "fast-underground-belt": 50, "fast-splitter": 20,
       "long-handed-inserter": 50, "arithmetic-combinator": 10, "decider-combinator": 10}
rows = [l for l in open(sys.argv[1]) if l.startswith(sys.argv[2]) and " tick=" in l]
tick = lambda l: int(re.search(r"tick=(\d+)", l)[1])
t0 = tick(rows[0]) - 3600
val = lambda l, k: float(re.search(rf" {k}=([\d.]+)", l)[1])
first = {}
for l in rows:
    for g, n in lim.items():
        if val(l, g) >= n and g not in first: first[g] = round((tick(l) - t0) / 3600)
print("full at minute:", dict(sorted(first.items(), key=lambda x: x[1])), "never:", sorted(set(lim) - set(first)))
items = ["iron-plate", "copper-plate", "steel-plate", "electronic-circuit", "advanced-circuit", "stone-brick", "iron-ore", "processing-unit", "water", "lubricant"]
full = max(first.values())
def per(a, b): 
    n = (tick(b) - tick(a)) / 3600
    return {i: round((val(b, i) - val(a, i)) / n) for i in items}
print("a minute, first 20 min:", per(rows[0], rows[19]))
print("most in any one minute:", {i: max(per(a, b)[i] for a, b in zip(rows, rows[1:])) for i in items})
print("idle, a minute, last 5 min:", per(rows[-6], rows[-1]))
print("total drawn by crafting:", {i: int(val(rows[-1], i)) for i in items})
print("MW by 5 min:", [val(l, "MW") for l in rows[::5]])
