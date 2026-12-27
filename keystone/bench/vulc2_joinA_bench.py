"""A joined end to end: vulc2_joinA_bench.py setup|run MINUTES [LABEL]|stop. Game .game/vulcw. Compile first: vulc2_joinA_make.py.
Given free: recipes on, flat ground, the ports of vulc2_joinA.fk, and power wired to its poles."""
import os, sys, importlib.util
H = os.path.dirname(os.path.abspath(__file__)); sys.argv, args = [sys.argv[0], "none"], sys.argv[1:]
spec = importlib.util.spec_from_file_location("vb", os.path.join(H, "vulc2_bench.py")); vb = importlib.util.module_from_spec(spec); spec.loader.exec_module(vb)
os.chdir(vb.ROOT)
X, Y = 0, -150
PIPES = {"molten-iron": 9, "molten-copper": 51, "sulfuric-acid": 34, "water": 39}
BELTS = {"stone": 4, "coal": 22, "calcite": 26}
EAST = {"tungsten-carbide": 30, "advanced-circuit": 52, "electric-engine-unit": 56, "electric-mining-drill": 42}
SHOW = ["foundry", "big-mining-drill"]
step = args[0]
if step == "setup":
    import subprocess
    subprocess.run([sys.executable, "-m", "fk", "sim", "stop", "--folder", vb.B], env=vb.ENV, capture_output=True); subprocess.run(["rm", "-rf", vb.B])
    vb.fk("sim", "start", "--kickoff", "--folder", vb.B)
    vb.lua("setup", "-60,-200,160,-40")
    print(vb.fk("paste", os.path.abspath(".game/mod/vulc2-joinA.fkp"), f"@{X},{Y}", "on", "vulcanus", "--sim", "--folder", vb.B).strip()[-120:])
    f = [f"pipe:{n}@{X},{Y+y}" for n, y in PIPES.items()] + [f"belt:{n}@{X},{Y+y}" for n, y in BELTS.items()] + [f"ebelt:{n}@{X+108},{Y+y}" for n, y in EAST.items()]
    print(vb.lua("feed", *f)); print(vb.lua("feed", f"power:{X-16},{Y+2}"))
elif step == "run":
    a = vb.stat(); vb.run(int(float(args[1]) * 60)); b = vb.stat(); m = (b["tick"] - a["tick"]) / 3600
    keys = sorted(k[5:] for k in b if k.startswith("made.") and b[k] - a.get(k, 0) > 0)
    print(f"--- {args[2] if len(args) > 2 else ''} ({m:.1f} min, to tick {b['tick']:.0f}) made/min: " + " ".join(f"{k}={(b['made.'+k]-a.get('made.'+k,0))/m:.1f}" for k in keys))
    print("    total: foundry=%d big-mining-drill=%d" % (b.get("made.foundry", 0), b.get("made.big-mining-drill", 0)))
    print("    " + " ".join(f"{n[3:]}x{int(v)}" for n, v in sorted(b.items()) if n.startswith("st.")))
    print("    " + vb.lua("mode", "status", "0,0,1,1") if False else "")
elif step == "stop":
    vb.fk("sim", "stop", "--folder", vb.B)
