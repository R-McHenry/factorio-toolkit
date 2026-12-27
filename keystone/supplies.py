"""What the shared supplies have to carry. python3.12 keystone/supplies.py -> SUPPLIES.md
Every use of the run is a line here, in things a minute; the game's own recipes take it apart. A new need is a new line, and the answer is a larger supply, never one of its own."""
import os, sys
from collections import defaultdict
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H))
from fk.facts.catalog import Catalog
from fk.api import technologies
C = Catalog.load(); T = technologies()
SPARE = 2.0      # built to twice what is known: the first attempt found a need nobody had listed every few hours
BLUE = 45      # a blue belt, things a second
SUPPLIES = "iron-plate copper-plate steel-plate plastic-bar electronic-circuit advanced-circuit processing-unit low-density-structure stone coal petroleum-gas light-oil".split()
STOP = {"iron-plate", "copper-plate", "stone", "coal", "petroleum-gas", "light-oil", "heavy-oil", "water", "steam", "crude-oil", "uranium-238", "uranium-235"}      # taken as they come; steel is counted, and the iron in it
PACK = lambda n, *kinds: {f"{k}-science-pack": n for k in kinds}
ROCKET = {"low-density-structure": 50, "processing-unit": 50, "rocket-fuel": 50}
OTHER = {"solid-fuel": "solid-fuel-from-light-oil"}      # made by a recipe of another name
def crude(gas, light):
    """Crude a minute for so much gas and light oil: advanced refining, 100 to 25 heavy, 45 light and 55 gas, all heavy cracked (40 to 30), the light left over cracked too (30 to 20)."""
    return max((gas + light * 2 / 3) / .975 * 1, light / .6375)
def times(n, d): return {k: v * n for k, v in d.items()}
# (phase, use, things a minute). Science at sixty a minute; a launch is fifty of each part.
USES = [
  ("1", "science: red, green, blue", PACK(60, "automation", "logistic", "chemical")),
  ("1", "science: military", PACK(20, "military")),
  ("1", "land: ports, poles, mines", {"roboport": 1.5, "big-electric-pole": 3, "land-mine": 40}),
  ("1", "robots", {"construction-robot": 4, "logistic-robot": 2}),
  ("1", "building: belts, hands, machines, drills", {"fast-transport-belt": 20, "transport-belt": 120, "underground-belt": 10, "splitter": 5, "inserter": 30, "fast-inserter": 15, "assembling-machine-2": 4, "electric-mining-drill": 5, "steel-furnace": 6, "chemical-plant": 1, "pipe": 60, "medium-electric-pole": 10, "gun-turret": 1, "piercing-rounds-magazine": 5}),
  ("2", "science: the six of home", PACK(60, "automation", "logistic", "chemical", "production", "utility")),
  ("2", "science: military", PACK(20, "military")),
  ("2", "land", {"roboport": .5, "big-electric-pole": 1, "land-mine": 40}),
  ("2", "robots", {"construction-robot": 3, "logistic-robot": 3}),
  ("2", "building, planets' goods with it", {"fast-transport-belt": 40, "transport-belt": 60, "fast-inserter": 30, "assembling-machine-2": 4, "electric-furnace": 2, "chemical-plant": 2, "speed-module": 1, "requester-chest": 2, "rocket-turret": .5} | {"concrete": 60}),
  ("2", "thirty launches an hour", times(.5, ROCKET)),
  ("2", "platform floor", {"space-platform-foundation": 15}),
  ("3", "science: the six of home", PACK(60, "automation", "logistic", "chemical", "production", "utility")),
  ("3", "science: military", PACK(20, "military")),
  ("3", "land, robots", {"roboport": .3, "land-mine": 40, "construction-robot": 3, "logistic-robot": 1}),
  ("3", "building", {"fast-transport-belt": 20, "fast-inserter": 10, "assembling-machine-3": 1, "speed-module-2": .5}),
  ("3", "sixty launches an hour", times(1, ROCKET)),
  ("3", "platform floor for a ship that makes its own ammunition", {"space-platform-foundation": 30}),
]
PHASE = {"1": "Land: from the first oil to the first rocket", "2": "Planets: launches, every pack of home", "3": "The ship"}
def b2(v): return f"{v * SPARE / 60 / BLUE:.1f}"
def split(goods):
    """{item: how many a minute pass through}, every step of the way down counted once."""
    out = defaultdict(float)
    def go(item, n):
        out[item] += n
        if item in STOP: return
        k = OTHER.get(item, item); r = C.recipe(k) if C.has_recipe(k) else None
        if not r: LOST.add(item); return
        made = next((p.get("amount", 1) for p in r["products"] if p["name"] == item), 1)
        for i in r["ingredients"]: go(i["name"], n * i["amount"] / made)
    for k, n in goods.items(): go(k, n)
    return out
LOST = set()
FOUNDRY = {"iron-plate": "casting-iron", "copper-plate": "casting-copper", "steel-plate": "casting-steel", "iron-gear-wheel": "casting-iron-gear-wheel", "copper-cable": "casting-copper-cable",
           "pipe": "casting-pipe", "iron-stick": "casting-iron-stick", "low-density-structure": "casting-low-density-structure"}
