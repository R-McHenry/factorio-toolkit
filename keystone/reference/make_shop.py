"""The parts shop (shop.fk): an assembler for each dear part that ships and planets are built of, each with a chest robots fill, and a hand that stops at so many in stock. South of the yard's silos.
One paste in place of thirty jobs carried to the benches by hand. `python3.12 keystone/make_shop.py` ; SHOP is what stands in it."""
from base import *
from make_m7 import LIM
A = "assembling-machine-2"
# item: what one takes | how many in stock at most | crafts' worth asked for
SHOP = {
    "space-platform-starter-pack": ("space-platform-foundation=60 steel-plate=20 processing-unit=20", 1, 1), "cargo-bay": ("steel-plate=20 processing-unit=5 low-density-structure=20", 12, 2),
    "asteroid-collector": ("processing-unit=5 electric-engine-unit=8 low-density-structure=20", 4, 1), "crusher": ("steel-plate=10 electric-engine-unit=10 low-density-structure=20", 4, 1),
    "thruster": ("steel-plate=10 processing-unit=10 electric-engine-unit=5", 4, 1), "assembling-machine-3": ("assembling-machine-2=2 speed-module=4", 4, 1),
    "constant-combinator": ("copper-cable=5 electronic-circuit=2", 5, 2), "decider-combinator": ("copper-cable=5 electronic-circuit=5", 5, 2), "engine-unit": ("steel-plate=1 iron-gear-wheel=1 pipe=2", 20, 5), "pump": ("steel-plate=1 engine-unit=1 pipe=1", 5, 2),
    "rocket-launcher": ("iron-plate=5 iron-gear-wheel=5 electronic-circuit=5", 40, 4), "rocket-turret": ("steel-plate=20 iron-gear-wheel=20 processing-unit=4 carbon-fiber=20 rocket-launcher=4", 24, 1),
    "nuclear-reactor": ("copper-plate=500 steel-plate=500 advanced-circuit=500 concrete=500", 1, 1), "heat-exchanger": ("copper-plate=100 steel-plate=10 pipe=10", 5, 1), "steam-turbine": ("copper-plate=50 iron-gear-wheel=50 pipe=20", 8, 1),
    "heat-pipe": ("copper-plate=20 steel-plate=10", 300, 5), "bulk-inserter": ("iron-gear-wheel=15 electronic-circuit=15 advanced-circuit=1 fast-inserter=1", 10, 2), "electric-furnace": ("steel-plate=10 advanced-circuit=5 stone-brick=10", 12, 2),
    "speed-module": ("electronic-circuit=5 advanced-circuit=5", 20, 4), "efficiency-module": ("electronic-circuit=5 advanced-circuit=5", 40, 4), "speed-module-2": ("speed-module=4 advanced-circuit=5 processing-unit=5", 12, 1), "storage-tank": ("iron-plate=20 steel-plate=5", 5, 2), "solar-panel": ("copper-plate=5 steel-plate=5 electronic-circuit=15", 20, 4), "boiler": ("pipe=4 stone-furnace=1", 6, 2),
    "heating-tower": ("boiler=2 heat-pipe=5 concrete=20", 3, 1), "cargo-landing-pad": ("steel-plate=25 processing-unit=10 concrete=200", 1, 1), "burner-inserter": ("iron-plate=1 iron-gear-wheel=1", 5, 5),
    "iron-stick": ("iron-plate=1", 400, 50), "fast-transport-belt": ("iron-gear-wheel=5 transport-belt=1", 300, 20), "fast-underground-belt": ("iron-gear-wheel=40 underground-belt=2", 10, 2), "fast-splitter": ("iron-gear-wheel=10 electronic-circuit=10 splitter=1", 5, 2),
    "gun-turret": ("iron-gear-wheel=10 copper-plate=10 iron-plate=20", 100, 6), "requester-chest": ("steel-chest=1 electronic-circuit=3 advanced-circuit=1", 20, 5), "storage-chest": ("steel-chest=1 electronic-circuit=3 advanced-circuit=1", 10, 5), "repair-pack": ("iron-gear-wheel=2 electronic-circuit=2", 200, 10),
    "centrifuge": ("steel-plate=50 iron-gear-wheel=100 advanced-circuit=100 concrete=100", 2, 1), "oil-refinery": ("steel-plate=15 iron-gear-wheel=10 electronic-circuit=10 pipe=10 stone-brick=10", 6, 1), "offshore-pump": ("iron-gear-wheel=2 pipe=3", 2, 2), "barrel": ("steel-plate=1", 12, 10),
    "logistic-robot": ("flying-robot-frame=1 advanced-circuit=2", 100, 10), "roboport": ("steel-plate=45 iron-gear-wheel=45 advanced-circuit=45", 5, 1)}
