"""Fulgora: the yard; then the scrap field with the belt it feeds and the bank of recyclers at its end, and the works along the belt."""
from base import *
from make_lantern import ent
from make_landfall import ask

BOX = (-73, -134, -19, -72)
X, OUT_X, BACK_X = -44, -33, -25                       # the field's belt, the bank's, the way back
ROWS = range(-127, -101, 5)                             # the drills' rows
A, B = -98, -81                                        # the belt's rows, out and back
S = "scrap"
CALM = ("efficiency-module",) * 3                      # a fifth of the power; the steam and the lightning carry that
DRILL, RECYCLER = fit("big-mining-drill", *CALM), fit("recycler", *CALM)
# they dig only while less than two thousand of any one kind lie behind the bank: the way back carries one lane, a piece of scrap comes to more than one
# piece on it, and the chests would fill
DIG = DRILL + (" circuit_read_resources=false circuit_enabled=true circuit_condition='{\"first_signal\":{\"type\":\"virtual\",\"name\":\"signal-everything\"},\"comparator\":\"<\",\"constant\":2000}'")


def under(item, n):
    return (" connect_to_logistic_network=true logistic_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"" + item
            + "\"},\"comparator\":\"<\",\"constant\":" + str(n) + "}'")


def pick(item):
    return " use_filters=true filters='[{\"index\":1,\"name\":\"" + item + "\",\"quality\":\"normal\",\"comparator\":\"=\"}]'"


L = []
for y in ROWS:
    L += [f"dw{-y}: big-mining-drill {X - 7},{y} E resource={S}{DIG}", f"recycler {X - 3},{y} E{RECYCLER}",
          f"de{-y}: big-mining-drill {X + 7},{y} W resource={S}{DIG}", f"recycler {X + 3},{y} W{RECYCLER}"]
top = min(ROWS) - 3
belt = [(X, y, "S") for y in range(top, A - 1)] + [(x, A - 1, "E") for x in range(X, OUT_X - 1)] + [(OUT_X - 1, A - 1, "S")] \
    + [(x, A, "W") for x in range(OUT_X - 1, -67, -1)] + [(-67, y, "S") for y in range(A, B)] \
    + [(x, B, "E") for x in range(-67, OUT_X)] + [(OUT_X, y, "N") for y in range(B, min(ROWS), -1)] \
    + [(BACK_X, y, "N") for y in range(B - 1, top + 2, -1)] + [(x, top + 2, "W") for x in range(BACK_X, -27, -1)] \
    + [(-27, y, "N") for y in range(top + 2, top, -1)] + [(x, top, "W") for x in range(-27, -40, -1)] \
    + [(x, top, "W") for x in range(-41, X, -1)] + [(x, top - 1, "W") for x in range(-41, X - 1, -1)] + [(X - 1, top - 1, "S"), (X - 1, top, "E")]
L += [f"$belt {x},{y} {d}" for x, y, d in belt] + [f"$split -40,{top - 1} W"]
# the bank: a hand and a recycler every two cells, and a chest behind each. No hand feeds a recycler that still holds pieces, so with all of them
# waiting for room on a full way back the loop stood for good. One wire adds the chests up and goes to the drills
ent("bank_scrap", [w for y in range(B - 2, min(ROWS) + 1, -2) for w in (f"$hand {OUT_X + 1},{y} W", f"recycler {OUT_X + 3},{y} E{RECYCLER}",
                                                                        f"c{-y}: steel-chest {OUT_X + 6},{y - 1}", f"fast-inserter {OUT_X + 7},{y - 1} W")])
