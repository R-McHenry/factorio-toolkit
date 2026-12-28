"""The eastern iron districts on their ground, changed over to the backstop while they run, in the game .game/bstop
(fk sim start and load start first). python3.12 keystone/bench/backstop_field.py BASE_DIR NEW_DIR  (the same twice: that drawing alone, no changeover)
BASE_DIR holds the layouts compiled from the drawing that stood (Steel<8>), NEW_DIR those grown from them (make with OLD)."""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
BASE, NEW = sys.argv[1], sys.argv[2]
G = ("--sim", "--folder", ".game/bstop")
def sh(*a, ok=True):
    r = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, stdin=subprocess.DEVNULL, env={**os.environ, "FK_HINDSIGHT": "off"})
    if ok and r.returncode: sys.exit(f"fk {' '.join(a)[:200]}\n{r.stdout[-1500:]}{r.stderr[-1500:]}")
    return r.stdout.strip()
def lua(f, *a): return sh("game", "--file", f"keystone/bench/{f}", *map(str, a), *G)
def run(t): sh("sim", "run", t, "--folder", ".game/bstop")
def say(*a): print(*a, flush=True)
def paste(path): say("\n".join(sh("paste", path, "@0,0", *G, ok=False).split("\n")[-6:])[:900])
def count(): return {l.split()[0]: {k: int(v) for k, v in (x.split("=") for x in l.split()[1:])} for l in lua("backstop_field.lua", "count").splitlines()}
def rates(what, minutes):
    a = count(); run(f"{minutes}m"); b = count()
    say(f"{what}: a minute over {minutes} min")
    for n in a:
        m = (b[n]["t"] - a[n]["t"]) / 3600
        say(f"  {n:6} plates made {(b[n]['plates'] - a[n]['plates']) / m:7.1f}  steel {(b[n]['steel'] - a[n]['steel']) / m:6.1f}"
            f"  ore into the row {(b[n]['plates'] - a[n]['plates'] + b[n]['ore'] - a[n]['ore']) / m:7.1f}  ore lying {b[n]['ore']}")
    return a, b
def lines(p): return [l.split() for l in open(p) if l.startswith("e ")]
say(lua("backstop_field.lua", "ground", 436, -108, 582, -36)); say(lua("backstop_field.lua", "ground", 448, -244, 580, -180))
ALONE = BASE == NEW            # one drawing from the start, no changeover: its deliveries, to set beside another run's
paste(f"{BASE}/iron-east.fkp"); paste(f"{BASE}/iron-east2.fkp")
say(lua("iron_east_feed.lua")[-200:]); say(lua("iron_east_join.lua")[-100:]); say(lua("backstop_field.lua", "feed2"))
run("10m")
if ALONE:
    rates("this drawing alone, all drawn", 20); rates("and 20 min more", 20); sys.exit()
rates("the drawing that stood", 10)
say("laid over, nothing taken away first:")
for n in ("iron-east", "iron-east2"):
    paste(f"{NEW}/{n}.fkp")
for n in ("iron-east", "iron-east2"):
    new = {(w[2], w[3]) for w in lines(f"{NEW}/{n}.fkp")}
    gone = [f"{w[2]}:{w[3].replace(',', ':')}" for w in lines(f"{BASE}/{n}.fkp") if (w[2], w[3]) not in new]
    say(n, "pieces of the old drawing not in the new:", len(gone), lua("backstop_field.lua", "gone", *gone))
say("and laid once more:")
for n in ("iron-east", "iron-east2"):
    paste(f"{NEW}/{n}.fkp")
run("8m")
rates("changed over, all drawn", 10)
for x, y in ((442, -53), (512, -240)):
    say(lua("backstop_field.lua", "shut", x, y))
rates("steel outlet shut, the first 5 min", 5)
rates("steel outlet shut, 5 to 25 min", 20)
