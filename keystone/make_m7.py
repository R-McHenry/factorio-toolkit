"""M7: Vulcanus. m7.plan, from the save m6s (the freighter whole over Nauvis): what the yard still has to make for the trips, Spine's landing, its worms with plain magazines (lab/worm.sh), Spine's works in four trips."""
import re
from base import *
from make_m6 import R, B, job, block
S = "../spine"
src = open(os.path.join(HERE, S, "out", "cargo_vulcanus.lua")).read()
GUNS, PODS, EACH = 190, 2, 9      # the first fight takes 140 turrets with nine rounds each at damage 5 (lab/worm.sh: 112 win with 60 left, 84 lose); the second 112 with ten
ROUNDS = PODS * 800      # a cargo pod holds ten stacks: the rounds come down behind the spider in pods of their own
src = src.replace('["gun-turret"] = 60, ["inserter"] = 3', f'["gun-turret"] = {GUNS}, ["inserter"] = 3').replace(', ["uranium-rounds-magazine"] = 400', "")
src = src.replace('["iron-plate"] = 2000', '["iron-plate"] = 7500').replace('["own"] = {', '["home"] = {["firearm-magazine"] = 50, ["gun-turret"] = 2, ["iron-plate"] = 1500, ["transport-belt"] = 20},\n  ["rounds"] = {["firearm-magazine"] = 800, ["gun-turret"] = 40},\n  ["own"] = {')      # plates for the fight's rounds go up a thousand to a rocket, 250 magazines; magazines fifty
src = src.replace('["2"] = {', '["2"] = {["gun-turret"] = 40, ', 1).replace('["carbon"] = "aboard"', '["carbon"] = "aboard", ["firearm-magazine"] = "aboard"')
src = src.replace(', ["repair-pack"] = 20', '')      # twenty in one list and fifty in another: the rest falls below the least load, and `loaded` waits for ever
i = src.index('["keep"]'); src = src[:i] + src[i:].replace('["advanced-circuit"] = 200', '["advanced-circuit"] = 100', 1)      # the stock keeps 130
assert f'= {GUNS}' in src and "uranium" not in src
open(os.path.join(OUT, "cargo_vulcanus.lua"), "w").write(least(src))
stand = lambda name, w, h: open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\n" + "".join(f"e g{i}_{j} gun-turret {2 * i + 1},{2 * j + 1}\n" for i in range(w) for j in range(h)))
stand("worm_block", 14, 10); stand("worm_bait", 4, 1); stand("worm_guns", 16, 7)
# The first worm's round runs along y -173 as far east as x 10, and the ground south of y -160 is nobody's (lua/edge.lua). The block stands there, twenty cells from the round, where no gun reaches the worm
# and none wakes it, all of it within the 21 cells of the spider's robots; then four loaded turrets in front call it. The second worm sleeps far off: it is fought later from the works.
A1, BAIT, A2, BAIT2 = (0, -150), (4, -162), (-34, -182), (-26, -200)
box = lambda a, w, h: f"{a[0]},{a[1]},{a[0] + 2 * w - 1},{a[1] + 2 * h - 1}"
ARM = "game --file ../spine/lua/arm.lua surface=vulcanus"
def walk(*way): return ["game --file spider.lua go " + " ".join("%d,%d" % q for q in way), "at +5s", "when arrived kit-spider"]
fight = walk((14, -60), (14, -139)) + [f"wh0: paste out/worm_block.fkp @{A1[0]},{A1[1]} ghosts force on vulcanus", f"{ARM} {box(A1, 14, 10)} firearm-magazine={EACH}", "when built wh0", "at +7m",
    f"wh1: paste out/worm_bait.fkp @{BAIT[0]},{BAIT[1]} ghosts force on vulcanus", f"{ARM} {box(BAIT, 4, 1)} firearm-magazine=10", "when built wh1", "at +40s"] + walk((14, -95)) + ["at +7m      # its round takes four"] + walk((14, -139)) + [f"decon {b} on vulcanus" for b in ("0,-163,10,-127", "18,-163,28,-127", "11,-163,17,-145", "11,-135,17,-127")] + ["at +6m"]      # four boxes round the spider: one it stands in takes it out too, and it stands still for ever
