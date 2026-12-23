"""Vulcanus: the lines that come in (ore, coal, calcite, acid), then the works."""
import re
from base import *
from lines import *
from make_lantern import ent
from make_landfall import ask

BOX = (-26, -110, 34, -20)
BAD = hard("vulcanus")
FEW = (" connect_to_logistic_network=true logistic_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"tungsten-carbide\"},"
       "\"comparator\":\"<\",\"constant\":600}'")


INLETS = set(rect(30, -60, 34, -55)) | set(rect(-26, -92, -22, -88)) | set(rect(-23, -21, -21, -17))        # where the works' own lines begin: no pole of a field's line goes there


def line(name, start):
    """A field and its line to the works, NAME.fk: the net lays the belt from the row's end at `start`, big poles go up along it, one at every port."""
    src = open(os.path.join(HERE, name + ".fk"), encoding="utf8").read()
    ports = [tuple(map(int, p)) for p in re.findall(r"= Port @\((-?\d+), (-?\d+)\)", src)]
    ends = [tuple(map(int, p)) for p in re.findall(r"@\((-?\d+), (-?\d+)", src)]
    xs, ys = [x for x, _ in ends], [y for _, y in ends]

    def edit(d, lay):
        return d, stood(lay, poles(way(lay, start), BAD | cells(lay) | INLETS, ports=ports))
    district(name, box=(min(xs) - 25, min(ys) - 25, max(xs) + 25, max(ys) + 25), planet="vulcanus", edit=edit, keep=rect(*BOX),
             options=dict(work=3_000_000, obstacles=Obstacles(no_underground=SITES["vulcanus", "wet"])))


if __name__ == "__main__":
    line("vulcan_ore", (-38, -236))
    line("vulcan_coal", (-28, 74))
    line("vulcan_calcite", (146, 82))
    before = ["vulcan_ore", "vulcan_coal", "vulcan_calcite"]
    district("vulcan_acid", box=(35, -72, 112, -40), planet="vulcanus", before=before)
    H = [  # carbide for the makers; the rocks' ore starts it
         "inserter -16,-75 E" + FEW, "passive-provider-chest -17,-75",
         "inserter -2,-86 W" + FEW.replace("carbide", "plate"), "passive-provider-chest -1,-86",       # for Aquilo's railguns
         "requester-chest -17,-74 " + ask({"tungsten-ore": 200}), "inserter -16,-74 W",
         # big drills and foundries
         "requester-chest 18,-75 " + ask({"advanced-circuit": 20, "electric-engine-unit": 20, "tungsten-carbide": 20, "electric-mining-drill": 2}),
         "inserter 17,-75 E", "inserter 17,-76 W", "passive-provider-chest 18,-76",
         "requester-chest 25,-66 " + ask({"steel-plate": 50, "electronic-circuit": 30, "tungsten-carbide": 50, "refined-concrete": 20}),
         "inserter 24,-66 E", "inserter 24,-67 W", "passive-provider-chest 25,-67",
         "requester-chest 25,-72 " + ask({"lubricant-barrel": 2}), "inserter 24,-72 E", "inserter 24,-73 W", "passive-provider-chest 25,-73",
         "pipe 22,-70", "pipe 22,-69", "pipe 22,-68",
         # the packs, for the silo's robots
         "inserter 4,-75 W", "passive-provider-chest 5,-75",
         "roboport 2,-64"]
    H += [f"solar-panel {x},{y}" for y in (-31, -28) for x in range(-13, 6, 3)]
    ent("vulcanus", H)
    district("vulcanus", box=BOX, planet="vulcanus", before=before + ["vulcan_acid"], joins=(999, 999, 999, 999), later={"vulcanus_silo": ["yard/l/silo"], "vulcanus_first": ["iron/", "drills/"], "vulcanus_cast": ["copper/", "plate1/", "plate2/", "packs/"], "vulcanus_yard": (-15, -44, 13, -26)})
    for name in before:                        # the works stand first
        bridge(name, "vulcanus", "vulcanus_yard", planet="vulcanus")
