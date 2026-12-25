"""M9, Gleba: gleba.plan, from the save fulgora. What the yard makes for the trips (rockets and landfill among them), the spider's ride from Fulgora, Spine's works in four trips by the one freighter."""
import re
from base import *
from make_m6 import B, job, block
import make_fulgora as ful
from make_fulgora import fkp, concrete, pad, S, R
R |= {"landfill": {"stone": 50}, "heat-pipe": {"copper-plate": 20, "steel-plate": 10}, "heat-exchanger": {"copper-plate": 100, "steel-plate": 10, "pipe": 10}, "productivity-module": {"advanced-circuit": 5, "electronic-circuit": 5},
      "burner-inserter": {"iron-plate": 1, "iron-gear-wheel": 1}, "heating-tower": {"boiler": 2, "heat-pipe": 5}}
src = lambda name: open(os.path.join(HERE, S, "out", name)).read()
put = lambda name, text: open(os.path.join(OUT, name), "w").write(text)
# Spine's layouts with what our run has: choppers in assemblers of the second kind (they last an hour, the third needs purple science), gun turrets for lasers
for n in ("gleba", "mods_gleba"):
    t = src(n + ".fkp").replace("assembling-machine-3", "assembling-machine-2").replace(',{"inventory":4,"stack":2},{"inventory":4,"stack":3}', ""); assert '"stack":2' not in t or n == "gleba"; put(n + ".fkp", t)
t = src("guard_gleba.fkp").replace("laser-turret", "gun-turret"); put("guard_gleba.fkp", t); GUARDS = [tuple(map(int, l.split()[3].split(","))) for l in t.split("\n") if " gun-turret " in l]
t = src("cargo_gleba.lua").replace(', ["repair-pack"] = 20', "").replace('["assembling-machine-3"] = 2, ', "").replace('["2"] = {["assembling-machine-2"] = 2', '["2"] = {["firearm-magazine"] = 100, ["assembling-machine-2"] = 4').replace('["laser-turret"]', '["gun-turret"]')
assert '"] = 100, ["assembling-machine-2"] = 4' in t and "laser" not in t.split("local FROM")[0]; 
# Rockets go up twenty-five to a launch. The bench's spider shot 84 on the first two nests and some fifty for the eggs: forty to a launcher, not seventy-five, and none for ever after
for a, b in (('["rocket"] = 300', '["rocket"] = 150'), ('["rocket"] = 100, ["rocket-fuel"] = 100}', '["rocket-fuel"] = 100}')): assert a in t; t = t.replace(a, b)
# eight chambers and the towers take fifty-one circuits, all there were: one maker holding five back left the eggs without chambers
i = t.index('["3"] = {'); t = t[:i] + t[i:].replace('["electronic-circuit"] = 35', '["electronic-circuit"] = 70', 1).replace('["iron-plate"] = 140', '["iron-plate"] = 220', 1).replace('["landfill"] = 107', '["landfill"] = 115', 1)
i = t.index('["4"] = {'); t = t[:i] + t[i:].replace('["steel-plate"] = 1000', '["steel-plate"] = 1100', 1)      # the towers' maker holds steel back: the silo stood at 930 of 1,000 for seven hours
put("cargo_gleba.lua", least(t))
fkp("gleba_mark", ["r radar 309,208"])
# rockets, beside the silo works' water: a plant for explosives, a hand from it into the assembler, three chests that robots fill; and a tap on the sulfur belt
# (its store lies west, by a belt: beside the bench it stood nine cells outside every port's reach, 360 rockets that no robot could see)
fkp("rockets", [f"w{x} pipe {x},30" for x in range(67, 73)] + ["x chemical-plant 73,32 recipe=explosives", "xa inserter 72,34 S", "xb inserter 74,34 S", "ca steel-chest 72,35", "cb steel-chest 74,35", "h inserter 75,32 W", "m assembling-machine-2 77,32 recipe=rocket",
    "mi inserter 77,34 S", "ci steel-chest 77,35", "o inserter 79,32 W", "o2 inserter 71,37 E", "co passive-provider-chest 70,37", *[f"b{y} transport-belt 80,{y} S" for y in range(32, 37)], *[f"b{x} transport-belt {x},37 W" for x in range(80, 71, -1)], "p medium-electric-pole 73,34", "q medium-electric-pole 76,34", "old medium-electric-pole 65,35",
    """t inserter 59,31 W connect_to_logistic_network=true logistic_condition='{"comparator":"<","constant":400,"first_signal":{"name":"sulfur","type":"item"}}'""", "tc passive-provider-chest 60,31"], ["old p", "p q"])
