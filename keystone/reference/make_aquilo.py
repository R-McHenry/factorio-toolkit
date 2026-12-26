"""M12: the far freighter and Aquilo. albatross.plan, from the save shop: Spine's Albatross over Nauvis, its parts out of the parts shop, its floor out of the floor works, and the studies it flies on.
aquilo.plan, from the save albatross: the spider's ride from Gleba, the warm landing, Spine's works in their steps."""
import re
from base import *
import make_fulgora as ful
from make_fulgora import fkp, S
src = lambda name: open(os.path.join(HERE, S, "out", name)).read()
put = lambda name, text: open(os.path.join(OUT, name), "w").write(text)
P3 = "platform-3"      # lantern, swallow, then this one
t = src("cargo_aquilo.lua"); i = t.index('["3"] = {'); j = t.index("}", i)
# two brine wells more and what warms them (make_brine.py), with the third trip
def more(s, **k):
    for n, c in k.items():
        n = n.replace("_", "-"); m = re.search(r'\["%s"\] = (\d+)' % n, s); s = s[:m.start(1)] + str(int(m[1]) + c) + s[m.end(1):] if m else s + f', ["{n}"] = {c}'
    return s
t = t[:i] + more(t[i:j], pumpjack=2, heat_pipe=40, pipe=20, pipe_to_ground=6, medium_electric_pole=3, concrete=80, speed_module_2=11) + t[j:]
i = t.index('["1"] = {') + 9; t = t[:i] + '["spidertron"] = 1, ' + t[i:]      # Gleba's, which waits in home's pad
for g in ("tungsten-carbide", "tungsten-plate"): assert f'["{g}"] = "vulcanus"' in t; t = t.replace(f'["{g}"] = "vulcanus"', f'["{g}"] = "nauvis"')      # the freighter brings them home: from Vulcanus to Fulgora Albatross flew back past Nauvis, and a round of six legs cost her all of 6,300 rockets
# three thousand packs are three rockets up from Aquilo, and the lists brought parts for two, less what the towers burnt: she came home with none, 2,248 packs lying ready
for n in ('["4"] = {', '["keep"] = {'):
    i = t.index(n); j = t.index("}", i); t = t[:i] + more(t[i:j], low_density_structure=100, rocket_fuel=100, processing_unit=100) + t[j:]
