"""The sulfur block on bare ground in a game of its own: sulfur_bench.py FOLDER   (Sulfur1, then Sulfur3 pasted over it running)"""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/" + sys.argv[1]
def fk(*a):
    p = subprocess.run(["python3.12", "-m", "fk", *a], capture_output=True, text=True)
    if p.returncode: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a): return fk("game", "--file", f"keystone/bench/{name}.lua", "40,40", *a, "--sim", "--folder", B)
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
W = 5
def stat():
    a, b = lua("sulfur", "count", str(W)).strip().split("\n")[:2]
    w = a.split(); return {w[i]: int(w[i + 1]) for i in range(0, len(w), 2)}, b
def window(label, minutes, draw=None):
    a, _ = stat(); left = minutes * 60
    while left > 0:
        step = 10 if draw else min(left, 240)
        run(step); left -= step
        if draw: lua("sulfur", "draw", str(draw // 6))
    b, st = stat(); m = (b["tick"] - a["tick"]) / 3600
    print(f"{label}: {m:.2f} min  sulfur/min {(b['made']-a['made'])/m:.1f}  gas/s {(b['gas']-a['gas'])/m/60:.1f}  water/s {(b['water']-a['water'])/m/60:.1f}  kW {b['kW']}  on belt {b['onbelt']}  plants {st}", flush=True)
def stamp(): return set(l for l in fk("game", "--file", "keystone/bench/stamp.lua", "40,40", "26", "17", "--sim", "--folder", B).splitlines() if l.strip())
def paste(n): print(f"paste {n}: " + fk("paste", f".game/mod/sulfur-{n}.fkp", "@40,40", "--sim", "--folder", B).strip().splitlines()[-1][:160])
if not os.path.exists(B + "/planner"): fk("sim", "start", "--kickoff", "--folder", B)
fk("sim", "stop", "--folder", B); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
try:
    lua("ground", "27,17"); paste(1); lua("sulfur", "feed")
    for n, w in ((1, 5), (3, 11), (7, 23)):
        W = w
        if n > 1:
            old = stamp(); paste(n); now = stamp()
            print(f"grow to {n} running: stood {len(old)}, gone or changed {len(old - now)}, now {len(now)}")
        run(60); window(f"n={n} steady", 7)
        if n < 7:
            window(f"n={n} drawn at 150/min, filling", 3, draw=150); window(f"n={n} drawn at 150/min, then", 7, draw=150)
            lua("sulfur", "shut"); window(f"n={n} output full (first 2 of 10)", 2); window(f"n={n} output full (last 8)", 8)
            lua("sulfur", "open"); window(f"n={n} back, first minute", 1); window(f"n={n} back, next 5", 5)
finally:
    fk("sim", "stop", "--folder", B)
