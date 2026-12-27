"""Keep the ground of the western island: python3.12 keystone/bench/fulg_site_ground.py  -> keystone/fields/fulg_base.ground
(`fk terrain read` has no word for another surface than Nauvis, so the call is made here.)"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.game.game import Game
from fk.planner.play import on_surface
from fk.terrain.read import read_terrain
from fk.terrain import file as tfile
from fk.cli import _game, _parser, _game_args
p = _parser("x", "x"); _game_args(p, saves=True)
game = on_surface(_game(p.parse_args(["--sim", "--folder", os.path.join(ROOT, ".game", "fulg")])), "fulgora")
t = read_terrain(game, (-450, -260, -101, 235))
tfile.save(t, os.path.join(ROOT, "keystone", "fields", "fulg_base.ground"))
print(t.surface, len(t.blocking()), "blocked", len(t.cliffs), "cliffs", {k: len(v) for k, v in t.resources.items()}, len(t.ungenerated), "ungenerated")
