"""Reads the ground of a planet on the bench (the run's map seed) into ground-PLANET.txt: python survey.py PLANET X0,Y0,X1,Y1"""
import os, sys
from fk.api import write_terrain
from fk.planner.game import attach
from fk.terrain.read import read_terrain
planet, area = sys.argv[1], tuple(map(int, sys.argv[2].split(",")))
folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".game", "spine-lab")
t = read_terrain(attach(folder), area, planet)
write_terrain(t, f"ground-{planet}.txt")
print({k: len(v) for k, v in t.resources.items()}, {k: len(v) for k, v in t.blocked.items()}, len(t.cliffs), {k: len(v) for k, v in t.rocks.items()})
