"""The Aquilo ship (blocks/aquilo_ship.fk) on a game of its own, .game/aqship (`fk sim start --kickoff --folder
.game/aqship` first). In the root:
    python3.12 keystone/bench/aqship_bench.py setup            draw, compile, a new platform with the ship and its spares
    python3.12 keystone/bench/aqship_bench.py parked MINUTES OUT.json [feed] [drain]
                                                              chunks put into the collectors by hand, a reading a minute
    python3.12 keystone/bench/aqship_bench.py show OUT.json   what each chain made a minute
    PRIME=1 python3.12 keystone/bench/aqship_bench.py fly OUT.json WALL_MINUTES
                                                              the ship (and surface2, put with put()) flown round and round;
                                                              with PRIME=1 chunks are fed until its first departure
    python3.12 keystone/bench/aqship_bench.py trips|rounds OUT.json   a line for each leg or each round trip
Given free: the ship itself (pasted built), the hub's load (aqship_spares.json), the chunks of a
parked test. No power, rounds, rockets or fluid: it starts from dark."""
import json, os, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
B = os.path.join(ROOT, "keystone", "bench")
G = os.path.join(ROOT, ".game", "aqship")
SURF = os.path.join(G, "surface")
HUB = (13, 108)
SPARES = json.dumps(json.load(open(os.path.join(B, "aqship_spares.json"))), separators=(",", ":"))
TECH = ("efficiency-module bulk-inserter inserter-capacity-bonus-2 construction-robotics stone-wall planet-discovery-vulcanus "
        "planet-discovery-gleba planet-discovery-aquilo rocket-turret advanced-asteroid-processing asteroid-reprocessing "
        "foundry explosives rocketry bioflux-processing nuclear-power logistics-2 space-platform-thruster military "
        "physical-projectile-damage-5 stronger-explosives-6").split()


def sh(*a):
    r = subprocess.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True, env=dict(os.environ, FK_HINDSIGHT="off"))
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def fk(*a):
    c, out, err = sh("-m", "fk", *a)
    if c:
        raise SystemExit("fk %s: %s %s" % (a[:4], out[-1500:], err[-800:]))
    return out


def lua(name, *w):
    return fk("game", "--sim", "--folder", G, "--file", os.path.join(B, "aqship_%s.lua" % name), *w)


def run(sec):
    fk("sim", "run", "%ds" % sec, "--folder", G)


def surface():
    return open(SURF).read().strip()


def setup(name="aqship"):
    for n in ("gen", "make", "deck"):
        c, out, err = sh(os.path.join(B, "aqship_%s.py" % n))
        print("\n".join(l[:200] for l in out.splitlines() if not l.startswith("(P")))
        if c:
            raise SystemExit(err)
    print(lua("setup", *TECH))
    put(name, SURF)


def put(name, path):
    surf = lua("new", name).splitlines()[-1]
    open(path, "w").write(surf)
    cells = ["%d,%d" % (x - HUB[0], y - HUB[1]) for x, y in json.load(open(os.path.join(G, "cells.json")))]
    for i in range(0, len(cells), 300):
        lua("tiles", surf, *cells[i:i + 300])
    print(fk("paste", os.path.join(G, "aqship.fkp"), "@-%d,-%d" % HUB, "--sim", "--folder", G, "on", surf)[-600:])
    print(lua("arm", surf, SPARES))
    print(lua("aim", surf))


def parked(minutes, out, *flags):
    rows = json.load(open(out)) if os.path.exists(out) else []
    for i in range(int(float(minutes) * 6)):
        o = json.loads(lua("stat", surface(), *flags).splitlines()[-1])
        rows.append(o)
        run(10)
        if i % 6 == 0:
            json.dump(rows, open(out, "w"))
    json.dump(rows, open(out, "w"))


def resettle(surf, v, mags, rkts, fluid):
    """What a player sets by hand and a paste over the standing ship clears: turret targets, the belts' reading, the
    pumps' speed condition (the wires stay)."""
    lua("aim", surf)
    lua("wire", surf, v, mags, rkts, fluid)


