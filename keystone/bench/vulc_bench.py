"""The Vulcanus blocks on flat ground on Vulcanus, everything fed free: vulc_bench.py setup|one|grow|cuts|full|stop
The game is .game/vulc. Compile first: vulc_make.py KIND N for n=1 and the grown size (vulc_bench.py make does all)."""
import os, subprocess, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/vulc"; H = "keystone/bench"
ENV = {**os.environ, "FK_HINDSIGHT": "off"}
def fk(*a, ok=True):
    p = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if ok and p.returncode: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a):
    o = fk("game", "--file", f"{H}/vulc_{name}.lua", *[str(v) for v in a], "--sim", "--folder", B).strip()
    if "Cannot execute" in o: sys.exit(o[:800])
    return o
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
# name: x, y, sizes (first, grown)
BLOCKS = {"steam": (0, -150, 1, 4), "condense": (60, -150, 1, 2), "copper": (0, -110, 1, 2), "iron": (40, -110, 1, 2),
          "carbide": (0, -70, 1, 2), "packs": (50, -70, 1, 2), "tungsten": (0, -45, 1, 2), "calcite": (40, -45, 1, 2), "coal": (80, -45, 1, 2)}
def paste(kind, n, x, y):
    out = fk("paste", os.path.abspath(f".game/mod/vulc-{kind}-{n}.fkp"), f"@{x},{y}", "on", "vulcanus", "--sim", "--folder", B)
    bad = [l for l in out.splitlines() if "short" in l or "refus" in l or "not" in l.lower()]
    if bad: print(kind, n, bad[:4])
def feeds(k):
    x, y = BLOCKS[k][:2]
    p = lambda s, dy: s % (x, y + dy)
    return {
      "steam": [p("pipe:sulfuric-acid@%d,%d", 3), p("belt:calcite@%d,%d", 5)],
      "condense": [p("pipe:steam@%d,%d", 0), p("drain:water@%d,%d", 4), "power:%d,%d" % (x + 3, y + 2)],
      "copper": [p("pipe:lava@%d,%d", 0), p("belt:calcite@%d,%d", 2), p("drain:molten-copper@%d,%d", 12), p("power:%d,%d", 8), p("power:%d,%d", 17)],
      "iron": [p("pipe:lava@%d,%d", 0), p("belt:calcite@%d,%d", 2), p("drain:molten-iron@%d,%d", 12), p("power:%d,%d", 8), p("power:%d,%d", 17)],
      "carbide": [p("pipe:sulfuric-acid@%d,%d", 0), p("belt:coal@%d,%d", 2), p("belt:tungsten-ore@%d,%d", 12), p("out:-@%d,%d", 13), "power:%d,%d" % (x + 3, y + 5)],
      "packs": [p("belt:tungsten-carbide@%d,%d", 0), p("belt:tungsten-ore@%d,%d", 1), p("pipe:molten-iron@%d,%d", 8), p("out:-@%d,%d", 10), p("pipe:molten-copper@%d,%d", 12), "power:%d,%d" % (x + 2, y + 4)],
      "tungsten": ["res:tungsten-ore@%d,%d,22,17" % (x - 2, y - 3), p("out:-@%d,%d", 5), "power:%d,%d" % (x + 2, y + 3)],
      "calcite": ["res:calcite@%d,%d,22,17" % (x - 2, y - 3), p("out:-@%d,%d", 5), "power:%d,%d" % (x + 2, y + 3)],
      "coal": ["res:coal@%d,%d,22,17" % (x - 2, y - 3), p("out:-@%d,%d", 5), "power:%d,%d" % (x + 2, y + 3)],
    }[k]
def stat():
    d = {}
    for t in lua("stat").split():
        a, b = t.split("=", 1); d[a] = float(b)
    return d
SHOW = ["steam", "water", "molten-copper", "molten-iron", "stone", "carbon", "tungsten-carbide", "tungsten-plate", "metallurgic-science-pack", "tungsten-ore", "calcite", "coal"]
def window(label, minutes, status=True):
    a = stat()
    run(int(minutes * 60))
    b = stat(); m = (b["tick"] - a["tick"]) / 3600
    r = {n: (b.get("made." + n, 0) - a.get("made." + n, 0)) / m for n in SHOW}
    print(f"--- {label} ({m:.1f} min), per minute: " + " ".join(f"{n}={v:.0f}" for n, v in r.items() if v > 0) + f" | turbines {b.get('turbMW', 0):.1f} MW", flush=True)
    if status: print("    " + " ".join(f"{n[3:]}x{int(v)}" for n, v in sorted(b.items()) if n.startswith("st.")), flush=True)