fight += walk((14, -95), (-12, -60))
# The second worm walks past the tungsten every few minutes. When the works stand and the ship has brought more rounds, the ore line's first ports go up (off its round), and from them the works' own robots
# build a block on the first worm's empty ground, 35 cells from the round; loaded, it is given a bait (lab/worm2.sh: 94 turrets at damage 5 win with 75 left).
ore = open(os.path.join(HERE, S, "out", "vulcan_ore.fkp")).read().split("\n")
E = {l.split()[1]: l for l in ore if l.startswith("e ") and l.split()[2] in ("roboport", "big-electric-pole", "medium-electric-pole") and int(l.split()[3].split(",")[1]) > -190}      # the pole at -37,-197 stands on the second worm's ground: it woke it before the block was up, and a third of the works went
short = lambda k: k.replace("/", "_").replace("+", "")
open(os.path.join(OUT, "ore_way.fkp"), "w").write("fkp 3 ore_way\n" + "".join(f"e {short(k)} " + " ".join(l.split()[2:4]) + "\n" for k, l in E.items()) + "".join("w " + " ".join(l.split()[1:3] + [short(q) for q in l.split()[3:5]]) + "\n" for l in ore if l.startswith("w ") and set(l.split()[3:5]) <= set(E)))
second = ["wo: paste out/ore_way.fkp @0,0 ghosts force on vulcanus", "game --file spider.lua go -2,-32", "at +5s", "when arrived kit-spider", "game --file spider.lua trash gun-turret firearm-magazine      # into the works' store", "when built wo", "at +3m",
    f"wt: paste out/worm_guns.fkp @{A2[0]},{A2[1]} ghosts force on vulcanus", f"{ARM} {box(A2, 16, 7)} firearm-magazine=10", "when built wt", "at +9m", f"wu: paste out/worm_bait.fkp @{BAIT2[0]},{BAIT2[1]} ghosts force on vulcanus", f"{ARM} {box(BAIT2, 4, 1)} firearm-magazine=10", "at +15m      # its round takes nine",
    "game --file out/cargo_vulcanus.lua pad=-10,-42 trip=0 as=rounds", f"decon {box(A2, 16, 7)} on vulcanus"] + walk((-12, -100), (-33, -133), (-42, -212)) + ["game --file spider.lua clear radius=20          # rocks: the first tungsten ore is in them", "at +3m"]
SILO = (286, 178)
R |= {"buffer-chest": {"steel-chest": 1, "electronic-circuit": 3, "advanced-circuit": 1}, "requester-chest": {"steel-chest": 1, "electronic-circuit": 3, "advanced-circuit": 1}, "storage-chest": {"steel-chest": 1, "electronic-circuit": 3, "advanced-circuit": 1}, "barrel": {"steel-plate": 1}, "radar": {"iron-plate": 10, "iron-gear-wheel": 5, "electronic-circuit": 5}, "iron-gear-wheel": {"iron-plate": 2},
      "steam-turbine": {"copper-plate": 50, "iron-gear-wheel": 50, "pipe": 20}, "iron-stick": {"iron-plate": .5}, "repair-pack": {"iron-gear-wheel": 2, "electronic-circuit": 2}}
def mix(item, n, y): return [f"  when have {item} >= {n}", f"  carry {item} {n} in @59,37 --name steel-chest"]
# K1 of the silo's maker: concrete for the last trip and for the refined, then the refined; and the barrels filled beside R1's lubricant
fkp = lambda name, ents, wires=(): open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\n" + "".join(f"e {l}\n" for l in ents) + "".join(f"w 0 copper {w}\n" for w in wires))
LIM = lambda item, n: f"connect_to_logistic_network=true logistic_condition='{{\"comparator\":\"<\",\"constant\":{n},\"first_signal\":{{\"name\":\"{item}\",\"type\":\"item\"}}}}'"
fkp("m7_home", ["h inserter 62,39 N", "c passive-provider-chest 62,40", "f assembling-machine-2 117,2 recipe=lubricant-barrel", "i inserter 116,4 S", "ic steel-chest 116,5", "o inserter 118,4 N", "oc passive-provider-chest 118,5", "p medium-electric-pole 117,6", "q medium-electric-pole 114,-2",
    f"oh inserter 263,-17 E {LIM('iron-ore', 400)}", "oo passive-provider-chest 262,-17"], ["p q"])      # ore off the near field's belt: all concrete wants it, and what the robots held was a remnant
