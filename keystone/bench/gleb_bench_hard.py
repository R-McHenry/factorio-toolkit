"""Harder than gleb_bench.py: A two segments from the start, B its fruit cut 3h..6h30, D its power cut 3h..4h30.
The Gleba pack chain on flat ground on Gleba: python3.12 keystone/bench/gleb_bench.py setup|run|stop   (game .game/glb)
Five copies in one game: A runs six hours; B has its fruit cut from 3h for 70 min; C every output shut 3h..7h; D its power
cut 3h..3h30; E gets a second segment at 1h. Compile first: gleb_make.py chain 1 and 2.
Given free: the ground, endless fruit and water, drains, power to the main grid, turret rounds, and once per segment one
egg in the keeper and 2,000 spoilage in the store and the keeper's chest; inserter capacity bonus 1..4."""
import os, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/glb"; H = "keystone/bench"
ENV = {**os.environ, "FK_HINDSIGHT": "off"}
def fk(*a):
    p = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if p.returncode > 1: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def lua(name, *a):
    o = fk("game", "--file", f"{H}/gleb_{name}.lua", *[str(v) for v in a], "--sim", "--folder", B).strip()
    if "Cannot execute" in o: sys.exit(o[:800])
    return o
def paste(n, x, y): return fk("paste", os.path.abspath(f".game/mod/gleb-chain-{n}.fkp"), f"@{x},{y}", "on", "gleba", "--sim", "--folder", B).strip().split("\n")[-1]
COPIES = {"A": (1275, 20, 2), "B": (1100, 20, 1), "C": (1100, 90, 1), "D": (1180, -50, 1), "E": (1180, 20, 1)}
def words(): return [f"{x},{y},{n}" for x, y, n in COPIES.values()]
def stat():
    lines = lua("stat", *words()).split("\n")
    for name, l in zip(COPIES, lines[1:]): print(f"{name} " + l.split(" ", 1)[1], flush=True)
def stamp(x, y, n): return set(lua("mode", "stamp", f"{x},{y}", n).split("\n"))
step = sys.argv[1]
if step == "setup":
    print(lua("setup"))
    for name, (x, y, n) in COPIES.items():
        print(name, paste(n, x, y)); print(lua("feed", x, y, n)); [print(lua("egg", f"{x + 38 * i},{y}")) for i in range(n)]
elif step == "run":
    hours = float(sys.argv[2]) if len(sys.argv) > 2 else 8
    for k in range(int(hours * 6)):
        t = k * 10
        x, y, n = COPIES["B"]
        if t == 180: print(lua("mode", "cut", f"{x},{y}"))
        if t == 390: print(lua("mode", "give", f"{x},{y}"))
        x, y, n = COPIES["C"]
        if t == 180: print(lua("mode", "shut", f"{x},{y}"))
        if t == 420: print(lua("mode", "open", f"{x},{y}"))
        x, y, n = COPIES["D"]
        if t == 180: print(lua("mode", "off", f"{x},{y}"))
        if t == 270: print(lua("mode", "on", f"{x},{y}"))
        x, y, n = COPIES["E"]
        if t == 60:
            old = stamp(x, y, 2); print("grow", paste(2, x, y)); now = stamp(x, y, 2)
            print(f"grow: stood {len(old)}, gone or changed {len(old - now)}, now {len(now)}")
            COPIES["E"] = (x, y, 2); print(lua("feed", x, y, 2, "grown")); print(lua("egg", f"{x + 38},{y}"))
        if t > 60: COPIES["E"] = (x, y, 2)
        started = time.time()
        fk("sim", "run", "10m", "--folder", B)
        print(f"=== to {t + 10} min ({time.time() - started:.0f} s)", flush=True)
        stat()
elif step == "stop": print(fk("sim", "stop", "--folder", B))
