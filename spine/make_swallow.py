"""The ship: its belts, hands, furnaces, bays and power. Turrets, collectors, crushers and plants are in swallow.fk with the nets that join them."""
from base import *
from make_lantern import ent, ship

SPEED = '[{"id":{"name":"speed-module"},"items":{"in_inventory":[{"inventory":4,"stack":0},{"inventory":4,"stack":1}]}}]'
ent("thruster", ["t: thruster 0,0 N"])
L = []


def when(item, op, n):
    return (f" circuit_enabled=true circuit_condition='{{\"first_signal\":{{\"type\":\"item\",\"name\":\"{item}\"}},"
            f"\"comparator\":\"{op}\",\"constant\":{n}}}'")


def hand(key, x, y, d, item, limit="", kind="inserter"):
    """a hand that moves one item, under a condition on the hub's count"""
    L.append(f"{key}: {kind} {x},{y} {d} use_filters=true filters='[{{\"index\":1,\"name\":\"{item}\",\"quality\":\"normal\","
             f"\"comparator\":\"=\"}}]'{limit}")


# the bow: collectors, long hands over the magazines' row (-11) on to the chunks' row (-10); what no crusher takes goes
# overboard at that belt's end, so no kind can stop the others
for x in (1, 4, 7):                  # upstream of the crushers: what falls on the belt behind them is lost
    L.append(f"long-handed-inserter {x},-12 N")
L += [f"transport-belt {x},-10 W" for x in range(7, -10, -1)] + [f"transport-belt -10,{y} S" for y in range(-10, -2)] + ["inserter -11,-3 E"]
for key, x, chunk, product, n in (("cm", -3, "metallic", "iron-ore", 400), ("cc", 0, "carbonic", "carbon", 100), ("co", 3, "oxide", "ice", 200)):
    hand(key, x, -9, "N", chunk + "-asteroid-chunk", when(product, "<", n))
# magazines: one hand to the bow and the sides, one to the stern. A gun with its bonuses empties two and a half a second, a slow hand gives less than one, and the belt
# more than a round and a half a second in flight: with slow hands nine guns of sixteen flew into Gleba empty, a thousand rounds in the hold
for x in (-10, -8, -6, -4, -2, 10):
    L.append(f"fast-inserter {x},-12 S")
for x in (-8, -6, 6, 8):
    L.append(f"long-handed-inserter {x},-9 N")
hand("gun1", 4, -1, "W", "firearm-magazine", kind="fast-inserter")       # no bulk hand: the mall makes none before the logistic system, and the ship lay an hour waiting for this one
hand("gun2", 4, 0, "W", "firearm-magazine", kind="fast-inserter")
for y in (-1, 0):
    L += [f"transport-belt 5,{y} E", f"underground-belt 6,{y} E ug=in", f"underground-belt 8,{y} E ug=out", f"transport-belt 9,{y} E"]
L += [f"transport-belt 10,{y} N" for y in range(-1, -11, -1)] + [f"transport-belt {x},-11 W" for x in range(10, -12, -1)]
L += [f"transport-belt -12,{y} S" for y in range(-11, -3)]
L += [f"transport-belt 10,{y} S" for y in range(0, 21)] + [f"transport-belt {x},21 W" for x in range(10, -12, -1)]
L += [f"fast-inserter {x},{y} {d}" for x, y, d in ((11, -5, "W"), (-13, -5, "E"), (11, -8, "W"), (-13, -8, "E"), (10, 22, "N"), (-10, 22, "N"))]
# south of the hub: magazines and plates. A trip takes nine hundred rounds, and with a plain hand and no modules the ship stood half an hour at home for them
L += ["mag: assembling-machine-2 -3,6 recipe=firearm-magazine items='" + SPEED + "'", "kiln: electric-furnace 3,6", "kiln2: electric-furnace 0,6"]
L += ["made: fast-inserter -3,4 S" + when("firearm-magazine", "<", 1700)]       # enough aboard, and the press fills up and stops
hand("plates", -4, 4, "N", "iron-plate", when("iron-plate", ">", 250), "fast-inserter")      # the last plates are freight, Gleba's chambers are made of them; the furnaces stop above that, or no ore ever turns to rounds
hand("ore", 3, 4, "N", "iron-ore", when("iron-ore", ">", 60))      # the oxidizer's ore first
hand("ore2", 0, 4, "N", "iron-ore", when("iron-ore", ">", 60))
L += [f"{k}: inserter {x},4 S" + when("iron-plate", "<", 400) for k, x in (("plate", 2), ("plate2", -1))]
# five bays, one behind the other off the hub's south-west corner (they stand on even cells only, and count only where they touch): with its own ice, ore and rounds aboard the hub alone has 31 slots free; three
# filled up on the second trip to the second planet, with what the first goes on needing and its packs aboard, and the ship waited over Nauvis for good
L += ["cargo-bay -6,4", "cargo-bay -6,8", "cargo-bay -10,8", "cargo-bay -6,12", "cargo-bay -10,12"]
# power
for y in (12, 15, 18):
    L += [f"solar-panel {x},{y}" for x in (-9, -6, -3, 2, 5, 8) if y > 12 or x > -6]
L += ["solar-panel 8,6", "solar-panel 8,9"]
L += ["substation 0,15", "post: medium-electric-pole -2,-5", "medium-electric-pole 1,-5"]
L += [f"medium-electric-pole {x},{y}" for x, y in ((4, 1), (-5, 1), (1, 4), (1, 8), (-7, -12), (0, -12), (6, -12), (-5, -9), (1, -9), (5, -9),
                                                  (9, -4), (-9, -4), (11, -7), (-11, -8), (8, 22), (-8, 22))]
ent("swallow", L)

if __name__ == "__main__":
    ship("swallow", box=(-17, -16, 15, 28), keep=rect(12, -16, 15, 28) | rect(-17, -16, -12, 28))
