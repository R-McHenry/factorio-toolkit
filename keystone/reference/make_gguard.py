"""Gleba's guard. In the play from the kit it had eight gun turrets, and some hour after 68 the labs, the silo, the pad and all else were gone; on the bench one wave of three small stompers, six strafers and twenty wrigglers did it and lost nobody. Stompers take half of what a gun does and all of what explodes: rocket turrets, which outrange the strafers, and mines (lab/mines.md).
And its pad: 80 slots, full of building goods and packs, so that 28,000 things of every load lay round it on the ground, ten thousand cryogenic packs among them, the storage chests full, and all fifty-five builders in the air with something nobody could take. Three bays, and ten chests more.
Writes out/gguard_bays.fkp, out/gguard_turrets.fkp, out/rocketworks.fkp, out/cargo_guard.lua."""
import os
from base import threeround
from make_mines import HERE, OUT, ask
AT = [(-84, -300), (-100, -300), (-69, -302), (-111, -289), (-51, -286), (-120, -300), (-84, -262), (-100, -262), (-66, -262), (-43, -270), (-131, -320), (-150, -335), (-90, -303), (-76, -304), (-104, -306), (-62, -306), (-48, -292), (-40, -282), (-34, -268), (-118, -310), (-116, -275), (-165, -380), (-127, -289), (-128, -279), (-110, -268), (-122, -272), (-130, -302), (-110, -314), (-96, -312), (-129, -312)]
CHESTS = [-75, -74, -73, -71, -70, -69, -68, -67, -66, -65]
GUNS = AT[:16]      # guns stand on these, from the first flight on
# and beside each a rocket turret. Drawn onto the guns' own places, the order took all sixteen guns away an hour before a turret had landed, and Gleba was gone again (hour 46)
TURRETS = [(-87, -300), (-103, -300), (-69, -305), (-114, -289), (-51, -283), (-123, -300), (-87, -262), (-103, -262), (-69, -262), (-43, -273), (-134, -320), (-153, -335), (-93, -303), (-79, -304), (-107, -306), (-65, -306)] + AT[16:]
FIRST = 18      # her first four hundred fibre are twenty
TRIPS = {"early": {"land-mine": 700, "gun-turret": 16, "piercing-rounds-magazine": 160, "landfill": 30}, "first": {"land-mine": 500, "cargo-bay": 3, "storage-chest": 10, "landfill": 30}, "guns": {"landfill": 45, "rocket-turret": len(TURRETS), "rocket": 500, "land-mine": 300}, "chest": {"passive-provider-chest": 1}, "fibre": {"carbon": 1200}, "tungsten": {"tungsten-carbide": 1000, "tungsten-plate": 450},      # home's, for Albatross to take on to Aquilo (make_aquilo.py)
         "keep": {"rocket-turret": 3, "rocket": 200, "land-mine": 300}}
