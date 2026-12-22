"""Gleba: the yard, the jellynut line, then the works round one loop."""
from base import *
from trail import *
from make_lantern import ent
from make_landfall import MAKER, ROCKET, ask, robots

T, B, LX, RX = -294, -288, -79, -58                     # the loop's rows and columns
TOWER, JELLY = (-83, -297), (-10, -240)                 # the farm towers: made soil for the yumako, the jellynut's own
LINE = "fast-transport-belt"


def under(item, n):
    return (" connect_to_logistic_network=true logistic_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"" + item
            + "\"},\"comparator\":\"<\",\"constant\":" + str(n) + "}'")


def pick(*items):
    f = [{"index": i, "name": n, "quality": "normal", "comparator": "="} for i, n in enumerate(items, 1)]
    return " use_filters=true filters='" + json.dumps(f, separators=(",", ":")) + "'"


yard = ["pad: cargo-landing-pad -84,-278", "silo: rocket-silo -65,-279 recipe=rocket-part use_transitional_requests=true",
        "silo_load: requester-chest -59,-279 " + ask(ROCKET), "silo_hand1: fast-inserter -60,-279 E",
        "silo_maker: assembling-machine-2 -75,-273 recipe=rocket-silo",
        "silo_parts: requester-chest -72,-273 " + ask(MAKER),
        "silo_hand2: fast-inserter -73,-273 E", "silo_hand3: fast-inserter -73,-272 W", "silo_out: passive-provider-chest -72,-272",
        "roboport -70,-285", *robots(-74, -287, -73, "W")]
# the farm towers want spoilage, which only Gleba has: they are made here
yard += ["assembling-machine-2 -90,-286 recipe=agricultural-tower", "requester-chest -87,-286 " + ask({"steel-plate": 20, "electronic-circuit": 6, "spoilage": 40, "landfill": 2}),
         "inserter -88,-286 E", "inserter -90,-284 N" + under("agricultural-tower", 3), "passive-provider-chest -90,-283"]
yard += [f"storage-chest -80,{y}" for y in range(-279, -275)]
yard += [f"solar-panel {x},{y}" for x, y in [(-92, -279), (-92, -276)] + [(x, -272) for x in range(-111, -86, 3)]]

