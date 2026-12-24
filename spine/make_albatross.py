"""The ship for Aquilo and the edge. Everything but the fluid pipes is placed here; the router lays those.
out/albatross.fkp flies with rockets; out/albatross_rail.fkp adds the railguns once they are made."""
from base import *
from make_lantern import aim, ent, ship

# hands, belts, bays and poles; what the hands serve stands in albatross.fk
L, RAIL = [], []

# a rocket (two plates and an explosive) kills a medium asteroid that eats ten plates' worth of bullets, and a launch lifts 500
# explosives: rockets take the big and the medium, far out, and bullets what comes through
BAYS = 6                                   # rows of two cargo bays, 40 slots each, between the hub and the reactor
D = 4 * (BAYS - 1)                         # so far everything behind them stands further aft (albatross.fk has it in its numbers)
TOP, FOOT, W, E = -11, 29 + D, -12, 11     # the ring's rows and columns


def when(item, op, n, kind="item"):
    return (f" circuit_enabled=true circuit_condition='{{\"first_signal\":{{\"type\":\"{kind}\",\"name\":\"{item}\"}},"
            f"\"comparator\":\"{op}\",\"constant\":{n}}}'")


def hand(key, x, y, d, item, limit="", kind="inserter"):
    """a hand that moves one item, under a condition on the hub's count"""
    L.append(f"{key}: {kind} {x},{y} {d} use_filters=true filters='[{{\"index\":1,\"name\":\"{item}\",\"quality\":\"normal\","
             f"\"comparator\":\"=\"}}]'{limit}")


# the ring: north up the east side, west over the bow, south, and back under the turbines; one tile counts it
READ = (E, 3)
ring = [(E, y, "N") for y in range(FOOT, TOP, -1)] + [(x, TOP, "W") for x in range(E, W, -1)] \
    + [(W, y, "S") for y in range(TOP, FOOT)] + [(x, FOOT, "E") for x in range(W, E)]
L += [("read: " if (x, y) == READ else "") + f"fast-transport-belt {x},{y} {d}" + (" circuit_read_hand_contents=true circuit_contents_read_mode=2" if (x, y) == READ else "") for x, y, d in ring]
L += [f"fast-transport-belt {x},-1 E" for x in range(5, E)] + [f"fast-transport-belt {x},0 E" for x in range(5, E - 1)] + [f"bulk-inserter {E - 1},0 W"]      # a belt from inside loads the inner lane, a hand the outer
L += [f"src{i}: bulk-inserter 4,{y} W use_filters=true circuit_set_filters=true" for i, y in ((1, -1), (2, 0))]
# the bow, from the west: guns, railguns' places, collectors; the chunks' row runs under it and overboard
L += [f"long-handed-inserter {x},-12 N" for x in (1, 4, 9)]       # the collectors', upstream of the crushers: what falls on the row behind them is lost
L += [f"fast-inserter {x},-12 S" for x in (-12, -7, -6, E)]            # the guns'
for x in (-10, -3, 6):
    RAIL.append(f"railhand{x}: inserter {x},-12 S")