# Stone for the robots: what they held was what had come home out of old chests, and with Gleba's fourth batch of ground it was gone; the field by the arms bench holds two hundred thousand. Four drills into two chests, which stop them when full
fkp("stone_pit", ["o medium-electric-pole 71,-10", "p medium-electric-pole 70,-17"] + [q for k, y in enumerate((-18, -21)) for q in (f"a{k} electric-mining-drill 68,{y} E", f"b{k} electric-mining-drill 72,{y} W", f"c{k} passive-provider-chest 70,{y}")], ["o p"])
home = ["[ # what the trips carry and nothing here makes yet", "  h: paste out/m7_home.fkp @0,0 ghosts"] + job("b", "solar-panel", 33, 61) + job("b", "requester-chest", 8, 8) + job("b", "requester-chest", 8, 16) + job("b", "requester-chest", 8, 24) + job("b", "requester-chest", 10, 34) + job("b", "requester-chest", 9, 43) + job("b", "requester-chest", 6, 49) + job("b", "buffer-chest", 24, 24) + job("b", "storage-chest", 6, 6) + job("b", "steam-turbine", 5, 17) + job("b", "repair-pack", 250, 250)
turrets = ["[ # Vulcanus's turrets on a bench of their own, or the ship takes the ring's whole reserve", "  recipe @286,186 assembling-machine-2 gun-turret"]
for _ in range(2):
    for item, n, c in (("iron-plate", 1000, 185), ("iron-plate", 1000, 185), ("iron-gear-wheel", 1000, 186), ("copper-plate", 1000, 187)): turrets += [f"  when have {item} >= {n}", f"  carry {item} {n} in @289,{c} --name steel-chest", "  at +2m"]