# Thirty railguns are three thousand quantum processors: 2,000 units, 2,000 carbide, 3,500 superconductors, 2,600 carbon fibre, 900 tungsten plates and 800 holmium with the packs' own. The standing list was the packs' alone, 300 fibre a round, and Ram would have waited nine rounds of five hours. Two or three rounds of this; and two bays for the pad, whose eighty slots were full
i = t.index('["keep"] = {'); j = t.index("}", i); keep = t[i:j]
for g, n in {"carbon-fiber": 1300, "holmium-plate": 600, "processing-unit": 1700, "low-density-structure": 600, "rocket-fuel": 600, "superconductor": 1800, "tungsten-carbide": 1000, "tungsten-plate": 450}.items(): keep, k = re.subn(r'(\["%s"\] = )\d+' % g, r"\g<1>%d" % n, keep); assert k == 1, g
t = t[:i] + keep + t[j:]
i = t.index('["4"] = {'); j = t.index("}", i); t = t[:i] + more(t[i:j], cargo_bay=6) + t[j:]
# and what lies there for Ram's visit: thirty-four launches of a railgun each, fifty of a kind to a rocket
i = t.index('["keep"] = {'); t = t[:i] + '["launches"] = {["low-density-structure"] = 1800, ["rocket-fuel"] = 1800, ["processing-unit"] = 2800}, ' + t[i:]
i = t.index('["1"] = {'); t = t[:i] + '["cryo"] = {["cryogenic-science-pack"] = 3000}, ' + t[i:]      # two trips for the 5,500 the last studies eat, not three: each is three hours
put("cargo_aquilo.lua", least(t))
fkp("aquilo_mark", ["r radar 309,212"])
# five speed modules in the one maker of quantum processors: 15 a minute for 6, and 8 MW, which the works have to spare
fkp("aquilo_quant", ["q electromagnetic-plant -5,-14 recipe=quantum-processor read_contents=true items='[{\"id\":{\"name\":\"speed-module-2\"},\"items\":{\"in_inventory\":[" + ",".join('{\"inventory\":4,\"stack\":%d}' % i for i in range(5)) + "]}}]'"])
# the towers' four chests once the works make their own solid fuel: rocket fuel lights them, and after that it is the silo's; left as they were they burnt forty an hour, all that came
SOLID = "request_filters='" + '{"sections":[{"filters":[{"comparator":"=","count":60,"index":1,"name":"solid-fuel","quality":"normal"}],"index":1}]}' + "'"
# The coolant loop has a gauge. Its maker ran while fewer than 400 packs lay in store, so with two thousand waiting for the ship it never ran again, and every quantum processor uses some up: at hour 137 the loop was dry, processors and packs stood still. Now the maker hears what lies in the last pack plant and in the quantum plant, full at some 44, and runs when either is short; and the packs rest at 3,500, or the four plants at the loop's near end drink it all
PACKS_REST = "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":3500,\"first_signal\":{\"name\":\"cryogenic-science-pack\",\"type\":\"item\"}}'"
open(os.path.join(OUT, "aquilo_ketone.fkp"), "w").write("fkp 3 aquilo_ketone\n" + "".join(f"e {l}\n" for l in ["m cryogenic-plant 4,7 E recipe=fluoroketone circuit_enabled=true circuit_condition='{\"comparator\":\"<\",\"constant\":40,\"first_signal\":{\"name\":\"fluoroketone-cold\",\"type\":\"fluid\"}}'",
    f"p1 cryogenic-plant -5,-4 E recipe=cryogenic-science-pack {PACKS_REST}", f"p2 cryogenic-plant 3,-4 E recipe=cryogenic-science-pack {PACKS_REST}", f"p3 cryogenic-plant 11,-4 E recipe=cryogenic-science-pack {PACKS_REST}", f"p4 cryogenic-plant 12,4 W recipe=cryogenic-science-pack read_contents=true {PACKS_REST}",
    "q electromagnetic-plant -5,-14 recipe=quantum-processor read_contents=true", "a medium-electric-pole -5,-11", "b medium-electric-pole 0,-4", "c medium-electric-pole 7,0"]) + "w 0 copper b c\nw 0 red q a\nw 0 red a b\nw 0 red b c\nw 0 red c m\nw 0 red c p4\n")
fkp("aquilo_bays", [f"b{x}{y} cargo-bay {x},{y}".replace("b-", "b") for y in (16, 20, 24) for x in (-30, -26)])
fkp("aquilo_fuel", ["a requester-chest -23,-24", "b requester-chest -23,-18", "c requester-chest -18,10 " + SOLID, "d requester-chest -16,12 " + SOLID])
t = open(os.path.join(HERE, S, "spine.plan")).read().split("\n")
i0 = next(i for i, l in enumerate(t) if l.strip() == "# aquilo {"); i1 = next(i for i, l in enumerate(t) if l.strip() == "# aquilo }"); L = t[i0 + 1:i1]
def ours(s):
    s = s.strip().replace("platform-4", P3).replace("out/mark4.fkp", "out/aquilo_mark.fkp").replace("as=home", "as=home4")
    if not any(q in s for q in ("cargo_aquilo", "aquilo_mark")): s = re.sub(r"\bout/", S + "/out/", s)
    return s.replace("--file lua/", f"--file {S}/lua/")
at = lambda what, k=0: next(i for i, l in enumerate(L) if what in l and i >= k)
ride, rest = [ours(l) for l in L[at("trip=1 as=west"):at("at +6h")]], [ours(l) for l in L[at("launchers.lua off"):]]
out = []
for s in ride + ["at +1h"] + rest:
    if not s or s in ("[", "]", "(", ")") or s.startswith("#") or "board x=-65 y=-279" in s and not s.startswith("folda"): continue
    out.append("  " + s.replace("folda: game --file spider.lua board x=-65 y=-279", "folda: game --file spider.lua list"))