fruit = [(LX - 1, y, "N") for y in range(-297, -300, -1)] + [(x, -300, "E") for x in range(LX - 1, RX)] + [(RX, y, "N") for y in range(-300, -312, -1)]
waste = [(-60, -296, "E"), (-59, -296, "E")] + [(-58, y, "N") for y in (-296, -297, -298)] + [(-58, -299, "E")] + [(-57, y, "N") for y in range(-299, -315, -1)]
loop = [(x, T, "E") for x in range(LX, RX)] + [(RX, y, "S") for y in range(T, B)] + [(x, B, "W") for x in range(RX, LX, -1)] + [(LX, y, "N") for y in range(B, T, -1) if y != -289]
works = [f"{LINE} {x},{y} {d}" for x, y, d in fruit + waste + loop]
works += [  # the north row: what goes from machine to machine, the loop's side, the fruit's side
    # (a hand whose chamber does not stand yet takes whatever comes and then holds it for ever: each is told what its chamber eats)
    "fast-inserter -76,-297 E" + pick("yumako-mash"), "bulk-inserter -72,-297 W" + pick("yumako-mash"),
    "bulk-inserter -68,-297 E" + pick("jelly"), "fast-inserter -64,-297 W" + pick("jelly"),
    "fast-inserter -74,-299 N", "fast-inserter -66,-299 N",
    "fast-inserter -79,-295 S" + pick("carbon", "nutrients"), "inserter -77,-295 N" + under("carbon-fiber", 400),
    "fast-inserter -73,-295 N" + pick("yumako-seed", "spoilage"),
    "inserter -75,-295 S" + pick("nutrients"), "inserter -67,-295 S" + pick("nutrients"),        # for the choppers, when those are chambers too
    "inserter -71,-295 S" + pick("nutrients"), "fast-inserter -65,-295 N" + pick("jellynut-seed", "spoilage"),
    "inserter -63,-295 S" + pick("bioflux", "nutrients"), "inserter -61,-295 N" + under("rocket-fuel", 200),
    "fast-inserter -60,-295 S" + pick("spoilage"),
    # the inner row
    "inserter -77,-289 N", "bulk-inserter -75,-291 E", "fast-inserter -73,-293 N" + pick("bioflux", "nutrients"), "bulk-inserter -71,-291 W", "inserter -69,-289 N",
    "fast-inserter -61,-291 W", "passive-provider-chest -60,-291", "inserter -59,-291 W" + pick("spoilage"),
    # off the loop into stock, and robots' things onto it
    "inserter -80,-293 E" + pick("carbon-fiber"), "passive-provider-chest -81,-293",
    "requester-chest -81,-292 " + ask({"pentapod-egg": 10}),
    "inserter -80,-291 E" + pick("yumako-seed", "jellynut-seed"), "passive-provider-chest -81,-291",
    "inserter -80,-290 E" + pick("spoilage") + under("spoilage", 3000), "passive-provider-chest -81,-290",      # to start again on
    "requester-chest -56,-290 " + ask({"carbon": 50}),
    "inserter -68,-287 N" + pick("rocket-fuel"), "passive-provider-chest -68,-286",
    # biochambers and soil, their parts by robot
    "assembling-machine-2 -66,-285 recipe=biochamber", "inserter -64,-285 E", "inserter -64,-286 W",
    "requester-chest -63,-285 " + ask({"iron-plate": 40, "electronic-circuit": 10, "landfill": 10, "yumako-seed": 4}), "passive-provider-chest -63,-286",
    "assembling-machine-2 -60,-285 recipe=artificial-yumako-soil", "inserter -62,-285 W", "inserter -62,-286 E",
    "assembling-machine-2 -57,-285 recipe=nutrients-from-spoilage", "inserter -55,-285 E", "spoil: requester-chest -54,-285 " + ask({"spoilage": 100}),
    # the yumako tower
    f"agricultural-tower {TOWER[0]},{TOWER[1]}", "fast-inserter -81,-297 W", "inserter -83,-295 S", "requester-chest -83,-294 " + ask({"yumako-seed": 10}),
    # wild fruit the spider picks, for the first seeds: robots bring it to the belt (the jellynut's hand is on its line)
    "inserter -77,-301 N" + pick("yumako"), "requester-chest -77,-302 " + ask({"yumako": 200}, only=True),
    # what rots on the fruit belt goes back into stock, and the odd wood, whether the tower is hungry or not: a lane of it lets no fruit through
    "fast-inserter -59,-305 E" + pick("spoilage", "wood"), "passive-provider-chest -60,-305",
    # heat: fruit to the one tower, waste to the other
    "fast-inserter -56,-314 W", "requester-chest -54,-307 " + ask({"rocket-fuel": 10}),
    "heat-pipe -54,-312 N", "heat-pipe -52,-310 N", "heat-pipe -52,-314 N"]


def soil():
    """out/gleba_soil.lua: made soil, as tile ghosts, under every plot of the yumako tower that is wetland and free."""
    p = [l.split() for l in open(os.path.join(HERE, "ground-gleba-wet.txt"))]
    rows = {int(q[0]): q[1] for q in p if len(q) == 2 and q[0].lstrip("-").isdigit()}
    taken = set().union(*(cells(read_layout(os.path.join(OUT, f + ".fkp"))) for f in ("gleba", "gleba_yard", "gleba_line")))
    plots = [rect(x - 1, y - 1, x + 1, y + 1) for x, y in sorted(((TOWER[0] + 3 * i, TOWER[1] + 3 * j) for i in range(-3, 4) for j in range(-3, 4)), key=lambda c: abs(c[0] - TOWER[0]) + abs(c[1] - TOWER[1]))]
    plots = [c for c in plots if not c & taken and all(rows.get(y, "")[x + 130:x + 131] in ("y", "Y") for x, y in c)]
    tiles = ", ".join(f"{{{x}, {y}}}" for c in plots for x, y in sorted(c) if rows[y][x + 130] == "y")
    with open(os.path.join(OUT, "gleba_soil.lua"), "w", encoding="utf8", newline="\n") as f:
        f.write(f"""-- Soil for the yumako tower, laid as tile ghosts, nearest plot first (make_gleba.py): {len(plots)} plots of nine.
local s, n = game.surfaces.gleba, 0
for _, t in ipairs{{{tiles}}} do
  if s.get_tile(t[1], t[2]).name == "wetland-yumako" and s.create_entity{{name = "tile-ghost", inner_name = "artificial-yumako-soil", position = {{t[1] + 0.5, t[2] + 0.5}}, force = "player"}} then n = n + 1 end
end
rcon.print(n .. " soil ghosts")
""")
    print(f"yumako: {len(plots)} plots")


