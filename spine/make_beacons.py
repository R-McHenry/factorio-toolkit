"""Beacons with speed modules beside the machines everything waits for: the labs' outer rows and the silo. Pasted when they stand."""
from base import *
from make_lantern import ent
MODS = json.dumps(CAT.module_requests("beacon", ["speed-module"] * 2), separators=(",", ":"))
spots = [(x, y) for y in (165, 186) for x in range(76, 92, 3)] + [(237, 273), (237, 276), (237, 279), (227, 282), (230, 282), (233, 282)]
ent("beacons", [f"beacon {x},{y} items='{MODS}'" for x, y in spots] + ["medium-electric-pole 93,167"])
with open(os.path.join(HERE, "beacons.fk"), "w", newline="\n") as f:
    f.write('# written by make_beacons.py\nall = Literal<file="ents/beacons.ent"> @(0, 0)\n')
district("beacons", box=(70, 160, 245, 290))
