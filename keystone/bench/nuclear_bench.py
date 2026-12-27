"""The reactor block on bare ground: nuclear_bench.py FOLDER (under .game/) setup | run SECONDS [NAME] | lua WORDS... | watch MINUTES | stop
The block stands at 40,40 (a second cluster at 88,40)."""
import os, subprocess, sys, re
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/" + sys.argv[1]
AT = "40,40"
def fk(*a):
    p = subprocess.run(["python3.12", "-m", "fk", *a], capture_output=True, text=True)
    if p.returncode: sys.exit(f"fk {a}: {p.stdout[-1500:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a): return fk("game", "--file", f"keystone/bench/{name}.lua", *[str(v) for v in a], "--sim", "--folder", B).strip()
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
def stat(name="R"): return lua("nuclear_stat", name, AT)
def parse(s): return dict(t.split("=", 1) for t in s.split()[1:] if "=" in t)
def window(a, b, label):
    A, Bb = parse(a), parse(b); dt = (int(Bb["t"]) - int(A["t"])) / 60
    if dt <= 0: return
    mw = (float(Bb["J"]) - float(A["J"])) / dt / 1e6
    ch = (int(Bb["cells"]) - int(A["cells"])) * 3600 / dt
    w = (float(Bb["water"]) - float(A["water"])) / dt
    print(f"{label:28s} {int(Bb['t'])/60:7.0f}s MW={mw:6.1f} cells/h={ch:5.1f} water/s={w:5.1f} hot={Bb['hot']} held={Bb['held']} ex={Bb['ex']}", flush=True)
step = sys.argv[2]
if step == "setup":
    if not os.path.exists(B + "/planner"): fk("sim", "start", "--kickoff", "--folder", B)
    fk("sim", "stop", "--folder", B); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
    lua("mine_peace"); lua("ground", AT, 130, 93)
    print(fk("paste", ".game/mod/nuclear-1.fkp", "@" + AT, "--sim", "--folder", B)[-600:])
    print(lua("nuclear_feed", AT, "feed"))
elif step == "watch":           # watch LABEL MINUTES [STEP seconds]
    label, mins = sys.argv[3], float(sys.argv[4]); sec = int(sys.argv[5]) if len(sys.argv) > 5 else 60
    a = stat()
    for i in range(int(mins * 60 / sec)):
        run(sec); b = stat(); window(a, b, label); a = b
elif step == "stat": print(stat())
elif step == "lua": print(lua(sys.argv[3], *sys.argv[4:]))
elif step == "run": run(int(sys.argv[3]))
elif step == "stop": fk("sim", "stop", "--folder", B)
