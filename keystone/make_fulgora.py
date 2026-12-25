"""M8, Fulgora: fulgora.plan, from the save m7. What the yard makes for the trips, the spider's ride from Vulcanus, Spine's works in four trips."""
import re
from base import *
from make_m6 import B, job, block
S = "../spine"
from make_m7 import R
R |= {"accumulator": {"iron-plate": 2, "battery": 5}, "lightning-rod": {"steel-plate": 8, "copper-cable": 12, "stone-brick": 4}, "bulk-inserter": {"iron-gear-wheel": 15, "electronic-circuit": 15, "fast-inserter": 1, "advanced-circuit": 1}, "copper-cable": {"copper-plate": .5},
      "boiler": {"pipe": 4, "stone-furnace": 1}, "steam-engine": {"iron-plate": 10, "iron-gear-wheel": 8, "pipe": 5}, "fast-transport-belt": {"iron-gear-wheel": 5, "transport-belt": 1}, "fast-splitter": {"iron-gear-wheel": 10, "electronic-circuit": 10, "splitter": 1}}
fkp = lambda name, ents, wires=(): open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\n" + "".join(f"e {l}\n" for l in ents) + "".join(f"w 0 copper {w}\n" for w in wires))
open(os.path.join(OUT, "cargo_fulgora.lua"), "w").write(least(open(os.path.join(HERE, S, "out", "cargo_fulgora.lua")).read().replace(', ["repair-pack"] = 20', "")
    .replace('["fast-transport-belt"] = 244', '["fast-transport-belt"] = 264').replace('["medium-electric-pole"] = 42', '["medium-electric-pole"] = 52')      # lightning takes a piece now and then: two were missing at the end of trip 2
    .replace('["keep"] = {', '["keep"] = {["fast-transport-belt"] = 20, ["medium-electric-pole"] = 10, ["lightning-rod"] = 4, ')))
fkp("fulgora_mark", ["r radar 309,204"])
R |= {"offshore-pump": {"iron-gear-wheel": 2, "pipe": 3}}
def concrete(n, first="  recipe @62,37 assembling-machine-2 concrete"):
    """The silo works' first machine: n of concrete, five bricks and one ore to ten of it."""
    out, left = [first], n // 2
    while left > 0: q = min(left, 500); left -= q; out += [f"  when have stone-brick >= {q} and have iron-ore >= {q // 5}", f"  carry stone-brick {q} in @59,37 --name steel-chest", f"  carry iron-ore {q // 5} in @59,37 --name steel-chest", "  at +5m"]
    return out[:-1] + ["]"]
PADC = ["  when have concrete >= 200", "  carry concrete 200 in @289,195 --name steel-chest"]
def pad(total): return job("c", "cargo-landing-pad", 1, total)[:-1] + PADC + [f"  when made cargo-landing-pad >= {total}"]
open(os.path.join(OUT, "wider.fkp"), "w").write("fkp 3 wider\ne a cargo-bay -14,8\ne b cargo-bay -14,12\n")      # Fulgora's second trip and Vulcanus's standing list together filled her 159 slots to the last
one = ["[ # the yard, bench b: belts, engines, a splitter; gears come off R1's works (m4_tap)"] + job("b", "cargo-bay", 2, 7) + ["  game --file lua/wider.lua surface=platform-2", "  at +5m", "  paste out/wider.fkp @0,0 ghosts on platform-2"] + job("b", "fast-transport-belt", 170, 170) + job("b", "fast-transport-belt", 170, 340) + job("b", "offshore-pump", 4, 4) + job("b", "steam-engine", 8, 8) + job("b", "fast-splitter", 1, 1)
two = ["[ # bench c"] + pad(3) + [l.replace("copper-cable >= 340", "copper-cable >= 290") for l in job("c", "copper-cable", 340, 0)] + ["  at +2m      # till the chest and the hand are empty: the count was full with fifty plates to go, the hand took one up, the bench changed to the rods, and they waited for steel behind it for ever"] + job("c", "lightning-rod", 22, 22) + job("c", "boiler", 4, 4) + job("c", "substation", 3, 4) + job("c", "requester-chest", 6, 55) + job("c", "storage-chest", 4, 10)
# accumulators in the silo's maker, batteries off M4's robot works; the bulk hands' four goods in the silo maker's chests
three = ["[ # the silo's maker: accumulators"] + job("a", "accumulator", 120, 120)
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
    s = s.replace("out/mark2.fkp", "out/fulgora_mark.fkp").replace("accumulator=54", "accumulator=53")
    if "cargo_fulgora" not in s: s = re.sub(r"\bout/(?!fulgora_mark)", S + "/out/", s)
    s = s.replace("--file lua/", f"--file {S}/lua/"); out.append("  " + s)
