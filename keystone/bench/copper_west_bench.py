"""The western copper over phase one, in its own game: python3.12 keystone/bench/copper_west_bench.py setup | run MINUTES | stop
setup: the kickoff map, no enemies or pollution (whole_setup.lua, copper_west_setup.lua), whole2.fkp pasted, then
copper-west-site.fkp over it at @0,0, then copper_west_feed.lua: the eastern copper's drills taken away, drains on the two
copper bus heads, one free source of power on the main grid. Each game minute a reading goes to .game/cuwest/read.jsonl."""
import os, subprocess, sys, json, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = os.path.join(".game", "cuwest"); H = "keystone/bench"; cmd = sys.argv[1]
ENV = {**os.environ, "FK_HINDSIGHT": "off", "FK_CHECKPOINT_HOURS": "0"}
def fk(*a, ok=True):
    r = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if ok and r.returncode: sys.exit(f"fk {' '.join(a)[:300]}\n{r.stdout[-2500:]}{r.stderr[-1500:]}")
    return r.stdout
def lua(f, *a):
    o = fk("game", "--file", f"{H}/{f}", *map(str, a), "--sim", "--folder", B)
    if "Cannot execute command" in o or "Error" in o[:200]: sys.exit(o[:1500])
    return o.strip()
def paste(name):
    t0 = time.time()
    o = fk("paste", os.path.abspath(f".game/mod/{name}.fkp"), "@0,0", "--sim", "--folder", B, ok=False)
    print(name, "wall %.0f s" % (time.time() - t0)); print("\n".join(o.strip().split("\n")[-12:])[:2000], flush=True)
if cmd == "setup":
    fk("sim", "load", "start", "--folder", B); time.sleep(3)
    print(lua("whole_setup.lua")[-300:]); print(lua("copper_west_setup.lua"))
    paste("whole2"); paste("copper-west-site")
    print(lua("copper_west_feed.lua"))
    if os.path.exists(os.path.join(B, "read.jsonl")): os.remove(os.path.join(B, "read.jsonl"))
elif cmd == "run":
    for i in range(int(sys.argv[2])):
        t0 = time.time()
        fk("sim", "run", "1m", "--folder", B)
        r = json.loads(lua("copper_west_stat.lua").split("\n")[-1])
        open(os.path.join(B, "read.jsonl"), "a").write(json.dumps(r) + "\n")
        print(f"min {r['tick']/3600:5.1f} wall {time.time()-t0:4.1f}s drain {r['drain']} plates {r['plates']:.0f} ore left {r['ore']}", flush=True)
elif cmd == "stop":
    fk("sim", "stop", "--folder", B, ok=False); print("stopped")
