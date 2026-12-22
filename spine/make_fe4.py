from base import *
from make_lantern import ent
ent("fe4", [f"fast-underground-belt {x},{y} S ug={k}" for x, a, b in ((63, 33, 39), (76, 32, 38)) for y, k in ((a, "in"), (b, "out"))])
district("fe4", pole=WOOD, box=(57, 32, 99, 107), keep=rect(57, 42, 57, 96) | rect(57, 34, 99, 39))