lua = lambda d: "{" + ", ".join(f'["{k}"] = {v}' for k, v in d.items()) + "}"
REST = {"rest": {"rocket-turret": len(TURRETS) - FIRST + 3, "rocket": 200, "land-mine": 300}}      # in a file of its own: the other is of an early hour, and a change to it sends every play back there
MORE = {"more": {"rocket-turret": 4, "rocket": 600, "land-mine": 400, "firearm-magazine": 200, "lab": 6, "inserter": 16, "fast-inserter": 8, "solar-panel": 8}}
def files():
    put = lambda n, t: open(os.path.join(OUT, n), "w").write(t)
    put("gguard_bays.fkp", "fkp 3 gguard_bays\ne a cargo-bay -82,-284\ne b cargo-bay -83,-272\ne c cargo-bay -79,-272\n" + "".join(f"e s{k} storage-chest {x},-274\n" for k, x in enumerate(CHESTS)))
    for n, k0, T in (("gguard_turrets", 0, TURRETS[:FIRST]), ("gguard_turrets2", FIRST, TURRETS[FIRST:])): put(n + ".fkp", f"fkp 3 {n}\n" + "".join(f"e t{k0 + k} rocket-turret {x},{y}\n" for k, (x, y) in enumerate(T)))
    lim = "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":600,\"first_signal\":{\"name\":\"rocket\",\"type\":\"item\"}}'"
    put("gguard_guns.fkp", "fkp 3 gguard_guns\n" + "".join(f"e n{k} gun-turret {x},{y}\n" for k, (x, y) in enumerate(GUNS)))
    # explosives for the rockets from the mine works' own plant
    put("expl_tap.fkp", "fkp 3 expl_tap\ne o inserter 89,34 N connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":300,\"first_signal\":{\"name\":\"explosives\",\"type\":\"item\"}}'\ne p passive-provider-chest 89,35\n")
    put("rocketworks.fkp", "fkp 3 rocketworks\n" + "".join(f"e {l}\n" for l in ["m assembling-machine-2 86,45 recipe=rocket", "i fast-inserter 84,45 W", "c requester-chest 83,45 " + ask([("iron-plate", 80), ("explosives", 40)]), "o inserter 88,45 W " + lim, "p passive-provider-chest 89,45", "u medium-electric-pole 87,39", "v medium-electric-pole 86,43"]) + "w 0 copper u v\n")
    # the launchers and turrets of a bench of their own, half an hour after the first fibre has landed: the parts shop's one bench came an hour later and had made nine when Gleba fell at 48.7
    lt = lambda i, n: "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":%d,\"first_signal\":{\"name\":\"%s\",\"type\":\"item\"}}'" % (n, i)
    put("turretworks.fkp", "fkp 3 turretworks\n" + "".join(f"e {l}\n" for l in ["l assembling-machine-2 86,50 recipe=rocket-launcher", "a fast-inserter 84,50 W", "b requester-chest 83,50 " + ask([("iron-plate", 100), ("iron-gear-wheel", 100), ("electronic-circuit", 100)]), "h inserter 88,50 W", "m assembling-machine-2 90,50 recipe=rocket-turret",
        "i fast-inserter 90,48 N", "c requester-chest 90,47 " + ask([("steel-plate", 60), ("iron-gear-wheel", 60), ("processing-unit", 12), ("carbon-fiber", 60)]), "o inserter 92,50 W " + lt("rocket-turret", 24), "p passive-provider-chest 93,50", "u medium-electric-pole 86,43", "v medium-electric-pole 85,48", "w medium-electric-pole 91,48"]) + "w 0 copper u v\nw 0 copper v w\n")
    src = open(os.path.join(OUT, "cargo_gleba.lua")).read(); i, j = src.index("local TRIPS = {"), src.index("local FROM = ")
    # carbon for Gleba's fibre: each takes one, the freighter brought fifty a round out of her own crushers, and three thousand fibre took a hundred and thirty hours. The railguns want 2,600, the guard's launchers 600. Two plants on Vulcanus make it for the carbide and stand with full hands
    put("vulcan_carbon.fkp", "fkp 3 vulcan_carbon\ne i inserter -12,-67 W connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":2000,\"first_signal\":{\"name\":\"carbon\",\"type\":\"item\"}}'\ne c passive-provider-chest -11,-67\n")
    assert '["carbon"] = "aboard"' in src; assert "game.surfaces[PLANET]" in src; src = src.replace('["carbon"] = "aboard"', '["carbon"] = "vulcanus"').replace("game.surfaces[PLANET]", "game.surfaces[kv.on or PLANET]"); j = src.index("local FROM = ")
    put("cargo_guard.lua", src[:i] + "local TRIPS = {" + ", ".join(f'["{k}"] = {lua(v)}' for k, v in TRIPS.items()) + "}\n" + src[j:])
    put("cargo_guard2.lua", src[:i] + "local TRIPS = {" + ", ".join(f'["{k}"] = {lua(v)}' for k, v in REST.items()) + "}\n" + src[j:])
    put("cargo_guard3.lua", src[:i] + "local TRIPS = {" + ", ".join(f'["{k}"] = {lua(v)}' for k, v in MORE.items()) + "}\n" + src[j:])