def stamp(k):
    x, y = BLOCKS[k][:2]
    return set(lua("mode", "stamp", f"{x},{y},{x + 40},{y + (21 if k == 'steam' else 18)}").split("\n"))
step = sys.argv[1]
if step == "make":
    for k, (x, y, a, b) in BLOCKS.items():
        for n in (a, b): print(subprocess.run([sys.executable, f"{H}/vulc_make.py", k, str(n)], capture_output=True, text=True).stdout.strip()[-300:], flush=True)
    for n in (2, 4): print(subprocess.run([sys.executable, f"{H}/vulc_make.py", "void", str(n)], capture_output=True, text=True).stdout.strip()[-300:])
elif step == "setup":
    fk("sim", "load", "start", "--folder", B)
    print(lua("setup"), flush=True)
    for k in ("tungsten", "calcite", "coal"): lua("feed", k, feeds(k)[0])
    for k, (x, y, a, b) in BLOCKS.items():
        paste(k, a, x, y)
    for k in ("copper", "iron"):
        x, y = BLOCKS[k][:2]; paste("void", 1, x, y + 16); lua("link", f"{x},{y}")
    for k in BLOCKS: print(lua("feed", k, *[f for f in feeds(k) if not f.startswith("res:")]), flush=True)
    run(30)
    print(lua("feed", "steamload", "load:9,-141,200000"))
    print(lua("link", "pole"))
elif step == "one":
    run(120); window("one segment each", 5)
elif step == "grow":
    old = {k: stamp(k) for k in BLOCKS}
    for k, (x, y, a, b) in BLOCKS.items():
        paste(k, b, x, y)
    for k in ("copper", "iron"):
        x, y = BLOCKS[k][:2]; paste("void", 2, x, y + 16)
    for k in BLOCKS:
        now = stamp(k); print(f"grow {k} {BLOCKS[k][2]}->{BLOCKS[k][3]}: stood {len(old[k])}, gone or changed {len(old[k] - now)}, now {len(now)}", flush=True)
    run(150); window("grown", 5)
elif step == "cuts":
    cuts = [("steam", "pipe", "sulfuric-acid@0,-147"), ("condense", "pipe", "steam@60,-150"), ("copper", "belt", "calcite@0,-108"),
            ("iron", "pipe", "lava@40,-110"), ("carbide", "belt", "tungsten-ore@0,-58"), ("packs", "pipe", "molten-copper@50,-58")]
    for k, t, at in cuts: lua("mode", "cut", t, at)
    print("flushed", lua("mode", "flush", "calcite", "-6,-112,20,-100"), lua("mode", "flush", "tungsten-ore", "-6,-72,12,-56"))
    window("cut, first 3 (acid to steam, steam to condense, calcite to copper, lava to iron, ore to carbide, copper metal to packs)", 3)
    window("cut, next 2", 2, False)
    for k, t, at in cuts: lua("mode", "give", t, at)
    window("given back, first 2", 2); window("given back, next 4", 4)
elif step in ("full", "drain"):
    shut = [("condense", "water@60,-146"), ("copper", "molten-copper@0,-98"), ("iron", "molten-iron@40,-98")]
    chests = ["-@0,-57", "-@50,-60", "-@0,-40", "-@40,-40", "-@80,-40"]
    if step == "full":
        for k, at in shut: lua("mode", "shut", at)
        for c in chests: lua("mode", "full", c)
        lua("loadoff")
        window("outputs full and no load, first 3", 3); window("outputs full, next 3", 3)
        sys.exit()
    for k, at in shut: lua("mode", "open", at)
    for c in chests: lua("mode", "drain", c)
    lua("loadon")
    window("drained, first 2", 2); window("drained, next 4", 4)
elif step == "window": window(sys.argv[2], float(sys.argv[3]))
elif step == "stop":
    fk("sim", "stop", "--folder", B)