turrets = turrets[:-1] + ["]"]
other = ["[ when built h"] + job("c", "barrel", 30, 30) + ["  carry barrel 30 in @116,5 --name steel-chest"] + job("c", "iron-stick", 300, 300) + job("c", "cargo-landing-pad", 1, 2)[:-1] + ["  when have concrete >= 200", "  carry concrete 200 in @289,195 --name steel-chest", "  when made cargo-landing-pad >= 2"] + job("c", "radar", 4, 4)
conc = ["[ when built h", "  when have stone-brick >= 500 and have iron-ore >= 230", "  carry stone-brick 500 in @59,37 --name steel-chest", "  carry iron-ore 230 in @59,37 --name steel-chest", "  at +5m", "  when have stone-brick >= 500", "  carry stone-brick 500 in @59,37 --name steel-chest", "  at +5m", "  when have stone-brick >= 200", "  carry stone-brick 200 in @59,37 --name steel-chest", "  when have concrete >= 1740 and have iron-stick >= 288", "  recipe @62,37 assembling-machine-2 refined-concrete"] + mix("concrete", 720, 0) + mix("iron-stick", 288, 0) + mix("steel-plate", 36, 0) + ["]"]      # 360 refined: 20 and 120 fly with trips 2 and 3, a hundred stay on Vulcanus's list and a foundry eats twenty; M11's shop has a maker for the eighteen foundries after
carriers = ["[ when built h and have advanced-circuit >= 120      # carriers for the planet: M4's robot works make them still", "  carry advanced-circuit 120 in @217,185 --name steel-chest", "  when have advanced-circuit >= 120", "  at +12m", "  carry advanced-circuit 120 in @217,185 --name steel-chest", "]"]
t = open(os.path.join(HERE, S, "spine.plan")).read().split("\n")
a = next(i for i, l in enumerate(t) if "cargo_vulcanus.lua hub=swallow trip=own as=own" in l); b = next(i for i, l in enumerate(t) if "swallow_floor.lua surface=platform-3" in l)
i0 = next(i for i, l in enumerate(t) if "game --file spider.lua requests clear" in l and i > a)
land = t[i0:b]
fkp("m7_mark", ["r radar 309,200"])      # beside the ring, not on it: at 300,196 two of its guns stand, and a mark that is refused leaves the ferry orders running for ever
own = [t[a].strip(), t[a + 1].strip(), t[a + 2].strip().split("      #")[0].rstrip().replace("nauvis:firearm-magazine>1600", f"nauvis:firearm-magazine>{ROUNDS + 900}")]
out = []
f0 = next(i for i, l in enumerate(land) if "foldv:" in l); f1 = next(i for i, l in enumerate(land) if "when stands spidertron < 1" in l)
land = land[:f0] + ["foldv: game --file spider.lua list      # it boards when a rocket stands ready (the beat at the plan's end)"] + land[f1:]
w0 = next(i for i, l in enumerate(land) if "go -12,-100 -50,-122" in l) - 1; w1 = next(i for i, l in enumerate(land) if "go -33,-133 -12,-100 -2,-32" in l)
k = next(i for i, l in enumerate(land) if "ore1v: paste" in l); land = land[:k] + second + land[k:]
land = land[:w0] + [q for k in range(PODS) for q in (f"game --file spider.lua drop platform=swallow x={3 * k} y=-14 spiders=0 firearm-magazine=800", "at +20s")] + ["at +20s", "game --file spider.lua empty x=0 y=-10 radius=10", "at +1m"] + fight + land[w1:]
for l in land:
    s = l.strip()
    if not s or "mark1.fkp" in s or "launchers.lua" in s: continue
    if "latev" in s: out.append("  " + s); continue
    if s.startswith("when arrived kit-spider ") and "three beats" in s: out += ["  " + s, "  paste out/m7_mark.fkp @0,0 ghosts      # a radar by the silo: it ends the three beats"]; continue
    s = s.replace("go -33,-133 -12,-100 -2,-32", "go -2,-32").replace("uranium-rounds-magazine", "firearm-magazine")
    if s.endswith("pad=-10,-42 trip=2"): out.append("  game --file out/cargo_vulcanus.lua pad=-10,-42 trip=rounds as=rounds")
    if s.endswith("hub=swallow trip=2"): out += ["  paste out/rounds_as.fkp @0,0 ghosts on platform-2      # the press back to its 1,700: `loaded` waits for the plates it would go on eating", "  game --file out/cargo_vulcanus.lua hub=swallow trip=home as=own"]
    s = s.replace("222,268 222,287", f"{SILO[0] - 8},{SILO[1] + 10}").replace("190,172", "150,120 200,150").replace("board x=230 y=276", f"board x={SILO[0]} y={SILO[1]}")
    if not re.search(r"cargo_vulcanus", s): s = re.sub(r"\bout/(?!worm_|m7_|rounds_|ore_way)", S + "/out/", s)
    s = s.replace("lua/arm.lua", S + "/lua/arm.lua").replace("lua/route.lua", S + "/lua/route.lua").replace("out/cargo_nauvis.lua", S + "/out/cargo_nauvis.lua")
    s = s.replace("--file lua/", f"--file {S}/lua/").replace(f"{S}/{S}", S).replace("../spine/../spine", "../spine")
    out.append("  " + s)
    if s == "when built works1": out.append("  paste out/vulcan_caps.fkp @0,0 ghosts force on vulcanus      # her makers of drills and foundries know an end")
