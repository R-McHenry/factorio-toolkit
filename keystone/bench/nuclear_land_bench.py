"""The second power supply on the real ground, nothing free: python3.12 keystone/bench/nuclear_land_bench.py
    setup | paste | run MINUTES | load MW | stop
setup: the kickoff map, wide ground, no enemies or pollution (whole_setup.lua), whole2.fkp pasted, five coal in the pilot
boilers. paste: nuclear_site.fkp over the running base. Each game minute a reading goes to .game/nukeland/read.jsonl."""
import os, subprocess, sys, json, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = os.path.join(".game", "nukeland"); H = "keystone/bench"; cmd = sys.argv[1]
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
    o = fk("paste", os.path.abspath(f".game/mod/{name}.fkp"), "@0,0", "--sim", "--folder", B, ok=False)
    print("\n".join(o.strip().split("\n")[-20:])[:3000])
if cmd == "setup":
    fk("sim", "stop", "--folder", B, ok=False)
    fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
    print(lua("whole_setup.lua")[-300:]); print(lua("nuclear_land_setup.lua"))
    paste("whole2")
    print(lua("nuclear_land_coal.lua"))
    if os.path.exists(os.path.join(B, "read.jsonl")): os.remove(os.path.join(B, "read.jsonl"))
elif cmd == "paste": paste("nuclear_site")
elif cmd == "run":           # run MINUTES [LOAD]: with LOAD, that test load goes on once every exchanger is at 500
    for i in range(int(sys.argv[2])):
        t0 = time.time()
        fk("sim", "run", "1m", "--folder", B)
        a = json.loads(lua("whole_stat.lua").split("\n")[-1]); b = json.loads(lua("nuclear_land_stat.lua").split("\n")[-1])
        b.update(units=a["units"], MW=a["MW"], packs={k: a["made"][k] for k in ("automation-science-pack", "logistic-science-pack", "chemical-science-pack")},
                 acid_used=a["used"].get("sulfuric-acid"), coal_made=a["made"]["coal"])
        open(os.path.join(B, "read.jsonl"), "a").write(json.dumps(b) + "\n")
        if len(sys.argv) > 3 and not b["load_MW"] and b["ex"] and b["ex"][0] >= 500:
            print(lua("nuclear_land_load.lua", sys.argv[3]))
        print(f"min {b['tick']/3600:6.1f} wall {time.time()-t0:4.1f}s units {b['units']:5.1f} MW {b['MW']:6.1f} ore {b['ore']} u235 {b['u235']} cells {b['cells']} loop {b.get('loop')} belt {b['cells_belt']} burnt {b['burnt']} held {b['held']} hot {b['hot']} ex {b['ex']} load {b['load_MW']}", flush=True)
elif cmd == "load": print(lua("nuclear_land_load.lua", sys.argv[2]))
elif cmd == "stop":
    fk("sim", "stop", "--folder", B, ok=False); print("stopped")
