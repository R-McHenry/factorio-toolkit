"""The Aquilo blocks on flat ground there: python3.12 keystone/bench/aqui_bench.py cmd ...  (game .game/aqb)
  start | stop | lua NAME args | paste NAME X Y | run TIME"""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/aqb"; H = "keystone/bench"
ENV = {**os.environ, "FK_HINDSIGHT": "off"}
def fk(*a):
    p = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if p.returncode > 1: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a):
    o = fk("game", "--file", f"{H}/aqui_{name}.lua", *[str(v) for v in a], "--sim", "--folder", B).strip()
    if "Cannot execute" in o: sys.exit(o[:800])
    return o
def paste(n, x, y): return fk("paste", os.path.abspath(f".game/mod/aqui-{n}.fkp"), f"@{x},{y}", "on", "aquilo", "--sim", "--folder", B).strip().split("\n")[-3:]
def run(t): fk("sim", "run", t, "--folder", B)
if __name__ == "__main__":
    c, a = sys.argv[1], sys.argv[2:]
    if c == "start": print(fk("sim", "start", "--folder", B))
    elif c == "stop": print(fk("sim", "stop", "--folder", B))
    elif c == "lua": print(lua(*a))
    elif c == "paste": print(paste(*a))
    elif c == "run": run(a[0])
