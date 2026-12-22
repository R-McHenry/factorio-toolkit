"""The planets' common yard, as ents/landfall.ent (landfall.fk places it in each planet's design)."""
import json
from make_lantern import ent


def ask(items, only=False):
    """The attribute that has a requester chest ask for {item: count}; only: and send off whatever else is in it (what rots)."""
    f = [{"comparator": "=", "count": n, "index": i, "name": k, "quality": "normal"} for i, (k, n) in enumerate(items.items(), 1)]
    return "request_filters='" + json.dumps({"sections": [{"filters": f, "index": 1}]} | ({"trash_not_requested": True} if only else {}), separators=(",", ":")) + "'"


MAKER = {"steel-plate": 1000, "processing-unit": 200, "electric-engine-unit": 200, "pipe": 100, "concrete": 1000}
ROCKET = {"processing-unit": 50, "low-density-structure": 50, "rocket-fuel": 50}


def robots(x, y, hx, side):
    """Robots come down as cargo: a chest at x,y and its hand at hx,y put them into the port (the first ten carriers are brought
    by the spider). No repair packs in it: a port offers those to its network, and chest and port would pass them round for ever."""
    return [f"requester-chest {x},{y} " + ask({"construction-robot": 50, "logistic-robot": 50}), f"inserter {hx},{y} {side}"]


# In three files, as the parts come down: what the spider builds from its pods (out/PLANET_yard.fkp), the works, and the silo
# with the chests that ask for its parts (out/PLANET_silo.fkp; asked for earlier they take the yard's own steel and pipes).
ent("landfall", [
    "pad: cargo-landing-pad 0,0",
    "port: roboport 18,4", *robots(21, 2, 20, "E"),
    "storage-chest 21,3", "storage-chest 21,4", "storage-chest 21,5",
    "silo: rocket-silo 10,0 recipe=rocket-part use_transitional_requests=true",
    "silo_load: requester-chest 4,0 " + ask(ROCKET), "silo_hand1: fast-inserter 5,0 W",
    "silo_maker: assembling-machine-2 18,-3 recipe=rocket-silo",
    "silo_parts: requester-chest 18,0 " + ask(MAKER), "silo_hand2: fast-inserter 18,-1 S",
    "silo_hand3: fast-inserter 20,-3 W", "silo_out: passive-provider-chest 21,-3",
])
