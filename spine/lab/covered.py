"""What stands out of every gun's reach: pieces of the plan on Nauvis by tens of cells, with no gun turret within its eighteen (lasers come late and are not counted). Two spitters in
such a corner ate belts for an hour, as fast as the robots laid them. python lab/covered.py [LEAST=25]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
from make_all import ORDER
guns, all_ = [], {}
for n in ORDER:
    if n in ("lantern", "swallow", "guns") or n.startswith(("vulc", "fulg", "gleba", "aquilo", "albatross", "starter")):
        continue
    for p in files(n):
        lay = read_layout(p)
        for e in lay.entities.values():
            x, y = lay.xy(e)
            if e.name == "gun-turret":
                guns.append((x, y))
            elif e.name not in ("land-mine", "laser-turret") and "electric-pole" not in e.name:
                all_[x, y] = os.path.basename(p)[:-4]
tens = {}
for (x, y), f in all_.items():
    if not any((x - a) ** 2 + (y - b) ** 2 <= 324 for a, b in guns):
        tens.setdefault((x // 20 * 20, y // 20 * 20), {}).setdefault(f, []).append((x, y))
for k, v in sorted(tens.items(), key=lambda t: -sum(map(len, t[1].values()))):
    n = sum(map(len, v.values()))
    if n >= int(sys.argv[1] if len(sys.argv) > 1 else 25):
        print(n, k, *(f"{f} {len(c)}" for f, c in sorted(v.items(), key=lambda t: -len(t[1]))[:3]))
print(len(guns), "guns", len(all_), "pieces", sum(len(c) for v in tens.values() for c in v.values()), "out of reach")
