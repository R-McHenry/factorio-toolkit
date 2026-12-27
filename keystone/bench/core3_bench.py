"""The growth of the core into one that launches, in a game of its own (core_bench.py's feeding: free supplies at the heads):
    python3.12 keystone/bench/core3_bench.py FOLDER setup CORE | grow GROWN STAGE CORE | run TAG MINUTES | real | rest | report | stop
setup pastes the standing core and feeds it; grow pastes the grown layout over it running and checks that nothing standing changed;
real holds copper to 2,650 and steel to 330 a minute. Readings go to .game/FOLDER/read.jsonl. Works' iron ore and the yard's cargo
are put into their chests by hand (core3_stat.lua)."""
import os, subprocess, sys, json, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
sys.path[:0] = [ROOT, os.path.join(ROOT, "keystone", "bench")]
import core_gen as G
B = os.path.join(".game", sys.argv[1]); H = "keystone/bench"; cmd = sys.argv[2]
ENV = {**os.environ, "FK_HINDSIGHT": "off", "FK_CHECKPOINT_HOURS": "0"}
def fk(*a, ok=True):
    r = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if ok and r.returncode: sys.exit(f"fk {' '.join(a)[:300]}\n{r.stdout[-2500:]}{r.stderr[-1500:]}")
    return r.stdout
def lua(f, *a): return fk("game", "--file", f"{H}/{f}", *map(str, a), "--sim", "--folder", B)

def counters():
    """label -> the cell of the belt counted: each lane at its head, each tap's taken belt, each lane past its last tap"""
    c = {}
    for g, (item, x, lanes, how, y, rate) in G.GROUPS.items():
        if g == "gc": lanes = 1
        for k in range(lanes):
            c[f"{g}.head{k}"] = (x + k, y + 21) if how == "join" else (x + k, y)
        for _, user, ty, _ in sorted((t for t in G.TAPS if t[0] == g), key=lambda t: t[2]): c[f"take.{g}_{user}"] = (x + 4, ty + 4)
    return c

def feeds(lay):
    words = []
    for g, (item, x, lanes, how, y, rate) in G.GROUPS.items():
        if how != "head": continue
        k = 43 if g == "fe" else 16 if g == "st" else 60
        words += [f"north:{item}:{x + i}:{y}:{k}" for i in range(lanes)]
    words += [f"pipe:{fluid}:{x}:{y - 1 if side == 'n' else y + 1}" for _, fluid, (x, y), side, _ in G.PIPES]
    return words

STAMP = ["-70,-260", "500", "684"]
def stamp(): return set(l for l in lua("stamp.lua", *STAMP).splitlines() if l.strip())

if cmd == "setup":
    lay = sys.argv[3]
    if not os.path.exists(os.path.join(B, "planner")): fk("sim", "start", "--kickoff", "--folder", B)
    fk("sim", "stop", "--folder", B, ok=False); fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
    print(lua("core_setup.lua").strip()[-200:])
    o = fk("paste", lay, "@0,0", "--sim", "--folder", B); print("\n".join(o.strip().split("\n")[-6:])[:900])
    words = feeds(lay) + ["study:rocket-silo"] + [f"port:{x}:{y}" for x, y in G.PORTS] + [f"count:{n}:{x}:{y}" for n, (x, y) in counters().items()]
    print(lua("core_feed.lua", *words).strip()[-1200:])
elif cmd == "grow":
    old = stamp(); had = counters()
    # what the grown layout no longer has where the core had it (the router laid it otherwise) is taken up first, as robots
    # would at a deconstruction: a paste builds nothing on a cell that is taken
    from fk.api import read_layout
    def at(l, e): return (e.name, l.xy(e), l.dir(e) or 0)
    a, b = read_layout(sys.argv[5]), read_layout(sys.argv[3])
    keep = {at(b, e) for e in b.entities.values()}
    took = [at(a, e) for e in a.entities.values() if at(a, e) not in keep and not e.name.endswith("pole")]
    # ... and the belts that stay in place but are another line's now (route's other-goods warning): what lies on them would stop it
    line = {at(b, e): e.owner for e in b.entities.values() if e.owner.startswith("~") and "belt" in e.name}
    swept = [at(a, e) for e in a.entities.values() if e.owner.startswith("~") and line.get(at(a, e), e.owner) != e.owner]
    print("belts of another line now", len(swept)); took += swept
    print("standing pieces taken up", len(took))
    for i in range(0, len(took), 40): lua("core3_ctl.lua", "take", *[f"{n}@{x},{y}" for n, (x, y), d in took[i:i + 40]])
    o = fk("paste", sys.argv[3], "@0,0", "--sim", "--folder", B, ok=False); print("\n".join(o.strip().split("\n")[-10:])[:1800])
    now = stamp()
    # the bench's own things (west of x 0) are no part of the core: the clock's and counters' combinators
    gone = old - now
    print(f"stood {len(old)}, gone or changed {len(gone)}, now {len(now)} (+{len(now - old)})", sorted(gone)[:10])
    G.use3(sys.argv[4])
    new = {n: c for n, c in counters().items() if n not in had}
    print(lua("core_count.lua", *[f"{n}:{x}:{y}" for n, (x, y) in new.items()]).strip()[-800:])
    print(lua("core3_ctl.lua", "platform").strip())
elif cmd == "run":
    tag, minutes = sys.argv[3], int(sys.argv[4])
    for i in range(minutes):
        fk("sim", "run", "1m", "--folder", B)
        r = json.loads(lua("core3_stat.lua").strip().split("\n")[-1]); r["tag"] = tag
        open(os.path.join(B, "read.jsonl"), "a").write(json.dumps(r) + "\n")
    print("read", tag, minutes, "tick", r["tick"], "units", round(r["units"], 1), "launched", r["launched"], "parts", r["made"]["rocket-part"], "PU", r["made"]["processing-unit"], "MW", round(r["MW"], 1), flush=True)
elif cmd == "real":
    for g, k in (("cu", 44), ("st", 11)):
        item, x, lanes, how, y, rate = G.GROUPS[g]
        for i in range(lanes): print(lua("core3_ctl.lua", "head", x + i, y, k).strip())
elif cmd == "rest":
    print(lua("core3_ctl.lua", "rest").strip())
elif cmd == "stop":
    fk("sim", "stop", "--folder", B, ok=False); print("stopped")