ROCKETS = 360
arms = ["[ # rockets for the spider: two to a sulfur and a coal, two plates each", "  rk: paste out/rockets.fkp @0,0 ghosts", "  when built rk and research rocketry"]
for k in range(2):
    arms += [f"  when have sulfur >= {ROCKETS // 4}", f"  carry sulfur {ROCKETS // 4} in @72,35 --name steel-chest", f"  carry coal {ROCKETS // 4} in @74,35 --name steel-chest", f"  carry iron-plate {ROCKETS} in @77,35 --name steel-chest"] + (["  at +10m"] if k == 0 else [])
arms += ["]"]
fill = ["[ # ground for the wet places: fifty stone to a cell"]
for k in range(1, 6): fill += job("a", "landfill", 38, 38 * k)
two = ["[ # bench c"] + pad(4) + job("c", "boiler", 8, 12) + job("c", "heat-pipe", 18, 24) + job("c", "burner-inserter", 1, 1) + ["  when research heating-tower      # opened by the first copper stromatolite the spider picks: the ship waits over Nauvis for them"] + job("c", "heating-tower", 3, 3)[:-1] + [
    "  when have concrete >= 60", "  carry concrete 60 in @289,195 --name steel-chest", "]"]
one = ["[ # bench b"] + job("b", "requester-chest", 7, 62) + job("b", "requester-chest", 12, 74) + job("b", "storage-chest", 4, 14) + job("b", "solar-panel", 11, 72) + job("b", "heat-exchanger", 2, 5) + job("b", "steam-turbine", 4, 21) + ["  when research productivity-module"] + job("b", "productivity-module", 8, 8) + job("b", "repair-pack", 200, 450)
t = open(os.path.join(HERE, S, "spine.plan")).read().split("\n")
i0 = next(i for i, l in enumerate(t) if l.strip() == "# gleba {"); i1 = next(i for i, l in enumerate(t) if l.strip() == "# gleba }"); L = t[i0:i1]
at = lambda what, k=0: next(i for i, l in enumerate(L) if what in l and i >= k)
ride, rest = L[at("hub=swallow trip=1"):at("at +1h")], L[at("when arrived kit-spider"):]
out = []
for l in ride + ["at +1h", "game --file spider.lua trash unrequested=no", "foldg: game --file spider.lua list", "at +25m", "lateg: game --file spider.lua list"] + rest:
    s = l.strip()
    if not s or s in ("[", "]", "(", ")") or "route.lua name=swallow home=firearm-magazine<1000" in s or "pyre.fkp" in s or "heating-tower or have" in s or "hub=martin trip=own" in s: continue
    s = s.replace("hub=martin", "hub=swallow").replace("name=martin", "name=swallow").replace("as=home", "as=home3").replace("out/mark3.fkp", "out/gleba_mark.fkp")
    if "vulcanus:loaded,keeps gleba:quiet>60" in s: s = s.replace(" vulcanus:loaded,keeps", "")      # the trips go straight there: what Vulcanus and Fulgora press meanwhile keeps
    if not any(q in s for q in ("cargo_gleba", "gleba_mark", "out/gleba.fkp", "mods_gleba", "guard_gleba")): s = re.sub(r"\bout/", S + "/out/", s)
    s = s.replace("--file lua/", f"--file {S}/lua/")
    # the last route is a round of all three planets, not there and back: one freighter carries every planet's packs, and what the yard at home still waits for. Gleba in the middle: base.py, threeround
    if "gleba:agricultural-science-pack>450" in s: out.append("  " + PLATES); s = "game --file " + threeround([("low-density-structure", 60), ("processing-unit", 60)])
    s = s.replace("ice>100 gleba:quiet>60", "ice>100 vulcanus:quiet>60,ice>100 gleba:quiet>60")      # by way of Vulcanus: the drills for the third iron, foundries and calcite lie there, and Gleba's trips take seven hours
    s = s.replace("launchers.lua rocket 75", "launchers.lua rocket 40").replace("# lasers round", "# turrets round")
    out.append("  " + s)
    if "guard_gleba.fkp" in s:
        x0, y0, x1, y1 = min(x for x, _ in GUARDS) - 1, min(y for _, y in GUARDS) - 1, max(x for x, _ in GUARDS), max(y for _, y in GUARDS); out.append(f"  game --file {S}/lua/arm.lua surface=gleba {x0},{y0},{x1},{y1} firearm-magazine=10")
