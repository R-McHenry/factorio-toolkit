"""Western copper laid on the running base, the eastern still at work, nothing free: python3.12 keystone/bench/copper_both_bench.py
    setup | paste | run MINUTES | stop
setup: the kickoff map, no enemies or pollution, whole2.fkp and fifteen coal; paste: copper-west-site.fkp over it. A minute's
reading prints science, power, plates of copper made a minute in the east and west, and what lies on the copper heads."""
import os, sys, json, runpy, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = os.path.join(".game", "cuboth"); H = "keystone/bench"; cmd = sys.argv[1]
ENV = {**os.environ, "FK_HINDSIGHT": "off", "FK_CHECKPOINT_HOURS": "0"}
def fk(*a, ok=True):
    r = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if ok and r.returncode: sys.exit(f"fk {' '.join(a)[:300]}\n{r.stdout[-2500:]}{r.stderr[-1500:]}")
    return r.stdout
def lua(f, *a):
    o = fk("game", "--file", f"{H}/{f}", *map(str, a), "--sim", "--folder", B)
    if "Cannot execute command" in o or "Error" in o[:200]: sys.exit(o[:1500])
    return o.strip()
def paste(name): print("\n".join(fk("paste", f".game/mod/{name}.fkp", "@0,0", "--sim", "--folder", B, ok=False).strip().split("\n")[-6:])[:1500])
if cmd == "setup":
    fk("sim", "start", "--kickoff", "--folder", B, ok=False); fk("sim", "load", "start", "--folder", B)
    print(lua("whole_setup.lua")[-300:]); print(lua("copper_west_setup.lua")); print(lua("nuclear_land_setup.lua"))
    paste("whole2"); print(lua("nuclear_land_coal.lua"))
elif cmd == "paste": paste("copper-west-site")
elif cmd == "run":
    p = os.path.join(B, "read.jsonl"); last = json.loads(open(p).read().split("\n")[-2]) if os.path.exists(p) else None
    for i in range(int(sys.argv[2])):
        fk("sim", "run", "1m", "--folder", B)
        a = json.loads(lua("whole_stat.lua").split("\n")[-1]); r = json.loads(lua("copper_both_stat.lua").split("\n")[-1])
        r.update(units=a["units"], MW=a["MW"], made=a["made"]); open(p, "a").write(json.dumps(r) + "\n")
        d = {k: round((r[k] - last[k]) / (r["tick"] - last["tick"]) * 3600) for k in ("east", "west")} if last else {}
        print(f"min {r['tick']/3600:5.0f} units {r['units']:5.1f} MW {r['MW']:6.1f} satisfied {r['sat']:.2f} copper a minute {d} heads {r['heads']}", flush=True); last = r
elif cmd == "stop": fk("sim", "stop", "--folder", B, ok=False); print("stopped")
