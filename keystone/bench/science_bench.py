"""The science block on bare ground, in a game of its own: science_bench.py N FOLDER PLAN...
PLAN steps, in order:  run:MIN[:LABEL]  (run and report that window)   set:ITEM:full|RATE (RATE a second)   grow:N   stamp:LABEL   drain:ROW:all|none|ITEM"""
import os, subprocess, sys, re
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
n, B = int(sys.argv[1]), ".game/" + sys.argv[2]
def fk(*a):
    p = subprocess.run(["python3.12", "-m", "fk", *a], capture_output=True, text=True)
    if p.returncode: sys.exit(f"fk {a}: {p.stdout[-600:]} {p.stderr[-600:]}")
    return p.stdout
def lua(name, *a): return fk("game", "--file", f"keystone/bench/{name}.lua", "40,40", *a, "--sim", "--folder", B)
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
def wires(): return set(l for l in fk("game", "--file", "keystone/bench/science_wires.lua", "40,40", "120", "36", "--sim", "--folder", B).split("\n") if "-" in l)
def paste(k):
    old = wires()
    out = fk("paste", f".game/mod/science-{k}.fkp", "@40,40", "--sim", "--folder", B).strip().splitlines()
    print("; ".join(l[:160] for l in out[-2:])); print(f"block's own pole wires before {len(old)}, of them cut {len(old - wires())}")
def stat(k):
    out = {l[0]: l[2:] for l in lua("science_stat", str(k)).splitlines() if len(l) > 2}
    w = out["T"].split(); out["T"] = {w[i]: int(w[i + 1]) for i in range(0, len(w), 2)}
    out["G"] = dict(zip(out.get("G", "").split()[::2], map(int, out.get("G", "").split()[1::2])))
    return out
if not os.path.exists(B + "/planner"): fk("sim", "start", "--kickoff", "--folder", B)
fk("sim", "stop", "--folder", B); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
try:
    big = max([n] + [int(s.split(":")[1]) for s in sys.argv[3:] if s.startswith("grow:")])
    lua("ground", f"{7 + 28 * big},38"); paste(n); print(lua("science_feed").strip())
    rates, stamps = {}, {}
    for step in sys.argv[3:]:
        kind, *a = step.split(":")
        if kind == "set":
            item, mode = a
            if mode == "full": rates.pop(item, None); lua("science_mode", item, "full")
            else: rates[item] = float(mode); lua("science_mode", item, "0")
        elif kind == "drain": print(lua("science_drain", a[0], a[1]).strip())
        elif kind == "grow": n = int(a[0]); paste(f"{n}-grown")
        elif kind == "stamp":
            now = set(l for l in fk("game", "--file", "keystone/bench/stamp.lua", "40,40", str(7 + 28 * big), "36", "--sim", "--folder", B).splitlines() if l.strip())
            if stamps: old = stamps[max(stamps, key=lambda k: stamps[k][0])][1]; print(f"STAMP {a[0]}: of {len(old)} standing, gone or changed {len(old - now)}; now {len(now)}")
            else: print(f"STAMP {a[0]}: {len(now)} standing")
            stamps[a[0]] = (len(stamps), now)
        else:
            sec, label = round(float(a[0]) * 60), a[1] if len(a) > 1 else ""
            a0 = stat(n); left = sec; owed = {}
            while left > 0:
                step_s = min(left, 10 if rates else 240)
                for item, r in rates.items():
                    owed[item] = owed.get(item, 0) + r * step_s; k = int(owed[item]); owed[item] -= k
                    if k: lua("science_mode", item, str(k))
                run(step_s); left -= step_s
            a1 = stat(n)
            if label:
                m = (a1["T"]["tick"] - a0["T"]["tick"]) / 3600
                d = {k: a1["T"][k] - a0["T"][k] for k in a1["T"] if k != "tick"}
                print(f"== {label}: {m:.2f} min, n={n}")
                print("  packs/min red {:.1f} green {:.1f} blue {:.1f}".format(*(d[k] / m for k in ("automation", "logistic", "chemical"))))
                print("  draw/s " + " ".join(f"{k} {d[k] / m / 60:.2f}" for k in list(d)[3:]))
                print("  by segment/min " + " ".join(f"{k} {(v - a0['G'].get(k, 0)) / m:.0f}" for k, v in sorted(a1["G"].items())))
                print("  now " + a1["S"]); print("  lanes " + a1["L"]); print("  power " + a1.get("P", "?"))
        sys.stdout.flush()
finally:
    fk("sim", "stop", "--folder", B)
