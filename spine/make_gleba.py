"""Gleba: the yard, the jellynut line, then the works round one loop."""
from base import *
from make_lantern import ent
from make_landfall import MAKER, ROCKET, ask, robots
from make_mall import ring
from make_gleba_lines import SITE, fill, line


def under(item, n, op="<"):
    return " connect_to_logistic_network=true logistic_condition='" + json.dumps({"first_signal": {"type": "item", "name": item}, "comparator": op, "constant": n}, separators=(",", ":")) + "'"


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

works = [  # the north row: what goes from machine to machine, the loop's side, the fruit's side
    # (a hand whose chamber does not stand yet takes whatever comes and then holds it for ever: each is told what its chamber eats)
    "fast-inserter -76,-297 E" + pick("yumako-mash"), "bulk-inserter -72,-297 W" + pick("yumako-mash"),
    "bulk-inserter -68,-297 E" + pick("jelly"), "fast-inserter -64,-297 W" + pick("jelly"),
    "fast-inserter -79,-295 S" + pick("carbon", "nutrients"), "inserter -77,-295 N" + under("carbon-fiber", 400),
    "fast-inserter -73,-295 N" + pick("yumako-seed", "spoilage"),
    "inserter -75,-295 S" + pick("nutrients"), "inserter -67,-295 S" + pick("nutrients"),        # for the choppers, when those are chambers too
    "inserter -71,-295 S" + pick("nutrients"), "fast-inserter -65,-295 N" + pick("jellynut-seed", "spoilage"),
    "inserter -63,-295 S" + pick("bioflux", "nutrients"), "inserter -61,-295 N" + under("rocket-fuel", 200),
    "fast-inserter -60,-295 S" + pick("spoilage"),
    # the inner row
    "inserter -77,-289 N", "bulk-inserter -75,-291 E" + pick("nutrients"), "fast-inserter -73,-293 N" + pick("bioflux", "nutrients"), "bulk-inserter -71,-291 W" + pick("nutrients"), "inserter -69,-289 N",
    "fast-inserter -61,-291 W", "passive-provider-chest -60,-291", "inserter -59,-291 W" + pick("spoilage"),
    # off the loop into stock, and robots' things onto it
    "inserter -80,-293 E" + pick("carbon-fiber"), 
    "requester-chest -81,-292 " + ask({"pentapod-egg": 10}),
    "inserter -80,-291 E" + pick("yumako-seed", "jellynut-seed"), 
    "inserter -80,-290 E" + pick("spoilage") + under("spoilage", 3000), "passive-provider-chest -81,-290",      # to start again on
    "requester-chest -56,-290 " + ask({"carbon": 50}),
    "inserter -68,-287 N" + pick("rocket-fuel"),
    # biochambers and soil, their parts by robot
    "assembling-machine-2 -66,-285 recipe=biochamber", "inserter -64,-285 E", "inserter -64,-286 W",
    "requester-chest -63,-285 " + ask({"iron-plate": 40, "electronic-circuit": 10, "landfill": 10}), "passive-provider-chest -63,-286",
    "assembling-machine-2 -57,-285 recipe=nutrients-from-spoilage", "inserter -55,-285 E", "spoil: requester-chest -54,-285 " + ask({"spoilage": 100}),
    "inserter -58,-306 W" + under("spoilage", 4000, ">"),            # what stock has too much of goes to the fire
    ]
heat = ["fast-inserter -56,-314 W", "requester-chest -54,-307 " + ask({"rocket-fuel": 10}), "heat-pipe -54,-312 N", "heat-pipe -52,-310 N", "heat-pipe -52,-314 N"]


guard = [f"laser-turret {x},{y}" for x, y in [(-66, -291), (-66, -289), (-60, -289), (-84, -293), (-87, -290), (-85, -284), (-56, -282), (-56, -288)]]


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
    ent("gleba_heat", heat)
    ring("ringgleba", 0, 21, 0, 6, (0, 5))
    force(research=HANDS)
    works_at = cells(standing_layout(elaborate(os.path.join(HERE, "gleba.fk")))) | rect(-80, -302, -56, -299) | rect(-58, -309, -57, -299)     # and where its own belts go
    district("gleba_yard", box=(-113, -288, -55, -270), planet="gleba", before=[], later={"gleba_silo": ["all/silo"]}, keep=works_at)
    line("gleba_jelly", works_at)
    line("gleba_yumako", works_at)
    # the chambers want eggs: they are pasted when the fields bear and a nest is raided. A raid brings ten and each chamber costs one, so first come the
    # three that need each other: bioflux, nutrients of it, and the breeder beside those; and only from then on the spoilage goes to nutrients: ten of it make
    # one, which rots in five minutes if nobody eats it. Then rocket fuel, which eats the jelly nobody else wants, and a second breeder; then packs and
    # fibre. The hands that fetch eggs for a chamber come with it: before it stands they would take the eggs and keep them till they hatch
    SITES["gleba"] = SITE - {(-55, -300)} - rect(-97, -300, -80, -300)          # filled for the two lines
    d, lay = district("gleba", box=(-86, -316, -35, -283), planet="gleba", before=["gleba_yard", "gleba_jelly", "gleba_yumako"],
             later={"gleba_first": ["flux/", "food/", "egg1/", "hands/spoil"], "gleba_more": ["fuel/", "egg2/", "egg2_in/"], "gleba_cells": ["fiber/", "pack/", "pack_in/"]}, but=("sushi-end",))      # the ash belt gets only what burns
    part("gleba_heat", d, lay, ["heat"])
    fill("gleba", lay)
    ent("guard_gleba", guard)
    district("guard_gleba", box=(-92, -298, -50, -278), planet="gleba", before=["gleba_yard", "gleba", "gleba_jelly", "gleba_yumako"])
    chop()