def named(l, name):
    """The spider gets a new name on each planet: `arrived` is true of one that still stands on the last."""
    if re.search(r"spider\.lua (go|trash|requests|empty|clear|board) ", l) or re.search(r"spider\.lua (go|trash|requests|empty|clear) *$", l):
        code, _, note = l.partition("#"); l = code.rstrip() + f" unit={name}" + (("      # " + note.strip()) if note else "")
    return l.replace("arrived kit-spider", "arrived " + name).replace("label=kit-spider", "label=" + name)
j = next(i for i, l in enumerate(out) if "hub=swallow trip=1" in l); out.insert(j, "  game --file out/cargo_vulcanus.lua pad=-10,-42 trip=stay      # only what its works go on needing: she comes by with Fulgora's goods aboard (base.py, least)")
k = next(i for i, l in enumerate(out) if "when arrived kit-spider" in l); out = out[:k] + [named(l, "spider-f") for l in out[k:]]
RAD = "stands radar < 2"
beats = [f"on boardf repeat 5m when done foldf and {RAD} do game --file lua/spider.lua board x=0 y=-42 surface=vulcanus ship=swallow aboard=accumulator:53,cargo-landing-pad:1,roboport:2,storage-chest:3,requester-chest:3,medium-electric-pole:24,inserter:3,substation:2,lightning-rod:7,construction-robot:50,logistic-robot:10", f"on upf repeat 10m when done foldf and {RAD} do game --file lua/spider.lua launch x=0 y=-42 platform=swallow surface=vulcanus with=spidertron",
         f"on downf repeat 10m when done latef and {RAD} do game --file lua/spider.lua drop platform=swallow over=fulgora x=-12 y=-10 construction-robot=50 logistic-robot=10 cargo-landing-pad=1 roboport=2 lightning-rod=7", f"on landf repeat 1m when done latef and {RAD} do game --file spider.lua deploy surface=fulgora x=-12 y=-10 radius=6 label=spider-f"]
if __name__ == "__main__":
    bulk = ["[ # and the bulk hands, with the last of the gears", "  when made accumulator >= 120", "  recipe @66,37 assembling-machine-2 bulk-inserter"]
    (x, y), chests = B["a"]
    for (cx, cy), (g, k) in zip([chests[0], chests[1], chests[2]], [("iron-gear-wheel", 15), ("electronic-circuit", 15), ("fast-inserter", 1)]): bulk += [f"  when have {g} >= {30 * k}", f"  carry {g} {30 * k} in @{cx},{cy} --name steel-chest"]
    bulk += ["  at +2m", "  when have advanced-circuit >= 30", f"  carry advanced-circuit 30 in @{chests[2][0]},{chests[2][1]} --name steel-chest", "]"]
    plan = ["# M8: Fulgora (written by make_fulgora.py)", "from m7", "[ # concrete for the pad, trip 2 and the silo"] + concrete(1800) + block(one) + block(two) + block(three) + bulk + ["[ when research planet-discovery-fulgora"] + out + ["  game --file out/cargo_yard.lua hub=swallow trip=plants as=yardf", "  game --file out/cargo_yard.lua hub=swallow trip=drills as=yardd      # for the third iron (make_farore.py)", "  request @38,157 cargo-landing-pad space-science-pack=6000 metallurgic-science-pack=400 electromagnetic-science-pack=400 foundry=5 calcite=1000 electromagnetic-plant=26 big-mining-drill=14", "  save fulgora", "]",
        "on keep repeat 1m when alert no-research do research planet-discovery-fulgora electric-energy-accumulators bulk-inserter logistics-2 planet-discovery-gleba"] + beats + ["end +600m", ""]
    open(os.path.join(HERE, "fulgora.plan"), "w").write(ahead("\n".join(plan), "cargo_fulgora", "fulgora", "-4,-10", [("scrap1", "../spine/out/scrap.fkp", "boiler", "3"), ("works1f", "../spine/out/fulgora.fkp", "offshore-pump", "4")]))
