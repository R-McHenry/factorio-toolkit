"""The blocks of Vulcanus's second half on flat ground on Vulcanus, fed free: vulc2_bench.py make|setup|one|grow|cuts|full|drain|stop
The game is .game/vulcw. Given free: recipes switched on (no research), flat ground, molten iron and copper, coal, calcite, acid,
water, stone, carbide, plates and every other input a block takes, and power (a source wired to each block's poles)."""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/vulcw"; H = "keystone/bench"
ENV = {**os.environ, "FK_HINDSIGHT": "off"}
def fk(*a):
    p = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL, timeout=600)
    if p.returncode: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a):
    o = fk("game", "--file", f"{H}/vulc2_{name}.lua", *[str(v) for v in a], "--sim", "--folder", B).strip()
    if "Cannot execute" in o or "Error" in o[:200]: sys.exit(o[:800])
    return o
def run(sec): fk("sim", "run", f"{sec}s", "--folder", B)
# name: x, y, sizes (first, grown)
BLOCKS = {"steel": (0, -200, 1, 2), "ironplate": (60, -200, 2, 4), "copperplate": (120, -200, 2, 3),
          "stick": (0, -170, 1, 2), "brick": (60, -170, 1, 2), "concrete": (120, -170, 1, 2),
          "refined": (0, -140, 1, 2), "lds": (60, -140, 1, 2), "heavycrack": (120, -140, 1, 2),
          "lightcrack": (0, -110, 1, 2), "liquefy": (60, -110, 2, 7), "fworks": (120, -110, 1, 1),
          "dworks": (0, -75, 1, 1), "rocketfuel": (60, -75, 2, 5)}
def feeds(k):
    x, y = BLOCKS[k][:2]
    p = lambda s, dy: s % (x, y + dy)
    cast = lambda metal: [p(f"pipe:molten-{metal}@%d,%d", 7), p("out:-@%d,%d", 0)]
    return {
      "steel": cast("iron"), "ironplate": cast("iron"), "stick": cast("iron"), "copperplate": cast("copper"),
      "brick": [p("belt:stone@%d,%d", 0), p("out:-@%d,%d", 6)],
      "concrete": [p("out:-@%d,%d", 0), p("belt:stone-brick@%d,%d", 1), p("pipe:molten-iron@%d,%d", 9), p("pipe:water@%d,%d", 11)],
      "lds": [p("out:-@%d,%d", 0), p("belt:plastic-bar@%d,%d", 1), p("pipe:molten-iron@%d,%d", 9), p("pipe:molten-copper@%d,%d", 11)],
      "refined": [p("out:-@%d,%d", 0), p("belt:concrete@%d,%d", 1), p("side:iron-stick+steel-plate@%d,%d", 7), p("pipe:water@%d,%d", 9)],
      "heavycrack": [p("pipe:heavy-oil@%d,%d", 0), p("pipe:water@%d,%d", 2), p("drain:light-oil@%d,%d", 7)],
      "lightcrack": [p("pipe:light-oil@%d,%d", 0), p("pipe:water@%d,%d", 2), p("drain:petroleum-gas@%d,%d", 7)],
      "liquefy": [p("drain:heavy-oil@%d,%d", 0), p("side:coal+calcite@%d,%d", 7), p("pipe:sulfuric-acid@%d,%d", 9)],
      "fworks": [p("lane:tungsten-carbide+refined-concrete@%d,%d", 0) + "#top", p("lane:steel-plate+electronic-circuit@%d,%d", 1), p("pipe:lubricant@%d,%d", 10)],
      "dworks": [p("lane:tungsten-carbide+electric-mining-drill@%d,%d", 0) + "#top", p("lane:advanced-circuit+electric-engine-unit@%d,%d", 1), p("pipe:molten-iron@%d,%d", 10)],
      "rocketfuel": [p("pipe:light-oil@%d,%d", 0), p("out:-@%d,%d", 7)],
    }[k]
def stat():
    d = {}
    for t in lua("stat").split():
        a, b = t.split("=", 1); d[a] = float(b)
    return d
SHOW = ["steel-plate", "iron-plate", "copper-plate", "iron-stick", "stone-brick", "concrete", "refined-concrete", "low-density-structure",
        "light-oil", "petroleum-gas", "heavy-oil", "foundry", "big-mining-drill", "rocket-fuel", "solid-fuel"]
