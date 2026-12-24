"""The launch yard's refineries (M10a) give light oil for rocket fuel and a little gas with it, and the gas went into one plastic plant for LowDensity. From M11a on plastic and structures come from elsewhere too: the casters rest, the plastic stands,
the refineries fill with gas and rocket fuel falls from 36 a minute to 11. So the plant makes solid fuel out of the gas from then on, and its belt goes along row -121 under the northern row of fuel makers, five of which take it with long hands over the pipe:
the gas is wanted whenever the light oil is. The old belt is taken up first, for the plastic on it would stand at the new end for ever. Writes out/gas_fuel.fkp; GAS is what the plan does."""
from base import *
def run(a, b, d):      # belts from a to b, both ends in
    (x0, y0), (x1, y1) = a, b; n = max(abs(x1 - x0), abs(y1 - y0)); return [(x0 + (x1 - x0) * i // max(n, 1), y0 + (y1 - y0) * i // max(n, 1), d) for i in range(n + 1)]
WAY = run((325, -147), (331, -147), "E") + run((332, -147), (332, -147), "N") + run((332, -148), (336, -148), "E") + run((337, -148), (337, -147), "S") + run((337, -146), (259, -146), "W") + run((258, -146), (258, -122), "S") + run((258, -121), (222, -121), "W")
E = [f"b{x}_{-y} transport-belt {x},{y} {d}" for x, y, d in WAY] + [f"h{x} long-handed-inserter {x},-123 S" for x in (246, 240, 234, 228, 222)]
open(os.path.join(OUT, "gas_fuel.fkp"), "w").write("fkp 3 gas_fuel\n" + "".join(f"e {l}\n" for l in E))
# The casters' plastic from M11a, whose trunk stands full till purple draws on it: without it the structures stopped with the gas, the freighter waited for the structures, and the plants for purple waited in Fulgora for the freighter (the way: lab/way.py, ents/casterway.json)
import json, sys
sys.path.insert(0, os.path.join(HERE, "lab"))
from way import pieces
open(os.path.join(OUT, "caster_way.fkp"), "w").write("fkp 3 caster_way\ne s fast-splitter 200,-210 W\n" + "".join(f"e {l}\n" for l in pieces("b", json.load(open(os.path.join(HERE, "ents", "casterway.json"))))))
GAS = ["  recipe @324,-142 chemical-plant solid-fuel-from-petroleum-gas      # the yard's gas into its fuel, no longer into plastic (make_gasfuel.py)", "  decon 325,-148,337,-147", "  decon 258,-146,337,-146", "  decon 258,-145,258,-121", "  at +2m", "  paste out/gas_fuel.fkp @0,0 ghosts", "  paste out/caster_way.fkp @0,0 ghosts force      # and the casters on the new works' plastic"]
if __name__ == "__main__": print(len(E), "pieces")
