"""The robot works (150..163,-48) live on plates from l1's little copper field at -45,40, which is worked out by hour 33 or so: no circuits, no robots, and by hour 40 a hundred and fifty builders left out of three hundred. From M10 on the far copper's row at y -18 sends them a branch, round by the north, into their own belt at 115,-49. The way was found by a search over what stood at hour 40 and what M10 and M11 lay down."""
from base import *
way = [("b", (152, -15), (147, -15), "W"), ("b", (146, -15), (146, -26), "N"), ("u", (146, -27), (146, -32), "N"), ("b", (146, -33), (146, -44), "N"), ("u", (146, -45), (146, -50), "N"), ("b", (146, -51), (116, -51), "W"), ("b", (115, -51), (115, -50), "S")]
E = ["s splitter 152,-16 S"]
for kind, (x0, y0), (x1, y1), d in way:
    if kind == "u": E += [f"u{len(E)} underground-belt {x0},{y0} {d} ug=in", f"u{len(E) + 1} underground-belt {x1},{y1} {d} ug=out"]; continue
    sx, sy = STEP[{"N": 0, "E": 4, "S": 8, "W": 12}[d]]
    x, y = x0, y0
    while True:
        E.append(f"b{len(E)} transport-belt {x},{y} {d}")
        if (x, y) == (x1, y1): break
        x, y = x + sx, y + sy
open(os.path.join(OUT, "robot_copper.fkp"), "w").write("fkp 3 robot_copper\n" + "".join(f"e {l}\n" for l in E)); print(len(E))
