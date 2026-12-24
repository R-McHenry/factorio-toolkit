"""M7: Vulcanus. m7.plan, from the save m6s (the freighter whole over Nauvis): what the yard still has to make for the trips, Spine's landing, its worms with plain magazines (lab/worm.sh), Spine's works in four trips."""
import re
from base import *
from make_m6 import R, B, job, block
S = "../spine"
src = open(os.path.join(HERE, S, "out", "cargo_vulcanus.lua")).read()
GUNS, ROUNDS, EACH = 240, 1250, 6      # 192 turrets with six rounds each (five win with 147 left, four lose them all); the first fight costs some 45, and so there are enough for a second
src = src.replace('["gun-turret"] = 60, ["inserter"] = 3', f'["gun-turret"] = {GUNS}, ["inserter"] = 3').replace(', ["uranium-rounds-magazine"] = 400', "")
src = src.replace('["iron-plate"] = 2000', '["iron-plate"] = 6000').replace('["own"] = {', '["home"] = {["firearm-magazine"] = 50, ["gun-turret"] = 2, ["iron-plate"] = 2000, ["repair-pack"] = 20, ["transport-belt"] = 20},\n  ["own"] = {')      # plates for the fight's rounds go up a thousand to a rocket, 250 magazines; magazines fifty
assert f'= {GUNS}' in src and "uranium" not in src
open(os.path.join(OUT, "cargo_vulcanus.lua"), "w").write(src)
W, H = 16, 12
open(os.path.join(OUT, "worm_guns.fkp"), "w").write("fkp 3 worm_guns\n" + "".join(f"e g{i}_{j} gun-turret {2 * i},{2 * j}\n" for i in range(W) for j in range(H)))
A1, A2 = (-58, -145), (-58, -232)      # the blocks' corners: on the first worm's round, and on the tungsten where the second comes through
box = lambda a: f"{a[0] - 1},{a[1] - 1},{a[0] + 2 * W},{a[1] + 2 * H}"
SILO = (286, 178)
R |= {"requester-chest": {"steel-chest": 1, "electronic-circuit": 3, "advanced-circuit": 1}, "storage-chest": {"steel-chest": 1, "electronic-circuit": 3, "advanced-circuit": 1}, "barrel": {"steel-plate": 1}, "iron-gear-wheel": {"iron-plate": 2},
      "steam-turbine": {"copper-plate": 50, "iron-gear-wheel": 50, "pipe": 20}, "iron-stick": {"iron-plate": 1}, "repair-pack": {"iron-gear-wheel": 2, "electronic-circuit": 2}}