def fly(out, minutes, v="33", mags="600", rkts="200", fluid="20000", *ships):
    """Fly one or two ships (surface, surface2) Nauvis - Gleba - Aquilo - Gleba - Nauvis for MINUTES of wall time: a reading
    each 20 game seconds into OUT (OUT2 for the second)."""
    ships = [(SURF, out)] + ([(SURF + "2", out + "2")] if os.path.exists(SURF + "2") else [])
    for ship, path in ships:
        if not os.path.exists(path):
            print(lua("wire", open(ship).read().strip(), v, mags, rkts, fluid))
            open(path, "w").close()
    t0 = time.time()
    state = {ship: {"trips": 0, "at": "start"} for ship, _ in ships}
    gone = set()                                  # ships that have left Nauvis once
    while ships and time.time() - t0 < 60 * float(minutes):
        for ship, _ in ships:                     # given free: chunks, while the empty ship fills for its first departure
            if ship not in gone and os.environ.get("PRIME"):
                lua("stat", open(ship).read().strip(), "feed")
        run(20)
        for ship, path in list(ships):
            o = json.loads(lua("fly", open(ship).read().strip()).splitlines()[-1])
            with open(path, "a") as f:
                f.write(json.dumps(o) + "\n")
            st = state[ship]
            if o.get("way"):
                gone.add(ship)
            port = o.get("at")
            if port and port != st["at"]:                       # arrived: freight changes hands
                what = {"nauvis": "home", "aquilo": "back"}.get(port)
                if port == "nauvis" and st["at"] != "start":
                    st["trips"] += 1
                if what:
                    surf = open(ship).read().strip()
                    top = [SPARES] if port == "nauvis" and st["trips"] and st["trips"] % 5 == 0 else []
                    o["freight"] = json.loads(lua("freight", surf, what, *top).splitlines()[-1])
                    if port == "nauvis":
                        if top:
                            o["paste"] = fk("paste", os.path.join(G, "aqship.fkp"), "@-%d,-%d" % HUB, "ghosts", "--sim",
                                            "--folder", G, "on", surf)[-300:]
                            resettle(surf, v, mags, rkts, fluid)     # a paste clears every setting the file lacks
                        o["loaded"] = json.loads(lua("freight", surf, "out").splitlines()[-1])
                    with open(path + ".freight", "a") as f:
                        f.write(json.dumps({"trip": st["trips"], "at": port, **{k: o[k] for k in ("freight", "loaded", "paste") if k in o}}) + "\n")
                st["at"] = port
            if o.get("lost"):
                print("LOST", ship, o["tick"], flush=True)
                ships.remove((ship, path))


def trips(path):
    """A line for each leg of such a record: from port to port."""
    r = [json.loads(l) for l in open(path)]
    lost = r and r[-1].get("lost")
    r = [o for o in r if not o.get("lost")]
    legs, cur = [], [r[0]]
    for a, b in zip(r, r[1:]):
        cur.append(b)
        if b.get("at") and not a.get("at"):
            legs.append(cur)
            cur = [b]
    if len(cur) > 1:
        legs.append(cur)
    print("leg                  min  wait  km/s mags/min rkt/min  least on belts  turrets dry(looks g/r)  lost pieces  tiles  fuel least   chunks m/c/o  MW  cells")
    for g in legs:
        a, b = g[0], g[-1]
        fly_ = [x for x in g if not x.get("at")]
        m = (b["tick"] - a["tick"]) / 3600
        way = (fly_[0]["way"] if fly_ else a.get("at")) + ("" if b.get("at") else " (cut)")
        wait = (m - len(fly_) / 3)
        lostp = {k: a["by"][k] - b["by"].get(k, 0) for k in a["by"] if b["by"].get(k, 0) < a["by"][k] and k != "cargo-pod"}
        print("%-20s %5.0f %5.0f %5.0f %7.0f %7.0f  %6d %6d   %4d %4d of %4d   %s  %d->%d  %6d  %3.0f %3.0f %3.0f  %.1f  %d" % (
            way, m, wait, sum(x["v"] for x in fly_) / max(1, len(fly_)),
            (b["made"]["firearm-magazine"] - a["made"]["firearm-magazine"]) / m, (b["made"]["rocket"] - a["made"]["rocket"]) / m,
            min(x["belt_mags"] for x in g), min(x["belt_rkts"] for x in g), sum(1 for x in fly_ if x["dry"]), sum(1 for x in fly_ if x["dry_r"]), len(fly_),
            lostp or "none", a["tiles"], b["tiles"], min(x["tank"].get("thruster-fuel", 0) for x in g),
            *[sum(x["lane"].get(k, 0) for x in g) / len(g) for k in "mco"], sum(x.get("mw", 0) for x in g) / len(g), b["cells"]))
    z, a = r[-1], r[0]
    print("at the end: ghosts %d tile ghosts %d, hurt %.0f, hub %d, used magazines %d rockets %d, kills %s" % (z["ghosts"], z["tileghosts"], z["hurt"], z["hub"],
          z["used"]["firearm-magazine"], z["used"]["rocket"], {k.replace("-asteroid", ""): v for k, v in sorted(z["kills"].items())}))
    print("spares", z["spare"])
    if lost:
        print("THE SHIP WAS LOST")


