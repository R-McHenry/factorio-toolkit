"""The Vulcanus base on its real ground, nothing fed: vulc_site_bench.py terr|setup|run MIN|acid cut|give|stop
The game is .game/vulc2. First: vulc_site_make.py base; vulc_site_make.py tungsten."""
import os, subprocess, sys, json, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT); sys.path.insert(0, ROOT)
from fk.api import read_layout, Catalog
B = ".game/vulc2"; H = "keystone/bench"
ENV = {**os.environ, "FK_HINDSIGHT": "off"}
def fk(*a, ok=True):
    p = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if ok and p.returncode: sys.exit(f"fk {str(a)[:200]}: {p.stdout[-1500:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a):
    o = fk("game", "--file", f"{H}/vulc_site_{name}.lua", *[str(v) for v in a], "--sim", "--folder", B).strip()
    if "Cannot execute" in o: sys.exit(o[:800])
    return o
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
def cells_of(*names):
    cat = Catalog.load(); c = set()
    for n in names:
        L = read_layout(f".game/mod/{n}.fkp")
        for e in L.entities.values(): c |= set(L.cells(cat, e))
    return sorted(c)
def paste(name):
    print(name, fk("paste", os.path.abspath(f".game/mod/{name}.fkp"), "@0,0", "on", "vulcanus", "--sim", "--folder", B, ok=False).strip()[-900:], flush=True)
def missing():
    """every piece of the two layouts that does not stand"""
    cat = Catalog.load(); want = []
    for n in ("vulc_base", "vulc_tungsten"):
        L = read_layout(f".game/mod/{n}.fkp")
        for k, e in L.entities.items():
            c = sorted(L.cells(cat, e))
            want.append(f"{k}|{e.name}|{(c[0][0] + c[-1][0] + 1) / 2}|{(c[0][1] + c[-1][1] + 1) / 2};")
    out = [lua("missing", "".join(want[i:i + 300])) for i in range(0, len(want), 300)]
    print("not standing:", [l for o in out for l in o.split("\n") if "|" not in l and l.startswith("MISS")][:20])
def stat():
    d = {}
    for t in lua("stat").split():
        a, b = t.split("=", 1)
        try: d[a] = float(b)
        except ValueError: d[a] = b
    return d
SHOW = ["metallurgic-science-pack", "tungsten-carbide", "tungsten-plate", "tungsten-ore", "carbon", "coal", "calcite", "molten-copper", "molten-iron", "sulfuric-acid", "steam", "stone", "lava"]
def row(a, b, detail=False):
    m = (b["tick"] - a["tick"]) / 3600
    v = {n: (b.get("made." + n, 0) - a.get("made." + n, 0)) / m for n in SHOW}
    ch = {k[6:]: (b[k] - a.get(k, 0)) / m for k in b if k.startswith("chest.")}
    print(f"t={b['tick']/3600:6.1f} packs {v['metallurgic-science-pack']:5.1f} carbide {v['tungsten-carbide']:5.1f} plate {v['tungsten-plate']:5.1f} ore {v['tungsten-ore']:5.0f} coal {v['coal']:4.0f} calcite {v['calcite']:4.0f} "
          f"Cu {v['molten-copper']:6.0f} Fe {v['molten-iron']:5.0f} acid {v['sulfuric-acid']:5.0f} steam {v['steam']:6.0f} | main made {b['main.made']} drew {b['main.drew']} MW ({b['main.by']}) | robo made {b['robo.made']} drew {b['robo.drew']} {b['roboports']} same={b['same']} | to chests/min " +
          " ".join(f"{k}={x:.0f}" for k, x in sorted(ch.items())) + f" | ore left {b["ore_left"]:.0f} wrecks {b["wrecks"]:.0f}", flush=True)
    if detail: print("      " + " ".join(f"{k[3:]}x{int(x)}" for k, x in sorted(b.items()) if k.startswith("st.")), flush=True)
cmd = sys.argv[1]
if cmd == "setup":
    fk("sim", "stop", "--folder", B, ok=False); fk("sim", "stop", "--folder", B, ok=False)
    fk("sim", "start", "--folder", B); fk("sim", "load", "start", "--folder", B)
    fk("game", "--file", f"{H}/vulc_site_setup.lua", "gen", "--sim", "--folder", B, ok=False); time.sleep(30)
    print(lua("setup", "ready"))
    c = cells_of("vulc_base", "vulc_tungsten")
    tot = []
    for i in range(0, len(c), 600):
        tot.append(lua("clear", ";".join(f"{x},{y}" for x, y in c[i:i + 600])))
    print("\n".join(tot))
    paste("vulc_base"); paste("vulc_tungsten")
    missing()
elif cmd == "run":
    a = stat()
    step = float(sys.argv[3]) if len(sys.argv) > 3 else 5
    n = int(float(sys.argv[2]) / step)
    for i in range(n):
        run(int(step * 60)); b = stat(); row(a, b, detail=(i == n - 1 or len(sys.argv) > 4)); a = b
elif cmd == "acid": print(lua("acid", sys.argv[2]))
elif cmd == "stop": fk("sim", "stop", "--folder", B, ok=False); fk("sim", "stop", "--folder", B, ok=False)
