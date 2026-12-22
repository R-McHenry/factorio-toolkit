"""Vulcanus: the lines that come in (ore, coal, calcite, acid), then the works."""
from base import *
from trail import *
from make_lantern import ent
from make_landfall import ask

BOX = (-26, -110, 34, -20)
BAD = hard("vulcanus")
FEW = (" connect_to_logistic_network=true logistic_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"tungsten-carbide\"},"
       "\"comparator\":\"<\",\"constant\":300}'")


def line(name, drills, belt, to, end, kind="electric-mining-drill", ports=()):
    """A field and its line: `drills` [(x, y, side it drops on)] along the cells of `belt`, whose last cell the trail to
    `to` runs on from; big poles and roboports all along. -> ents/NAME.ent, out/NAME.fkp"""
    size = 2 if kind == "big-mining-drill" else 1
    body = {c for x, y, _, _ in drills for c in rect(x - size, y - size, x + size, y + size)}
    row = [c for c, _ in belt[:-1]]
    bad = BAD | body | set(row) | set(rect(*BOX)) - {to}
    way = trail(belt[-1][0], to, bad, belt[-1][1], end, wet=SITES["vulcanus", "wet"])
    cells = {c for c, _, _ in way}
    L = [f"{kind} {x},{y} {d} resource={r}" for x, y, d, r in drills] + [f"transport-belt {x},{y} {d}" for (x, y), d in belt[:-1]] + belts(way)
    stop = [p for p in ports for p in [next((x, y) for r in range(3, 14) for x, y in sorted(rect(p[0] - r, p[1] - r, p[0] + r, p[1] + r))
                                            if not rect(x - 2, y - 2, x + 1, y + 1) & (bad | cells))]]
    L += [f"roboport {x},{y}" for x, y in stop]
    for x, y in stop:
        bad = bad | rect(x - 2, y - 2, x + 1, y + 1)
    L += [f"big-electric-pole {x},{y}" for x, y in poles(way, bad, ports=stop)]
    ent(name, L)
    with open(os.path.join(HERE, name + ".fk"), "w", newline="\n") as f:
        f.write(f"# written by make_vulcanus.py: a field on Vulcanus and its line to the works\nall = Literal<file=\"ents/{name}.ent\"> @(0, 0)\n")
    xs, ys = [c[0] for c in cells | body], [c[1] for c in cells | body]
    print(f"{name}: {len(way)} belts, {len(stop)} roboports at {stop}")
    district(name, box=(min(xs) - 8, min(ys) - 8, max(xs) + 8, max(ys) + 8), planet="vulcanus")


if __name__ == "__main__":
    T = "tungsten-ore"
    line("vulcan_ore", [(x, -239, "S", T) for x in range(-57, -36, 5)] + [(x, -233, "N", T) for x in range(-57, -36, 5)],
         [((x, -236), "E") for x in range(-59, -33)], (-26, -90), "E", "big-mining-drill", [(-33, -228), (-32, -182), (-32, -155), (-30, -136), (-30, -98)])
    line("vulcan_coal", [(x, y, d, "coal") for y in (72, 75, 78, 81) for x, d in ((-14, "E"), (-10, "W"))],
         [((-12, y), "N") for y in range(82, 69, -1)], (-22, -20), "N", ports=[(-12, 62), (-14, 14)])
    line("vulcan_calcite", [(x, y, d, "calcite") for x in (149, 152) for y, d in ((80, "S"), (84, "N"))],
         [((x, 82), "W") for x in range(153, 145, -1)], (34, -56), "W", ports=[(143, 78), (98, 80), (56, 66), (52, 22), (50, -24)])
    before = ["vulcan_ore", "vulcan_coal", "vulcan_calcite"]
    district("vulcan_acid", box=(35, -72, 112, -40), planet="vulcanus", before=before)
    H = [  # carbide for the makers; the rocks' ore starts it
         "inserter -16,-75 E" + FEW, "passive-provider-chest -17,-75",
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