fkp("vulcan_caps", [f"d inserter 17,-76 W {LIM('big-mining-drill', 16)}", f"f inserter 24,-67 W {LIM('foundry', 20)}"])      # in the chain they went on for ever: 84 big drills and 28 foundries by hour 28, and all the thirty barrels, the engines and the concrete of every round with them
ABOARD = "cargo-landing-pad:1,roboport:1,solar-panel:14,storage-chest:3,requester-chest:3,medium-electric-pole:18,inserter:3,construction-robot:50,logistic-robot:10,gun-turret:%d,firearm-magazine:%d" % (GUNS, ROUNDS)      # the first landing asks all this of the hub: the spider boards when it is there
up = [f"on boardv repeat 5m when done foldv and stands spidertron >= 1 do game --file lua/spider.lua board x={SILO[0]} y={SILO[1]} ship=swallow aboard={ABOARD}",
      f"on upv repeat 10m when done foldv and stands radar < 1 do game --file lua/spider.lua launch x={SILO[0]} y={SILO[1]} platform=swallow with=spidertron",
      f"on downv repeat 10m when done latev and stands radar < 1 do game --file lua/spider.lua drop platform=swallow over=vulcanus x=0 y=-10 construction-robot=50 logistic-robot=10 gun-turret={GUNS}",
      "on landv repeat 1m when done latev and stands radar < 1 do game --file spider.lua deploy surface=vulcanus x=0 y=-10 radius=6 label=kit-spider"]
# What goes up by the hundred lies ready beside the silo: carriers bring two at a time and the stock is 240 cells off, so a rocket of steel took five minutes, more than its own parts
STORE = [("steel-plate", 8), ("transport-belt", 6), ("concrete", 10), ("electronic-circuit", 2), ("iron-gear-wheel", 5)]
fkp("silostore", [q for i, (g, bar) in enumerate(STORE) for q in (f"r{i} requester-chest 293,{177 + i} request_filters='{{\"sections\":[{{\"filters\":[{{\"comparator\":\"=\",\"count\":200,\"index\":1,\"name\":\"{g}\",\"quality\":\"normal\"}}],\"index\":1}}]}}'", f"h{i} inserter 294,{177 + i} W", f"c{i} passive-provider-chest 295,{177 + i} bar={bar}")] + ["p medium-electric-pole 296,175", "q medium-electric-pole 296,180"], ["p q"])
ASK = lambda item, n: f"request_filters='{{\"sections\":[{{\"filters\":[{{\"comparator\":\"=\",\"count\":{n},\"index\":1,\"name\":\"{item}\",\"quality\":\"normal\"}}],\"index\":1}}]}}'"
# The second reactor's fifty cells last under three hours, and it burns them hot or cold (the kit's own takes one only when it cools): from now on robots bring them
fkp("cells", ["c requester-chest -3,-13 " + ASK("uranium-fuel-cell", 5), "i requester-chest 417,84 " + ASK("iron-plate", 200)])      # and the cells' iron: a raid took the chest with the 600 a hand had put there
# Rocket fuel for the planets' first launches, off the silo's own belt; and two of the mall's hands to a higher stock: a silo sends 25 poles only when 25 lie there
fkp("fuel_tap", [f"h fast-inserter 298,175 N {LIM('rocket-fuel', 160)}", "c passive-provider-chest 298,176", "p medium-electric-pole 296,175"])
fkp("mall_up", [f"a inserter 82,105 S {LIM('big-electric-pole', 60)}", f"b inserter 110,13 E {LIM('steel-chest', 40)}"])
fkp("m7_tap", ["h fast-inserter 280,152 S", "c passive-provider-chest 280,151"])      # plates for the ship beside the silo: carriers bring two at a time, and the base's stock lies 240 cells off
press = lambda n: ["made fast-inserter -3,4 S circuit_condition='{\"first_signal\":{\"type\":\"item\",\"name\":\"firearm-magazine\"},\"comparator\":\"<\",\"constant\":%d}' circuit_enabled=true" % n]
fkp("rounds_up", press(ROUNDS + 1200)); fkp("rounds_as", press(1700))
fly = ["[ # the ship asks for its own needs and the first trip, and its magazine press goes past its 1,700", "  paste out/m7_tap.fkp @0,0 ghosts", "  paste out/rounds_up.fkp @0,0 ghosts on platform-2", *("  " + l.replace("lua/route.lua", S + "/lua/route.lua") for l in own), "]"]
trip = ["[ when research physical-projectile-damage-5 and research weapon-shooting-speed-4 and research planet-discovery-vulcanus and done sent      # below that the worm wins"] + out + ["  paste out/calcite_tap.fkp @0,0 ghosts on vulcanus", "  game --file out/cargo_yard.lua hub=swallow trip=foundries as=yardv      # what the launch yard is built of comes home with the packs", "  request @38,157 cargo-landing-pad space-science-pack=6000 metallurgic-science-pack=400 foundry=5 calcite=1000      # and robots take them to the labs (labs_more)", "  save m7", "]"]
# back to concrete when the refined is done: the landing pad's two hundred and the refined's seven hundred left the ship a hundred and seventy-seven short of her thousand, with bricks for four hundred and sixty lying in this bench's chest
BACK = ["[ when made refined-concrete >= 360      # the bench uses up its bricks (make_m7.py)", "  at +1m", "  recipe @62,37 assembling-machine-2 concrete", "]"]
# requester chests to stock, beside the ports' maker: the mines, the concrete and the packs took twelve that were counted for Gleba, and at hour 36 her second load waited for five
from make_mines import ask as buffer
# (out/arms_pass.fkp, by hand.) At hour 84 the last passive chest was gone, one was all Albatross waited for, and only the kit's bench had ever made them; its own goes into a storage chest, for there is none to spare
PASS = ["[ when built sv_struck and have requester-chest >= 1 and have storage-chest >= 1", "  paste out/arms_pass.fkp @0,0 ghosts", "]"]
CHESTS = ["[ when built sv_struck      # (make_m7.py)", "  paste out/arms_req.fkp @0,0 ghosts", "]", "[ when built sv_struck and have assembling-machine-2 >= 1", "  paste out/landfill.fkp @0,0 ghosts      # Gleba's guard and its pad want some, and the benches made only what the works took", "]"]
open(os.path.join(OUT, "landfill.fkp"), "w").write("fkp 3 landfill\n" + "".join(f"e {l}\n" for l in ["m assembling-machine-2 206,173 recipe=landfill", "a fast-inserter 205,171 N", "o inserter 207,171 S connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":120,\"first_signal\":{\"name\":\"landfill\",\"type\":\"item\"}}'",
    "r buffer-chest 205,170 " + buffer([("stone", 100)]), "p passive-provider-chest 207,170", "q medium-electric-pole 206,171", "s medium-electric-pole 200,171"]) + "w 0 copper s q\n")
