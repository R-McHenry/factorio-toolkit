"""The planets' common yard, as ents/landfall.ent (landfall.fk places it in each planet's design)."""
import json
from make_lantern import ent


def ask(items):
    """The attribute that has a requester chest ask for {item: count}."""
    f = [{"comparator": "=", "count": n, "index": i, "name": k, "quality": "normal"} for i, (k, n) in enumerate(items.items(), 1)]
    return "request_filters='" + json.dumps({"sections": [{"filters": f, "index": 1}]}, separators=(",", ":")) + "'"


ent("landfall", [
    "pad: cargo-landing-pad 0,0",
    "silo: rocket-silo 10,0 recipe=rocket-part use_transitional_requests=true",
    "requester-chest 4,0 " + ask({"processing-unit": 50, "low-density-structure": 50, "rocket-fuel": 50}),
    "fast-inserter 5,0 W",
    "maker: assembling-machine-2 18,-3 recipe=rocket-silo",
    "requester-chest 18,0 " + ask({"steel-plate": 1000, "processing-unit": 200, "electric-engine-unit": 200, "pipe": 100, "concrete": 1000}),
    "fast-inserter 18,-1 S",
    "fast-inserter 20,-3 W",
    "passive-provider-chest 21,-3",
    "port: roboport 18,4",
    "storage-chest 21,3", "storage-chest 21,4", "storage-chest 21,5",
])
