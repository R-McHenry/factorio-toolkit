"""Third screen: flamethrowers in front, and what to put round them. screen3.py STAGE ..."""
import sys
from bench import *
from designs import design
f, g, l = (lambda p: ("flame", p)), (lambda p: ("gun", p)), (lambda p: ("laser", p))
D = [design("none", 0, (f(8), g(4))), design("none", 0, (f(8), g(8))), design("none", 0, (f(8), l(8))), design("none", 0, (f(8), l(4))), design("none", 0, (f(12), g(4))),
     design("solid:1", 6, (f(8), g(4))), design("solid:2", 6, (f(8), g(4))), design("solid:2", 10, (f(8), g(4))), design("solid:2", 6, (f(8), l(4))), design("solid:1", 2, (f(12), g(4))),
     design("solid:1", 2, (f(6), g(4))), design("solid:1", 2, (f(4), g(4))), design("solid:1", 2, (f(8), f(8), g(4))), design("solid:1", 2, (f(8), g(4), l(4))), design("solid:1", 2, (f(8), l(8))),
     design("none", 0, (f(8), g(8)), mines=4), design("none", 0, (f(12), g(8)), mines=4), design("none", 0, (f(8), g(4)), mines=8), design("solid:1", 2, (f(8), g(4)), mines=4), design("none", 0, (f(16), g(8)), mines=8)]
SIZES = {"blue": (100, 200, 400, 800), "yellow": (50, 100, 200, 400, 800)}
if __name__ == "__main__":
    for stage in sys.argv[1:]:
        t = time.time(); rows = ladder(D, stage, sizes=SIZES[stage], name="screen3")
        print(stage, f"{len(rows)} cases {time.time() - t:.0f} s"); show(rows); sys.stdout.flush()
