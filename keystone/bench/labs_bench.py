"""The labs block on bare ground in a game of its own: labs_bench.py SEGMENTS FOLDER [GROW_SEGMENTS | fourth]"""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
n, B = int(sys.argv[1]), ".game/" + sys.argv[2]
only = sys.argv[3:] == ["fourth"]   # only the fourth kind added to a running block, in short windows
grow = int(sys.argv[3]) if len(sys.argv) > 3 and not only else 0
def fk(*a):
    p = subprocess.run(["python3.12", "-m", "fk", *a], capture_output=True, text=True)
    if p.returncode: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a): return fk("game", "--file", f"keystone/bench/{name}.lua", "40,40", *a, "--sim", "--folder", B)
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
def stat():
    out = {l[0]: l[2:] for l in lua("labs", "stat", str(n)).splitlines() if len(l) > 2}
    w = out["T"].split(); out["T"] = {w[i]: int(w[i + 1]) for i in range(0, len(w), 2)}
    return out
rates = {}   # kind: packs a second given in place of a full chest
def go(seconds):
    owed, left = {}, seconds
    while left > 0:
        step = 10 if rates else min(left, 240)
        for k, r in rates.items():
            owed[k] = owed.get(k, 0) + r * step; c = int(owed[k]); owed[k] -= c
            lua("labs", "lane", k, str(c))
        run(step); left -= step
def wait(seconds):   # outside a window: the research is set back so that it never finishes
    while seconds > 0:
        step = min(seconds, 300); go(step); seconds -= step; lua("labs", "reset")
def window(label, minutes):
    a = stat(); go(int(minutes * 60)); b = stat()
    m = (b["T"]["tick"] - a["T"]["tick"]) / 3600
    d = {k: (b["T"][k] - a["T"][k]) / 1000 / m for k in a["T"] if k not in ("tick", "progress")}
    print(f"== {label}: {m:.2f} min, {2 * n} labs; packs/min " + " ".join(f"{k} {v:.1f}" for k, v in d.items()) + f"; units/min {b['T']['progress'] / 1000 / m:.1f}; {b['P']}")
    print("   " + b["S"]); print("   " + b["R"], flush=True)
def wires(w): return lua("sulfur_wires", str(w), "9").split("\n")[0]
def stamp(w): return set(l for l in fk("game", "--file", "keystone/bench/stamp.lua", "40,40", str(w), "9", "--sim", "--folder", B).splitlines() if l.strip())
def paste(k): print(f"paste {k}: " + fk("paste", f".game/mod/labs-{k}.fkp", "@40,40", "--sim", "--folder", B).strip().splitlines()[-1][:160])
if not os.path.exists(B + "/planner"): fk("sim", "start", "--kickoff", "--folder", B)
fk("sim", "stop", "--folder", B); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
try:
    lua("ground", f"{6 * max(n, grow)},11"); paste(n); lua("labs", "feed"); print(wires(6 * n))
    print(lua("labs", "tech", "rocket-silo").strip()); wait(180)
    if only:
        lua("labs", "connect", "production"); print(lua("labs", "tech", "mining-productivity-3").strip())
        for i in range(6): window(f"four kinds, minutes {2 * i}-{2 * i + 2} after", 2)
        sys.exit()
    window("steady, three kinds", 7)
    # a lane holds 4 packs a tile: 6n + 8 tiles of them must drain before a shortage shows
    rates["red"] = n / 60; wait(2400); window("red at half (after 40 min)", 10); rates.clear(); lua("labs", "lane", "red", "full")
    window("red full again, first 2", 2); window("red full again, next 5", 5)
    rates["green"] = 0; window("green cut, first 10", 10); wait(900); window("green cut, min 25-30", 5); rates.clear(); lua("labs", "lane", "green", "full")
    window("green back, first 2", 2); window("green back, next 5", 5)
    old, ow = stamp(6 * n), wires(6 * n)
    lua("labs", "connect", "production"); print(lua("labs", "tech", "mining-productivity-3").strip()); wait(180)
    now = stamp(6 * n)
    print(f"fourth kind added running: stood {len(old)}, gone or changed {len(old - now)}, now {len(now)}; {ow} -> {wires(6 * n)}")
    window("four kinds", 7)
    if grow:
        old = stamp(6 * n); paste(grow); now = stamp(6 * grow)
        print(f"grow to {2 * grow} labs running: stood {len(old)}, gone or changed {len(old - now)}, now {len(now)}; {wires(6 * grow)}")
        n = grow; wait(180); window("grown", 5)
finally:
    fk("sim", "stop", "--folder", B)