def chop():
    """out/gleba_chop.fkp: chambers where the choppers' assemblers stood, for half as many seeds again."""
    P = "productivity-module"
    lay = read_layout(os.path.join(OUT, "gleba.fkp"))
    out = [dataclasses.replace(e, name="biochamber", attrs=type(e.attrs)((dict(e.attrs) | {"items": json.dumps(CAT.module_requests("biochamber", [P] * 4), separators=(",", ":"))}).items()))
           for k, e in lay.entities.items() if e.name == "assembling-machine-3"]
    write_layout(dataclasses.replace(lay.with_entities(remove=list(lay.entities), add=out), wires=()), os.path.join(OUT, "gleba_chop.fkp"))


if __name__ == "__main__":
    ent("gleba_yard", yard)
    ent("gleba", works)
    force(research="all")
    works_at = cells(standing_layout(elaborate(os.path.join(HERE, "gleba.fk"))))
    district("gleba_yard", box=(-113, -288, -55, -270), planet="gleba", before=[], later={"gleba_silo": ["all/silo"]}, keep=works_at)
    force(research="all")
    mine = works_at | cells(read_layout(os.path.join(OUT, "gleba_yard.fkp")))
    ground = hard("gleba")
    body = rect(JELLY[0] - 1, JELLY[1] - 1, JELLY[0] + 1, JELLY[1] + 1)
    shore = rect(-66, -303, -61, -302) | {(-56, -303)} | rect(-66, -301, -63, -301)      # the water's way to the works
    way = trail((JELLY[0] + 3, JELLY[1]), (-61, -301), ground | mine | body | shore | rect(-81, -300, -57, -283), None, "W", reach=7)
    way += [((-62, -301), "W", "in"), ((-67, -301), "W", "out"), ((-68, -301), "S", "belt")]
    bad = ground | mine | body | {c for c, _, _ in way}
    port = next((x, y) for r in range(20) for x, y in sorted(rect(-24 - r, -262 - r, -24 + r, -262 + r)) if not rect(x - 2, y - 2, x + 1, y + 1) & bad)
    line = belts(way, LINE) + ["inserter -47,-303 N" + pick("jellynut"), "requester-chest -47,-304 " + ask({"jellynut": 200}, only=True), f"agricultural-tower {JELLY[0]},{JELLY[1]}", f"fast-inserter {JELLY[0] + 2},{JELLY[1]} W", f"roboport {port[0]},{port[1]}",
                               f"inserter {JELLY[0]},{JELLY[1] - 2} N", f"requester-chest {JELLY[0]},{JELLY[1] - 3} " + ask({"jellynut-seed": 10})]
    bad |= rect(port[0] - 2, port[1] - 2, port[0] + 1, port[1] + 1) | {(JELLY[0] + 2, JELLY[1]), (JELLY[0], JELLY[1] - 2), (JELLY[0], JELLY[1] - 3)} | shore
    line += [f"big-electric-pole {x},{y}" for x, y in poles(way[:-8], bad, ports=[port])]
    ent("gleba_line", line)
    print(f"jellynut: {len(way)} belts, roboport {port}")
    district("gleba_line", src="gleba_line.fk", box=(-70, -305, 0, -238), planet="gleba", before=["gleba_yard"], keep=mine | shore)
    # the chambers want eggs: they are pasted when the rest stands and the nests are raided. A raid brings ten and each chamber
    # costs one, so first come the three that need each other: bioflux, nutrients of it, and the breeder beside those; and only from then on the spoilage
    # goes to nutrients: ten of it make one, which rots in five minutes if nobody eats it. Then rocket fuel, which eats the jelly nobody else wants, or
    # the nuts would never be chopped for their seeds, and a second breeder. Packs and fibre wait for fields that bear. The hands that fetch eggs for a
    # chamber come with it: before it stands they would take the eggs and keep them till they hatch
    district("gleba", box=(-86, -316, -35, -283), planet="gleba", before=["gleba_yard", "gleba_line"],
             later={"gleba_first": ["flux/", "food/", "egg1/", "hands/spoil"], "gleba_more": ["fuel/", "egg2/", "egg2_in/"], "gleba_cells": ["fiber/", "pack/", "pack_in/"]})
    soil()
    chop()
