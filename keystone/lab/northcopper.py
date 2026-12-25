"""Finds the belt for make_northcopper.py over what stood in the play from the kit at hour 58 (occ.lua's file) and what the plan lays down later; writes ents/northcopper.json."""
import json, sys
from way import *
from make_artillery import way as poles, rect
occ = standing(sys.argv[1]); blocked = {(204, -83)} | set(occ) | later(("art_", "plastic", "quarry", "front", "north", "pocket")) | set(HARD)
G = json.load(open(os.path.join(HERE, "ents", "art_guns.json"))); STANDS = [(33, -222), (6, -214)]
for x, y in [q for v in G.values() for q in v] + STANDS: blocked |= rect(x - 1, y - 1, x + 7, y + 5)
mine = rect(18, -220, 30, -206); PORT = (38, -184); blocked |= mine | rect(PORT[0] - 2, PORT[1] - 2, PORT[0] + 1, PORT[1] + 1)
P = search((24, -205), "S", ((204, -84), "S"), blocked, occ, box=(0, -235, 225, -60)); assert P, "no way"
print(len(P), "steps", sum(h != "b" for _, _, h in P), "undergrounds")
B = blocked | took(P); chain = poles((73, -141), (25, -213), B - mine); print("poles", chain)
near = poles(chain[min(range(len(chain)), key=lambda i: abs(chain[i][0] - PORT[0]) + abs(chain[i][1] - PORT[1]))], (PORT[0] + 2, PORT[1]), B); print("port's", near)
json.dump({"way": P, "poles": chain, "port": near, "at": PORT, "stands": STANDS}, open(os.path.join(HERE, "ents", "northcopper.json"), "w"))