# electromagnetic plants for the works, and recyclers for the bank
L += ["assembling-machine-2 -70,-96 recipe=iron-stick", "inserter -68,-96 E", "inserter -70,-94 N",
      "inserter -68,-92 E", "inserter -70,-90 N",
      "assembling-machine-2 -70,-88 recipe=electromagnetic-plant", "fast-inserter -68,-88 E",
      "requester-chest -70,-85 " + ask({"holmium-plate": 150}), "inserter -70,-86 S",
      "inserter -72,-88 E" + under("electromagnetic-plant", 5), "passive-provider-chest -73,-88",
      f"assembling-machine-2 -49,{B - 3} recipe=recycler", f"fast-inserter -49,{B - 1} S",
      f"inserter -49,{B - 5} S" + under("recycler", 10), f"passive-provider-chest -49,{B - 6}",
      # the first dozen are made of what comes along, for scrap gives nothing before a recycler stands; later the chest fills from the works' own stock
      f"requester-chest -52,{B - 3} " + ask({"processing-unit": 72, "steel-plate": 240, "iron-gear-wheel": 480, "concrete": 240}), f"inserter -51,{B - 3} W"]
# circuits and structures for the rocket, into stock; ice for the boilers
for y, item, n in ((-91, "processing-unit", 300), (-89, "low-density-structure", 150)):
    L += [f"fast-inserter -66,{y} W" + pick(item) + under(item, n), f"passive-provider-chest -65,{y}"]
L.append(f"fast-inserter -62,{B + 1} N")
L += ["roboport -36,-73", "roboport -70,-103", "substation -60,-116"]
L += [f"accumulator {x},{y}" for x in range(-64, -53, 2) for y in range(-122, -111, 2) if (x, y) != (-60, -116)]
# a battery takes 300 kW, so their number is also how much of a stroke is kept: what room the east and the north shore have
RODS = [(-24, y) for y in (-124, -112, -100, -88)]
SHORE = [(-22, -124), (-22, -122), *((-22, y) for y in range(-117, -102, 2)), *((-20, y) for y in range(-117, -106, 2)),
         (-46, -131), (-44, -132), (-42, -132), (-40, -133), (-38, -133), (-38, -131), (-36, -133), (-36, -131), (-34, -132)]
L += [f"accumulator {x},{y}" for x, y in SHORE]
L += [f"lightning-rod {x},{y}" for x, y in ((-54, -125), (-54, -110), *RODS, (-72, -99), (-54, -73), (-32, -73), (-66, -114))]
ent("scrap", L)

# the works: a machine's own hand takes only what its recipe wants
L = [f"fast-inserter {x},{A + 1} N" for x in (-63, -62, -58, -57, -53, -52, -46, -40, -36)]
L += [f"fast-inserter {x},{B - 1} S" for x in (-64, -63, -56)]
L += [f"fast-inserter {x},{B + 1} N" for x in (-57, -33)]
L += ["inserter -60,-96 E", "inserter -55,-96 W"]           # superconductor
L += ["inserter -33,-76 N" + under("rocket-fuel", 100), "passive-provider-chest -33,-75",
      "inserter -49,-75 N", "passive-provider-chest -49,-74", "inserter -41,-75 N", "passive-provider-chest -41,-74",
      "inserter -39,-85 W" + under("holmium-plate", 600), "passive-provider-chest -38,-85",
      "long-handed-inserter -57,-92 N" + under("superconductor", 600), "passive-provider-chest -57,-90"]        # for Aquilo: its machines, its processors, its guns
ent("fulgora", L)

ent("fulgora_base", ["roboport -5,-28", "substation 5,-28", "substation 5,-20"]
    + [f"accumulator {x},{y}" for y in range(-32, -19, 2) for x in range(-1, 14, 2) if (x, y) not in ((5, -28), (5, -20), (13, -32))]
    + [f"lightning-rod {x},{y}" for x, y in ((-9, -30), (-14, -14), (16, -30), (22, -14), (16, 0), (2, 2), (-12, -2))])
if __name__ == "__main__":
    district("fulgora_base", box=(-20, -38, 26, 6), planet="fulgora", before=[], later={"fulgora_silo": ["yard/l/silo"]})
    # the loop goes first and the works later, along it: one design, two pastes; every pole is in the first
    district("scrap", src="fulgora.fk", box=(-77,) + BOX[1:], planet="fulgora", before=[], but=("sushi-end",), later={"fulgora": [
        "hands/", "cap", "super", "hol", "melt", "accu", "lyte", "plate", "crack", "pack", "fuel", "ocean", "heavy", "light", "solution"]})
