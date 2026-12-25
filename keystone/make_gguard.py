"""Gleba's guard. In the play from the kit it had eight gun turrets, and some hour after 68 the labs, the silo, the pad and all else were gone; on the bench one wave of three small stompers, six strafers and twenty wrigglers did it and lost nobody. Stompers take half of what a gun does and all of what explodes: rocket turrets, which outrange the strafers, and mines (lab/mines.md).
And its pad: 80 slots, full of building goods and packs, so that 28,000 things of every load lay round it on the ground, ten thousand cryogenic packs among them, the storage chests full, and all fifty-five builders in the air with something nobody could take. Three bays, and ten chests more.
Writes out/gguard_bays.fkp, out/gguard_turrets.fkp, out/rocketworks.fkp, out/cargo_guard.lua."""
import os
from make_mines import HERE, OUT, ask
AT = [(-84, -300), (-100, -300), (-69, -302), (-111, -289), (-51, -286), (-120, -300), (-84, -262), (-100, -262), (-66, -262), (-43, -270), (-131, -320), (-150, -335), (-90, -303), (-76, -304), (-104, -306), (-62, -306), (-48, -292), (-40, -282), (-34, -268), (-118, -310), (-116, -275), (-165, -380), (-127, -289), (-128, -279), (-110, -268), (-122, -272), (-130, -302), (-110, -314), (-96, -312), (-129, -312)]
CHESTS = [-75, -74, -73, -71, -70, -69, -68, -67, -66, -65]
TRIPS = {"first": {"land-mine": 1000, "cargo-bay": 3, "storage-chest": 10, "landfill": 30}, "guns": {"landfill": 45, "rocket-turret": len(AT), "rocket": 500, "land-mine": 300}, "chest": {"passive-provider-chest": 1}, "fibre": {"carbon": 1200}, "tungsten": {"tungsten-carbide": 1000, "tungsten-plate": 450},      # home's, for Albatross to take on to Aquilo (make_aquilo.py)
         "keep": {"rocket-turret": 3, "rocket": 200, "land-mine": 300}}
lua = lambda d: "{" + ", ".join(f'["{k}"] = {v}' for k, v in d.items()) + "}"
def files():
    put = lambda n, t: open(os.path.join(OUT, n), "w").write(t)
    put("gguard_bays.fkp", "fkp 3 gguard_bays\ne a cargo-bay -82,-284\ne b cargo-bay -83,-272\ne c cargo-bay -79,-272\n" + "".join(f"e s{k} storage-chest {x},-274\n" for k, x in enumerate(CHESTS)))
    put("gguard_turrets.fkp", "fkp 3 gguard_turrets\n" + "".join(f"e t{k} rocket-turret {x},{y}\n" for k, (x, y) in enumerate(AT)))
    lim = "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":600,\"first_signal\":{\"name\":\"rocket\",\"type\":\"item\"}}'"
    put("rocketworks.fkp", "fkp 3 rocketworks\n" + "".join(f"e {l}\n" for l in ["m assembling-machine-2 86,45 recipe=rocket", "i fast-inserter 84,45 W", "c requester-chest 83,45 " + ask([("iron-plate", 80), ("explosives", 40)]), "o inserter 88,45 W " + lim, "p passive-provider-chest 89,45", "u medium-electric-pole 87,39", "v medium-electric-pole 86,43"]) + "w 0 copper u v\n")
    src = open(os.path.join(OUT, "cargo_gleba.lua")).read(); i, j = src.index("local TRIPS = {"), src.index("local FROM = ")
    # carbon for Gleba's fibre: each takes one, the freighter brought fifty a round out of her own crushers, and three thousand fibre took a hundred and thirty hours. The railguns want 2,600, the guard's launchers 600. Two plants on Vulcanus make it for the carbide and stand with full hands
    put("vulcan_carbon.fkp", "fkp 3 vulcan_carbon\ne i inserter -12,-67 W connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":2000,\"first_signal\":{\"name\":\"carbon\",\"type\":\"item\"}}'\ne c passive-provider-chest -11,-67\n")
    assert '["carbon"] = "aboard"' in src; assert "game.surfaces[PLANET]" in src; src = src.replace('["carbon"] = "aboard"', '["carbon"] = "vulcanus"').replace("game.surfaces[PLANET]", "game.surfaces[kv.on or PLANET]"); j = src.index("local FROM = ")
    put("cargo_guard.lua", src[:i] + "local TRIPS = {" + ", ".join(f'["{k}"] = {lua(v)}' for k, v in TRIPS.items()) + "}\n" + src[j:])
G = "  game --file out/cargo_guard.lua "
def lists(trip): return [G + f"hub=swallow trip={trip} as=guard", G + f"pad=-84,-278 trip={trip} as=guard"]
RING = "  game --file lua/sow.lua ring -200,-440,10,-230 in=4 out=26 step=3 surface=gleba"
# only once the turrets stand: cleared before that, the first builders woke a nest at 37 cells, it followed them home, and in five minutes nothing stood
# nine nests had settled within eighty cells of the works at hour 68, hardly one of them in the spores: neighbours, not raiders, and five hundred hit points each
CLEAR = ["  game --file lua/mineround.lua surface=gleba"]
FIBRE = ["[ # carbon for Gleba's fibre (make_gguard.py)", "  when built ga", G + "hub=swallow trip=chest as=chest", G + "pad=-10,-42 on=vulcanus trip=chest as=chest      # Vulcanus has none left", "  paste out/vulcan_carbon.fkp @0,0 ghosts on vulcanus", "  game --file ../spine/lua/limit.lua -77,-295 2000 surface=gleba", G + "hub=swallow trip=fibre as=fibre", G + "pad=-84,-278 trip=fibre as=fibre", "]"]
PLAN = FIBRE + ["[ # Gleba's pad and its mines (make_gguard.py)", "  when have cargo-bay >= 3 and have land-mine >= 1000 and have storage-chest >= 5"] + lists("first") + [
        "  game --file out/cargo_gleba.lua pad=-84,-278 trip=keep only=yes      # the works stand: what the trips brought is asked for no more", "  game --file lua/baygleba.lua", "  gbay: paste out/gguard_bays.fkp @0,0 ghosts force on gleba", RING, "  when built gbay", "  at +30m", RING,
        "  when research rocket-turret and built j      # its explosives are the north's (M11e)", "  rw: paste out/rocketworks.fkp @0,0 ghosts", "  when built rw"] + lists("guns") + ["  gtur: paste out/gguard_turrets.fkp @0,0 ghosts force on gleba", "  game --file lua/rocketarm.lua surface=gleba rocket=20", "  when built gtur"] + lists("keep") + [
        q for k in range(60) for q in ("  game --file lua/rocketarm.lua surface=gleba rocket=20", *CLEAR, RING, "  at +1h")][:-1] + ["]"]
if __name__ == "__main__": files(); print(len(PLAN), "lines")
