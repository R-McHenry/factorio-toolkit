"""Keep the ground round Aquilo's landing place: python3.12 keystone/bench/aqui_ground.py  -> keystone/fields/aqui_base.ground
(a planner in .game/aqb on the run's seed: `fk sim start --kickoff --folder .game/aqb`; the surface is made here if
no one has been there, a ring of chunks a call: one call for all outlasts the link)"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.planner.play import on_surface
from fk.terrain.read import read_terrain
from fk.terrain import file as tfile
from fk.cli import _game, _parser, _game_args
p = _parser("x", "x"); _game_args(p, saves=True)
args = p.parse_args(["--sim", "--folder", os.path.join(ROOT, ".game", "aqb")])
game = _game(args)
for r in range(1, 21):
    game.lua("local s = game.planets.aquilo.surface or game.planets.aquilo.create_surface() "
             "s.request_to_generate_chunks({0, 0}, %d) s.force_generate_chunk_requests()" % r)
game = on_surface(game, "aquilo")
t = read_terrain(game, (-640, -640, 639, 639))
tfile.save(t, os.path.join(ROOT, "keystone", "fields", "aqui_base.ground"))
print(t.surface, sum(map(len, t.blocked.values())), "water", {k: len(v) for k, v in t.resources.items()}, len(t.ungenerated), "ungenerated")
