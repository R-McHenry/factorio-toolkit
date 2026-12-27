"""The second eastern iron laid on the running base, nothing free: python3.12 keystone/bench/iron_east2_bench.py
    setup | run MINUTES | paste [first] | count | stop      (own game folder .game/fe2)
setup: the kickoff map, no enemies or pollution, whole2.fkp and fifteen coal; paste: iron-east2-site[-first].fkp over it;
count: counters on the new belts (after paste). A minute's reading (.game/fe2/read.jsonl): science units, MW, belt pulse
counters, plates and steel the furnaces of both eastern iron districts have made, drills and furnaces by status, lanes."""
import os, sys, json, subprocess, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = os.path.join(".game", "fe2"); H = "keystone/bench"; cmd = sys.argv[1]
ENV = {**os.environ, "FK_HINDSIGHT": "off", "FK_CHECKPOINT_HOURS": "0"}
def fk(*a, ok=True):
    r = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if ok and r.returncode: sys.exit(f"fk {' '.join(a)[:300]}\n{r.stdout[-2500:]}{r.stderr[-1500:]}")
    return r.stdout
def lua(f, *a):
    o = fk("game", "--file", f"{H}/{f}", *map(str, a), "--sim", "--folder", B)
    if "Cannot execute command" in o or "Error" in o[:200]: sys.exit(o[:1500])
    return o.strip()
def paste(name): print("\n".join(fk("paste", f".game/mod/{name}.fkp", "@0,0", "--sim", "--folder", B, ok=False).strip().split("\n")[-8:])[:1500])
def counts(*c): return [f"count:{n}:{x}:{y}" for n, x, y in c]
if cmd == "setup":
    fk("sim", "start", "--kickoff", "--folder", B, ok=False); fk("sim", "load", "start", "--folder", B)
    print(lua("whole_setup.lua")[-300:])
    paste("whole2")
    print(lua("whole_feed.lua", *counts(("steel_head", 90, -250), ("fe72", 72, -250), ("fe73", 73, -250), ("fe74", 74, -250),
                                       ("fe75", 75, -250), ("coal_head", 114, -250)))[-300:])
elif cmd == "paste": paste("iron-east2-site" + ("-first" if sys.argv[2:] == ["first"] else ""))
elif cmd == "count":
    print(lua("iron_east2_setup.lua", *counts(("join", 82, -296), ("join_in", 80, -295), ("side", 440, -215),
                                             ("coal_in", 510, -237), ("coal_take", 135, -191), ("plates_out", 514, -236), ("steel_out", 512, -236))))
elif cmd == "run":
    for i in range(int(sys.argv[2])):
        t0 = time.time()
        fk("sim", "run", "1m", "--folder", B)
        a = json.loads(lua("whole_stat.lua").split("\n")[-1]); r = json.loads(lua("iron_east2_stat.lua").split("\n")[-1])
        r.update(units=a["units"], MW=a["MW"], made=a["made"], used=a["used"], count=a["count"], head=a["head"], wall=time.time() - t0)
        open(os.path.join(B, "read.jsonl"), "a").write(json.dumps(r) + "\n")
        print(f"tick {r['tick']} units {r['units']:.1f} MW {r['MW']:.1f} second {r['second']} first {r['first']} ghosts {r['ghosts']} wall {r['wall']:.0f}s", flush=True)
elif cmd == "stop": fk("sim", "stop", "--folder", B, ok=False); print("stopped")
