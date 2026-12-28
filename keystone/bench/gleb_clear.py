"""The nests within 300 tiles of the base and the farms, by one spidertron with rockets (run on the farm's game):
python3.12 keystone/bench/gleb_clear.py  . Given free: the spidertron, 500 rockets, rocketry. It walks to 30 tiles off
each nest, shoots, goes on; reports time, rockets and health."""
import math, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
B = ".game/glb"; H = "keystone/bench"
ENV = {**os.environ, "FK_HINDSIGHT": "off"}
def fk(*a):
    p = subprocess.run([sys.executable, "-m", "fk", *a], capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    if p.returncode > 1: sys.exit(f"fk {a}: {p.stdout[-800:]} {p.stderr[-800:]}")
    return p.stdout
def lua(*a):
    o = fk("game", "--file", f"{H}/gleb_clear.lua", *[str(v) for v in a], "--sim", "--folder", B).strip()
    if "Cannot execute" in o: sys.exit(o[:800])
    return o
def look():
    w = lua("look").split()
    if w[0] == "spider": sys.exit("the spider is lost")
    x, y, hp, rockets, walking = map(int, w[:5])
    return (x, y), hp, rockets, walking, [tuple(map(int, n.split(","))) for n in (w[5].split(";") if len(w) > 5 else [])]
def run(s): fk("sim", "run", f"{s}s", "--folder", B)
print(lua("give"))
pos, hp, r0, _, nests = look(); print(f"nests {len(nests)}: {nests}")
t = 0; low = hp; give_up = {}
while nests:
    target = min(nests, key=lambda n: (give_up.get(n, 0), math.dist(n, pos)))
    d = math.dist(target, pos)
    at = (target[0] + (pos[0] - target[0]) * 28 / d, target[1] + (pos[1] - target[1]) * 28 / d) if d > 28 else pos
    lua("go", round(at[0]), round(at[1]))
    for k in range(60):
        run(5); t += 5
        pos, hp, rockets, walking, left = look(); low = min(low, hp)
        if target not in left or (not walking and k > 4): break
    if target in left:
        give_up[target] = give_up.get(target, 0) + 1
        if give_up[target] == 1:                      # try again from closer in
            lua("go", target[0] + 15, target[1] + 15); run(40); t += 40
            pos, hp, rockets, walking, left = look(); low = min(low, hp)
    nests = [n for n in left if give_up.get(n, 0) < 3]
    print(f"t={t}s at {pos} hp={hp} rockets used {r0 - rockets} left {len(left)}", flush=True)
    if rockets == 0: break
print(f"done: {t}s, rockets used {r0 - rockets}, lowest health {low}, nests left {look()[4]}")
