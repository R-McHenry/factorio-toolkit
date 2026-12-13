"""Writes ground.txt, the terrain of the story's lab surface as a terrain file (Z1, Z3): no
blocked tiles, no cliffs, iron ore in one box under the drill field. setup.lua makes the same
ground in a game; a read of that game (`fk terrain read`) gives this file back.

    python story/ground.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # the repo

from fk.terrain import Terrain, save

FLOOR = (-70, -60, 130, 40)
ORE = (-40, -36, 30, -10)

if __name__ == "__main__":
    x0, y0, x1, y1 = ORE
    ore = {(x, y): 1000000 for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    here = os.path.dirname(os.path.abspath(__file__))
    save(Terrain("nauvis", FLOOR, {}, {"iron-ore": ore}), os.path.join(here, "ground.txt"))
