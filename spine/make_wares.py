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
         ("firearm-magazine", {"iron-plate": 20}, 400),
         ("piercing-rounds-magazine", {"firearm-magazine": 10, "steel-plate": 5, "copper-plate": 10}, 100),
         ("uranium-rounds-magazine", {"piercing-rounds-magazine": 5, "uranium-238": 5}, 300)]
X, Y = 209, 220
if __name__ == "__main__":
    L = []
    for i, (recipe, parts, n) in enumerate(WARES):
        y = Y + 3 * i
        L += [("fill: " if "lubricant" in recipe else "") + f"assembling-machine-2 {X},{y} recipe={recipe}",
              f"requester-chest {X - 3},{y - 1} " + ask(parts), f"inserter {X - 2},{y - 1} W",
              f"inserter {X - 2},{y + 1} E" + keep(recipe, n), f"passive-provider-chest {X - 3},{y + 1}"]
        L += [f"medium-electric-pole {X - 2},{y}"]
    ent("wares", L)
    district("wares", box=(204, 216, 213, 245))
