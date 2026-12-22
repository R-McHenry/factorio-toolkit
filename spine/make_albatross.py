"""The ship for Aquilo and the edge. Everything but the fluid pipes is placed here; the router lays those.
out/albatross.fkp flies with rockets; out/albatross_rail.fkp adds the railguns once they are made."""
from base import *
from make_lantern import aim, ent, ship

L, RAIL = [], []
# a rocket kills a medium one outright for two plates and an explosive; in bullets it is seven plates. Guns take what gets near
GUN, BIG = aim("medium", "small"), aim("big", "medium")
TOP, FOOT, W, E = -11, 25, -12, 11         # the ring's rows and columns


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
L += [("read: " if (x, y) == READ else "") + f"transport-belt {x},{y} {d}" + (" circuit_read_hand_contents=true circuit_contents_read_mode=2" if (x, y) == READ else "") for x, y, d in ring]
L += ["transport-belt 5,0 N"] + [f"transport-belt {x},-1 E" for x in range(5, E)]
L += [f"src{i}: bulk-inserter 4,{y} W use_filters=true circuit_set_filters=true" for i, y in ((1, -1), (2, 0))]
# the bow, from the west: guns, railguns' places, collectors; the chunks' row runs under it and overboard
for x in (-7, 1, 9):
    L += [f"asteroid-collector {x},-14 N", f"long-handed-inserter {x},-12 N"]
for x in (-12, -4, 4, 12):
    L += [f"gun-turret {x},-13" + GUN, f"inserter {min(x, E)},-12 S"]
for x in (-10, -2, 6):
    RAIL += [f"railgun-turret {x},-15 N" + aim("huge", "big"), f"inserter {x},-12 S"]
L += [f"transport-belt {x},-10 W" for x in range(9, -11, -1)]
L += ["underground-belt -11,-10 W ug=in", "underground-belt -13,-10 W ug=out", "fast-inserter -14,-10 E"]
# the hub has 59 slots and a full one stops everything. In slots: ore 10, carbon 6, ice 6, plate 2, rockets 4, magazines 3,
# railgun rounds 6 (ten a slot), and from the ground explosives 10, steel 2, cable 1, cells 2, floor 1: 53
for key, x, chunk, product, n in (("cm", -3, "metallic", "iron-ore", 500), ("cc", 0, "carbonic", "carbon", 300), ("co", 3, "oxide", "ice", 300)):
    hand(key, x, -9, "N", chunk + "-asteroid-chunk", when(product, "<", n))
# behind it, over the chunks' row
L += ["rocket-turret -7,-7" + BIG, "long-handed-inserter -7,-9 N", "gun-turret -9,-7" + GUN, "long-handed-inserter -9,-9 N",
      "rocket-turret 7,-7" + BIG, "long-handed-inserter 7,-9 N", "gun-turret 10,-7" + GUN, "long-handed-inserter 9,-9 N"]
# the sides and the stern
L += ["rocket-turret -15,-6" + BIG, "inserter -13,-6 E", "rocket-turret 14,-6" + BIG, "inserter 12,-6 W"]
for y in (1, 16, 22):
    L += [f"gun-turret -14,{y}" + GUN, f"inserter -13,{y} E", f"gun-turret 14,{y}" + GUN, f"inserter 12,{y} W"]
# a magazine works on each flank: the ring's ore through two furnaces straight into the maker, magazines back on the ring.
# A medium asteroid takes 27 plain bullets, so a leg burns half a magazine a second: two plates, more than the hub's furnace makes
for key, hx, x, a, b in (("me", 12, 14, "W", "E"), ("mw", -13, -15, "E", "W")):
    L += [f"electric-furnace {x},{y}" for y in (4, 12)] + [f"inserter {hx},{y} {a}" for y in (4, 12)]
    L += [f"inserter {x},6 N", f"inserter {x},10 S", f"assembling-machine-2 {x},8 recipe=firearm-magazine",
          f"{key}: inserter {hx},8 {b}" + when("firearm-magazine", "<", 120)]
L += ["gun-turret -8,28" + GUN, "inserter -9,26 N", "gun-turret 9,28" + GUN, "inserter 9,26 N"]
# the hub's sides: rockets and railgun rounds west, magazines and plates east
for key, x, y, recipe, product, n in (("rocket", -7, -3, "rocket", "rocket", 400), ("rail", -7, 2, "railgun-ammo", "railgun-ammo", 60), ("mag", 6, -3, "firearm-magazine", "firearm-magazine", 300)):
    hx, a, b = (-5, "E", "W") if x < 0 else (4, "W", "E")
    L += [f"assembling-machine-2 {x},{y} recipe={recipe}", f"{key}: inserter {hx},{y - 1} {a}" + when(product, "<", n), f"inserter {hx},{y + 1} {b}"]
L += ["electric-furnace 6,2"]
hand("ore", 4, 1, "W", "iron-ore", when("iron-ore", ">", 200))       # the oxidizer's ore first
L += ["plate: inserter 4,3 E" + when("iron-plate", "<", 200)]
# the reactor: a cell in while it is cool, the spent one out
hand("cell", 0, 4, "N", "uranium-fuel-cell", when("signal-T", "<", 600, "virtual"))
L += ["inserter 1,4 S"]
# the fluids' makers, off the ring; the reactor's water comes first, so thruster fluids are made of spare ice only
L += [f"inserter {x},6 {d}" for x, d in ((-11, "W"), (10, "E"))]
L += [f"{k}: inserter {x},11 {d}" + when("ice", ">", 120) for k, x, d in (("ox", -11, "W"), ("fu", 10, "E"))]
L += [f"solar-panel {x},{y}" for x in (-2, 1) for y in (13, 16)]     # enough to start the reactor
L += ["post: medium-electric-pole -2,-5", "medium-electric-pole 1,-5"]
L += [f"medium-electric-pole {x},{y}" for x, y in ((-11, -12), (-5, -12), (0, -12), (5, -12), (10, -12), (-11, -9), (-5, -9), (1, -9), (5, -9), (8, -9),
      (12, -8), (-5, -5), (4, -5), (-5, 0), (4, 2), (-1, 4), (8, 3), (-11, 8), (10, 8), (-13, 3), (12, 3), (-13, 10), (12, 10), (-13, 15), (12, 15), (-13, 20), (12, 20), (-3, 11), (3, 11),
      (3, 15), (-7, 15), (-11, 21), (10, 21), (-11, 26), (11, 26))]
ent("albatross", L + RAIL)

if __name__ == "__main__":
    ship("albatross", box=(-17, -18, 16, 31), keep=rect(12, -18, 16, 31) | rect(-17, -18, -13, 31) | rect(-17, -18, 16, -5) | rect(-17, 31, 16, 31))