open(os.path.join(OUT, "arms_req.fkp"), "w").write("fkp 3 arms_req\n" + "".join(f"e {l}\n" for l in ["m assembling-machine-2 200,173 recipe=requester-chest", "a fast-inserter 199,171 N", "o inserter 201,171 S connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":15,\"first_signal\":{\"name\":\"requester-chest\",\"type\":\"item\"}}'",
    "r buffer-chest 199,170 " + buffer([("steel-chest", 5), ("electronic-circuit", 15), ("advanced-circuit", 5)]), "p passive-provider-chest 201,170", "q medium-electric-pole 200,171", "s medium-electric-pole 194,171"]) + "w 0 copper s q\n")
# builders to stock: in the fresh run home had a hundred and thirty, all at work or mending, one bench making two a minute, and the ship stood two hours for the hundred that Fulgora takes; the carriers' frames ran past on a belt with nobody to take them
BUILDERS = ["[ when built sv_struck      # (make_m7.py)", "  paste out/builders.fkp @0,0 ghosts", "]"]
open(os.path.join(OUT, "builders.fkp"), "w").write("fkp 3 builders\n" + "".join(f"e {l}\n" for l in ["m assembling-machine-2 215,194 recipe=construction-robot", "a fast-inserter 213,194 W", "b inserter 217,194 E", "c requester-chest 218,194 " + __import__("make_mines").ask([("electronic-circuit", 60)]),
    "o inserter 216,192 S connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":150,\"first_signal\":{\"name\":\"construction-robot\",\"type\":\"item\"}}'", "p passive-provider-chest 216,191", "q medium-electric-pole 214,192", "s medium-electric-pole 215,186"]) + "w 0 copper s q\n")
