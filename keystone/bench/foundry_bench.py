"""The home foundry blocks (blocks/foundry_home.fk) on flat ground on Nauvis, fed free:  foundry_bench.py setup|run STEP...   game .game/fndy
Given free: recipes switched on (no research, no bonuses), flat ground, no enemies, ore and calcite full belts, power, and a taker
for plates and steel. Blocks: A iron 4-4-2 and B copper 4-4-3 (full rate), C iron 2-2-1 (grown to 4-4-2 while running)."""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/fndy"; H = "keystone/bench"
ENV = {**os.environ, "FK_HINDSIGHT": "off"}
def fk(*a):
    p = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL, timeout=900)
    if p.returncode: sys.exit(f"fk {a}: {p.stdout[-1500:]} {p.stderr[-1500:]}")
    return p.stdout
def lua(name, *a):
    o = fk("game", "--sim", "--folder", B, "--file", f"{H}/foundry_{name}.lua", *[str(v) for v in a]).strip()
    if "Cannot execute" in o or "Error" in o[:200]: sys.exit(o[:1500])
    return o
def run(minutes): fk("sim", "run", f"{int(minutes * 60)}s", "--folder", B)
# x, y, kind, ore, ports: row of each outlet
BLOCKS = {"A": (1000, 0, "iron-4-4-2", "iron-ore", (17, 33)), "B": (1000, 60, "copper-4-4-3", "copper-ore", (17, 33)), "C": (1000, 120, "iron-2-2-1", "iron-ore", (17, 33))}
def area(k):
    x, y = BLOCKS[k][:2]; return f"{k}:{x - 3},{y},{x + 30},{y + 42}"
def port(k, row): x, y = BLOCKS[k][:2]; return x - 3, y + row
def w(kind, k, row, item=""):
    x, y = port(k, row); return f"{kind}{':' + item if item else ''}@{x},{y}"
def paste(k, name):
    x, y = BLOCKS[k][:2]
    print(k, fk("paste", os.path.abspath(f".game/mod/foundry-{name}.fkp"), f"@{x},{y}", "--sim", "--folder", B).strip()[-200:], flush=True)
def feed(k):
    x, y, name, ore, outs = BLOCKS[k]
    lua("rig", w("in", k, 0, "calcite"), w("in", k, 1, ore), *[w("out", k, r) for r in outs], f"power@{x - 7},{y + 4}")
def stat(keys="ABC"):
    d = {}
    for line in lua("stat", *[area(k) for k in keys]).split("\n"):
        name, *words = line.split()
        d[name] = {a: float(b) for a, b in (t.split("=", 1) for t in words)}
    return d
# items a finished craft stands for: productivity 50 % gives crafts of its own, counted in products_finished
YIELD = {"casting-iron": 2, "casting-copper": 2, "casting-steel": 1, "iron-ore-melting": 500, "copper-ore-melting": 500}
NAME = {"casting-iron": "plate", "casting-copper": "plate", "casting-steel": "steel", "iron-ore-melting": "molten", "copper-ore-melting": "molten"}
def show(label, a, b, keys="ABC", full=False):
    for k in keys:
        if k not in b: continue
        m = (b[k]["tick"] - a[k]["tick"]) / 3600
        r = {NAME[n]: (b[k].get("made." + n, 0) - a[k].get("made." + n, 0)) * y / m for n, y in YIELD.items() if "made." + n in b[k]}
        extra = " ".join(f"{n}={int(v) if n != 'MW' else v}" for n, v in sorted(b[k].items()) if full or n.split(".")[0] in ("st", "held", "most", "MW", "pipes"))
        print(f"{label:28} {k} {m:5.1f}min  " + " ".join(f"{n}/min={v:.0f}" for n, v in sorted(r.items())) + "  | " + extra, flush=True)
def window(label, minutes, keys="ABC", full=False):
    a = stat(keys); run(minutes); b = stat(keys); show(label, a, b, keys, full)
