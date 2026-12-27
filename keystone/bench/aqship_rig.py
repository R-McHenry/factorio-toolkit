"""The guns of the Aquilo ship on a bare rig, Nauvis - Gleba - Aquilo and back (game .game/aqship, started first).
    python3.12 keystone/bench/aqship_rig.py OUT.json GAME_MINUTES NAME=FILL[,bow=8,flank=2,...] ...
Each NAME is a rig platform; FILL is the thrusters' fill (0.1 gives some 33 km/s, 0.2 some 75). Defaults: 8 rocket
turrets on the bow and 2 a side (big rocks only), 12 gun turrets and 3 a side (medium and small), 4 collectors on the
bow and 2 a side, hull 90 long. Given free: the hull, the turrets, endless rockets, magazines, power and fluid.
    python3.12 keystone/bench/aqship_rig.py table OUT.json     the table of a record"""
import collections, json, os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
B = os.path.join(ROOT, "keystone", "bench")
G = os.path.join(ROOT, ".game", "aqship")
TECH = ("planet-discovery-aquilo rocket-turret advanced-asteroid-processing asteroid-reprocessing explosives rocketry "
        "physical-projectile-damage-5 stronger-explosives-6 bulk-inserter").split()

def fk(*a):
    r = subprocess.run([sys.executable, "-m", "fk", *a], cwd=ROOT, capture_output=True, text=True,
                       env=dict(os.environ, FK_HINDSIGHT="off"))
    if r.returncode:
        raise SystemExit("fk %s: %s %s" % (a[:4], r.stdout[-800:], r.stderr[-400:]))
    return r.stdout.strip()

def lua(name, *w):
    return fk("game", "--sim", "--folder", G, "--file", os.path.join(B, "aqship_%s.lua" % name), *w)

def fly(out, minutes, ships):
    print(lua("tech", *TECH))
    fk("sim", "run", "1s", "--folder", G)
    for spec in ships:
        name, rest = spec.split("=", 1)
        fill, *more = rest.split(",")
        kv = dict(cfl=2, rocket=8, frocket=2, gun=12, fgun=3, rm="big", len=90)
        kv.update(dict(m.split("=") for m in more))
        print(lua("rig", "name=" + name, "fuel=" + fill, *["%s=%s" % i for i in kv.items()]))
    rows = []
    for _ in range(int(float(minutes) * 6)):
        fk("sim", "run", "10s", "--folder", G)
        rows.append(json.loads(lua("count").splitlines()[-1]))
        json.dump(rows, open(out, "w"))

def table(path):
    rows = json.load(open(path))
    for n in sorted(rows[0]):
        ser = [r[n] for r in rows if n in r]
        print(n, "(lost)" if len(ser) < len(rows) else "", "pieces", ser[0]["n"], "->", ser[-1]["n"], ser[-1].get("by"))
        legs = collections.OrderedDict()
        for a, b in zip(ser, ser[1:]):
            g = legs.setdefault(b.get("way") or "in port", [0, 0, 0, 0, collections.Counter(), 0, collections.Counter()])
            g[0] += 1 / 6
            g[1] += b["mag"] - a["mag"]
            g[2] += b["rkt"] - a["rkt"]
            g[3] += b["v"] / 6
            for k, v in b["kills"].items():
                g[4][k.split("-")[0]] += v - a["kills"].get(k, 0)
            g[5] += a["n"] - b["n"]
        for k, g in legs.items():
            m = g[0]
            print("   %-24s %5.1f min %4.0f km/s  magazines %4.0f rockets %4.0f a min  rocks %s  pieces lost %d" % (
                k, m, g[3] / m, g[1] / m, g[2] / m, {a: round(b / m) for a, b in g[4].items()}, g[5]))
        peak = lambda key: max([(ser[i][key] - ser[i - 12][key]) / 2 for i in range(12, len(ser))] or [0])
        print("   most in 2 minutes: magazines %.0f rockets %.0f a min" % (peak("mag"), peak("rkt")))

if __name__ == "__main__":
    if sys.argv[1] == "table":
        table(sys.argv[2])
    else:
        fly(sys.argv[1], sys.argv[2], sys.argv[3:])