k = next(i for i, l in enumerate(out) if "when arrived kit-spider" in l); out = [ful.named(l, "spider-g") for l in out[:k]] + [ful.named(l, "spider-a") for l in out[k:]]
k = next(i for i, l in enumerate(out) if "spider.lua go 2,-16" in l); out[k + 1:k + 1] = ["  at +6m", "  game --file spider.lua go -18,-2 unit=spider-a      # back over the south: two pieces of it were left the first time, and the wait below held the spider in the north"]
RAD = "stands radar < 4"
ABOARD = "cargo-landing-pad:1,roboport:1,concrete:200,heat-pipe:253,rocket-fuel:600,heating-tower:3,chemical-plant:3,medium-electric-pole:30,solar-panel:11,requester-chest:6,storage-chest:3,steam-turbine:2,heat-exchanger:2,offshore-pump:1,pumpjack:1,ice:50,construction-robot:50,logistic-robot:10"
DROP = f"game --file lua/spider.lua drop platform=albatross over=aquilo x=-14 y=4 construction-robot=50 logistic-robot=10 heat-pipe=253 rocket-fuel=40"
beats = [f"on boarda repeat 5m when done folda and {RAD} do game --file lua/spider.lua board x=-65 y=-279 unit=spider-g surface=gleba ship=albatross aboard={ABOARD}",
         f"on upa repeat 10m when done folda and {RAD} do game --file lua/spider.lua launch x=-65 y=-279 platform=albatross surface=gleba with=spidertron",
         f"on downa repeat 2m when done latea and {RAD} do {DROP}", f"on landa repeat 1m when done latea and {RAD} do game --file spider.lua deploy surface=aquilo x=-14 y=4 radius=6 label=spider-a"]
