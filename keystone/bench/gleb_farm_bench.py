"""The farm on the real ground, feeding one chain segment: gleb_farm_bench.py setup|run HOURS|stop   (game .game/glb)
Compile first: gleb_farm_make.py, gleb_farm_clear.py, gleb_make.py chain 1.
Given free: the chain's power and water, its packs taken, recipes, inserter capacity, damage and speed 1..4, rounds in
the turrets, one egg, 2,000 spoilage in each store, thirty seeds a tower; the landfill and the clearing done by script."""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/glb"; H = "keystone/bench"
ENV = {**os.environ, "FK_HINDSIGHT": "off"}
def fk(*a):
    p = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if p.returncode > 1: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def lua(path, *a):
    o = fk("game", "--file", path, *[str(v) for v in a], "--sim", "--folder", B).strip()
    if "Cannot execute" in o: sys.exit(o[:800])
    return o
def land():
    for q in ("-5 -5 5", "5 -5 5", "-5 5 5", "5 5 5", "0 -10 5", "0 10 5"): lua(f"{H}/gleb_land.lua", *q.split())
def paste(f, at): return fk("paste", os.path.abspath(f), at, "on", "gleba", "--sim", "--folder", B).strip().split("\n")[-1]
step = sys.argv[1]
if step == "setup":
    land()
    print(lua(f"{H}/gleb_farm_setup.lua")); print(lua(".game/mod/gleb-farm-clear.lua"))
    print(paste(".game/mod/gleb-farm.fkp", "@0,0")); print(paste(".game/mod/gleb-chain-1.fkp", "@8,-12"))
    print(lua(f"{H}/gleb_farm_feed.lua")); print(lua(f"{H}/gleb_egg.lua", "8,-12"))
elif step == "run":
    for k in range(int(float(sys.argv[2]) * 6)):
        fk("sim", "run", "10m", "--folder", B); print(lua(f"{H}/gleb_farm_stat.lua"), flush=True)
elif step == "stop": print(fk("sim", "stop", "--folder", B))
