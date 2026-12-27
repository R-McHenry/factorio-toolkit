"""Where the spider stands and which turret block it puts down, step by step, to clear each nest group.
A step keeps the spider at least SAFE from every living worm (its robots die when worms shoot at it: that is what killed
the block at 502,-189) and takes the block that covers the most of what is still alive within a turret's reach.
    python3.12 clear_gen.py   -> out/n*_*.fkp and steps.py (STEPS = {group: [(stand, fkp name, cells)]})"""
import os, math, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); sys.path.insert(0, ROOT)
from fk.api import *
G = read_terrain(os.path.join(ROOT, "keystone", "fields", "middle.ground"))
OFF = set(G.blocking()) | set(G.cliffs)
NAT = set(G.trees) | {c for v in G.rocks.values() for c in v}
WORMS = sorted(G.nests["small-worm-turret"])
SPAWN = sorted(set(G.nests.get("biter-spawner", ())) | set(G.nests.get("spitter-spawner", ())))
SAFE, REACH, BOT = 30.5, 17.5, 20          # worm reaches 25; turret 18; the spider's robots 21 (a square)
GROUPS = {"n5": (488, -40), "n4": (502, -191), "n3": (478, -258), "n2": (224, -261), "n1": (91, -275)}

def near(p, pts, r): return [q for q in pts if math.dist(p, q) <= r]
def cells(x0, y0, nx, ny): return [(x0 + 2 * i, y0 + 2 * j) for i in range(nx) for j in range(ny)]
def clear_of(c):
    return all((c[0] - 1 + i, c[1] - 1 + j) not in OFF for i in (0, 1) for j in (0, 1))

def mags_json(n):
    return "'[{\"id\":{\"name\":\"firearm-magazine\"},\"items\":{\"in_inventory\":[{\"inventory\":1,\"stack\":0,\"count\":%d}]}}]'" % n

def solve(group, centre, size=(3, 6)):
    worms, spawn = near(centre, WORMS, 30), near(centre, SPAWN, 30)
    steps = []
    stands = [(x, y) for x in range(int(centre[0]) - 45, int(centre[0]) + 46, 2) for y in range(int(centre[1]) - 45, int(centre[1]) + 46, 2)]
    while worms or spawn:
        best = None
        targets = [(q, 3) for q in worms] + [(q, 1) for q in spawn]
        for nx, ny in (size, (size[1], size[0])):
            for x0 in range(int(centre[0]) - 30, int(centre[0]) + 30, 2):
                for y0 in range(int(centre[1]) - 30, int(centre[1]) + 30, 2):
                    bl = cells(x0, y0, nx, ny)
                    cover = {q: sum(1 for c in bl if math.dist(c, q) <= REACH) for q, _ in targets}
                    score = sum(w * min(cover[q], 8) for q, w in targets)
                    if score < 6 or (best and score <= best[0]): continue
                    if any(not clear_of(c) or any(math.dist(c, q) < 3.5 for q, _ in targets) for c in bl): continue
                    mid = (x0 + nx - 1, y0 + ny - 1)
                    ok = [s for s in stands if all(math.dist(s, w) >= SAFE for w in near(s, WORMS, 40) if w in worms or w not in near(centre, WORMS, 30))
                          and all(max(abs(c[0] - s[0]), abs(c[1] - s[1])) <= BOT for c in bl) and s not in OFF and s not in bl]
                    if not ok: continue
                    stand = min(ok, key=lambda s: (math.dist(s, mid), s[0]))
                    best = (score, stand, bl, cover)
        if not best: break
        score, stand, bl, cover = best
        killed_w = [q for q in worms if cover[q] >= 3]; killed_s = [q for q in spawn if cover[q] >= 2]
        if not killed_w and not killed_s: break
        steps.append((stand, bl))
        worms = [q for q in worms if q not in killed_w]; spawn = [q for q in spawn if q not in killed_s]
    return steps, worms, spawn

os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
out = {}
for g, c in GROUPS.items():
    steps, lw, ls = solve(g, c, (3, 4) if g == "n2" else (3, 6))
    res = []
    for i, (stand, bl) in enumerate(steps):
        name = f"{g}_{i}"
        lines = [f"fkp 3 {name}"] + [f"e {name}/e{k} gun-turret {x},{y} items={mags_json(10)}" for k, (x, y) in enumerate(bl)]
        open(os.path.join(HERE, "out", name + ".fkp"), "w").write("\n".join(lines) + "\n")
        res.append((stand, name, bl))
        nat = sum(1 for x, y in bl for i in (0, 1) for j in (0, 1) if (x - 1 + i, y - 1 + j) in NAT)
        print(g, i, "stand", stand, "block", bl[0], bl[-1], "nature", nat)
    print(g, "left", lw, ls)
    out[g] = res
open(os.path.join(HERE, "steps.py"), "w").write("STEPS = " + repr(out) + "\n")
