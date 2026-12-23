"""What each planet is sent, trip by trip: out/cargo_PLANET.lua, which writes the list into a platform's hub (to be brought from
Nauvis) or a planet's landing pad; out/cargo_nauvis.lua is the way back. The lists are counted off the layouts: every piece, every chest's own request, and what is
named here besides. python make_cargo.py [PLANET ...] also says how many launches a trip is, how many of the hub's slots it
fills, and which items nobody on Nauvis makes."""
import json, re, sys
from collections import Counter
from base import *
from make_landfall import MAKER, ROCKET

ITEMS = json.load(open(os.path.join(HERE, "items.json")))        # item: [stack, how many one rocket lifts], from the game
AS = {"curved-rail-a": "rail"}
SLOTS = {"aquilo": 90}           # of a ship's slots, what its own ammunition, ore and fuel leave free
HOLD, STORES = 159, 51           # a freighter's slots (the hub and five bays); its own rounds, plates, ore, ice and carbon. What each planet before this one goes on needing rides
SPARE = 10                       # along on every trip, and its packs: that comes off too, and some slots for what a last trip left aboard
# the first trip goes down with the spider: the yard's pieces, its robots, ten carriers for the port, a few hands and poles over
LAND = {"construction-robot": 50, "logistic-robot": 10, "medium-electric-pole": 10, "inserter": 2, "requester-chest": 2}
GUNS = {"gun-turret": 30, "uranium-rounds-magazine": 200}
ROBOTS = {"construction-robot": 50, "logistic-robot": 50, "repair-pack": 50}       # the port's own: its chest's, aboard since the first trip
PARTS = {k: 100 for k in ROCKET}
# what another planet than Nauvis makes, and the carbon every ship crushes for itself
FROM = {"foundry": "vulcanus", "big-mining-drill": "vulcanus", "tungsten-carbide": "vulcanus", "tungsten-plate": "vulcanus", "metallurgic-science-pack": "vulcanus",
        "holmium-plate": "fulgora", "superconductor": "fulgora", "electromagnetic-plant": "fulgora", "recycler": "fulgora", "electromagnetic-science-pack": "fulgora",
        "biochamber": "gleba", "carbon-fiber": "gleba", "agricultural-science-pack": "gleba",
        "lithium-plate": "aquilo", "quantum-processor": "aquilo", "railgun-turret": "aquilo", "cryogenic-science-pack": "aquilo", "carbon": "aboard"}
# what a planet goes on needing (trip=keep)
KEEP = {
    "vulcanus": {**PARTS, "advanced-circuit": 200, "electric-engine-unit": 200, "electric-mining-drill": 10, "steel-plate": 200, "electronic-circuit": 200, "refined-concrete": 100, "lubricant-barrel": 5},
    "fulgora": {"processing-unit": 50, "low-density-structure": 50},
    "gleba": {**PARTS, "carbon": 50, "landfill": 20, "rocket": 100},
    "aquilo": {**PARTS, "holmium-plate": 500, "superconductor": 400, "tungsten-carbide": 250, "tungsten-plate": 100, "carbon-fiber": 300, "processing-unit": 350, "refined-concrete": 100}      # 2000 packs a round, and in three rounds seven railguns: a hundred quantum processors each,
}
# what a freighter itself wants aboard over Nauvis (trip=own): a leg eats 400 to 550 magazines, a round 1500, and a rocket lifts a hundred of them or
# the plates for 250, made up aboard (more plates took the slots the last trip's concrete needed)
OWN = {"firearm-magazine": 50, "iron-plate": 2000, "repair-pack": 20, "transport-belt": 20, "gun-turret": 2}
FAR = {"explosives": 500, "iron-plate": 1000, "steel-plate": 100, "copper-cable": 200, "uranium-fuel-cell": 20, "speed-module": 8, "repair-pack": 50,
       # spares: a ship rebuilds what is shot out of it from its own hold or not at all. One belt tile gone from the ring, none aboard, and every gun was empty two minutes later
       "fast-transport-belt": 30, "fast-inserter": 5, "inserter": 5, "medium-electric-pole": 5, "gun-turret": 4, "rocket-turret": 2, "space-platform-foundation": 100}
