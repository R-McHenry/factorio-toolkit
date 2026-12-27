"""The whole base in one game, nothing free: python3.12 keystone/bench/whole_bench.py setup | run TAG MINUTES [EVERY] | cut | join | stop
   setup: a fresh game in .game/whole, the ground as it is, whole.fkp (whole_make.py) pasted at once and built at once.
   Readings, one a game minute, go to .game/whole/read.jsonl."""
import os, subprocess, sys, json, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
import core_gen as G
B = os.path.join(".game", "whole"); H = "keystone/bench"; cmd = sys.argv[1]
ENV = {**os.environ, "FK_HINDSIGHT": "off", "FK_CHECKPOINT_HOURS": "0"}
def fk(*a, ok=True):
    r = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if ok and r.returncode: sys.exit(f"fk {' '.join(a)[:300]}\n{r.stdout[-2500:]}{r.stderr[-1500:]}")
    return r.stdout
def lua_checked(o):
    if "Cannot execute command" in o or "Error" in o[:200]: sys.exit(o[:1500])
    return o
def lua(f, *a): return lua_checked(fk("game", "--file", f"{H}/{f}", *map(str, a), "--sim", "--folder", B))

def counters():
    """label -> the cell of the belt counted: each lane at its head, each tap's taken belt, each lane past its last tap"""
    c = {}
    for g, (item, x, lanes, how, y, rate) in G.GROUPS.items():
        for k in range(lanes):
            c[f"{g}.head{k}"] = (x + k, y + 21) if how == "join" else (x + k, y)
        mine = sorted((t for t in G.TAPS if t[0] == g), key=lambda t: t[2])
        for _, user, ty, _ in mine: c[f"take.{g}_{user}"] = (x + 4, ty + 4)
        for k in range(lanes): c[f"{g}.south{k}"] = (x + k, G.end_row(g) - 1)
    return c

if cmd == "setup":
    fk("sim", "stop", "--folder", B, ok=False)
    fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
    print(lua("whole_setup.lua").strip()[-300:])
    o = fk("paste", os.path.abspath(".game/mod/whole2.fkp"), "@0,0", "--sim", "--folder", B, ok=False)    # exits 1: dry drills are refused
    print("\n".join(o.strip().split("\n")[-14:])[:2500])
    words = [f"count:{n}:{x}:{y}" for n, (x, y) in counters().items()]
    print(lua("whole_feed.lua", *words).strip()[-800:])
    if os.path.exists(os.path.join(B, "read.jsonl")): os.remove(os.path.join(B, "read.jsonl"))
elif cmd == "run":
    tag, minutes = sys.argv[2], int(sys.argv[3]); step = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    for i in range(minutes // step):
        t0 = time.time()
        fk("sim", "run", f"{step}m", "--folder", B)
        r = json.loads(lua("whole_stat.lua").strip().split("\n")[-1]); r["tag"] = tag
        open(os.path.join(B, "read.jsonl"), "a").write(json.dumps(r) + "\n")
        print(tag, i + 1, "tick", r["tick"], "wall %.1f s" % (time.time() - t0), "units", round(r["units"], 1), "MW %.1f" % r["MW"], flush=True)
elif cmd in ("cut", "join"):     # the plant's coal at the field
    print(lua("power_stat.lua", cmd).strip())
elif cmd == "stop":
    fk("sim", "stop", "--folder", B, ok=False); print("stopped")
