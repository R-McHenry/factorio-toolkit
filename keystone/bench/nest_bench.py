"""The caught nest on flat ground, six copies in one game: python3.12 keystone/bench/nest_bench.py setup|run HOURS
Compile first (nest_make.py). Game folder .game/biol.
A on time: a ship every 40 min with 60 bioflux a quarter spoiled; eggs wanted and taken from 0:30 to 1:30.
B cut: no bioflux (and none left in chests) from 0:30 to 1:30, then ships again.
C shut: 100 eggs wanted, nobody takes them.
D dark: 100 eggs wanted, power off 1:00 to 2:00.
E late: the ship due at 1:20 comes at 2:00.
F old: every ship brings bioflux 90 % spoiled.
Given free: the ground, the wild nest, power, robots, bioflux (by 'ships' into a provider chest), coal, rounds, capture
rockets, spare pieces in a storage chest; research (rocket turret, heating tower, captivity, robots, damage 5, speed 4)."""
import os, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/biol"; H = "keystone/bench"
ENV = {**os.environ, "FK_HINDSIGHT": "off"}
def fk(*a):
    p = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if p.returncode > 1: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def L(*a):
    o = fk("game", "--file", f"{H}/nest_bench.lua", *[str(v) for v in a], "--sim", "--folder", B).strip()
    if "Cannot execute" in o: sys.exit(o[:800])
    return o
C = {"A": "1000,1000", "B": "1100,1000", "C": "1200,1000", "D": "1000,1150", "E": "1100,1150", "F": "1200,1150"}
def paste(f, at): return fk("paste", os.path.abspath(f".game/mod/{f}.fkp"), "@" + at, "--sim", "--folder", B).strip().split("\n")[-1]
def stat():
    lines = L("stat", *C.values()).split("\n")
    print(lines[0])
    for n, l in zip(C, lines[1:]): print(f"{n} " + l.split("| ", 1)[1], flush=True)
step = sys.argv[1]
if step == "setup":
    print(L("ground"))
    for n, at in C.items():
        print(L("site", at), paste("nest", at), L("link", at), L("robots", at), L("ship", 60, 0.9 if n == "F" else 0.25, at))
    fk("sim", "run", "2m", "--folder", B)
    for at in C.values(): print(paste("nest_guns", at))
    print(L("want", 100, C["C"]), L("want", 100, C["D"]))
    stat()
elif step == "setup2":   # A egg rate, B cut and back, F old bioflux, H pieces broken
    print(L("ground"))
    for n in "ABFH":
        at = {"H": "1100,1150"}.get(n, C[n])
        print(L("site", at), paste("nest", at), L("link", at), L("robots", at), L("ship", 60, 0.9 if n == "F" else 0.25, at))
    fk("sim", "run", "2m", "--folder", B)
    for n in "ABFH": print(paste("nest_guns", {"H": "1100,1150"}.get(n, C[n])))
    print(L("want", 100, C["A"]))
elif step == "run2":
    four = {"A": C["A"], "B": C["B"], "F": C["F"], "H": "1100,1150"}
    def st():
        lines = L("stat", *four.values()).split("\n")
        print(lines[0])
        for n, l in zip(four, lines[1:]): print(f"{n} " + l.split("| ", 1)[1], flush=True)
    st()
    for t in range(1, 181):
        L("take", four["A"])
        if t == 10: print(L("break", four["H"]))
        if t == 30: L("cut", four["B"])
        fk("sim", "run", "1m", "--folder", B)
        if t % 40 == 0:
            L("ship", 60, 0.25, four["A"]); L("ship", 60, 0.9, four["F"]); L("ship", 60, 0.25, four["H"])
            if t >= 120: L("ship", 60, 0.25, four["B"])
        if t in (1, 5, 11, 12, 20, 21, 30, 40, 45, 60, 80, 110, 121, 130, 150, 180): st()
elif step == "run":
    hours = float(sys.argv[2])
    t = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    while t < hours * 60:
        if t == 30: L("want", 100, C["A"])
        if t == 90: L("want", 0, C["A"])
        if t == 30: L("cut", C["B"])
        if t == 60: L("off", C["D"])
        if t == 120: L("on", C["D"])
        if t and t % 40 == 0:
            for n in "ABCDF":
                if n == "B" and t < 90: continue
                L("ship", 60, 0.9 if n == "F" else 0.25, C[n])
            if t != 80: L("ship", 60, 0.25, C["E"])
        if t == 120: L("ship", 60, 0.25, C["E"])
        if 30 < t <= 90: print("A", L("take", C["A"]))
        fk("sim", "run", "1m", "--folder", B); t += 1
        if t in (31, 32, 35) or t % 10 == 0 or (30 < t < 46 and t % 2 == 0): stat()
