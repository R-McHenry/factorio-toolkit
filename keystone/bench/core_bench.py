"""The joined core in the planner's game: python3.12 keystone/bench/core_bench.py FOLDER setup STEP | run TAG MINUTES [TAKE] |
cut | back | stop   (FOLDER under .game/; setup after core_make.py STEP; readings go to .game/FOLDER/read.jsonl)"""
import os, subprocess, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "keystone", "bench"))
import core_gen as G
B = os.path.join(".game", sys.argv[1]); H = "keystone/bench"; cmd = sys.argv[2]
ENV = {**os.environ, "FK_HINDSIGHT": "off", "FK_CHECKPOINT_HOURS": "0"}
def fk(*a, ok=True):
    r = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if ok and r.returncode: sys.exit(f"fk {' '.join(a)[:300]}\n{r.stdout[-1500:]}{r.stderr[-1500:]}")
    return r.stdout
def lua(f, *a): return fk("game", "--file", f"{H}/{f}", *map(str, a), "--sim", "--folder", B)
state = os.path.join(B, "state.json")
def points(step):
    taps, links = G.layout(step)
    count, on, used = [], [], {}
    for n, item, a, ae, b, be in links:
        lane = n.split("_")[0]
        if lane == "gas": continue
        if n.endswith("_t"):
            count.append((n, a)); on.append((n + ".end", b))
        elif "_end" in n:
            on.append((n + ".end", b))
    # the head of each lane place: the first link that starts it
    for n, item, a, ae, b, be in links:
        lane = n.split("_")[0]
        if ae == "n" and a[1] == G.HEAD and lane not in G.MADE: count.append((f"{lane}.head{G.LANES[lane][1].index(a[0])}", a))
    for lane, out in G.MADE.items():
        px, py = G.port_cell(out)
        if any(n.split("_")[0] == lane for n, *_ in links): count.append((f"{lane}.head0", (px - 1, py)))
    for n, item, a, ae, b, be in links:
        if "_end" in n: count.append((f"{n.split('_')[0]}.south{n.split('_end')[1]}", (b[0], b[1] - 3)))
    return links, count, on
if cmd == "setup":
    step = int(sys.argv[3])
    if not os.path.exists(os.path.join(B, "planner")): fk("sim", "start", "--kickoff", "--folder", B)
    fk("sim", "stop", "--folder", B, ok=False); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
    print(lua("core_setup.lua").strip()[-200:])
    for line in open(os.path.join(".game", "k1", f"core-{step}.paste")):
        f, x, y = line.split()
        o = fk("paste", f, f"@{x},{y}", "--sim", "--folder", B)
        print(os.path.basename(f), x, y, "|", " ".join(o.split("\n")[-4:])[:220])
    links, count, on = points(step)
    words = []
    fed = {n.split("_")[0] for n, *_ in links}
    for lane, (item, xs, rate) in G.LANES.items():
        if lane in fed and lane not in G.MADE:
            k = 43 if rate == 21.5 else 16 if rate == 8 else 60
            words += [f"head:{item}:{x}:{k}" for x in xs]
    if step >= 1: words += ["pipe:water:177:213", "pipe:crude-oil:177:215"]
    if step >= 2: words += ["pipe:water:177:134", "ports:178:105"]
    if step == 1: words += ["drain:72"]     # nobody takes red yet: the bench does
    if step >= 3: words += ["drain:241", "drain:274"]
    words += [f"count:{n}:{x}:{y}" for n, (x, y) in count]
    print(lua("core_feed.lua", *words).strip()[-600:])
    json.dump({"step": step, "on": [f"on:{n}:{x}:{y}" for n, (x, y) in on]}, open(state, "w"))
elif cmd == "run":
    tag, minutes, take = sys.argv[3], int(sys.argv[4]), (sys.argv[5] if len(sys.argv) > 5 else "none")
    st = json.load(open(state))
    for i in range(minutes):
        fk("sim", "run", "1m", "--folder", B)
        r = json.loads(lua("core_stat.lua", take, *st["on"]).strip().split("\n")[-1])
        r["tag"] = tag
        open(os.path.join(B, "read.jsonl"), "a").write(json.dumps(r) + "\n")
    print("read", tag, minutes, "tick", r["tick"])
elif cmd in ("cut", "back"):
    x, y = G.port_cell("plastic.coal")
    print(lua("core_cut.lua", cmd, x - 1, y).strip())
elif cmd == "stop":
    fk("sim", "stop", "--folder", B, ok=False); print("stopped")
