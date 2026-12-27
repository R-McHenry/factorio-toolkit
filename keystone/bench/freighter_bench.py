"""The plain freighter on a game of its own. In the root:
    python3.12 keystone/bench/freighter_bench.py setup                 draw, compile, a new platform with the ship, its load
    python3.12 keystone/bench/freighter_bench.py parked [N]            endless chunks fed by hand: what each chain makes a minute
    python3.12 keystone/bench/freighter_bench.py fly OUT MINUTES [V]   Nauvis and Vulcanus to and fro at V km/s (30), a line each 15 game s
    python3.12 keystone/bench/freighter_bench.py trips OUT             the trips and losses of such a record
    python3.12 keystone/bench/freighter_bench.py sweep V...            one round trip at each cruising speed
Needs a sim game in .game/freighter (fk sim start --kickoff --folder .game/freighter). Given free: the ship itself
(pasted built), the load of freighter_ins.lua (400 magazines and spares), the freight as stand-ins (freighter_fly.lua),
and the hub's one wire (freighter_speed.lua). No power, ammunition or fuel once loaded; nothing is indestructible."""
import json, os, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BENCH = os.path.join(ROOT, "keystone", "bench")
G = os.path.join(ROOT, ".game", "freighter")
SURF = os.path.join(G, "surface")
TECH = ("efficiency-module bulk-inserter inserter-capacity-bonus-2 construction-robotics stone-wall planet-discovery-vulcanus "
        "military physical-projectile-damage-2 logistics-2 space-platform-thruster").split()
CRUISE = 30

def sh(*a):
    r = subprocess.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True, env=dict(os.environ, FK_HINDSIGHT="off"))
    return r.returncode, r.stdout.strip(), r.stderr.strip()

def fk(*a, ok=False):
    c, out, err = sh("-m", "fk", *a)
    if c and not ok:
        raise SystemExit("fk %s: %s %s" % (a[:4], out[-1500:], err[-500:]))
    return out

def lua(name, *w):
    return fk("game", "--sim", "--folder", G, "--file", os.path.join(BENCH, "freighter_%s.lua" % name), *w)

def run(sec):
    fk("sim", "run", "%ds" % sec, "--folder", G)

SHIP = [SURF]

def surface():
    return open(SHIP[0]).read().strip()

def setup(second=None):
    """A new ship; with a name, one more beside those that stand (its surface kept in surface2)."""
    for n in ("gen", "make", "deck"):
        c, out, err = sh(os.path.join(BENCH, "freighter_%s.py" % n))
        print(out if n != "make" else "\n".join(l for l in out.splitlines() if not l.startswith("(P")))
        if c:
            raise SystemExit(err)
    if not second:
        lua("tech", *TECH)                                      # (which also clears away old platforms)
    surf = lua("build", "y" if second else "x", second or "freighter").splitlines()[-1]
    open(SURF + ("2" if second else ""), "w").write(surf)
    cells = ["%d,%d" % (x - 12, y - 67) for x, y in json.load(open(os.path.join(G, "cells.json")))]
    for i in range(0, len(cells), 300):
        lua("tiles", surf, *cells[i:i + 300])
    print(fk("paste", os.path.join(G, "freighter.fkp"), "@-12,-67", "--sim", "--folder", G, "on", surf))
    print(lua("ins", surf))

def parked(n=60):
    rows = []
    for i in range(n):
        rows.append(json.loads(lua("stat", surface(), "feed", "drain").splitlines()[-1]))
        run(5)
        if i % 12 == 11:
            a, b = rows[-12], rows[-1]
            m = (b["tick"] - a["tick"]) / 3600
            print({k: round((b[k] - a[k]) / m) for k in ("iron-ore", "iron-plate", "firearm-magazine", "ice", "carbon",
                                                        "thruster-fuel", "thruster-oxidizer")}, flush=True)

def snap(*w):
    return json.loads(lua("fly", surface(), *w).splitlines()[-1])

def depart(v):
    print(lua("speed", surface(), str(v)))
    held = 0                                                    # parked till the belts stand full of magazines
    for _ in range(40):
        run(60)
        now = snap()["belt_mags"]
        if now >= 800 or (now <= held + 5 and now > 600):
            break
        held = now
    print("departing with %d magazines on the belts" % now)
    print(lua("fly_init", surface(), "120"))

def fly(out, minutes, v=CRUISE):
    """One ship, or two: with surface2 there, its record goes to OUT2 beside OUT."""
    ships = [(SURF, out)] + ([(SURF + "2", out + "2")] if os.path.exists(SURF + "2") else [])
    for ship, path in ships:
        SHIP[0] = ship
        if not os.path.exists(path):
            depart(v)
    t0 = time.time()
    state = {ship: [False, False] for ship, _ in ships}            # freight swapped at Vulcanus, outward load aboard
    while ships and time.time() - t0 < 60 * float(minutes):
        run(15)
        for ship, path in list(ships):
            SHIP[0] = ship
            o, st = snap(), state[ship]
            if not o.get("lost"):
                if o.get("at") == "vulcanus" and not st[0]:
                    o, st[:] = snap("home"), [True, False]
                if o.get("at") == "nauvis" and not st[1] and st[0] and not o["hold"].get("calcite"):
                    o, st[:] = snap("out"), [False, True]
            with open(path, "a") as f:
                f.write(json.dumps(o) + "\n")
            if o.get("lost"):
                print("LOST", ship, "at tick", o["tick"], flush=True)
                ships.remove((ship, path))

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
                  "calcite landed %d, tiles %d, pieces %d, ghosts %d, hurt %d, hub %d" % (
                      trip, m, sum(x["v"] for x in seg) / len(seg), max(x["v"] for x in seg), o["belt_mags"],
                      min(x["belt_mags"] for x in seg), o["turret_mags"], (o["made"]["firearm-magazine"] - a["made"]["firearm-magazine"]) / m,
                      (o["used_mags"] - a["used_mags"]) / m, sum(max(0, x["hold"].get("calcite", 0) - y["hold"].get("calcite", 0)) for x, y in zip(seg, seg[1:]) if y.get("at") == "nauvis"), o["tiles"],
                      o["pieces"], o["ghosts"], o["hurt"], o["hub"]))
            seg = [o]
        prev = o

def sweep(*speeds):
    depart(int(speeds[0]))
    for v in speeds:
        print(lua("speed", surface(), str(v)))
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
        print("target %s: round %.1f min, %.0f km/s avg %.0f max, magazines %.0f made %.0f used a min, turrets dry in %d of %d looks, "
              "least magazines on belts %d, pieces %d -> %d" % (v, m, sum(x["v"] for x in fly_) / max(1, len(fly_)), max(x["v"] for x in rows),
              (z["made"]["firearm-magazine"] - a["made"]["firearm-magazine"]) / m, (z["used_mags"] - a["used_mags"]) / m,
              sum(1 for x in fly_ if x["dry"]), len(fly_), min(x["belt_mags"] for x in rows), a["pieces"], z["pieces"]), flush=True)

if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    {"setup": setup, "parked": lambda *a: parked(int(a[0]) if a else 60), "fly": fly, "trips": trips, "sweep": sweep}[cmd](*args)
