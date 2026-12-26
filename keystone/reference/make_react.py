"""The second reactor: react.plan, from M5a's save m5b. One reactor gives 40 MW and the base asks 38 to 43 from hour 7 on; two side by side give 160 of heat. It stands on the first one's east side, where the water column was;
the first's southern exchangers get their water by a new line down the west. Seven exchangers and fourteen turbines, 70 MW more."""
from collections import Counter
from base import *
F = lambda name, ents, wires=(): open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\n" + "".join(f"e {l}\n" for l in ents) + "".join(f"w 0 copper {w}\n" for w in wires))
P = "medium-electric-pole"
water = [f"w{y} pipe -22,{y}" for y in range(-30, -7)] + [f"x{x} pipe {x},-8" for x in range(-21, -15)]
F("react_water", water)
heat = [f"a{y} heat-pipe -7,{y}" for y in (-11, -10)] + [f"b{i} heat-pipe {x},-9" for i, x in enumerate(range(-7, 3))] + [f"c{i} heat-pipe {x},-14" for i, x in enumerate(range(-4, 9))]
north, south = (-2, 1, 5, 8), (-6, -2, 2)
ex = [f"n{i} heat-exchanger {x},-15" for i, x in enumerate(north)] + [f"s{i} heat-exchanger {x},-8 S" for i, x in enumerate(south)]
tu = [f"tn{i}{k} steam-turbine {x},{y}" for i, x in enumerate(north) for k, y in enumerate((-19, -24))] + [f"ts{i}{k} steam-turbine {x},{y}" for i, x in enumerate(south) for k, y in enumerate((-4, 1))]
pipes = [f"p{i} pipe {x},{y}" for i, (x, y) in enumerate([(-7, -17), (-6, -17), (-5, -17), (-4, -17), (-4, -16), (-4, -15), (3, -15), (-4, -8), (0, -8)])]
poles = {"pa": (-4, -20), "pb": (-4, -24), "pc": (3, -19), "pd": (3, -24), "pe": (10, -20), "pf": (10, -24), "pg": (-4, -5), "ph": (-4, 0), "pi": (0, -5), "pj": (0, 0), "pk": (-3, -10), "q": (10, -15), "r": (6, -6)}
hands = ["fh inserter -4,-13 E", "fc steel-chest -3,-13", "sh inserter -4,-12 W", "sc steel-chest -3,-12"]
E = ["r2 nuclear-reactor -7,-14"] + heat + ex + tu + pipes + [f"{k} {P} {x},{y}" for k, (x, y) in poles.items()] + hands
F("react", E + [f"old {P} 10,-6"], ["r old", "pa pc", "pc pe", "pa pb", "pc pd", "pe pf", "pe q", "pg pi", "pg ph", "pi pj", "pg pk", "pi r"])
if __name__ == "__main__":
    lay = read_layout(os.path.join(OUT, "react.fkp")); n = Counter(tuple(c) for e in lay.entities.values() for c in lay.cells(CAT, e)); print("on each other:", [c for c, k in n.items() if k > 1][:6]); print(Counter(e.name for e in lay.entities.values()))
    C = {"copper-plate": "289,185", "iron-gear-wheel": "289,186", "steel-plate": "289,185", "pipe": "289,187", "advanced-circuit": "289,187", "concrete": "286,183"}
    MOST = {"copper-plate": 300, "advanced-circuit": 200, "iron-gear-wheel": 600, "concrete": 500}      # the stock's taps stop at 500 copper: more than that at once is never there
    def load(item, n, c):
        m, out = MOST.get(item, 1000), []
        while n > 0: k = min(n, m); out += (["  at +2m"] if out else []) + [f"  when have {item} >= {k}", f"  carry {item} {k} in @{c} --name steel-chest"]; n -= k
        return out
    L = ["# The second reactor (written by make_react.py)", "from m5b", "w: paste out/react_water.fkp @0,0 ghosts",
         "[ # concrete for the reactor: the silo works' first machine", "  when made centrifuge >= 3", "  carry stone-brick 260 in @59,37 --name steel-chest", "  at +2m", "  carry iron-ore 52 in @59,37 --name steel-chest", "]",
         "[ # the centrifuges' bench goes on: turbines, exchangers, pipes for the heat, the reactor. The kit's store has 4 exchangers, 21 heat pipes and 2 turbines left", "  when made centrifuge >= 4", "  at +30s", "  recipe @286,186 assembling-machine-2 steam-turbine"]
    L += load("copper-plate", 700, "289,185") + load("iron-gear-wheel", 600, "289,186") + load("pipe", 260, "289,187") + ["  when made steam-turbine >= 12", "  recipe @286,186 assembling-machine-2 heat-exchanger"]
    L += load("copper-plate", 300, "289,185") + load("steel-plate", 30, "289,186") + load("pipe", 30, "289,187") + ["  when made heat-exchanger >= 3", "  recipe @286,186 assembling-machine-2 heat-pipe"]
    L += load("copper-plate", 120, "289,185") + load("steel-plate", 60, "289,186") + ["  when made heat-pipe >= 6 and research nuclear-power", "  recipe @286,186 assembling-machine-2 nuclear-reactor"]
    L += load("copper-plate", 500, "289,185") + load("steel-plate", 500, "289,186") + load("advanced-circuit", 600, "289,187") + load("concrete", 500, "286,183") + ["  when made nuclear-reactor >= 1 and built w",
         "  decon -8,-16,-8,-9                      # the water column where it goes", "  at +20s", "  n: paste out/react.fkp @0,0 ghosts", "  when built n and have uranium-fuel-cell >= 60", "  carry uranium-fuel-cell 50 in @-3,-13 --name steel-chest", "  save react", "]",
         "[ when done n and have uranium-fuel-cell >= 20      # the kit's chest asks for one cell at a time, and from the fuel works a robot flies longer than one lasts: at hour 15 both reactors went out and took the robots with them", "  request @-16,-14 requester-chest uranium-fuel-cell=10", "  when have uranium-fuel-cell >= 110", "  carry uranium-fuel-cell 100 in @-3,-13 --name steel-chest", "]",
         "on keep repeat 1m when alert no-research do research nuclear-power solar-energy", "end +300m", ""]
    open(os.path.join(HERE, "react.plan"), "w").write("\n".join(L))
