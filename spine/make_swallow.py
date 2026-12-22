"""The ship. Everything but the fluid pipes is placed here; the router lays those."""
from base import *
from make_lantern import ent, ship

ent("thruster", ["t: thruster 0,0 N"])
L = []


def when(item, op, n):
    return (f" circuit_enabled=true circuit_condition='{{\"first_signal\":{{\"type\":\"item\",\"name\":\"{item}\"}},"
            f"\"comparator\":\"{op}\",\"constant\":{n}}}'")


def hand(key, x, y, d, item, limit="", kind="inserter"):
    """a hand that moves one item, under a condition on the hub's count"""
    L.append(f"{key}: {kind} {x},{y} {d} use_filters=true filters='[{{\"index\":1,\"name\":\"{item}\",\"quality\":\"normal\","
             f"\"comparator\":\"=\"}}]'{limit}")


# the bow: collectors with long hands over the magazines' row on to the chunks' row
KIND = {"m": "metallic", "c": "carbonic", "o": "oxide"}
for i, (cx, kinds) in enumerate(((-6, "o"), (-1, "mc"), (4, "o"))):
    L.append(f"asteroid-collector {cx},-13 N chunk-filter='[" + ",".join(f'"{KIND[k]}-asteroid-chunk"' for k in kinds) + "]'")
    for j, k in enumerate(kinds):
        item = KIND[k] + "-asteroid-chunk"
        hand(f"k{i}{j}", cx - j, -11, "N", item, when(item, "<", 5 if k == "o" else 3), "long-handed-inserter")
L += [f"transport-belt {x},-9 W" for x in range(4, -10, -1)] + [f"transport-belt -10,{y} S" for y in range(-9, -1)]
L += ["transport-belt -10,-1 E", "underground-belt -9,-1 E ug=in", "underground-belt -6,-1 E ug=out", "inserter -5,-1 W"]
# magazines: one hand to the bow and the sides, one to the stern
for x in (-8, -3, 2, 7):
    L += [f"gun-turret {x},-12", f"inserter {x},-11 S"]
hand("gun1", 4, -1, "W", "firearm-magazine")
hand("gun2", 4, 0, "W", "firearm-magazine")
for y in (-1, 0):
    L += [f"transport-belt 5,{y} E", f"underground-belt 6,{y} E ug=in", f"underground-belt 8,{y} E ug=out", f"transport-belt 9,{y} E"]
L += [f"transport-belt 10,{y} N" for y in range(-1, -10, -1)] + [f"transport-belt {x},-10 W" for x in range(10, -12, -1)]
L += [f"transport-belt -12,{y} S" for y in range(-10, -3)]
L += [f"transport-belt 10,{y} S" for y in range(0, 19)] + [f"transport-belt {x},19 W" for x in range(10, -12, -1)]
for x, y, hx, hy, d in ((13, -5, 11, -5, "W"), (-14, -5, -13, -5, "E"), (10, 22, 10, 20, "N"), (-10, 22, -10, 20, "N")):
    L += [f"gun-turret {x},{y}", f"inserter {hx},{hy} {d}"]
# south of the hub: magazines and plates
L += ["mag: assembling-machine-2 -3,6 recipe=firearm-magazine", "inserter -3,4 S", "kiln: electric-furnace 3,6"]
hand("plates", -4, 4, "N", "iron-plate", when("firearm-magazine", "<", 200))
hand("ore", 3, 4, "N", "iron-ore", when("iron-ore", ">", 60))      # the oxidizer's ore first
L.append("plate: inserter 2,4 S" + when("iron-plate", "<", 200))
# power
for y in (10, 13, 16):
    L += [f"solar-panel {x},{y}" for x in (-9, -6, -3, 2, 5, 8)]
L += ["substation 0,13", "post: medium-electric-pole -2,-5", "medium-electric-pole 1,-5"]
L += [f"medium-electric-pole {x},{y}" for x, y in ((4, 1), (-5, 0), (1, 4), (1, 8), (-7, -11), (0, -11), (6, -11), (9, -4), (-9, -4), (11, -4), (-13, -4), (8, 20), (-8, 20), (9, -11), (-11, -8))]
ent("swallow", L)

if __name__ == "__main__":
    ship("swallow", box=(-17, -14, 15, 26), keep=rect(12, -14, 15, 26) | rect(-17, -14, -12, 26))
