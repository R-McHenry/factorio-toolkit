from base import *
from make_lantern import ent
from make_landfall import ask


def keep(item, n):
    return (f" connect_to_logistic_network=true logistic_condition='{{\"first_signal\":{{\"type\":\"item\",\"name\":\"{item}\"}},"
            f"\"comparator\":\"<\",\"constant\":{n}}}'")


ent("oretap", ["inserter 106,39 W" + keep("iron-ore", 100), "passive-provider-chest 107,39"])
ent("refined", ["r: assembling-machine-2 150,104 W recipe=refined-concrete",
                "inserter 150,102 N", "requester-chest 151,101 " + ask({"steel-plate": 20}), "inserter 151,102 N",
                "assembling-machine-2 154,104 recipe=iron-stick", "inserter 152,104 E",
                "requester-chest 157,104 " + ask({"iron-plate": 50}), "inserter 156,104 E",
                "inserter 150,106 N" + keep("refined-concrete", 500), "store: passive-provider-chest 150,107"])
if __name__ == "__main__":
    d, lay = district("concrete", pole=WOOD, box=(141, 98, 157, 107), later={"refined": ["fine/"]})      # its two asking chests are more than the kit has: it waits for the research that makes them
    district("oretap", pole=WOOD, box=(104, 35, 109, 39))
