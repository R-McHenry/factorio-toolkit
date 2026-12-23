from base import *
from make_lantern import ent
from make_landfall import ask
from make_concrete import keep

# recipe, what its chest asks for (two or three makings), how many are kept
WARES = [("lubricant-barrel", {"barrel": 5}, 10),
         ("barrel", {"steel-plate": 10}, 10),
         ("logistic-robot", {"flying-robot-frame": 4, "advanced-circuit": 8}, 60),
         ("accumulator", {"iron-plate": 10, "battery": 25}, 100),
         ("assembling-machine-3", {"speed-module": 8, "assembling-machine-2": 4}, 5),
         ("firearm-magazine", {"iron-plate": 40}, 600),
         ("piercing-rounds-magazine", {"firearm-magazine": 10, "steel-plate": 5, "copper-plate": 10}, 100),
         ("uranium-rounds-magazine", {"piercing-rounds-magazine": 5, "uranium-238": 5}, 300),
         # the ring round the base (make_lasers.py), two makers of them
         ("laser-turret", {"steel-plate": 40, "electronic-circuit": 44, "battery": 24}, 30),
         ("laser-turret", {"steel-plate": 40, "electronic-circuit": 44, "battery": 24}, 60),
         # for the far ship
         ("rocket-turret", {"steel-plate": 40, "iron-gear-wheel": 40, "processing-unit": 8, "carbon-fiber": 40, "rocket-launcher": 8}, 4),
         ("decider-combinator", {"copper-cable": 10, "electronic-circuit": 10}, 2),
         ("constant-combinator", {"copper-cable": 10, "electronic-circuit": 4}, 2)]
# one over another on the lubricant main's side, then a second row that faces it, as far as the robots rib's port serves
AT = [(209, 220 + 3 * i, -1) for i in range(8)] + [(201, y, 1) for y in (220, 223, 228, 231, 234, 237, 240)]
if __name__ == "__main__":
    L = []
    for (recipe, parts, n), (x, y, s) in zip(WARES, AT):
        a, b, d = x + 2 * s, x + 3 * s, "WE"
        L += [("fill: " if "lubricant" in recipe else "") + f"assembling-machine-2 {x},{y} recipe={recipe}",
              f"requester-chest {b},{y - 1} " + ask(parts), f"inserter {a},{y - 1} {d[s > 0]}",
              f"inserter {a},{y + 1} {d[s < 0]}" + keep(recipe, n), f"passive-provider-chest {b},{y + 1}"]
        L += [f"medium-electric-pole {a},{y}"]
    L += ["roboport 219,222", "medium-electric-pole 216,223"]        # the robots rib's port ends half a tile short of the hands: they stood still, told by no network
    ent("wares", L)
    district("wares", box=(200, 216, 220, 245), loose=["corner"])