G = "  game --file out/cargo_guard.lua "
def lists(trip): return [G + f"hub=swallow trip={trip} as=guard", G + f"pad=-84,-278 trip={trip} as=guard"]
RING = "  game --file lua/sow.lua ring -200,-440,10,-230 in=4 out=26 step=3 surface=gleba"
# only once the turrets stand: cleared before that, the first builders woke a nest at 37 cells, it followed them home, and in five minutes nothing stood
# nine nests had settled within eighty cells of the works at hour 68, hardly one of them in the spores: neighbours, not raiders, and five hundred hit points each
CLEAR = ["  game --file lua/mineround.lua surface=gleba"]
FIBRE = ["[ # carbon for Gleba's fibre (make_gguard.py)", "  when built ga", G + "hub=swallow trip=chest as=chest", G + "pad=-10,-42 on=vulcanus trip=chest as=chest      # Vulcanus has none left", "  paste out/vulcan_carbon.fkp @0,0 ghosts on vulcanus", "  game --file ../spine/lua/limit.lua -77,-295 2000 surface=gleba", G + "hub=swallow trip=fibre as=fibre", G + "pad=-84,-278 trip=fibre as=fibre", "]"]
L = "  game --file out/cargo_glabs.lua "
def lab(trip, name, pad=True): return [L + f"hub=swallow trip={trip} as={name}"] + ([L + f"pad=-84,-278 trip={trip} as={name}"] if pad else [])
STRAIGHT = "  game --file lua/route.lua name=swallow home=firearm-magazine<600 nauvis:firearm-magazine>1600,iron-plate>2400,ice>100,land-mine>500,gun-turret>10,lab>12,chemical-science-pack>1000,space-science-pack>1000 gleba:quiet>60"
# As soon as she has brought the fibre she goes there and back with nothing else but them, and only when they stand on her round again. On the round of three planets she waited over Nauvis for two hundred structures from hour 45 on; at 52 the guns that stand from hour 40 had fallen
# (No plates asked: sixteen hundred magazines do for two legs, and at six rockets an hour she hung four hours over Nauvis for them.)
TO = "  game --file lua/route.lua name=swallow home=firearm-magazine<600 nauvis:firearm-magazine>1600,ice>100,rocket-turret>17,rocket>300,land-mine>250 gleba:quiet>60"
AFTER = "  game --file " + threeround([("low-density-structure", 200), ("processing-unit", 200), ("rocket-fuel", 200)], "calcite>1900,")
# The ring's mines lay on the fruit trees' own plots too: of seventeen four were left, and in the replay the farm starved at hour 78, eggs, nutrients and all. lua/sow2.lua keeps off them and takes up what lies there; from the seventeenth round on, for the play was past the others when it was found
def stage(route):
    """The end of Gleba's own stage. Its guard and its labs used to wait for the parts shop and for purple packs: in the play from the kit pentapods had the whole of it seven hours after it was founded, while the ship stood at home for structures. Now her first flight goes straight there with mines, guns and sixteen labs, the two studies to the rocket turret are done on the spot, and ROUTE (the round of three planets) begins after."""
    return ["[ when built sv_gleba      # the guard and the labs at once (make_gguard.py)", "  game --file ../spine/lua/first.lua stronger-explosives-2 carbon-fiber rocket-turret",
            "  game --file out/cargo_gleba.lua pad=-84,-278 trip=keep only=yes      # the works stand: what the trips brought is asked for no more"] + lists("early") + lab("labs", "glabs") + [L + "pad=-84,-278 trip=stock1 as=packs", L + "hub=swallow trip=load1 as=packs"] + lab("store", "store") + lab("fiber", "home3", False) + [
            "  ga: paste out/glabs_a.fkp @0,0 ghosts force on gleba", "  gb: paste out/glabs_b.fkp @0,0 ghosts force on gleba", "  gguns: paste out/gguard_guns.fkp @0,0 ghosts force on gleba", "  game --file lua/arm.lua surface=gleba -200,-440,10,-230 piercing-rounds-magazine=10", RING, STRAIGHT,
            "  when built gguns and built ga and built gb", "  " + route] + lab("mods", "glabs") + ["  save glabs", RING, "  at +2h", RING, "]",
            "[ when built sv_gleba and research rocketry and have requester-chest >= 1      # rockets out of the mine works' explosives", "  paste out/expl_tap.fkp @0,0 ghosts", "  rw: paste out/rocketworks.fkp @0,0 ghosts", "]"] + FIBRE + [
            "[ # Gleba's pad: three bays, ten chests", "  when built sv_glabs and have cargo-bay >= 3 and have storage-chest >= 5", "  when built gtur      # five rockets of mines: not before the turrets"] + [G + "hub=swallow trip=first as=bays", G + "pad=-84,-278 trip=first as=bays", "  game --file lua/baygleba.lua", "  gbay: paste out/gguard_bays.fkp @0,0 ghosts force on gleba", "  when built gbay", G + "hub=swallow trip=0 as=bays", "]",
            "[ # and its rocket turrets", "  when built rw and built sv_glabs and research rocket-turret", "  tw: paste out/turretworks.fkp @0,0 ghosts", "  when built tw and have carbon-fiber >= 60      # she is home, by way of Fulgora: the shop wants its plants"] + lists("guns") + [L + "hub=swallow trip=0 as=packs      # seven rockets of packs nobody needs before purple", TO, "  gtur: paste out/gguard_turrets.fkp @0,0 ghosts force on gleba", "  game --file lua/rocketarm.lua surface=gleba rocket=20", "  when built gtur", AFTER, L + "hub=swallow trip=load1 as=packs", "  gtur2: paste out/gguard_turrets2.fkp @0,0 ghosts force on gleba"] + [l.replace("guard.lua", "guard2.lua") for l in lists("rest")] + [
            q for k in range(60) for q in ("  game --file lua/rocketarm.lua surface=gleba rocket=20", *CLEAR, RING if k < 17 else RING.replace("sow.lua", "sow2.lua"), "  at +1h")][:-1] + ["]"] + ["[ when built gtur2", *lists("keep"), "]"]