def ask(goods, k): return "request_filters='{\"sections\":[{\"filters\":[" + ",".join('{"comparator":"=","count":%d,"index":%d,"name":"%s","quality":"normal"}' % (int(n) * k, i + 1, g) for i, (g, n) in enumerate(q.split("=") for q in goods.split())) + "],\"index\":1}]}'"
# military packs for the far weapons and the railgun, six thousand of them: two makers here beside the arms bench's two, whose chests robots fill from now on (arms_auto)
SHOP |= {"military-science-pack": ("piercing-rounds-magazine=1 grenade=1 stone-wall=2", 400, 10), "grenade": ("iron-plate=5 coal=10", 300, 8), "stone-wall": ("stone-brick=5", 600, 20), "piercing-rounds-magazine": ("firearm-magazine=2 steel-plate=1 copper-plate=2", 1500, 20)}
TWICE = ["military-science-pack", "grenade", "grenade", "piercing-rounds-magazine"]
ROWS, X0, N = (-35, -29, -23, -10, -4), 207, 12
E = ["port: roboport 224,-16"]
for i, (item, (goods, most, k)) in enumerate([*SHOP.items()] + [(t, SHOP[t]) for t in TWICE]):
    x, y = X0 + 3 * (i % N), ROWS[i // N]
    E += [f"m{i}: {A} {x},{y} recipe={item}", f"a{i}: fast-inserter {x - 1},{y + 2} S", f"o{i}: inserter {x + 1},{y + 2} N {LIM(item, most)}", f"r{i}: requester-chest {x - 1},{y + 3} {ask(goods, k)}", f"p{i}: passive-provider-chest {x + 1},{y + 3}", f"q{i}: medium-electric-pole {x},{y + 2}"]
ent("shop", E); open(os.path.join(HERE, "shop.fk"), "w").write('# the parts shop (make_shop.py)\nbox (20, -270) (470, 230)\nw = Literal<file="ents/shop.ent"> @(0, 0)\n')
if __name__ == "__main__":
    print(i + 1, "makers"); district("shop", box=(200, -46, 262, 6), stands=Stands("h17.json"), research="all", parts={"shop": []})
# concrete stays at the silo works, where the water is: robots fill its chest too, and its hand keeps 1,500 in stock
open(os.path.join(OUT, "concrete_auto.fkp"), "w").write(f"fkp 3 concrete_auto\ne c requester-chest 59,37 {ask('stone-brick=5 iron-ore=1', 40)}\ne o inserter 62,39 N {LIM('concrete', 1500)}\n")
# and refined concrete beside it, which Aquilo's trips take 400 of and nothing made after M7: its hand drops into a chest where the last silo's maker stood
open(os.path.join(OUT, "refined_auto.fkp"), "w").write(f"fkp 3 refined_auto\ne c requester-chest 69,33 {ask('concrete=20 iron-stick=8 steel-plate=1', 5)}\ne o fast-inserter 66,35 N {LIM('refined-concrete', 600)}\ne p passive-provider-chest 66,36\n")
# the arms bench's seven chests, asking
ARMS = {123: "firearm-magazine=100", 124: "steel-plate=50", 125: "copper-plate=100", 127: "grenade=50", 120: "grenade=50", 128: "stone-wall=100", 121: "stone-wall=100"}
# and its two hands stop at three thousand packs: without a limit a hundred carriers flew coal and bricks across the base while the silos waited for plates
open(os.path.join(OUT, "arms_cap.fkp"), "w").write(f"fkp 3 arms_cap\ne a inserter 42,130 N {LIM('military-science-pack', 3000)}\ne b inserter 42,118 S {LIM('military-science-pack', 3000)}\n")
open(os.path.join(OUT, "arms_auto.fkp"), "w").write("fkp 3 arms_auto\n" + "".join(f"e c{y} requester-chest 39,{y} {ask(g, 1)}\n" for y, g in ARMS.items()))
