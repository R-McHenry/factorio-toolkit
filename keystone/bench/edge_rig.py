"""Bare rigs from Aquilo to the solar system edge, fed for nothing (game .game/edge, started first):
    python3.12 keystone/bench/edge_rig.py OUT.json GAME_MINUTES NAME=rail=5,fuel=0.15,... ...
    python3.12 keystone/bench/edge_rig.py table OUT.json
Given free: the hull, every turret, endless rounds, rockets, magazines, fluid and power. Studies: railgun and what
stands before the edge, bullet damage 5, explosives 6, no railgun damage."""
import collections, json, os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
B = os.path.join(ROOT, "keystone", "bench")
G = os.path.join(ROOT, ".game", "edge")
TECH = ("stellar-discovery-solar-system-edge rocket-turret physical-projectile-damage-5 stronger-explosives-6 "
        "bulk-inserter advanced-asteroid-processing asteroid-reprocessing").split()


def fk(*a):
    r = subprocess.run([sys.executable, "-m", "fk", *a], cwd=ROOT, capture_output=True, text=True,
                       env=dict(os.environ, FK_HINDSIGHT="off"))
    if r.returncode:
        raise SystemExit("fk %s: %s %s" % (a[:4], r.stdout[-800:], r.stderr[-400:]))
    return r.stdout.strip()


def lua(name, *w):
    return fk("game", "--sim", "--folder", G, "--file", os.path.join(B, "edge_%s.lua" % name), *w)


def fly(out, minutes, ships):
    print(lua("tech", *TECH))
    fk("sim", "run", "1s", "--folder", G)
    names = []
    for spec in ships:
        name, rest = spec.split("=", 1)
        names.append(name)
        print(lua("rig", "name=" + name, *rest.split(",")))
    rows = []
    for _ in range(int(float(minutes) * 2)):
        fk("sim", "run", "30s", "--folder", G)
        rows.append(json.loads(lua("count").splitlines()[-1]))
        json.dump(rows, open(out, "w"))
        if all(rows[-1].get(n, {}).get("at") == "solar-system-edge" or n not in rows[-1] for n in names):
            break
    table(out)
    for n in names:                                   # when each rig's railguns went
        print(n, "railguns", " ".join("%.2f:%d" % (r[n]["d"], len(r[n]["rg"])) for r in rows[::4] if n in r))


def table(path):
    rows = json.load(open(path))
    names = sorted(k for k in rows[0] if k != "tick")
    print("rig      min  km/s arrived  rounds rockets mags  pieces  tiles  hub   kills huge/big/medium/small   catch m/c/o")
    for n in names:
        ser = [(r["tick"], r[n]) for r in rows if n in r]
        end = next((i for i, (t, o) in enumerate(ser) if o.get("at") == "solar-system-edge"), None)
        cut = ser[:end + 1] if end is not None else ser
        (t0, a), (t1, z) = cut[0], cut[-1]
        k = collections.Counter()
        for name, v in z["kills"].items():
            k[name.split("-")[0]] += v
        c = collections.Counter()
        for _, o in cut:
            c.update(o["c"] or {})
        vs = [o["v"] for _, o in cut if o["d"] >= 0]
        lost = "" if len(ser) == len(rows) else " (LOST at d=%.2f)" % max(o["d"] for _, o in ser)
        print("%-7s %4.0f %5.0f %7s %7d %7d %5d %4d->%-4d %4d->%-4d %4d   %d/%d/%d/%d   %d/%d/%d%s" % (
            n, (t1 - t0) / 3600, sum(vs) / max(1, len(vs)), "yes" if end is not None else "no d=%.2f" % z["d"], z["rail"], z["rkt"],
            z["mag"], a["n"], z["n"], a["tiles"], z["tiles"], z["hub"], k["huge"], k["big"], k["medium"], k["small"],
            c["metallic"], c["carbonic"], c["oxide"], lost))


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table(sys.argv[2])
    else:
        fly(sys.argv[1], sys.argv[2], sys.argv[3:])
