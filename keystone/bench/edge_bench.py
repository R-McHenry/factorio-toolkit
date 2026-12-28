"""The edge ship (blocks/edge_ship.fk) from Aquilo to the solar system edge, on a game of its own, .game/edge
(`fk sim start --kickoff --folder .game/edge` first):
    python3.12 keystone/bench/edge_bench.py build NAME=V ...   draw, compile; a ship over Aquilo for each NAME, which
                                                              will fly at V km/s
    python3.12 keystone/bench/edge_bench.py fly OUT MINUTES    a reading of each ship every 20 game seconds; chunks are
                                                              fed by hand until it has left Aquilo
    python3.12 keystone/bench/edge_bench.py table OUT          the flights
Given free: the ship pasted built over Aquilo, its freight (edge_spares.json: 1,200 railgun rounds, spares, 30 fuel
cells), the chunks that fill it before it leaves. No power, magazines, rockets or fluid."""
import json, os, subprocess, sys, time, collections
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
B = os.path.join(ROOT, "keystone", "bench")
G = os.path.join(ROOT, ".game", "edge")
SHIPS = os.path.join(G, "ships.json")
HUB = (13, 111)
SPARES = json.dumps(json.load(open(os.path.join(B, "edge_spares.json"))), separators=(",", ":"))
TECH = ("stellar-discovery-solar-system-edge rocket-turret physical-projectile-damage-5 stronger-explosives-6 "
        "bulk-inserter advanced-asteroid-processing asteroid-reprocessing efficiency-module inserter-capacity-bonus-2 "
        "construction-robotics stone-wall foundry explosives rocketry logistics-2 bioflux-processing nuclear-power "
        "railgun automation-3 speed-module-3").split()


def sh(*a):
    r = subprocess.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True, env=dict(os.environ, FK_HINDSIGHT="off"))
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def fk(*a):
    c, out, err = sh("-m", "fk", *a)
    if c:
        raise SystemExit("fk %s: %s %s" % (a[:4], out[-1500:], err[-800:]))
    return out


def lua(name, *w):
    return fk("game", "--sim", "--folder", G, "--file", os.path.join(B, "edge_%s.lua" % name), *w)


def run(sec):
    fk("sim", "run", "%ds" % sec, "--folder", G)


def build(*specs):
    for n in ("gen", "make", "deck"):
        c, out, err = sh(os.path.join(B, "edge_%s.py" % n))
        print("\n".join(l[:200] for l in out.splitlines() if not l.startswith("(P")))
        if c:
            raise SystemExit(err)
    print(lua("setup", *TECH))
    cells = ["%d,%d" % (x - HUB[0], y - HUB[1]) for x, y in json.load(open(os.path.join(G, "cells.json")))]
    ships = []
    for spec in specs:
        name, v = spec.split("=")
        surf = lua("new", name).splitlines()[-1]
        for i in range(0, len(cells), 300):
            lua("tiles", surf, *cells[i:i + 300])
        print(fk("paste", os.path.join(G, "edge.fkp"), "@-%d,-%d" % HUB, "--sim", "--folder", G, "on", surf)[-300:])
        print(lua("arm", surf, SPARES))
        print(lua("aim", surf))
        print(lua("wire", surf, v, "500", "200", "20000"))
        ships.append([name, surf, v])
    json.dump(ships, open(SHIPS, "w"))


def fly(out, minutes):
    ships = json.load(open(SHIPS))
    t0 = time.time()
    gone, done = set(), set()
    while time.time() - t0 < 60 * float(minutes) and len(done) < len(ships):
        for name, surf, v in ships:
            if name not in gone:
                lua("stat", surf, "feed")
        run(int(os.environ.get("STEP", "5")) if gone else 20)
        for name, surf, v in ships:
            if name in done:
                continue
            o = json.loads(lua("fly", surf).splitlines()[-1])
            o["ship"], o["target"] = name, v
            with open(out, "a") as f:
                f.write(json.dumps(o) + "\n")
            if o.get("way"):
                gone.add(name)
            if o.get("lost") or o.get("at") == "solar-system-edge":
                done.add(name)
                print(name, "LOST" if o.get("lost") else "ARRIVED", o["tick"], flush=True)


def table(path):
    rows = [json.loads(l) for l in open(path)]
    by = collections.OrderedDict()
    for o in rows:
        by.setdefault(o["ship"], []).append(o)
    print("ship  set  result        min  km/s  rounds rockets  mags  rails least(hub+belt+guns rounds)  tiles  pieces  hub  "
          "least mags/rockets  dry g/r(looks)  kills huge/big")
    for name, r in by.items():
        fl = [o for o in r if o.get("way") or o.get("at") == "solar-system-edge"]
        if not fl:
            print(name, "has not left")
            continue
        a = fl[0]
        live = [o for o in fl if not o.get("lost")]
        z = live[-1]
        res = "AT THE EDGE" if z.get("at") == "solar-system-edge" else "LOST" if r[-1].get("lost") else "d=%.2f" % z["d"]
        m = (z["tick"] - a["tick"]) / 3600
        k = collections.Counter()
        for n, v in z["kills"].items():
            k[n.split("-")[0]] += v
        print("%-4s %4s  %-12s %4.0f %5.0f %7d %7d %6d  %d->%d  %d  %d->%d  %d->%d  %d  %d/%d  %d/%d  %d/%d" % (
            name, z["target"], res, m, sum(o["v"] for o in live) / len(live), z["rail"] - a["rail"],
            z["used"]["rocket"] - a["used"]["rocket"], z["used"]["firearm-magazine"] - a["used"]["firearm-magazine"],
            a["rg"], z["rg"], min(o["hub_rounds"] + o["belt_rounds"] + o["rg_rounds"] for o in live), a["tiles"], z["tiles"],
            sum(a["by"].values()), sum(z["by"].values()), z["hub"], min(o["belt_mags"] for o in live),
            min(o["belt_rkts"] for o in live), sum(1 for o in live if o["dry"]), sum(1 for o in live if o["dry_r"]),
            k["huge"], k["big"]))
        print("      spares left", {k: z["spare"].get(k, 0) for k in ("railgun-turret", "space-platform-foundation", "stone-wall", "gun-turret", "rocket-turret", "uranium-fuel-cell")},
              "reactor", z.get("temp"), "ghosts", z["ghosts"], z["tileghosts"])


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    {"build": build, "fly": fly, "table": table}[cmd](*args)