USED = ["molten-iron", "molten-copper", "coal", "calcite", "sulfuric-acid", "water", "heavy-oil", "light-oil", "plastic-bar"]
def window(label, minutes, status=False):
    a = stat()
    run(int(minutes * 60))
    b = stat(); m = (b["tick"] - a["tick"]) / 3600
    r = {n: (b.get("made." + n, 0) - a.get("made." + n, 0)) / m for n in SHOW}
    u = {n: (b.get("used." + n, 0) - a.get("used." + n, 0)) / m for n in USED}
    print(f"--- {label} ({m:.1f} min) made/min: " + " ".join(f"{n}={v:.1f}" for n, v in r.items() if v > 0), flush=True)
    print("    used/min: " + " ".join(f"{n}={v:.0f}" for n, v in u.items() if v > 0), flush=True)
    if status: print("    " + " ".join(f"{n[3:]}x{int(v)}" for n, v in sorted(b.items()) if n.startswith("st.")), flush=True)
def box(k):
    x, y = BLOCKS[k][:2]; return f"{x},{y},{x + 80},{y + 13}"
step = sys.argv[1]
if step == "make":
    sys.path.insert(0, H); from vulc2_make import build
    for k, (x, y, a, b) in BLOCKS.items():
        for n in sorted({a, b}):
            try: build(k, n)
            except Exception as e: print(k, n, "FAILED", e)
elif step == "setup":
    subprocess.run([sys.executable, "-m", "fk", "sim", "stop", "--folder", B], env=ENV, capture_output=True); subprocess.run(["rm", "-rf", B]); fk("sim", "start", "--kickoff", "--folder", B)
    print(lua("setup", "-60,-240,210,-30"), flush=True)
    for k, (x, y, a, b) in BLOCKS.items():
        out = fk("paste", os.path.abspath(f".game/mod/vulc2-{k}-{a}.fkp"), f"@{x},{y}", "on", "vulcanus", "--sim", "--folder", B)
        print(k, out.strip()[-160:], flush=True)
    for k in BLOCKS: lua("feed", *feeds(k))
    for k, (x, y, a, b) in BLOCKS.items(): lua("feed", f"power:{x - 16},{y}")
    print("fed")
elif step == "one":
    run(60); window("first size", 5, True); print(lua("mode", "take", "-60,-240,210,-30"))
elif step == "grow":
    old = {k: set(lua("mode", "stamp", box(k)).split("\n")) for k in BLOCKS}
    for k, (x, y, a, b) in BLOCKS.items():
        if a != b: fk("paste", os.path.abspath(f".game/mod/vulc2-{k}-{b}.fkp"), f"@{x},{y}", "on", "vulcanus", "--sim", "--folder", B)
    for k, (x, y, a, b) in BLOCKS.items():
        now = set(lua("mode", "stamp", box(k)).split("\n"))
        print(f"grow {k} {a}->{b}: stood {len(old[k])}, gone or changed {len(old[k] - now)}, now {len(now)}", flush=True)
    for k, (x, y, a, b) in BLOCKS.items(): lua("feed", f"power:{x - 16},{y + 4}")
    run(90); window("grown", 5, True)
elif step in ("cuts", "full"):
    x = lambda k: BLOCKS[k][:2]
    at = lambda s, k, dy: f"{s}@{x(k)[0]},{x(k)[1] + dy}"
    if step == "cuts":
        cuts = [at("pipe:molten-iron", "steel", 7), at("belt:stone", "brick", 0), at("pipe:water", "heavycrack", 2),
                at("pipe:sulfuric-acid", "liquefy", 9), at("belt:plastic-bar", "lds", 1)]
        lua("mode", "cut", *cuts); window("cut: metal to steel, stone to brick, water to heavy cracking, acid to liquefaction, plastic to structures", 3)
        lua("mode", "give", *cuts); window("given back, first 2", 2); window("given back, next 3", 3)
    else:
        shut = [at("drain:heavy-oil", "liquefy", 0), at("drain:light-oil", "heavycrack", 7), at("drain:petroleum-gas", "lightcrack", 7)]
        outs = [at("out", k, dy) for k, dy in (("steel", 0), ("ironplate", 0), ("concrete", 0), ("lds", 0), ("rocketfuel", 7))]
        lua("mode", "shut", *shut); lua("mode", "full", *[o.replace("out@", "out:-@") for o in outs])
        window("outputs full, first 3", 3); window("outputs full, next 3", 3, True)
        lua("mode", "open", *shut); lua("mode", "drain", *[o.replace("out@", "out:-@") for o in outs])
        window("drained, first 2", 2); window("drained, next 4", 4)
elif step == "window": window(sys.argv[2], float(sys.argv[3]), True)
elif step == "stop":
    fk("sim", "stop", "--folder", B)