# the far ship makes its own rounds: what they are made of (trip=far of Aquilo's), and more of it when it arms for the edge
WAYS = {"aquilo": {"far": FAR, "edge": {**FAR, "explosives": 800, "iron-plate": 1500, "steel-plate": 300, "copper-cable": 600, "speed-module": 12, "inserter": 10, "assembling-machine-3": 2, "railgun-turret": 7}, "guns": {"railgun-turret": 7}, "gunlift": {"low-density-structure": 250, "processing-unit": 250, "rocket-fuel": 250}}}      # a railgun takes a rocket for itself
PACKS = {"vulcanus": "metallurgic", "fulgora": "electromagnetic", "gleba": "agricultural", "aquilo": "cryogenic"}
# what flies home, in the ship's hold (trip=PLANET) and down to the pad by the labs (trip=all)
LOAD = {"cryogenic": 2000}          # packs a round, where it is not 800: the last studies eat 5500 of these, and a round to Aquilo is two hours
HOME = {k: {f"{v}-science-pack": LOAD.get(v, 800)} for k, v in PACKS.items()} | {"all": {f"{v}-science-pack": LOAD.get(v, 1000) for v in ("space", *PACKS.values())} | {"carbon-fiber": 100, "spoilage": 1000}}      # what rots on the way comes down too: a hand by the pad puts it by
HOME["gleba"]["carbon-fiber"] = 100              # the rocket turrets are made on Nauvis
SILO = Counter(MAKER) + Counter({k: 2 * n for k, n in ROCKET.items()})       # the last trip: a silo and two rockets
# what a machine made on its planet still takes from Nauvis: it comes along for each of them that is pasted
MAKES = {"foundry": {"steel-plate": 50, "electronic-circuit": 30, "refined-concrete": 20, "lubricant-barrel": 1},
         "big-mining-drill": {"advanced-circuit": 10, "electric-engine-unit": 10, "electric-mining-drill": 1},
         "biochamber": {"iron-plate": 20, "electronic-circuit": 5, "landfill": 1}, "agricultural-tower": {"steel-plate": 10, "electronic-circuit": 3, "landfill": 1},
         "cryogenic-plant": {"processing-unit": 20, "refined-concrete": 40, "superconductor": 20}}
# planet: its trips, each (layouts, what else goes along), and what of the count is made on the planet
TRIPS = {
    "vulcanus": ([(["vulcanus_yard"], {**LAND, **{k: 2 * n for k, n in GUNS.items()}}), (["vulcanus"], ROBOTS), (["vulcan_acid", "vulcan_calcite", "vulcan_coal", "vulcan_ore", "vulcanus_first", "vulcanus_cast"], {}), (["vulcanus_silo"], SILO)],
                 ["foundry", "big-mining-drill", "tungsten-carbide", "tungsten-ore"]),
    "fulgora": ([(["fulgora_base"], LAND), (["scrap"], {**ROBOTS, "accumulator": 5}), (["fulgora"], {}), (["fulgora_silo"], SILO)], ["electromagnetic-plant", "recycler", "holmium-plate"]),
    "gleba": ([(["gleba_yard"], {**LAND, "rocket": 100}), (["gleba", "guard_gleba"], {**ROBOTS, "rocket": 300, "landfill": 40, "rocket-fuel": 90, "productivity-module": 8}), (["gleba_jelly", "gleba_yumako", "gleba_first", "gleba_more", "gleba_cells"], {"rocket": 100, "landfill": 100}), (["gleba_silo"], SILO)], ["biochamber", "pentapod-egg", "yumako-seed", "jellynut-seed", "spoilage", "agricultural-tower", "yumako", "jellynut"]),
    "aquilo": ([(["aquilo_west", "aquilo_pad"], {**LAND, "rocket-fuel": 600}), (["aquilo", "-aquilo_west", "-aquilo_pad"], {**ROBOTS, "rocket-fuel": 300}), (["aquilo_lines", "aquilo_cells"], {"processing-unit": 100, "superconductor": 100, "holmium-plate": 100}), (["aquilo_silo"], SILO)], ["cryogenic-plant", "ice-platform", "lithium-plate", "solid-fuel", "quantum-processor"]),
}