# military packs by robot as soon as there are chests for it, not only from the shop on: the hand-carried ones were counted to the last, the mines' study took a hundred, and Gleba's rockets waited at 0.77 of theirs
PACKS_AUTO = ["[ when built sv_struck and have requester-chest >= 12      # (make_m7.py)", "  paste out/arms_auto.fkp @0,0 ghosts force", "  paste out/arms_cap.fkp @0,0 ghosts force", "  paste out/arms_on.fkp @0,0 ghosts force      # and their grenades and walls: the hands were taken away when the counted ones were made", "]"]
STOP = lambda item, n: "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":%d,\"first_signal\":{\"name\":\"%s\",\"type\":\"item\"}}'" % (n, item)
open(os.path.join(OUT, "arms_on.fkp"), "w").write("fkp 3 arms_on\n" + "".join(f"e {l}\n" for l in ["h0 fast-inserter -23,86 N", "h1 fast-inserter -17,86 N", "o0 inserter -23,90 N " + STOP("grenade", 200), "o1 inserter -17,90 N " + STOP("grenade", 200), "c requester-chest -20,88 " + __import__("make_mines").ask([("iron-plate", 100), ("coal", 50)]), "j0 inserter -21,88 E", "j1 inserter -19,88 W",      # their belt has no iron any more: home's first field is done by hour 30
    "h fast-inserter 81,-9 S", "o inserter 81,-13 S " + STOP("stone-wall", 400)]))
if __name__ == "__main__":
    fly[-2] = "  sent: " + fly[-2].strip()
    from make_clean import CLEAN
    from make_front import FRONT
    from make_mines import AGAIN, CONCRETE, CORNER_
    open(os.path.join(HERE, "m7.plan"), "w").write(ahead("\n".join(["# M7: Vulcanus (written by make_m7.py)", "from m6s", "game --file ../spine/lua/first.lua radar repair-pack      # small ones the benches wait for", "game --file ../spine/lua/limit.lua 143,-32 320      # electric engines: each planet's silo takes three hundred", "game --file ../spine/lua/limit.lua 199,204 320", "paste out/loops_home.fkp @0,0 ghosts      # more ways round for the grid, which grew as a tree (make_loops.py)", "paste out/mall_up.fkp @0,0 ghosts", "paste out/fuel_tap.fkp @0,0 ghosts", "paste out/stone_pit.fkp @0,0 ghosts", "[ when made requester-chest >= 1 and research logistic-system", "  decon -3,-13,-3,-13", "  decon 417,84,417,84", "  at +40s", "  paste out/cells.fkp @0,0 ghosts", "]", "[ when made requester-chest >= 43", "  lm: paste out/labs_more.fkp @0,0 ghosts", "  when built lm and research physical-projectile-damage-5", "  game --file ../spine/lua/first.lua weapon-shooting-speed-5      # its military packs come by robot now: the belt's lane is the white ones'", "]", "[ when made requester-chest >= 8", "  paste out/silostore.fkp @0,0 ghosts", "]"] + turrets + block(home) + block(other) + conc + carriers + fly + trip + CLEAN[:3] + FRONT + ["on tails repeat 15m when done sent do game --file lua/tails.lua      # the last few of a list", CLEAN[3]] + ["on keep repeat 1m when alert no-research do research radar repair-pack space-platform-thruster planet-discovery-vulcanus logistic-system planet-discovery-fulgora planet-discovery-gleba circuit-network efficiency-module speed-module-2      # none that wants military packs: nobody makes those now, and what stands at the head of the queue without its packs stops all twenty labs"] + up + ["end +600m", ""]), "cargo_vulcanus", "vulcanus", "-10,-42", [("works1", "../spine/out/vulcanus.fkp", "steam-turbine", "3"), ("acid1v", "../spine/out/vulcan_acid.fkp", "pumpjack", "4")]))
    f = os.path.join(HERE, "m7.plan"); m = open(f).read(); i = m.index("\non ") + 1; open(f, "w").write(m[:i] + "\n".join(AGAIN + BACK + CONCRETE + PACKS_AUTO + CHESTS + BUILDERS + CORNER_ + PASS) + "\n" + m[i:])
