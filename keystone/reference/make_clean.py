"""Clean air: home's drills give more than half its smoke (599 of 1,070 a minute at hour 19), and what the ground and the trees do not take feeds the nests. Three efficiency modules take four fifths of a drill's power and smoke.
Six robot-fed benches by the red circuits' store, from M7 on: four of efficiency modules, one of piercing rounds, which until then hang on loads counted out in M8's plan, and one of repair packs: M7's 250 were used up at hour 16.8, and from then on nothing was mended. lua/clean.lua orders the modules in, as the upgrade planner does. Writes out/clean.fkp; CLEAN is what the plan does."""
from make_m7 import *
from make_shop import ask
CELLS = [(191, "efficiency-module", "electronic-circuit=5 advanced-circuit=5", 8, 300)] + [(x, "efficiency-module", "electronic-circuit=5 advanced-circuit=5", 8, 300) for x in (194, 197, 200)] + [(203, "piercing-rounds-magazine", "firearm-magazine=2 steel-plate=1 copper-plate=2", 25, 3000), (206, "repair-pack", "iron-gear-wheel=2 electronic-circuit=2", 25, 400)]
E, W = [], []
for i, (x, item, goods, k, most) in enumerate(CELLS):
    E += [f"m{i} assembling-machine-2 {x},166 recipe={item}", f"a{i} fast-inserter {x - 1},168 S", f"o{i} inserter {x + 1},168 N {LIM(item, most)}", f"r{i} requester-chest {x - 1},169 {ask(goods, k)}", f"p{i} passive-provider-chest {x + 1},169", f"q{i} medium-electric-pole {x},168"]
    if i: W.append(f"q{i - 1} q{i}")
E += ["old1 medium-electric-pole 183,165", "old2 medium-electric-pole 209,171"]; W += ["old1 q0", "q5 old2"]
fkp("clean", E, W)
BEAT = "on clean repeat 10m when research efficiency-module and made efficiency-module >= 12 do game --file lua/clean.lua efficiency-module electric-mining-drill pumpjack big-mining-drill assembling-machine-2 assembling-machine-1 chemical-plant oil-refinery      # what holds no module yet, drills first, as far as the stock goes"
CLEAN = ["[ when research logistic-system and made requester-chest >= 6", "  paste out/clean.fkp @0,0 ghosts      # clean air for the nests' sake (make_clean.py)", "]", BEAT]
if __name__ == "__main__": print(len(E), "pieces")
