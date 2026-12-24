"""How far the nests are from the start, map by map: the toolkit's kickoff map and some others. python3.12 nests.py SEED ... (0: the kickoff's)"""
import json, sys
from cloud import START, GROW, planner, Oracle
for seed in map(int, sys.argv[1:]):
    gen = json.load(open(planner.KIT_MAP_GEN)); gen["seed"] = seed or gen["seed"]
    with Oracle(name=f"nests{seed}", research="none") as o:
        o._send(START % ("[==[" + json.dumps(gen) + "]==]"))
        ring = sorted(((x, y) for x in range(-14, 14) for y in range(-14, 14)), key=lambda c: max(map(abs, c)))
        for i in range(0, len(ring), 60): o._send(GROW % ("[==[" + json.dumps(ring[i:i + 60]) + "]==]"))
        print(seed, "nests within 100, 150, ... 450 tiles", o._send("""local s = game.surfaces.cloud local out = {} for r = 100, 450, 50 do out[#out + 1] = s.count_entities_filtered{type = 'unit-spawner', position = {0, 0}, radius = r} end
rcon.print(table.concat(out, ' ') .. ' trees within 450: ' .. s.count_entities_filtered{type = 'tree', position = {0, 0}, radius = 450} .. ' water ' .. s.count_tiles_filtered{name = {'water', 'deepwater'}, position = {0, 0}, radius = 450})"""), flush=True)