GAIN = 1.5      # a foundry's own half more, at the melting and again at the casting; no modules
def ore(goods, foundry):
    """Iron ore and copper ore a minute, and calcite: smelted in furnaces, or melted and cast in foundries all the way they can go."""
    out = defaultdict(float)
    def go(item, n):
        if item in ("iron-ore", "copper-ore"): out[item] += n; return
        if foundry and item in ("molten-iron", "molten-copper"):
            out[item[7:] + "-ore"] += n / 10 / GAIN; out["calcite"] += n / 500 / GAIN; return
        k = FOUNDRY.get(item) if foundry else None
        k = k or {"iron-plate": "iron-plate", "copper-plate": "copper-plate"}.get(item) or OTHER.get(item, item)
        if item in STOP and item not in ("iron-plate", "copper-plate"): return
        r = C.recipe(k) if C.has_recipe(k) else None
        if not r: return
        made = next((p.get("amount", 1) for p in r["products"] if p["name"] == item), 1) * (GAIN if k in FOUNDRY.values() else 1)
        for i in r["ingredients"]: go(i["name"], n * i["amount"] / made)
    for k, n in goods.items(): go(k, n)
    return out
def research():
    """Packs of each kind over the shortest way to the edge."""
    need, todo, packs, units = set(), [n for n in T if n.endswith("solar-system-edge")], defaultdict(float), 0
    while todo:
        n = todo.pop()
        if n in need: continue
        need.add(n); todo += T[n].prerequisites
        u = T[n].unit
        if u and u.get("ingredients"):
            units += u["count"]
            for k, a in u["ingredients"].items(): packs[k] += a * u["count"]
    return len(need), units, packs
if __name__ == "__main__":
    by = {p: [(u, split(g)) for q, u, g in USES if q == p] for p in PHASE}
    n = lambda v: f"{v:,.0f}" if v >= 9.5 else f"{v:.1f}"
    o = ["# The shared supplies", "", f"Written by `supplies.py` from the uses it lists and the game's recipes, plain, with no modules or foundries. Things a minute. **Build** is {SPARE:g} times the sum: the spare is for needs nobody has listed yet.", ""]
    for p, title in PHASE.items():
        o += [f"## {p}. {title}", "", "| supply | sum | **build** | the largest users |", "|---|---|---|---|"]
        for s in SUPPLIES:
            us = sorted(((d.get(s, 0), u) for u, d in by[p]), reverse=True); t = sum(v for v, _ in us)
            if t: o.append(f"| {s.replace('-', ' ')} | {n(t)} | **{n(t * SPARE)}** | " + ", ".join(f"{u.split(':')[0] if 'science' not in u else u} {100 * v / t:.0f} %" for v, u in us[:3] if v / t > .04) + " |")
        t = {i: sum(d.get(i, 0) for _, d in by[p]) for i in ("iron-plate", "steel-plate", "copper-plate")}
        iron = t["iron-plate"] - 5 * t["steel-plate"]; b = lambda v: f"{v * SPARE / 60 / BLUE:.1f}"
        gas, light = (sum(d.get(i, 0) for _, d in by[p]) for i in ("petroleum-gas", "light-oil"))
        o += ["", f"Oil: {n(crude(gas, light) * SPARE / 60)} crude a second as built."]
        g, r_ = (sum(d.get(i, 0) for _, d in by[p]) for i in ("electronic-circuit", "advanced-circuit"))
        o += ["", f"Green circuits: the copper and iron that go into them fill {b2(g * 2.5)} blue belts, the circuits themselves {b2(g)}. Copper that goes elsewhere: {b2(sum(d.get('copper-plate', 0) for _, d in by[p]) - g * 1.5)}."]
        o += ["", f"On blue belts, as built: {b(t['iron-plate'])} of iron if all of it travels as plates; with steel smelted at the patches **{b(iron)} of iron and {b(t['steel-plate'])} of steel**; {b(t['copper-plate'])} of copper.", ""]
    o += ["## Ore, in furnaces and in foundries", "", f"Things a second, {SPARE:g} times the sum as built. A foundry melts and casts, half more at each; gears, cable, pipes and structures straight from the melt.", "",
          "| phase | iron ore, furnaces | copper ore, furnaces | iron ore, foundries | copper ore, foundries | calcite a minute |", "|---|---|---|---|---|---|"]
    for p in PHASE:
        a, f = ({k: sum(ore(g, w)[k] for q, _, g in USES if q == p) * SPARE for k in ("iron-ore", "copper-ore", "calcite")} for w in (False, True))
        o.append(f"| {p} | {a['iron-ore'] / 60:.0f} | {a['copper-ore'] / 60:.0f} | {f['iron-ore'] / 60:.0f} | {f['copper-ore'] / 60:.0f} | {f['calcite']:.0f} |")
    o.append("")
    k, units, packs = research()
    o += ["## The whole research", "", f"{k} technologies, {units:,.0f} units, {units / 60:,.0f} minutes of packs at sixty: " + ", ".join(f"{i.replace('-science-pack', '')} {v:,.0f}" for i, v in sorted(packs.items(), key=lambda q: -q[1])) + ".", ""]
    tot = split({i: v for i, v in packs.items() if C.has_recipe(i) and i.split("-")[0] in ("automation", "logistic", "chemical", "production", "utility", "military")})
    o += [f"Home's packs alone take {tot['iron-plate'] / 1e6:.1f} million iron plates and {tot['copper-plate'] / 1e6:.1f} million copper."]
    if LOST: o += ["", "Taken as they come, no recipe followed: " + ", ".join(sorted(LOST)) + "."]
    open(os.path.join(H, "SUPPLIES.md"), "w").write("\n".join(o) + "\n"); print("\n".join(o))
