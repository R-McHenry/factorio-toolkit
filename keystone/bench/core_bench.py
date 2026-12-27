"""The core in a game of its own: python3.12 keystone/bench/core_bench.py FOLDER (under .game/)
   setup LAYOUT | run TAG MINUTES | cut | back | grow LAYOUT | stop.  Readings go to .game/FOLDER/read.jsonl."""
import os, subprocess, sys, json, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
import core_gen as G
B = os.path.join(".game", sys.argv[1]); H = "keystone/bench"; cmd = sys.argv[2]
ENV = {**os.environ, "FK_HINDSIGHT": "off", "FK_CHECKPOINT_HOURS": "0"}
def fk(*a, ok=True):
    r = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if ok and r.returncode: sys.exit(f"fk {' '.join(a)[:300]}\n{r.stdout[-2500:]}{r.stderr[-1500:]}")
    return r.stdout
def lua(f, *a): return fk("game", "--file", f"{H}/{f}", *map(str, a), "--sim", "--folder", B)
STUDY = os.environ.get("STUDY", "rocket-silo")

def counters(green=1):
    """label -> the cell of the belt counted: each lane at its head, each tap's taken belt, each lane past its last tap"""
    c = {}
    for g, (item, x, lanes, how, y, rate) in G.GROUPS.items():
        if g == "gc": lanes = green
        for k in range(lanes):
            c[f"{g}.head{k}"] = (x + k, y + 21) if how == "join" else (x + k, y)
        mine = sorted((t for t in G.TAPS if t[0] == g), key=lambda t: t[2])
        for _, user, ty, _ in mine: c[f"take.{g}_{user}"] = (x + 4, ty + 4)
        for k in range(lanes): c[f"{g}.south{k}"] = (x + k, G.end_row(g) - 1)
    return c

def state(): return os.path.join(B, "state.json")

if cmd == "setup":
    lay = sys.argv[3]
    if not os.path.exists(os.path.join(B, "planner")): fk("sim", "start", "--kickoff", "--folder", B)
    fk("sim", "stop", "--folder", B, ok=False); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
    print(lua("core_setup.lua").strip()[-200:])
    o = fk("paste", lay, "@0,0", "--sim", "--folder", B); print("\n".join(o.strip().split("\n")[-6:])[:900])
    words = []
    for g, (item, x, lanes, how, y, rate) in G.GROUPS.items():
        if how != "head": continue
        k = 43 if g == "fe" else 16 if g == "st" else 60
        heads = {l.split()[3]: l.split()[2] for l in open(lay) if l.startswith("e ")}
        if not heads.get(f"{x},{y}", "").startswith("fast-"): k = min(60, 2 * k)      # a yellow head takes half as fast
        words += [f"north:{item}:{x + i}:{y}:{k}" for i in range(lanes)]
    words += [f"pipe:{fluid}:{x}:{y - 1 if side == 'n' else y + 1}" for _, fluid, (x, y), side, _ in G.PIPES]
    words += [f"study:{STUDY}"] + [f"port:{x}:{y}" for x, y in G.PORTS]
    words += [f"count:{n}:{x}:{y}" for n, (x, y) in counters().items()]
    print(lua("core_feed.lua", *words).strip()[-1200:])
elif cmd == "run":
    tag, minutes = sys.argv[3], int(sys.argv[4])
    for i in range(minutes):
        fk("sim", "run", "1m", "--folder", B)
        r = json.loads(lua("core_stat.lua").strip().split("\n")[-1]); r["tag"] = tag
        open(os.path.join(B, "read.jsonl"), "a").write(json.dumps(r) + "\n")
    print("read", tag, minutes, "tick", r["tick"], "units", round(r["units"], 1), flush=True)
elif cmd in ("cut", "back"):
    x, y = next((x + 4, ty + 4) for g, u, ty, _ in G.TAPS for x in [G.GROUPS[g][1]] if (g, u) == ("co", "plastic"))
    print(lua("core_cut.lua", cmd, x, y).strip())
elif cmd == "grow":
    def stamp(): return set(l for l in fk("game", "--file", f"{H}/stamp.lua", f"{G.WEST - 2},{G.NORTH - 2}", str(G.EAST - G.WEST + 5), str(G.SOUTH - G.NORTH + 5), "--sim", "--folder", B).splitlines() if l.strip())
    old = stamp()
    o = fk("paste", sys.argv[3], "@0,0", "--sim", "--folder", B, ok=False); print("\n".join(o.strip().split("\n")[-8:])[:1500])
    now = stamp()
    gone = old - now
    print(f"stood {len(old)}, gone or changed {len(gone)}, now {len(now)} (+{len(now - old)})", sorted(gone)[:10])
    have = counters(); new = {n: c for n, c in counters(green=2).items() if n not in have}
    print(new)
    print(lua("core_count.lua", *[f"{n}:{x}:{y}" for n, (x, y) in new.items()]).strip()[-500:])
elif cmd == "stop":
    fk("sim", "stop", "--folder", B, ok=False); print("stopped")