# At hour 68 she hung over Nauvis for a thousand purple that no stone was left to make; Gleba's turrets shot their last rocket and twelve labs were gone. From the last great study on she waits for no pack, and there lie three times the rockets, and labs
G3 = G.replace("guard.lua", "guard3.lua")
LATE = ["[ when research advanced-asteroid-processing and built sv_m11b      # (make_gguard.py)", "  game --file " + threeround([("low-density-structure", 200), ("processing-unit", 200), ("rocket-fuel", 200)], "calcite>1900,", full=True).replace("iron-plate>2400", "iron-plate>4200"), "]",
        "[ when built gleba_gtur2      # and the rockets as soon as all its turrets stand", G3 + "hub=swallow trip=more as=guard", G3 + "pad=-84,-278 trip=more as=guard", "]"]
# One chest took both kinds of seed, and by hour 93 its 48 slots held 480 of the jellynut's: no yumako seed was put by any more, a hundred went round on the belt, the hand at -59,-295 burnt what was over eight, and there was none to plant. Now the yumako's have a chest of their own, only what is over a hundred and fifty in store burns, and a chest that asks for them draws the jellynut's off (out/gleba_seeds.fkp, by hand)
SEEDS = ["[ when built gleba_gtur2 and have requester-chest >= 1      # (make_gguard.py)", "  paste out/gleba_seeds.fkp @0,0 ghosts on gleba", "]"]
ROUND = ["[ when research planet-discovery-aquilo      # (lua/route2.lua)", "  game --file " + threeround([("low-density-structure", 200), ("processing-unit", 200), ("rocket-fuel", 200)], "calcite>1900,", full=True).replace("iron-plate>2400", "iron-plate>4200").replace("route.lua", "route2.lua"), "]"]
if __name__ == "__main__": files(); print(len(stage("")), "lines")