k = next(i for i, l in enumerate(out) if "when arrived kit-spider" in l); out = [ful.named(l, "spider-f") for l in out[:k]] + [ful.named(l, "spider-g") for l in out[k:]]
RAD = "stands radar < 3"
ABOARD = "cargo-landing-pad:1,roboport:1,solar-panel:11,storage-chest:4,medium-electric-pole:22,requester-chest:4,inserter:5,assembling-machine-2:1,passive-provider-chest:1,rocket:100,construction-robot:50,logistic-robot:10"
i = next(i for i, l in enumerate(out) if "yard1g: paste" in l); j = next(j for j in range(i, len(out)) if "at +1m" in out[j]); out[j] = "  at +2m"; out = out[:i + 1] + [out[i + 1].replace("-90,-290", "-94,-286")] + out[i + 2:]      # from -90 the far west panel is a cell out of its robots' reach
i = next(i for i, l in enumerate(out) if "heat1g: paste" in l); j = next(j for j in range(i, len(out)) if "at +2m" in out[j]); out[j] = "  at +6m      # ten robots of the yard's load its launchers first: at two minutes it walked off empty and died"
beats = [f"on boardg repeat 5m when done foldg and {RAD} do game --file lua/spider.lua board x=6 y=-10 unit=spider-f surface=fulgora ship=swallow aboard={ABOARD}", f"on upg repeat 10m when done foldg and {RAD} do game --file lua/spider.lua launch x=6 y=-10 platform=swallow surface=fulgora with=spidertron",
         f"on downg repeat 10m when done lateg and {RAD} do game --file lua/spider.lua drop platform=swallow over=gleba x=-102 y=-292 construction-robot=50 logistic-robot=10", f"on landg repeat 1m when done lateg and {RAD} do game --file spider.lua deploy surface=gleba x=-102 y=-292 radius=6 label=spider-g"]
if __name__ == "__main__":
    out = [l for l in out if "board x=6 y=-10" not in l]
    plan = ["# M9: Gleba (written by make_gleba.py)", "from fulgora", "[ # concrete for the pad, the towers and the silo"] + concrete(1300) + arms + block(fill) + two + block(one) + ["[ when research planet-discovery-gleba"] + out + ["  request @38,157 cargo-landing-pad space-science-pack=6000 metallurgic-science-pack=400 electromagnetic-science-pack=400 agricultural-science-pack=400 foundry=5 calcite=1000 electromagnetic-plant=26 big-mining-drill=14 carbon-fiber=100" + SPIDER, "  save gleba",
            "  game --file ../spine/lua/launchers.lua off                      # and the spider goes home (base.py, SPIDER): it boards empty, launchers, trunk and trash", "  game --file spider.lua trash construction-robot unrequested=yes unit=spider-g", "  at +5m", "  game --file spider.lua requests clear trash=no unit=spider-g", "  foldn: game --file spider.lua list", "]",
        "on keep repeat 1m when alert no-research do research rocketry productivity-module planet-discovery-gleba"] + beats + ["on boardn repeat 5m when done foldn and stands radar < 4 do game --file lua/spider.lua board x=-65 y=-279 unit=spider-g surface=gleba ship=swallow", "on upn repeat 1m when done foldn and stands radar < 4 do game --file lua/spider.lua launch x=-65 y=-279 platform=swallow surface=gleba with=spidertron", "end +900m", ""]
    put("../gleba.plan", ahead("\n".join(plan), "cargo_gleba", "gleba", "-84,-278", [("heat1g", "../spine/out/gleba_heat.fkp", "heating-tower", "3"), ("yports1g", "../spine/out/gleba_yumako_ports.fkp", "roboport", "4")]))
    import make_gguard
    g = open(os.path.join(HERE, "gleba.plan")).read(); i = g.index("\non ") + 1; route = "game --file " + threeround([("low-density-structure", 60), ("processing-unit", 60)])
    open(os.path.join(HERE, "gleba.plan"), "w").write(g[:i] + "\n".join(make_gguard.stage(route)) + "\n" + g[i:])
