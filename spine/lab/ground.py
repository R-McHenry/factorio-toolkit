"""python lab/ground.py X0,Y0,X1,Y1: every cell of a box that some file of the plan's takes on Nauvis, a letter a file, for finding a place for the next district"""
import sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))
import re
from base import *
x0, y0, x1, y1 = map(int, sys.argv[1].split(","))
names = [f for f in dict.fromkeys(re.findall(r"paste out/([\w.]+)\.fkp @0,0 ghosts\s*(?:#|$)", open(os.path.join(HERE, "spine.plan"), encoding="utf8").read(), re.M)) if os.path.exists(os.path.join(OUT, f + ".fkp"))]
at, who = {}, {}
for f in names:
    lay = read_layout(os.path.join(OUT, f + ".fkp"))
    for k, e in lay.entities.items():
        if not k.startswith("+stands"):
            for x, y in lay.cells(CAT, e):
                if x0 <= x <= x1 and y0 <= y <= y1:
                    at[x, y] = who.setdefault(f, chr(97 + len(who)) if len(who) < 26 else chr(39 + len(who)))
for y in range(y0, y1 + 1):
    print(f"{y:4d} " + "".join(at.get((x, y), "#" if (x, y) in HARD else ".") for x in range(x0, x1 + 1)))
print({v: k for k, v in who.items()})
