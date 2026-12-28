"""One ship for both legs, on .game/edge (`fk sim start --kickoff --folder .game/edge` first):
    python3.12 keystone/bench/edge_round.py build           the edge ship's drawing over Nauvis, the railguns left as ghosts
    python3.12 keystone/bench/edge_round.py fly OUT MINUTES five round trips Nauvis - Gleba - Aquilo with freight, then out
                                                            once more, fitted over Aquilo and on to the solar system edge
Given free: the ship pasted built, its spares, the freight as stand-ins, the chunks that fill it before the first
departure, over Aquilo the research and the edge's load in the hub, and the five railguns' priorities."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from edge_bench import B, G, HUB, fk, lua, run, sh

NAME = os.path.join(G, "round.txt")
HOME = json.load(open(os.path.join(B, "aqship_spares.json")))
HOME.update({"assembling-machine-3": 1, "speed-module": 4})
EDGE = json.load(open(os.path.join(B, "edge_spares.json")))
EDGE["railgun-turret"] = 9                       # five for the ghosts, four spare
TECH = ("efficiency-module bulk-inserter inserter-capacity-bonus-2 construction-robotics stone-wall planet-discovery-vulcanus "
        "planet-discovery-gleba planet-discovery-aquilo rocket-turret advanced-asteroid-processing asteroid-reprocessing "
        "foundry explosives rocketry bioflux-processing nuclear-power logistics-2 space-platform-thruster military "
        "physical-projectile-damage-5 stronger-explosives-6 automation-3 speed-module-3").split()
j = lambda d: json.dumps(d, separators=(",", ":"))


def aqlua(name, *w):
    return fk("game", "--sim", "--folder", G, "--file", os.path.join(B, "aqship_%s.lua" % name), *w)


def build():
    for n in ("gen", "make", "deck"):
        c, out, err = sh(os.path.join(B, "edge_%s.py" % n))
        if c:
            raise SystemExit(err)
        print("\n".join(l[:200] for l in out.splitlines() if "Verdict" in l or l.startswith("deck")))
    print(lua("setup", *TECH))
    surf = fk("game", "--sim", "--folder", G, "--file", os.path.join(B, "edge_new.lua"), "one", "nauvis").splitlines()[-1]
    cells = ["%d,%d" % (x - HUB[0], y - HUB[1]) for x, y in json.load(open(os.path.join(G, "cells.json")))]
    for i in range(0, len(cells), 300):
        lua("tiles", surf, *cells[i:i + 300])
    print(fk("paste", os.path.join(G, "edge.fkp"), "@-%d,-%d" % HUB, "--sim", "--folder", G, "on", surf)[-300:])
    print(lua("start", surf))
    print(lua("arm", surf, j(HOME)))
    print(aqlua("aim", surf))
    print(lua("wire", surf, "33", "600", "200", "20000", "home"))
    open(NAME, "w").write(surf)


def fly(out, minutes):
    surf = open(NAME).read().strip()
    t0, trips, at, left, fitted, armed = time.time(), 0, "start", False, False, False
    note = lambda o: (open(out + ".events", "a").write(j(o) + "\n"), print(j(o)[:600], flush=True))
    while time.time() - t0 < 60 * float(minutes):
        if not left:
            aqlua("stat", surf, "feed")                     # given free: chunks while the empty ship first fills
        run(20 if not (fitted and left) else 5)
        o = json.loads(lua("fly", surf).splitlines()[-1])
        o["ship"], o["trip"], o["fitted"] = "one", trips, fitted
        open(out, "a").write(j(o) + "\n")
        if o.get("lost"):
            note({"lost": o["tick"], "trip": trips})
            return
        if o.get("way"):
            left = True
        port = o.get("at")
        if fitted and not armed and o.get("rg") == 5:       # the hub has built them: told what to shoot at
            note({"railguns built": o["tick"], "aim": lua("aim", surf)})
            armed = True
        if port and port != at:
            note({"arrived": port, "tick": o["tick"], "trips": trips})
            if port == "nauvis" and at != "start":
                trips += 1
                note({"home": json.loads(aqlua("freight", surf, "home", *([j(HOME)] if trips % 5 == 0 else [])).splitlines()[-1])})
                note({"loaded": json.loads(aqlua("freight", surf, "out").splitlines()[-1])})
            elif port == "aquilo" and trips < 5:
                note({"aquilo": json.loads(aqlua("freight", surf, "back").splitlines()[-1])})
            elif port == "aquilo" and not fitted:
                note({"fit": json.loads(lua("fit", surf, j(EDGE)).splitlines()[-1])})
                note({"wire": lua("wire", surf, "27", "500", "200", "20000", "36000")})   # held ten minutes at least
                fitted, left = True, False
                o["at"] = port
            elif port == "solar-system-edge":
                note({"EDGE": o["tick"]})
                return
            at = port


if __name__ == "__main__":
    {"build": build, "fly": fly}[sys.argv[1]](*sys.argv[2:])
