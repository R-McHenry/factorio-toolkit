"""Second screen: what shoots. Guns, lasers, flamethrowers, mines and their mixtures, at each stage that has them. screen2.py STAGE ..."""
import sys
from bench import *
from designs import design
g, l, f = (lambda p: ("gun", p)), (lambda p: ("laser", p)), (lambda p: ("flame", p))
S = "solid:1"
GUNS = [design(S, 2, (g(4),)), design(S, 2, (g(2),)), design(S, 2, (g(2), g(2))), design("solid:2", 3, (g(2), g(2), g(2)))]
MINES = [design("none", 0, (g(4),), mines=2), design(S, 2, (g(4),), mines=4), design(S, 2, (g(4),), mines=8), design(S, 2, (g(8),), mines=8)]
FLAME = [design(S, 2, (f(16),)), design(S, 2, (f(8),)), design(S, 2, (g(8), f(16))), design(S, 2, (g(4), f(16))), design(S, 2, (g(4), f(8))), design(S, 2, (g(2), f(8))),
         design("none", 0, (g(4), f(8))), design("solid:2", 2, (g(4), f(8))), design("solid:2", 6, (g(4), f(8))), design(S, 2, (f(8), g(4))), design(S, 2, (g(4), f(4)))]
LASER = [design(S, 2, (l(4),)), design(S, 2, (l(2),)), design(S, 2, (l(2), l(2))), design(S, 2, (l(4), f(16))), design(S, 2, (l(4), f(8))), design("solid:2", 6, (l(4), f(8)))]
SETS = {"green": GUNS, "black": GUNS + MINES + FLAME, "blue": GUNS + MINES + FLAME + LASER, "yellow": GUNS + MINES + FLAME + LASER}
SIZES = {"green": (100, 200, 283, 400, 566, 800), "black": (50, 100, 141, 200, 283, 400, 566, 800), "blue": (50, 71, 100, 141, 200, 283, 400, 566, 800),
         "yellow": (25, 35, 50, 71, 100, 141, 200, 283, 400, 566)}
if __name__ == "__main__":
    for stage in sys.argv[1:]:
        t = time.time()
        rows = ladder(SETS[stage], stage, sizes=SIZES[stage], name="screen2")
        print(stage, f"{len(rows)} cases {time.time() - t:.0f} s"); show(rows); sys.stdout.flush()
