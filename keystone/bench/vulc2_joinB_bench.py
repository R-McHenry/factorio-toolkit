"""B joined end to end: vulc2_joinB_bench.py setup|run MINUTES [LABEL]|stop. Game .game/vulcw. Compile first: vulc2_joinB_make.py.
Given free: recipes on, flat ground, the ports of vulc2_joinB.fk, power, a platform over Vulcanus, robots in the yard's ports and
freight in its storage chests."""
import os, subprocess, sys, importlib.util
H = os.path.dirname(os.path.abspath(__file__)); sys.argv, args = [sys.argv[0], "none"], sys.argv[1:]
spec = importlib.util.spec_from_file_location("vb", os.path.join(H, "vulc2_bench.py")); vb = importlib.util.module_from_spec(spec); spec.loader.exec_module(vb)
os.chdir(vb.ROOT)
Y = -150
PIPES = {"molten-iron": 14, "molten-copper": 28, "sulfuric-acid": 72, "water": 78}
BELTS = [("coal", 56), ("calcite", 60), ("coal", 120)]
YARD = f"150,{Y+25},230,{Y+75}"
def yard(*a):
    return vb.fk("game", "--file", "keystone/bench/vulc2_yard.lua", *a, "--sim", "--folder", vb.B).strip()
def read():
    d = {}
    for t in yard("read").split():
        a, b = t.split("=", 1); d[a] = float(b)
    return d
step = args[0]
if step == "setup":
    subprocess.run([sys.executable, "-m", "fk", "sim", "stop", "--folder", vb.B], env=vb.ENV, capture_output=True); subprocess.run(["rm", "-rf", vb.B])
    vb.fk("sim", "start", "--kickoff", "--folder", vb.B)
    print(vb.lua("setup", f"-40,{Y-20},230,{Y+130}"))
    print(vb.fk("paste", os.path.abspath(".game/mod/vulc2-joinB.fkp"), f"@0,{Y}", "on", "vulcanus", "--sim", "--folder", vb.B).strip()[-120:])
    print(vb.lua("feed", *[f"pipe:{n}@0,{Y+y}" for n, y in PIPES.items()], *[f"belt:{n}@0,{Y+y}" for n, y in BELTS]))
    print(vb.lua("feed", f"power:-16,{Y}", f"power:-16,{Y+40}", f"power:-16,{Y+80}", f"power:200,{Y+40}"))
    print(yard("make"))
    print(yard("stock", YARD, "robots"))
elif step == "run":
    a = read(); vb.run(int(float(args[1]) * 60)); b = read(); m = (b["tick"] - a["tick"]) / 3600
    print(f"--- {args[2] if len(args) > 2 else ''} ({m:.1f} min, to tick {b['tick']:.0f}) made/min: " + " ".join(f"{k[5:]}={(b[k]-a.get(k,0))/m:.1f}" for k in b if k.startswith("made.")))
    print(f"    launched {b['launched']-a['launched']:.0f} (total {b['launched']:.0f}), per hour {(b['launched']-a['launched'])/m*60:.1f}; landed: " + " ".join(f"{k[4:]}={v:.0f}" for k, v in b.items() if k.startswith("hub.")))
    print("    " + " ".join(f"{n[3:]}x{int(v)}" for n, v in sorted(b.items()) if n.startswith("st.")))
    yard("stock", YARD)
elif step == "stop":
    vb.fk("sim", "stop", "--folder", vb.B)