def mix(item, n, y): return [f"  when have {item} >= {n}", f"  carry {item} {n} in @59,37 --name steel-chest"]
# K1 of the silo's maker: concrete for the last trip and for the refined, then the refined; and the barrels filled beside R1's lubricant
fkp = lambda name, ents, wires=(): open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\n" + "".join(f"e {l}\n" for l in ents) + "".join(f"w 0 copper {w}\n" for w in wires))
fkp("m7_home", ["h inserter 62,39 N", "c passive-provider-chest 62,40", "f assembling-machine-2 117,2 recipe=lubricant-barrel", "i inserter 116,4 S", "ic steel-chest 116,5", "o inserter 118,4 N", "oc passive-provider-chest 118,5", "p medium-electric-pole 117,6", "q medium-electric-pole 114,-2"], ["p q"])
home = ["[ # what the trips carry and nothing here makes yet", "  h: paste out/m7_home.fkp @0,0 ghosts"] + job("b", "solar-panel", 14, 42) + job("b", "requester-chest", 16, 16) + job("b", "storage-chest", 6, 6) + job("b", "iron-gear-wheel", 350, 350) + job("b", "steam-turbine", 4, 4) + job("b", "repair-pack", 70, 70)
other = ["[ when built h"] + job("c", "barrel", 10, 10) + ["  carry barrel 10 in @116,5 --name steel-chest"] + job("c", "iron-stick", 60, 120) + job("c", "cargo-landing-pad", 1, 2)
conc = ["[ when built h", "  when have stone-brick >= 500 and have iron-ore >= 130", "  carry stone-brick 500 in @59,37 --name steel-chest", "  carry iron-ore 130 in @59,37 --name steel-chest", "  at +5m", "  when have stone-brick >= 160", "  carry stone-brick 160 in @59,37 --name steel-chest", "  when have concrete >= 1290 and have iron-stick >= 112", "  recipe @62,37 assembling-machine-2 refined-concrete"] + mix("concrete", 280, 0) + mix("iron-stick", 112, 0) + mix("steel-plate", 14, 0) + ["]"]
carriers = ["[ when built h and have advanced-circuit >= 120      # carriers for the planet: M4's robot works make them still", "  carry advanced-circuit 120 in @217,185 --name steel-chest", "  when have advanced-circuit >= 120", "  at +12m", "  carry advanced-circuit 120 in @217,185 --name steel-chest", "]"]
t = open(os.path.join(HERE, S, "spine.plan")).read().split("\n")
a = next(i for i, l in enumerate(t) if "cargo_vulcanus.lua hub=swallow trip=own as=own" in l); b = next(i for i, l in enumerate(t) if "swallow_floor.lua surface=platform-3" in l)
i0 = next(i for i, l in enumerate(t) if "game --file spider.lua requests clear" in l and i > a)
land = t[i0:b]
fkp("m7_mark", ["r radar 300,196"])
own = [t[a].strip(), t[a + 1].strip(), t[a + 2].strip().split("      #")[0].rstrip().replace("nauvis:firearm-magazine>1600", f"nauvis:firearm-magazine>{ROUNDS + 900}")]
out = []
f0 = next(i for i, l in enumerate(land) if "foldv:" in l); f1 = next(i for i, l in enumerate(land) if "when stands spidertron < 1" in l)
land = land[:f0] + ["foldv: game --file spider.lua list      # it boards when a rocket stands ready (the beat at the plan's end)"] + land[f1:]
for l in land:
    s = l.strip()
    if not s or "mark1.fkp" in s or "launchers.lua" in s: continue
    if "latev" in s: out.append("  " + s); continue
    if s.startswith("when arrived kit-spider ") and "three beats" in s: out += ["  " + s, "  paste out/m7_mark.fkp @0,0 ghosts      # a radar by the silo: it ends the three beats"]; continue
    if s.endswith("hub=swallow trip=0") and "trip=home" not in str(out): out.append("  game --file out/cargo_vulcanus.lua hub=swallow trip=home as=own")
    s = s.replace("222,268 222,287", f"{SILO[0] - 8},{SILO[1] + 10}").replace("190,172", "150,120 200,150").replace("board x=230 y=276", f"board x={SILO[0]} y={SILO[1]}")
    s = s.replace("out/guns.fkp @-51,-138", f"out/worm_guns.fkp @{A1[0]},{A1[1]}").replace("ghosts on vulcanus", "ghosts force on vulcanus" if "guns.fkp" in s else "ghosts on vulcanus").replace("-60,-146,-42,-130", box(A1)).replace("out/guns.fkp @-46,-222", f"out/worm_guns.fkp @{A2[0]},{A2[1]}").replace("-54,-228,-38,-216", box(A2)).replace("uranium-rounds-magazine", "firearm-magazine").replace("firearm-magazine=8", f"firearm-magazine={EACH}")
    if not re.search(r"cargo_vulcanus", s): s = re.sub(r"\bout/(?!worm_guns)", S + "/out/", s)
    s = s.replace("lua/arm.lua", S + "/lua/arm.lua").replace("lua/route.lua", S + "/lua/route.lua").replace("out/cargo_nauvis.lua", S + "/out/cargo_nauvis.lua")
    s = s.replace("--file lua/", f"--file {S}/lua/").replace(f"{S}/{S}", S).replace("../spine/../spine", "../spine")
    out.append("  " + s)
ride = [f"on upv repeat 10m when done foldv and not_landed do game --file spider.lua launch x={SILO[0]} y={SILO[1]} platform=swallow"]
up = [f"on boardv repeat 5m when done foldv and stands spidertron >= 1 do game --file spider.lua board x={SILO[0]} y={SILO[1]}",
      f"on upv repeat 10m when done foldv and stands radar < 1 do game --file spider.lua launch x={SILO[0]} y={SILO[1]} platform=swallow",
      f"on downv repeat 10m when done latev and stands radar < 1 do game --file lua/spider.lua drop platform=swallow over=vulcanus x=0 y=-10 construction-robot=50 logistic-robot=10 gun-turret={GUNS} firearm-magazine={ROUNDS}",
      "on landv repeat 1m when done latev and stands radar < 1 do game --file spider.lua deploy surface=vulcanus x=0 y=-10 radius=6 label=kit-spider"]
fkp("m7_tap", ["h fast-inserter 280,152 S", "c passive-provider-chest 280,151"])      # plates for the ship beside the silo: carriers bring two at a time, and the base's stock lies 240 cells off
fkp("rounds_up", ["made fast-inserter -3,4 S circuit_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"firearm-magazine\"},\"comparator\":\"<\",\"constant\":%d}' circuit_enabled=true" % (ROUNDS + 1300)])
fly = ["[ # the ship asks for its own needs and the first trip, and its magazine press goes past its 1,700", "  paste out/m7_tap.fkp @0,0 ghosts", "  paste out/rounds_up.fkp @0,0 ghosts on platform-2", *("  " + l.replace("lua/route.lua", S + "/lua/route.lua") for l in own), "]"]
trip = ["[ when research physical-projectile-damage-4 and research weapon-shooting-speed-4 and research planet-discovery-vulcanus and done sent      # below that the worm wins"] + out + ["  save m7", "]"]
if __name__ == "__main__":
    fly[-2] = "  sent: " + fly[-2].strip()
    open(os.path.join(HERE, "m7.plan"), "w").write("\n".join(["# M7: Vulcanus (written by make_m7.py)", "from m6s"] + block(home) + block(other) + conc + carriers + fly + trip + ["on keep repeat 1m when alert no-research do research space-platform-thruster planet-discovery-vulcanus logistic-system planet-discovery-fulgora planet-discovery-gleba"] + up + ["end +600m", ""]))
