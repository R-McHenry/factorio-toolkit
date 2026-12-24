"""How a train of the bench gains speed and stops: front position every tick or so on a long straight track."""
import game, parts, autosignal, bench, json
from kit import *
m = parts.Rails(); m.run((0, 1, 12), 'S' * 14, True); m.run((0, 1, 4), 'S' * 700, True)
m.stops = [Stop((-28, 1, 12), (-27, -1), 12, 'A0'), Stop((1400, 1, 4), (1399, 3), 4, 'B0')]; T = autosignal.compile(m); game.clear(); print(game.build(T, 'run#1'))
S = bench.Scene('x', 0, 0, [bench.Site('A0', 'A', 0, 0, 1), bench.Site('B0', 'B', 0, 0, 1)], [])
game.lua('BENCH={} rcon.print("ok")'); game.lua(bench.start(S, T, 'run#1', 1, 1).replace('station=p[6]', 'station="B0"') + 'rcon.print("ok")')
Z = game.watch('local t=BENCH["run#1"].trains[1]; return string.format("%.3f|%.4f",t.carriages[1].position.x,t.speed)', 30, 0.1)
rows = [(t - Z[0][0], *map(float, z.split('|'))) for t, z in Z]; json.dump(rows, open('results/speed.json', 'w')); x0 = rows[0][1]
for r in rows[::3]: print(r[0], round(abs(r[1] - x0), 1), round(abs(r[2]), 3))
