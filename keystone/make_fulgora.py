"""M8, Fulgora: fulgora.plan, from the save m7. What the yard makes for the trips, the spider's ride from Vulcanus, Spine's works in four trips."""
import re
from base import *
from make_m6 import B, job, block
S = "../spine"
from make_m7 import R
R |= {"accumulator": {"iron-plate": 2, "battery": 5}, "lightning-rod": {"steel-plate": 8, "copper-cable": 12, "stone-brick": 4}, "bulk-inserter": {"iron-gear-wheel": 15, "electronic-circuit": 15, "fast-inserter": 1, "advanced-circuit": 1}, "copper-cable": {"copper-plate": .5},
      "boiler": {"pipe": 4, "stone-furnace": 1}, "steam-engine": {"iron-plate": 10, "iron-gear-wheel": 8, "pipe": 5}, "fast-transport-belt": {"iron-gear-wheel": 5, "transport-belt": 1}, "fast-splitter": {"iron-gear-wheel": 10, "electronic-circuit": 10, "splitter": 1}}
fkp = lambda name, ents, wires=(): open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\n" + "".join(f"e {l}\n" for l in ents) + "".join(f"w 0 copper {w}\n" for w in wires))
open(os.path.join(OUT, "cargo_fulgora.lua"), "w").write(open(os.path.join(HERE, S, "out", "cargo_fulgora.lua")).read().replace(', ["repair-pack"] = 20', ""))
fkp("fulgora_mark", ["r radar 300,200"])
more = lambda item, n: ["  # " + item] + job("b", item, n, n)
one = ["[ # the yard, bench b: gears first, then what is made of them; and rods"] + more("iron-gear-wheel", 1400)[1:] + more("fast-transport-belt", 260)[1:] + more("iron-gear-wheel", 500)[1:] + more("steam-engine", 8)[1:] + more("fast-splitter", 1)[1:] + ["  recipe @286,190 assembling-machine-2 iron-gear-wheel"] + more("iron-gear-wheel", 830)[2:]
two = ["[ # bench c"] + job("c", "copper-cable", 240, 0) + job("c", "lightning-rod", 18, 18) + job("c", "boiler", 4, 4) + job("c", "substation", 3, 4) + job("c", "requester-chest", 6, 22) + job("c", "storage-chest", 4, 10)
# batteries off M4's belt beside its robot works, and the accumulators of a machine of its own; the bulk hands' four goods in the silo maker's chests
fkp("fulgora_tap", ["h fast-inserter 207,191 S", "c passive-provider-chest 207,190"])
three = ["[ # the silo's maker: accumulators", "  bt: paste out/fulgora_tap.fkp @0,0 ghosts"] + job("a", "accumulator", 120, 120)
t = open(os.path.join(HERE, S, "spine.plan")).read().split("\n")
i0 = next(i for i, l in enumerate(t) if l.strip() == "# fulgora {"); i1 = next(i for i, l in enumerate(t) if "twin: paste out/swallow.fkp" in l and i > i0); L = t[i0:i1]
def without(L, first, last):
    a = next(i for i, l in enumerate(L) if first in l); b = next(i for i, l in enumerate(L) if last in l and i >= a); return L[:a] + L[b + 1:]
P = "\n".join(L)
arrive = P[P.index("          when arrived kit-spider"):P.index("          when built yard1f") + len("          when built yard1f")].split("\n")
ride = P[P.index("      game --file out/cargo_fulgora.lua hub=swallow trip=1"):P.index("      latef:")].split("\n")
works = P[P.index("      carry logistic-robot 10 in @14,-6"):].split("\n")
out = []
for l in ride[:4] + ["at +1h", "game --file spider.lua trash unrequested=no", "foldf: game --file spider.lua list", "at +25m", "latef: game --file spider.lua list"] + arrive + works:
    s = l.strip()
    if not s or any(w in s for w in ("outpost", "first.lua", "limit.lua", "decon 538", "swallow_floor", "scrap1f")) or s in ("[", "]", "(", ")"): continue
    s = s.replace("out/mark2.fkp", "out/fulgora_mark.fkp")
    if "cargo_fulgora" not in s: s = re.sub(r"\bout/(?!fulgora_mark)", S + "/out/", s)
    s = s.replace("--file lua/", f"--file {S}/lua/"); out.append("  " + s)
RAD = "stands radar < 2"
beats = [f"on boardf repeat 5m when done foldf and {RAD} do game --file spider.lua board x=0 y=-42", f"on upf repeat 10m when done foldf and {RAD} do game --file lua/spider.lua launch x=0 y=-42 platform=swallow surface=vulcanus with=spidertron",
         f"on downf repeat 10m when done latef and {RAD} do game --file lua/spider.lua drop platform=swallow over=fulgora x=-12 y=-10 construction-robot=50 logistic-robot=10 cargo-landing-pad=1 roboport=2 lightning-rod=7", f"on landf repeat 1m when done latef and {RAD} do game --file spider.lua deploy surface=fulgora x=-12 y=-10 radius=6 label=kit-spider"]
if __name__ == "__main__":
    bulk = ["[ # and the bulk hands, with the last of the gears", "  when made accumulator >= 120", "  recipe @66,37 assembling-machine-2 bulk-inserter"]
    (x, y), chests = B["a"]
    for (cx, cy), (g, k) in zip([chests[0], chests[1], chests[2]], [("iron-gear-wheel", 15), ("electronic-circuit", 15), ("fast-inserter", 1)]): bulk += [f"  when have {g} >= {24 * k}", f"  carry {g} {24 * k} in @{cx},{cy} --name steel-chest"]
    bulk += ["  at +2m", "  when have advanced-circuit >= 24", f"  carry advanced-circuit 24 in @{chests[2][0]},{chests[2][1]} --name steel-chest", "]"]
    plan = ["# M8: Fulgora (written by make_fulgora.py)", "from m7"] + block(one) + block(two) + block(three) + bulk + ["[ when research planet-discovery-fulgora"] + out + ["  save fulgora", "]",
        "on keep repeat 1m when alert no-research do research planet-discovery-fulgora electric-energy-accumulators bulk-inserter logistics-2 planet-discovery-gleba"] + beats + ["end +600m", ""]
    open(os.path.join(HERE, "fulgora.plan"), "w").write("\n".join(plan))
