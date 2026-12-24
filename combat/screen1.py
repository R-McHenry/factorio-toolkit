"""First screen: what the wall before the guns is worth, and how close the guns should stand. One stage a call: screen1.py STAGE"""
import sys
from bench import *
from designs import design
stage = sys.argv[1]
G = lambda p, rows=1: tuple(("gun", p) for _ in range(rows))                                                    # noqa: E731
D = [design("none", 0, G(4)), design("solid:1", 0, G(4)), design("solid:1", 1, G(4)), design("solid:1", 2, G(4)), design("solid:1", 4, G(4)),
     design("solid:2", 2, G(4)), design("solid:3", 2, G(4)), design("broken:2,6,2", 2, G(4)), design("stagger:1,5,3", 2, G(4)), design("teeth:3", 2, G(4)),
     design("solid:1", 2, G(8)), design("solid:1", 2, G(2)), design("solid:1", 2, G(4, 2)), design("none", 0, G(2)), design("solid:2", 2, G(2, 2))]
rows = ladder(D, stage, seeds=(1, 2, 3), name="screen1")
print(stage); show(rows)
