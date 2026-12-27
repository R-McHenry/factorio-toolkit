"""The uranium supply on a bench: uranium_bench.py FOLDER (under .game/) setup | watch LABEL MINUTES [STEP] | lua WORDS... | run S
The layout stands at 200,40."""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/" + sys.argv[1]; AT = "200,40"
def fk(*a):
    p = subprocess.run(["python3.12", "-m", "fk", *a], capture_output=True, text=True)
    if p.returncode: sys.exit(f"fk {a}: {p.stdout[-1500:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a): return fk("game", "--file", f"keystone/bench/{name}.lua", *[str(v) for v in a], "--sim", "--folder", B).strip()
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
def stat(): return lua("uranium_stat", AT)
def parse(s): return dict(t.split("=", 1) for t in s.split() if "=" in t)
step = sys.argv[2]
if step == "setup":
    if not os.path.exists(B + "/planner"): fk("sim", "start", "--kickoff", "--folder", B)
    fk("sim", "stop", "--folder", B); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
    lua("mine_peace"); print(lua("uranium_feed", AT, "ground"))
    print(fk("paste", ".game/mod/uranium.fkp", "@" + AT, "--sim", "--folder", B)[-500:])
    print(lua("uranium_feed", AT, "feed"))
elif step == "watch":
    label, mins = sys.argv[3], float(sys.argv[4]); sec = int(sys.argv[5]) if len(sys.argv) > 5 else 600
    a = parse(stat())
    for i in range(int(mins * 60 / sec)):
        run(sec); line = stat(); b = parse(line)
        h = (int(b["t"]) - int(a["t"])) / 216000
        r = lambda k: (float(b[k]) - float(a[k])) / h
        print(f"{label} t={int(b['t'])/3600:6.1f}min | per hour: ore={r('ore'):6.0f} U235={r('u235'):5.1f} U238={r('u238'):6.0f} cells={r('cells'):5.1f} acid={r('acid'):6.0f} | u238-stored={b['u238-stored']} u235-kept={b['u235-kept']} spent-kept={b['spent-kept']}", flush=True)
        a = b
elif step == "stat": print(stat())
elif step == "lua": print(lua(sys.argv[3], *sys.argv[4:]))
elif step == "run": run(int(sys.argv[3]))
elif step == "stop": fk("sim", "stop", "--folder", B)