# a railgun turns 36 degrees either way: what drifts in from the side is the flanks' to stop. One huge asteroid takes the hub at a blow
for y in (-3, 35 + D // 12 * 3):
    RAIL += [f"railhandw{y}: inserter -13,{y} E", f"railhande{y}: inserter 12,{y} W"]
L += [f"transport-belt {x},-10 W" for x in range(9, -11, -1)]
L += ["fast-underground-belt -11,-10 W ug=in", "fast-underground-belt -17,-10 W ug=out", "fast-inserter -18,-10 E"]      # under the ring and the corner's rocket turret
# the hub has 59 slots, a bay 20 more, and a full hub stops everything. It leaves for the edge with its ammunition made:
# rockets 100, magazines 50, railgun rounds 60 (ten a slot), explosives 16 and plates 15 for what it shoots on the way, ore 10, carbon 6, ice 6,
# and steel, cable, cells, floor 10: 273 of 299.
# The last leg by the game's own tables (count = probability x km x 3.8, measured to Aquilo): 680 big and 400 huge asteroids, which break into 1200 big
# and 5600 medium. Flown, it takes 2200 rockets to Aquilo and 900 for each tenth of the last leg, 300 magazines a tenth, 220 railgun rounds to seven tenths and as many again after. At half speed 10,000 rockets, 600 rounds and 5000
# magazines reached the edge with 356, 73 and 1877 left and nothing lost.
for key, x, chunk, product, n in (("cm", -3, "metallic", "iron-ore", 500), ("cc", 0, "carbonic", "carbon", 300), ("co", 3, "oxide", "ice", 300)):
    hand(key, x, -9, "N", chunk + "-asteroid-chunk", when(product, "<", n))
# behind it, over the chunks' row
L += [f"long-handed-inserter {x},-9 N" for x in (-9, -7, 7, 9)]
# the sides and the stern
L += [f"fast-inserter {x},{y} {d}" for y in (-6, -10) for x, d in ((-13, "E"), (12, "W"))]        # none astern: they only shoot at what has passed
for y in (1, 16, 31, 31 + D // 2, FOOT - 1):
    L += [f"fast-inserter -13,{y} E", f"fast-inserter 12,{y} W"]
# a magazine works on each flank: the ring's ore through two furnaces straight into the maker, magazines back on the ring.
# A medium asteroid takes 27 plain bullets, so a leg burns half a magazine a second: two plates, more than the hub's furnace makes
for key, hx, x, a, b in (("me", 12, 14, "W", "E"), ("mw", -13, -15, "E", "W")):
    for n, c in ((1, 8), (2, 23)):
        L += [f"inserter {hx},{y} {a}" for y in (c - 4, c + 4)]
        L += [f"inserter {x},{c - 2} N", f"inserter {x},{c + 2} S", f"assembling-machine-2 {x},{c} recipe=firearm-magazine",
              f"{key}{n}: inserter {hx},{c} {b}" + when("firearm-magazine", "<", 120)]
L += [f"inserter -9,{30 + D} N", f"inserter 9,{30 + D} N"]
# the hub's sides: rockets and railgun rounds west, magazines and plates east
# each hand told what it may take: one that stands before its machine does takes whatever lies first in the hold, and holds it for ever
FROM = {"rocket": ("iron-plate", "explosives"), "rail": ("steel-plate", "copper-cable", "explosives"), "mag": ("iron-plate",)}
for key, x, y, recipe, product, n in (("rocket", -7, -3, "rocket", "rocket", 4500), ("rail", -7, 2, "railgun-ammo", "railgun-ammo", 600), ("mag", 6, -3, "firearm-magazine", "firearm-magazine", 2000)):
    only = " use_filters=true filters='" + json.dumps([{"index": i + 1, "name": g, "quality": "normal", "comparator": "="} for i, g in enumerate(FROM[key])], separators=(",", ":")) + "'"
    hx, a, b = (-5, "E", "W") if x < 0 else (4, "W", "E")
    L += [f"{key}m: assembling-machine-{2 if key == 'mag' else 3} {x},{y} recipe={recipe}", f"{key}: inserter {hx},{y - 1} {a}" + only + when(product, "<", n), f"inserter {hx},{y + 1} {b}"]
L += ["electric-furnace 6,2"]
hand("ore", 4, 1, "W", "iron-ore", when("iron-ore", ">", 200))       # the oxidizer's ore first
L += ["plate: inserter 4,3 E" + when("iron-plate", "<", 200)]
# the reactor: a cell in while it is cool, the spent one out
# between the rows of bays, from the hub by a long hand and a belt
L += [f"cargo-bay {x},{6 + 4 * i}" for i in range(BAYS) for x in (-2, 4)]
hand("cells", 0, 5, "N", "uranium-fuel-cell", when("uranium-fuel-cell", "<", 3), "long-handed-inserter")       # by what lies on that belt, which would hold eighty
L += [("way: " if y == 7 else "") + f"transport-belt 0,{y} S" + (" circuit_read_hand_contents=true circuit_contents_read_mode=2" if y == 7 else "") for y in range(7, 8 + D)] + [f"cell: inserter 0,{8 + D} N" + when("signal-T", "<", 600, "virtual")]
L += [f"inserter 1,{8 + D} S"] + [f"transport-belt 1,{y} N" for y in range(7 + D, 6, -1)] + ["long-handed-inserter 1,5 S"]
# the fluids' makers, off the ring; the reactor's water comes first, so thruster fluids are made of spare ice only
L += [f"inserter {x},6 {d}" for x, d in ((-11, "W"), (10, "E"))]
L += [f"{k}: inserter {x},{y} {d}" + when("ice", ">", 120) for k, x, y, d in (("ox", -11, 11 + D, "W"), ("fu", 10, 11 + D, "E"), ("ox2", -11, 13, "W"), ("fu2", 10, 13, "E"))]
L += [f"solar-panel {x},{y}" for x in (-2, 1) for y in (17 + D, 20 + D)]     # enough to start the reactor
L += ["post: medium-electric-pole -2,-5", "medium-electric-pole 1,-5"]
L += [f"medium-electric-pole {x},{y}" for x, y in ((-11, -12), (-5, -12), (0, -12), (5, -12), (10, -12), (-11, -9), (-5, -9), (1, -9), (5, -9), (8, -9),
      (12, -8), (-5, -5), (4, -5), (-5, 0), (4, 2), (0, 6), (8, 3), (-11, 8), (10, 8), (-13, 3), (12, 3), (-13, 10), (12, 10), (-13, 17), (12, 17), (-13, 25), (12, 25), (-13, 30), (12, 30))]
L += [f"medium-electric-pole {x},{y + D}" for x, y in ((-13, 30), (12, 30), (-3, 15), (3, 15), (3, 19), (-7, 19), (-11, 14), (10, 14), (-11, 25), (10, 25), (0, 24), (-7, 30), (7, 30))]
L += [f"medium-electric-pole {x},{y}" for y in range(12, 8 + D, 6) for x in (-6, 6, -11, 10)]      # past the bays
ent("albatross", L + RAIL)
ent("gun", ["m: gun-turret 0,0 N" + aim("medium", "small")])
ent("rocketgun", ["m: rocket-turret 0,0 N" + aim("big", "medium")])
ent("railgun", ["m: railgun-turret 0,0 N" + aim("huge")])

if __name__ == "__main__":
    ship("albatross", box=(-18, -18, 17, 35 + D), keep=rect(12, -18, 17, 35 + D) | rect(-18, -18, -13, 35 + D) | rect(-18, -18, 17, -5) | rect(-18, 35 + D, 17, 35 + D), later={"albatross_rail": ["hull/l/railm", "hull/l/railh", "rail"]})
    # for the edge its hands fill the hold and it cruises at half the speed, so half as many huge ones come at a time (flown at 35 the bow
    # was broken at 97 of 100): the same three pieces under other limits, pasted over them
    lay = read_layout(os.path.join(OUT, "albatross.fkp"))
    new = []
    for k, was, n in (("hull/l/rocket", 4500, 12000), ("hull/l/mag", 2000, 5000), ("hull/l/rail", 600, 700), ("slow/p/m", 30, 15)):
        a = dict(lay.entities[k].attrs)
        a["circuit_condition"] = a["circuit_condition"].replace(f'"constant":{was}', f'"constant":{n}')
        assert a["circuit_condition"] != dict(lay.entities[k].attrs)["circuit_condition"], k
        new.append(dataclasses.replace(lay.entities[k], attrs=tuple(sorted(a.items()))))
    write_layout(dataclasses.replace(lay.with_entities(remove=list(lay.entities), add=new), wires=()), os.path.join(OUT, "albatross_full.fkp"))