STUDY = "production-science-pack utility-science-pack stronger-explosives-2 stronger-explosives-3 asteroid-reprocessing worker-robots-speed-3 carbon-fiber rocket-turret automation-3 worker-robots-storage-2 worker-robots-storage-3 stronger-explosives-4 advanced-asteroid-processing planet-discovery-aquilo physical-projectile-damage-6 weapon-shooting-speed-6 stronger-explosives-5 stronger-explosives-6 speed-module-2"      # first what needs neither purple nor much yellow: with worker-robots-storage-2 at the head all labs stood from hour 43 on, waiting for the first purple pack
if __name__ == "__main__":
    ship = ["# M12a: the far freighter (written by make_aquilo.py)", "from shop",
            "[ # its pack and its floor, when purple works (its first bench at 56,-106): from the shop on her floor took every structure, the freighter waited for hers, and the plants for purple waited in Fulgora for the freighter", "  when finished @56,-106 >= 5", "  when have space-platform-starter-pack >= 1", "  game --file platform.lua create name=albatross", "  when used space-platform-starter-pack >= 3", "  at +2m", f"  game --file {S}/out/albatross_floor.lua surface={P3}",
      "  when research rocket-turret and research automation-3 and research circuit-network", "  at +90m      # two thousand tiles, fifty to a rocket", f"  hull: paste out/albatross.fkp @0,0 ghosts on {P3}", f"  game --file {S}/lua/meter.lua surface={P3}      # on the ghost: with nothing to tell them the crushers filled the hold with ore, and the last four parts had no slot",
      "  when built hull", "  game --file out/cargo_aquilo.lua hub=albatross trip=far as=own", "  save albatross", "]",
      f"on study repeat 1m when alert no-research do research circuit-network {STUDY} speed-module", "end +1200m", ""]
    hull = open(os.path.join(HERE, S, "out", "albatross.fkp")).read(); assert hull.count('"constant":4500') == 1; put("albatross.fkp", hull.replace('"constant":4500', '"constant":6600'))      # rockets: with 4,400 she stood over Aquilo below what the way home asks for and left before anything was dropped, and came home with none
    put("../albatross.plan", "\n".join(ship))
    pad = "  request @38,157 cargo-landing-pad space-science-pack=6000 " + PACKS + " carbon-fiber=600 calcite=3000 tungsten-plate=1200 tungsten-carbide=1500" + SPARES
    k = next(i for i, l in enumerate(out) if "cells1a: paste" in l)
    out[k:k] = ["  game --file out/aquilo_brine_floor.lua", "  at +6m", "  game --file out/aquilo_brine_floor.lua      # concrete on the platform that lies by now", "  at +6m", "  brine: paste out/aquilo_brine.fkp @0,0 ghosts on aquilo"]
    k = next(i for i, l in enumerate(out) if "paste" in l and "aquilo_lines.fkp" in l); again = [l.strip().split(": ", 1)[-1] for l in out if "aquilo.fkp" in l or "aquilo_west.fkp" in l]
    out[k:k] = ["  " + l + "      # and again: a belt's one tile was refused before its floor lay; ice stood, ammonia with it, and the towers went cold" for l in again]
    KETONE = "  paste out/aquilo_ketone.fkp @0,0 ghosts on aquilo"
    FUEL = "  paste out/aquilo_fuel.fkp @0,0 ghosts on aquilo"
    k = next(i for i, l in enumerate(out) if "when built silo1a" in l); out[k + 1:k + 1] = [FUEL, KETONE]
    k = next(i for i, l in enumerate(out) if "silo1a: paste" in l); out[k:k] = ["  game --file lua/bayaquilo.lua"]
    # what the far stores keep ready for the ship: at four to six hundred nothing gathered while she was away
    k = next(i for i, l in enumerate(out) if "when built silo1a" in l); out[k + 1:k + 1] = ["  game --file lua/bayaquilo.lua      # the ice lies: concrete on it", "  at +5m", "  paste out/aquilo_bays.fkp @0,0 ghosts on aquilo      # only now: the game refuses them on bare ice"] + [f"  game --file {S}/lua/limit.lua {x},{y} {n} surface={p}" for x, y, n, p in ((-57, -92, 2500, "fulgora"), (-39, -85, 1200, "fulgora"), (-77, -295, 2000, "gleba"), (-16, -75, 2000, "vulcanus"), (-2, -86, 1200, "vulcanus"))]
    k = next(i for i, l in enumerate(out) if "pad=-28,10 trip=keep" in l); out[k] += " only=yes      # not what the trips brought any more"; out[k + 1:k + 1] = ["  game --file out/cargo_aquilo.lua pad=-28,10 trip=launches as=launches only=yes"]
    # the first way out: Gleba, where the spider boards, before Fulgora. From Vulcanus to Fulgora the way leads back past Nauvis: five legs of six hundred rockets, and she stood over Gleba with 2,300, turned home before the spider was up, and would have for ever
    k = next(i for i, l in enumerate(out) if "route.lua" in l); a, b = " fulgora:loaded,keeps gleba:spidertron>0,keeps", " gleba:loaded,keeps fulgora:loaded,keeps"; assert a in out[k], out[k]; out[k] = out[k].replace(a, b)
    k = next(i for i, l in enumerate(out) if "route.lua" in l); out[k] = out[k].replace("rocket>4400", "rocket>6400,spidertron>0")
    k = next(i for i, l in enumerate(out) if "requester-chest=6" in l and "drop platform" in l); out[k + 1:k + 1] = ["  game --file spider.lua drop platform=albatross x=-20 y=9 spiders=0 requester-chest=6      # once more: the first pod went down without them, and nothing else brings any before the works stand"]
    k = next(i for i, l in enumerate(out) if "cargo_nauvis.lua hub=albatross trip=aquilo as=home4" in l); out[k] = "  game --file out/cargo_aquilo.lua hub=albatross trip=cryo as=home4"
    # her standing round: Fulgora, Aquilo, then Gleba, where the labs stand (make_glabs.py) and her cryogenic packs come down, then home: four legs, 600, 1,700, 1,700 and 600 rockets
    TAIL = "fulgora:loaded,keeps,ice>110,carbon>200,thruster-fuel>10000 aquilo:quiet>240,ice>110,thruster-fuel>15000 gleba:loaded,quiet>60"; n = 0      # four minutes of quiet over Aquilo: its one silo takes three from launch to launch, and with one she left after the first or second thousand packs
    for k, l in enumerate(out):
        if "route.lua" not in l: continue
        assert " vulcanus:loaded,keeps" in l, l; l = l.replace(" vulcanus:loaded,keeps", "").replace("rocket>4400", "rocket>6400")
        if "aquilo:quiet>60," in l: l = l[:l.index(" gleba:")] + " " + TAIL; n += 1
        out[k] = l
    assert n == 2, n
    plan = ["# M12: Aquilo (written by make_aquilo.py)", "from albatross", "[ # she loads while the study still runs, but not before the two that lead to it are known: given at once her lists took every rocket for two hours, and the freighter and the labs waited", "  when research advanced-asteroid-processing and research asteroid-reprocessing", "  request @38,157 cargo-landing-pad space-science-pack=6000 " + PACKS + " carbon-fiber=600 calcite=3000 tungsten-plate=1200 tungsten-carbide=1500" + SPARES + "      # the pad lets go of the spider", "  game --file out/cargo_guard.lua hub=swallow trip=tungsten as=aquilo"] + out[:3] + ["  when research planet-discovery-aquilo"] + out[3:] + [pad, "  save aquilo", "]", "[ when built brine and research quantum-processor and research speed-module-2", KETONE, "  paste out/aquilo_quant.fkp @0,0 ghosts on aquilo", "]", "[ when done works1a      # floor and works again, five times more: concrete goes only on a platform that lies, a piece only on its floor, and when the landing drags on the set times above run out before either; one belt missing at 18,0 stopped the ice, the ammonia and the heat"] + ["  at +150m"] + [q for k in range(5) for q in ["  game --file ../spine/out/aquilo_west_floor.lua", "  game --file ../spine/out/aquilo_floor.lua", "  game --file ../spine/out/aquilo_lines_floor.lua"] + ["  " + l for l in again] + ["  paste ../spine/out/aquilo_lines.fkp @0,0 ghosts on aquilo", "  at +30m"]] + ["  when built silo1a", FUEL + "      # last: the works laid again ask for rocket fuel again", KETONE, "]", "on study2 repeat 1m when alert no-research do research quantum-processor railgun fusion-reactor stellar-discovery-solar-system-edge"] + beats + ["end +1800m", ""]
    # the fluorine well stood full and no coolant ran, hour 84 to 88: two cells of its line are sea here, and the drawing has no platform for them
    k = max(i for i, l in enumerate(plan) if l == "]"); ice = "  game --file lua/icegap.lua -49,61 -48,61"
    plan[k + 1:k + 1] = ["[ when done silo1a", ice, "  at +15m", ice, "  at +15m", "  paste ../spine/out/aquilo_lines.fkp @0,0 ghosts on aquilo", "  at +1h", ice, "  paste ../spine/out/aquilo_lines.fkp @0,0 ghosts on aquilo", "]"]
    # the parts shop's list for spares came after this stage's and took the carbide off the pad: a thousand lay in the freighter, and Albatross hung over Nauvis from hour 75 to 88 for twenty
    req = next(l for l in plan if l.startswith("  request @38,157") and "tungsten-carbide=1500" in l).split("      #")[0]
    k = max(i for i, l in enumerate(plan) if l == "]"); plan[k + 1:k + 1] = ["[ when research planet-discovery-aquilo", "  at +1m", req, "]"]
    rnd = [l for l in plan if "route.lua name=albatross" in l and "gleba:loaded,quiet>60" in l][-1].split("      #")[0].replace("../spine/", "").replace("lua/route.lua", "lua/route3.lua").replace("name=albatross", "name=albatross short=rocket>5000")
    k = max(i for i, l in enumerate(plan) if l == "]"); plan[k + 1:k + 1] = ["[ when done silo1a      # (lua/route3.lua)", "  at +1m", rnd, "]"]
    from make_gguard import ROUND
    k = max(i for i, l in enumerate(plan) if l == "]"); plan[k + 1:k + 1] = ["[ when done silo1a      # (lua/route4.lua)", "  at +2m", ROUND[1].replace("route2.lua name=swallow", "route4.lua name=swallow short=iron-plate>2400"), "]"]
    # over Aquilo she shoots eleven hundred rockets an hour while the packs come up; under 2,300 she turned for home with three thousand packs aboard, was filled for hours and did the same again (the replay, hour 98 and 139). With nine hundred packs and fewer than 2,900 rockets she goes on to Gleba, seventeen hundred away
    rnd5 = rnd.replace("route3.lua", "route5.lua").replace("home=rocket<2300", "home=rocket<1500").replace("thruster-fuel>15000 gleba", "thruster-fuel>15000,or,rocket<2900,cryogenic-science-pack>900 gleba"); assert "or,rocket" in rnd5
    k = max(i for i, l in enumerate(plan) if l == "]"); plan[k + 1:k + 1] = ["[ when done silo1a      # (lua/route5.lua)", "  at +3m", rnd5, "]"]
    ice2 = "  game --file lua/icegap.lua 78,5"      # and one of the brine line's, which cut off the first of its three wells
    k = max(i for i, l in enumerate(plan) if l == "]"); plan[k + 1:k + 1] = ["[ when done silo1a", "  at +4m", ice2, "  at +15m", ice2, "  at +15m", "  paste ../spine/out/aquilo_lines.fkp @0,0 ghosts on aquilo", "]"]
    # she came home from that round without one rocket: from the second full load on she leaves Aquilo with thirty-five hundred
    k = max(i for i, l in enumerate(plan) if l == "]"); plan[k + 1:k + 1] = ["[ when research quantum-processor", rnd5.replace("rocket<2900", "rocket<3500"), "]"]
    # and the freighter waits for nothing any more but her rounds, a rocket of plates and the structures Vulcanus' silo needs: with Ram loading no processing unit was ever left for her, home's calcite ran out at hour 98, and with it the foundries that make every rocket's structures
    fr = next(l for l in plan if "lua/route4.lua name=swallow" in l).replace("route4.lua", "route5.lua").replace("short=iron-plate>2400", "").replace("  home=", " home=").replace("iron-plate>4200", "iron-plate>1200").replace(",processing-unit>200,rocket-fuel>200", "").replace("metallurgic-science-pack>1500,", "")
    # two kinds of trip from then on: the packs' own, by Fulgora to Gleba, with thirty-four hundred of each, which is all the studies to the edge still take, and no part asked for; and Vulcanus and back for calcite
    HEAD = fr[:fr.index(" nauvis:")]; RV = HEAD + " nauvis:firearm-magazine>1600,ice>100,low-density-structure>400,processing-unit>500,rocket-fuel>300 vulcanus:calcite>3400,quiet>60,ice>100"
    # by the clock the pack trip went out while she still hung over Nauvis for processing units, and the next calcite trip took its place: at hour 106 Gleba had no pack left and home no calcite, with 3,400 of each kind aboard. One round for both from then on, Gleba first, and no ice waited for at home (her tanks are full there)
    RG = HEAD + " nauvis:firearm-magazine>1600,low-density-structure>400,processing-unit>400,rocket-fuel>300 gleba:" + ",".join(f"{q}-science-pack<1800" for q in "automation logistic chemical space production utility".split()) + ",or,quiet>60 vulcanus:calcite>3400,quiet>60,ice>100"
    RB = HEAD + " nauvis:firearm-magazine>1600,iron-plate>1200,ice>100,military-science-pack>1700,chemical-science-pack>1700,space-science-pack>1700,utility-science-pack>1700 fulgora:electromagnetic-science-pack>2400,quiet>60 gleba:quiet>60"
    k = max(i for i, l in enumerate(plan) if l == "]"); plan[k + 1:k + 1] = ["[ when research quantum-processor", "  game --file out/cargo_yard2.lua hub=swallow trip=lime as=yardv      # four thousand calcite a round: the foundries take seven hundred an hour",
        "  game --file out/cargo_yard2.lua hub=swallow trip=0 as=home      # and what Vulcanus' silo sends is fifty processing units a rocket: no metallurgic packs (twelve thousand lie on Gleba), no carbon",
        "  game --file out/cargo_yard2.lua hub=swallow trip=0 as=fibre", "  game --file out/cargo_glabs2.lua hub=swallow trip=load2 as=packs", "]", "[ when research quantum-processor      # first to Vulcanus and back at once, for calcite; plates she has not, but sixteen hundred magazines do for two legs", fr[:fr.index(" nauvis:")] + " nauvis:firearm-magazine>1600,ice>100,low-density-structure>400,processing-unit>500,rocket-fuel>300 vulcanus:calcite>3400,quiet>60,ice>100", "  at +2h", "  game --file out/cargo_glabs3.lua hub=swallow trip=load3 as=packs", RB, "  at +70m", RV, "  at +3h", RB, "  at +2h", RV, "  at +3h", RG, "]"]
    # and from the railgun's study on she goes when her rockets are aboard, whatever else is not: a thousand processing units kept her at home from hour 100 on, with nineteen hundred packs lying on Aquilo for the last two studies
    k = max(i for i, l in enumerate(plan) if l == "]"); plan[k + 1:k + 1] = ["[ when research railgun", rnd5.replace("rocket<2900", "rocket<3500").replace("nauvis:loaded,rocket>6400", "nauvis:rocket>6300").replace("short=rocket>5000 ", ""), "]"]
    # two thousand of each kind come down at once: what is left of the studies takes thirteen hundred. Nothing is asked for Gleba's own building any more, its silo's processing units above all
    k = max(i for i, l in enumerate(plan) if l == "]"); plan[k + 1:k + 1] = ["[ when research railgun      # packs to Gleba, then calcite from Vulcanus, round and round", "  game --file out/cargo_glabs4.lua pad=-84,-278 trip=last as=packs", "  game --file out/cargo_glabs4.lua pad=-84,-278 trip=0", "  game --file out/cargo_glabs4.lua hub=swallow trip=0 as=packs", RG, "]"]
    import make_shuttle; k = max(i for i, l in enumerate(plan) if l == "]"); plan[k + 1:k + 1] = make_shuttle.PLAN
    import make_glabs; g = open(os.path.join(OUT, "cargo_glabs.lua")).read(); i = g.index("local TRIPS = {") + len("local TRIPS = {")
    put("cargo_glabs2.lua", g[:i] + '["load2"] = {' + ", ".join([f'["{q}"] = 1800' for q in make_glabs.HOME] + ['["electromagnetic-science-pack"] = 1600']) + "}, " + g[i:])
    put("cargo_glabs3.lua", g[:g.index("local TRIPS = {") + 15] + '["load3"] = {' + ", ".join(f'["{q}"] = 3400' for q in [*make_glabs.HOME, "electromagnetic-science-pack"]) + "}, " + g[g.index("local TRIPS = {") + 15:])
    put("cargo_glabs4.lua", g[:i] + '["last"] = {' + ", ".join([f'["{q}"] = 2000' for q in make_glabs.HOME if "military" not in q] + ['["metallurgic-science-pack"] = 1000, ["electromagnetic-science-pack"] = 1000, ["cryogenic-science-pack"] = 2600']) + "}, " + g[i:])
    y = open(os.path.join(OUT, "cargo_yard.lua")).read(); assert '["lime"] = {["calcite"] = 2000}' in y; put("cargo_yard2.lua", y.replace('["lime"] = {["calcite"] = 2000}', '["lime"] = {["calcite"] = 4000}'))
    put("../aquilo.plan", "\n".join(plan)); print(len(ship), len(plan), "lines")