def rounds(path):
    """A line for each round trip: from leaving Nauvis to being back."""
    r = [json.loads(l) for l in open(path)]
    r = [o for o in r if not o.get("lost")]
    cut, prev = [], r[0]
    for i, o in enumerate(r):
        if o.get("at") == "nauvis" and not prev.get("at"):
            cut.append(i)
        prev = o
    start = next(i for i, o in enumerate(r) if not o.get("at"))
    marks = [start] + cut + ([len(r) - 1] if not cut or cut[-1] != len(r) - 1 else [])
    print("trip   min  magazines made  rockets made  least mags rockets  dry looks g/r  pieces lost  tiles   ghosts  spare walls tiles  cells")
    for n, (i, j) in enumerate(zip(marks, marks[1:]), 1):
        g = r[i:j + 1]
        a, b = g[0], g[-1]
        m = (b["tick"] - a["tick"]) / 3600
        lost = sum(max(0, x["by"][k] - y["by"].get(k, 0)) for x, y in zip(g, g[1:]) for k in x["by"] if k != "cargo-pod")
        print("%3d%s %5.0f  %6d (%3.0f/min) %5d (%2.0f/min)  %5d %5d     %3d/%3d      %5d    %4d     %4d     %4d %4d   %d" % (
            n, " " if b.get("at") == "nauvis" else "*", m, b["made"]["firearm-magazine"] - a["made"]["firearm-magazine"],
            (b["made"]["firearm-magazine"] - a["made"]["firearm-magazine"]) / m, b["made"]["rocket"] - a["made"]["rocket"],
            (b["made"]["rocket"] - a["made"]["rocket"]) / m, min(x["belt_mags"] for x in g), min(x["belt_rkts"] for x in g),
            sum(1 for x in g if x["dry"]), sum(1 for x in g if x["dry_r"]), lost, b["tiles"], b["ghosts"],
            b["spare"].get("stone-wall", 0), b["spare"].get("space-platform-foundation", 0), b["cells"]))


def places(path, width=34, height=147, band=12):
    """A map of what was destroyed and where: rows in bands, the walls of each flank and the rest of each third."""
    r = [json.loads(l) for l in open(path)]
    m = {}
    for o in r:
        for x, y, name in o.get("gone") or []:
            col = "W wall" if x == 0 else "E wall" if x == width - 1 else "west" if x < 11 else "middle" if x < 23 else "east"
            m[(y // band, col)] = m.get((y // band, col), 0) + 1
    cols = ["W wall", "west", "middle", "east", "E wall"]
    print("rows      " + "".join("%8s" % c for c in cols))
    for b in range((height + band - 1) // band):
        print("%3d-%3d   " % (b * band, min(height, (b + 1) * band) - 1) + "".join("%8d" % m.get((b, c), 0) for c in cols))


def show(path, every="6"):
    r = json.load(open(path))
    keys = ["iron-ore", "iron-plate", "firearm-magazine", "rocket", "explosives", "coal", "carbon", "sulfur", "ice", "calcite",
            "molten-iron", "water", "thruster-fuel"]
    print("min " + " ".join("%6s" % k[:6] for k in keys) + "  MW made mags rkts temp cells")
    n = int(every)
    for i in range(n, len(r), n):
        a, b = r[i - n], r[i]
        m = (b["tick"] - a["tick"]) / 3600
        print("%3d " % ((b["tick"] - r[0]["tick"]) / 3600) + " ".join("%6.0f" % ((b.get(k, 0) - a.get(k, 0)) / m) for k in keys)
              + "  %4.1f %4.1f %4d %4d %4d %3d %s" % (b.get("mw", 0), b.get("made_mw", 0), b["belt_mags"], b["belt_rkts"], b["temp"],
                                                  b["cells"], "LOW" if b.get("lowpower") else ""))
    print(r[-1]["states"])
    print(r[-1]["tank"])


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    {"setup": setup, "parked": parked, "show": show, "fly": fly, "trips": trips, "rounds": rounds, "places": places}[cmd](*args)
