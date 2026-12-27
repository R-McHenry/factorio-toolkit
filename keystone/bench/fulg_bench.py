"""The Fulgora scrap sorter on flat ground on Fulgora, lightning on: fulg_bench.py setup|one|grow|cut|full|allfull|status|stop
The game is .game/fulg. Compile first: fulg_make.py scrap 1. Given free: the ground, scrap (endless), power, the drains."""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/fulg"; H = "keystone/bench"
ENV = {**os.environ, "FK_HINDSIGHT": "off"}
def fk(*a):
    p = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if p.returncode > 1: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a):
    o = fk("game", "--file", f"{H}/fulg_{name}.lua", *[str(v) for v in a], "--sim", "--folder", B).strip()
    if "Cannot execute" in o: sys.exit(o[:800])
    return o
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
sys.path.insert(0, H)
from fulg_gen_info import GOODS, lane_row
X, Y = 900, 0
def paste(k): print(fk("paste", os.path.abspath(f".game/mod/fulg-scrap-{k + 1}.fkp"), f"@{X},{Y}", "on", "fulgora", "--sim", "--folder", B)[-600:])
def stat(empty=True):
    d = {}
    for t in lua("stat", *(["empty"] if empty else [])).split():
        a, b = t.split("=", 1); d[a] = float(b)
    return d
SHORT = {"iron-gear-wheel": "gear", "low-density-structure": "LDS", "processing-unit": "PU", "electronic-circuit": "green", "holmium-ore": "holm", "solid-fuel": "solid", "copper-cable": "cable", "steel-plate": "steel", "plastic-bar": "plastic"}
def window(label, minutes, status=True):
    a = stat(); run(int(minutes * 60)); b = stat()
    m = (b["tick"] - a["tick"]) / 3600
    scrap = (b.get("used.scrap", 0) - a.get("used.scrap", 0)) / m
    r = {SHORT.get(n, n): b.get("got." + n, 0) / m for n, _ in GOODS}
    print(f"--- {label} ({m:.1f} min): scrap {scrap:.0f}/min | delivered/min " + " ".join(f"{n}={v:.0f}" for n, v in r.items()), flush=True)
    if status: print("    " + " ".join(f"{n[3:]}x{int(v)}" for n, v in sorted(b.items()) if n.startswith("st.")), f"hurt={b.get('hurt')} ghosts={b.get('ghosts')}", flush=True)
def port(k, i): return (X + 36 * k if i is not None else X + 36 * k + 18, Y + (lane_row(i) if i is not None else 0))
def west(i): return f"{X},{Y + lane_row(i)}"
step = sys.argv[1]
if step == "setup":
    fk("sim", "load", "start", "--folder", B) if False else None
    print(lua("setup")); paste(0)
    print(lua("feed", f"in:scrap@{X + 17},{Y}:N", *[f"out:-@{west(i)}" for i in range(len(GOODS))], f"power:{X - 10},{Y + 4}"))
    print(fk("game", f"local s=game.planets.fulgora.surface local p=s.create_entity{{name='medium-electric-pole',position={{{X - 2.5},{Y + 1.5}}},force='player'}} rcon.print('pole')", "--sim", "--folder", B))
elif step == "one":
    run(120); window("one segment", 4)
elif step == "grow":
    before = set(lua("mode", "stamp", f"{X - 12},{Y - 6},{X + 36},{Y + 55}").split("\n"))
    paste(1); lua("feed", f"in:scrap@{X + 36 + 17},{Y}:N")
    now = set(lua("mode", "stamp", f"{X - 12},{Y - 6},{X + 36},{Y + 55}").split("\n"))
    print(f"standing {len(before)} pieces, gone or changed {len(before - now)}")
    run(120); window("two segments", 4)
elif step == "cut":
    for k in (0, 1): lua("mode", "cut", f"{X + 36 * k + 18},{Y}")
    window("scrap cut, 2 min", 2, False); window("scrap cut, next 1 min", 1)
    for k in (0, 1): lua("mode", "give", f"{X + 36 * k + 18},{Y}")
    window("given back, first minute", 1, False); window("given back, next 2", 2)
elif step == "full":
    names = [n for n, _ in GOODS]
    for item in sys.argv[2:]:
        lua("mode", "shut", west(names.index(item)))
        run(90); window(f"{item} full", 3)
        lua("mode", "open", west(names.index(item)))
    run(60); window("all drained again", 2)
elif step == "allfull":
    for i in range(len(GOODS)): lua("mode", "shut", west(i))
    run(120); window("every output full", 3)
    for i in range(len(GOODS)): lua("mode", "open", west(i))
    run(30); window("drained again", 2)
elif step == "window": window(sys.argv[2], float(sys.argv[3]))
elif step == "stop": fk("sim", "stop", "--folder", B)
