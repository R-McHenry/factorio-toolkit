"""The shuttle on a game of its own. In the root:
    python3.12 keystone/bench/shuttle_bench.py setup            draw, compile, a new platform with the ship on it, its load
    python3.12 keystone/bench/shuttle_bench.py parked [N]       endless chunks fed by hand: what each chain makes a minute
    python3.12 keystone/bench/shuttle_bench.py fly OUT MINUTES  Nauvis and Vulcanus to and fro, one line each 15 game seconds
    python3.12 keystone/bench/shuttle_bench.py trips OUT        the trips and losses of such a record
    python3.12 keystone/bench/shuttle_bench.py sweep N...       one round trip at each fuel limit (the speed)
Needs a sim game in .game/shuttle (fk sim start --kickoff --folder .game/shuttle). What is given free: the ship itself
(pasted built), the load of shuttle_ins.lua (400 magazines and spares), packs and carbide put into the hold at Vulcanus
as stand-in freight (fly). No power, ammunition or fuel is given once the ship is loaded, and nothing is indestructible."""
import json, os, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BENCH = os.path.join(ROOT, "keystone", "bench")
G = os.path.join(ROOT, ".game", "shuttle")
SURF = os.path.join(G, "surface")
TECH = ("advanced-asteroid-processing asteroid-reprocessing efficiency-module bulk-inserter inserter-capacity-bonus-4 "
        "construction-robotics stone-wall planet-discovery-vulcanus military").split()

def sh(*a):
    r = subprocess.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True, env=dict(os.environ, FK_HINDSIGHT="off"))
    return r.returncode, r.stdout.strip(), r.stderr.strip()

def fk(*a, ok=False):
    c, out, err = sh("-m", "fk", *a)
    if c and not ok:
        raise SystemExit("fk %s: %s %s" % (a[:4], out[-1500:], err[-500:]))
    return out

def lua(name, *w):
    return fk("game", "--sim", "--folder", G, "--file", os.path.join(BENCH, "shuttle_%s.lua" % name), *w)

def run(sec):
    fk("sim", "run", "%ds" % sec, "--folder", G)

def surface():
    return open(SURF).read().strip()

def setup():
    for s in ("shuttle_gen.py", "shuttle_make.py", "shuttle_deck.py"):
        c, out, err = sh(os.path.join(BENCH, s))
        print(out)
        if c:
            raise SystemExit(err)
    lua("tech", *TECH)
    surf = lua("build", "x").splitlines()[-1]
    open(SURF, "w").write(surf)
    cells = ["%d,%d" % (x - 15, y - 77) for x, y in json.load(open(os.path.join(G, "cells.json")))]
    for i in range(0, len(cells), 300):
        lua("tiles", surf, *cells[i:i + 300])
    # the paste ends in an error for the collectors (see shuttle_fixc.lua)
    print(fk("paste", os.path.join(G, "shuttle.fkp"), "@-15,-77", "--sim", "--folder", G, "on", surf, ok=True))
    print(lua("fixc", surf))
    print(lua("ins", surf))

def parked(n=60):
    rows = []
    for i in range(n):
        rows.append(json.loads(lua("stat", surface(), "feed", "drain").splitlines()[-1]))
        run(5)
        if i % 12 == 11:
            a, b = rows[-12], rows[-1]
            m = (b["tick"] - a["tick"]) / 3600
            print({k: round((b[k] - a[k]) / m) for k in ("iron-ore", "iron-plate", "firearm-magazine", "calcite", "ice",
                                                        "carbon", "thruster-fuel", "thruster-oxidizer")}, flush=True)

def snap(*w):
    return json.loads(lua("fly", surface(), *w).splitlines()[-1])

def depart():
    run(360)                                                    # parked: the tanks fill and the belt takes the stock
    print(lua("fly_init", surface(), "120"))

def fly(out, minutes):
    if not snap().get("way") and snap().get("at") == "nauvis":
        depart()
    t0, freighted = time.time(), False
    with open(out, "a") as f:
        while time.time() - t0 < 60 * float(minutes):
            run(15)
            o = snap()
            if o.get("at") == "vulcanus" and not freighted:
                o, freighted = snap("freight"), True
            if o.get("at") == "nauvis":
                freighted = False
            f.write(json.dumps(o) + "\n")
            f.flush()
            if o.get("lost"):
                print("LOST SHIP at tick", o["tick"])
                break

def trips(path):
    r = [json.loads(l) for l in open(path)]
    r = [o for o in r if not o.get("lost")]
    t0, seg, trip, prev = r[0]["tick"], [r[0]], 0, r[0]
    for o in r[1:]:
        seg.append(o)
        lost = {k: prev["by"][k] - o["by"].get(k, 0) for k in prev["by"] if o["by"].get(k, 0) < prev["by"][k] and k != "cargo-pod"}
        if lost:
            print("  loss at %.1f min, d %.2f, %.0f km/s, %d turrets dry: %s" % ((o["tick"] - t0) / 3600, o["d"], o["v"], o["dry"], lost))
        if o.get("at") != "nauvis" and prev.get("at") == "nauvis" and len(seg) > 8:
            trip, a, m = trip + 1, seg[0], (o["tick"] - seg[0]["tick"]) / 3600
            print("trip %d: %.1f min, %.0f km/s avg %.0f max, magazines on belts %d (least %d), in turrets %d, made %.0f used %.0f a min, "
                  "calcite landed %d, tanks %s, pieces %d, ghosts %d, hurt %d, hub %d" % (
                      trip, m, sum(x["v"] for x in seg) / len(seg), max(x["v"] for x in seg), o["belt_mags"],
                      min(x["belt_mags"] for x in seg), o["turret_mags"], (o["made"]["firearm-magazine"] - a["made"]["firearm-magazine"]) / m,
                      (o["used_mags"] - a["used_mags"]) / m, sum(x["pad"].get("calcite", 0) for x in seg[1:]), o["tank"],
                      o["pieces"], o["ghosts"], o["hurt"], o["hub"]))
            seg = [o]
        prev = o

def sweep(*limits):
    depart()
    for lim in limits:
        print(lua("fuel", surface(), str(lim)))
        a, rows, left = snap(), [], False
        for _ in range(300):
            run(10)
            o = snap()
            if o.get("lost"):
                print("SHIP LOST")
                return
            rows.append(o)
            left = left or o.get("at") == "vulcanus"
            if left and o.get("at") == "nauvis":
                break
        z, fly_ = rows[-1], [x for x in rows if not x.get("at")]
        m = (z["tick"] - a["tick"]) / 3600
        print("limit %s: round %.1f min, %.0f km/s avg %.0f max, magazines %.0f made %.0f used a min, turrets dry in %d of %d looks, "
              "calcite made %.0f a min, pieces %d -> %d" % (lim, m, sum(x["v"] for x in fly_) / max(1, len(fly_)), max(x["v"] for x in rows),
              (z["made"]["firearm-magazine"] - a["made"]["firearm-magazine"]) / m, (z["used_mags"] - a["used_mags"]) / m,
              sum(1 for x in fly_ if x["dry"]), len(fly_), (z["made"]["calcite"] - a["made"]["calcite"]) / m, a["pieces"], z["pieces"]), flush=True)

if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    {"setup": setup, "parked": lambda *a: parked(int(a[0]) if a else 60), "fly": fly, "trips": trips, "sweep": sweep}[cmd](*args)
