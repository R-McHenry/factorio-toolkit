"""Writes rockets/test.plan (a private game: rocketry and 200 rockets given): where the spider stands to shoot each nest
group from outside the worms' reach (25; its launchers reach 36).   python3.12 keystone/opening/rockets/gen.py"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); sys.path.insert(0, ROOT)
from fk.api import *
G = read_terrain(os.path.join(ROOT, "keystone", "fields", "middle.ground"))
WORMS = sorted(G.nests["small-worm-turret"])
ALL = WORMS + sorted(set(G.nests["biter-spawner"]) | set(G.nests["spitter-spawner"]))
def stands(c):
    left = [q for q in ALL if math.dist(q, c) <= 32]; out = []
    while left:
        best = max(((x, y) for x in range(c[0] - 70, c[0] + 71, 2) for y in range(c[1] - 70, c[1] + 71, 2)
                    if all(math.dist((x, y), w) >= 29 for w in WORMS)),
                   key=lambda s: (sum(math.dist(s, q) <= 35 for q in left), -math.dist(s, (8, 8))))
        hit = [q for q in left if math.dist(best, q) <= 35]
        if not hit: break
        out.append(best); left = [q for q in left if q not in hit]
    return out
ORDER = [("n5", (488, -40), []), ("n4", (502, -191), [(468, -100)]), ("n3", (478, -258), []), ("n2", (224, -261), [(440, -230), (300, -215), (200, -215)]), ("n1", (91, -275), [(150, -250), (130, -335)])]
S = "game --file spider.lua"
def go(*p): return [f"{S} go " + " ".join(f"{x},{y}" for x, y in p), "at +3s", "when arrived kit-spider"]
lines = []
for g, c, via in ORDER:
    st = stands(c); print(g, st)
    if via: lines += go(*via)
    for s in st: lines += go(s) + ["at +25s"]
    lines += [f"game --file done.lua {g}"]
open(os.path.join(HERE, "test.plan"), "w").write("\n".join(["# TEST (private game): rocketry and 200 rockets given; the spider shoots the five nest groups", "from start",
    "on mon repeat 2s when time >= 1s do game --file mon.lua", "[", "  game --file give.lua", "  at +5s", *["  " + l for l in lines], "  stop", "]", "end +15m"]) + "\n")