def floor(name):
    """{tile item: count} of a layout's floor script, or nothing"""
    p, c = os.path.join(OUT, name + "_floor.lua"), Counter()
    if os.path.exists(p):
        for tile, x0, y0, x1, y1 in re.findall(r'\{"([\w-]+)", (-?\d+), (-?\d+)(?:, (-?\d+), (-?\d+))?\}', open(p).read()):
            c[tile] += (int(x1) - int(x0) + 1) * (int(y1) - int(y0) + 1) if x1 else 1
    return c


def load(files, more, made):
    c = Counter()
    for f in files:
        if f[0] == "-":                              # what an earlier trip brought
            c.subtract(load([f[1:]], {}, []))
            continue
        for e in read_layout(os.path.join(OUT, f + ".fkp")).entities.values():
            c[AS.get(e.name, e.name)] += 1
            v = dict(e.attrs).get("request_filters")
            for sec in (json.loads(v) if isinstance(v, str) else v or {"sections": []})["sections"]:
                ask = {q["name"]: q["count"] for q in sec["filters"]}
                if ask not in (MAKER, ROCKET):       # those go with the last trip
                    c.update(ask)
        c.update(floor(f))
    c.pop("rocket-silo", None)                       # made on the spot
    c.update(more)
    for k in made:
        n = c.pop(k, 0)
        c.update({i: m * n for i, m in MAKES.get(k, {}).items()})
    return +c


def makers():
    """what some machine on Nauvis makes, from every district's recipes"""
    from make_all import ORDER
    got = {"wood", "coal", "stone", "iron-ore", "copper-ore", "iron-plate", "copper-plate", "steel-plate", "stone-brick", "uranium-ore"}
    for f in ORDER:
        for p in files(f):
            got |= {dict(e.attrs).get("recipe") for e in read_layout(p).entities.values()}
    return got


def slots_of(c):
    return sum(-(-n // ITEMS[k][0]) for k, n in c.items())


if __name__ == "__main__":
    known = makers()
    for planet in sys.argv[1:] or [*TRIPS, "nauvis"]:
        rows, carried = [], set()
        trips, made = TRIPS.get(planet, ((), ()))
        before = list(TRIPS)[:list(TRIPS).index(planet)] if planet in TRIPS else []
        room = SLOTS.get(planet, HOLD - STORES - SPARE - sum(5 + slots_of(KEEP[p]) for p in before))
        for i, (files, more) in [(k, ([], v)) for k, v in HOME.items()] if planet == "nauvis" else \
                list(enumerate(trips, 1)) + [("keep", ([], KEEP[planet])), ("own", ([], OWN))] + [(k, ([], v)) for k, v in WAYS.get(planet, {}).items()]:
            c = load(files, more, made if type(i) is int else [])
            slots = slots_of(c)
            lifts = sum(n / ITEMS[k][1] for k, n in c.items())
            print(f"{planet} {i}: {len(c)} items, {lifts:.1f} launches, {slots} slots" + (f" OVER {room}" if slots > room else f" of {room}"))
            print("   nobody makes:", *sorted(f"{k} {n}" for k, n in c.items() if k not in known and k not in FROM))
            carried |= set(c)
            rows.append(f'["{i}"] = {{' + ", ".join(f'["{k}"] = {n}' for k, n in sorted(c.items())) + "}")
        if planet == "aquilo":           # what no longer has a use aboard when it arms for the edge: the home pad asks for it (trip=left). Forty slots of it stood in four thousand rockets' place
            left = sorted((carried | {"cryogenic-science-pack"}) - set(WAYS[planet]["edge"]) - {"firearm-magazine", "ice", "carbon", "rocket", "iron-ore", "railgun-ammo"})
            rows.append('["left"] = {' + ", ".join(f'["{k}"] = 2000' for k in left) + "}")
        with open(os.path.join(OUT, f"cargo_{planet}.lua"), "w", newline="\n") as f:
            f.write(f'local PLANET = "{planet}"\nlocal TRIPS = {{\n  ' + ",\n  ".join(rows) + "}\nlocal FROM = {" + ", ".join(f'["{k}"] = "{v}"' for k, v in FROM.items()) + "}\n" + open(os.path.join(HERE, "lua", "cargo.lua")).read())
