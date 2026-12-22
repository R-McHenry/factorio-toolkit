"""Where a layout stands with every piece on ground that takes it, nearest a wish: python lab/footing.py BENCH SURFACE LAYOUT X,Y [REACH]"""
import os, subprocess, sys
sys.path.insert(0, "C:/fk/spine")
from base import *
bench, surface, name, at = sys.argv[1:5]; r = int((sys.argv[5:] or [25])[0]); X, Y = map(int, at.split(","))
l = read_layout(os.path.join(OUT, name + ".fkp")); mine = {tuple(c) for e in l.entities.values() for c in l.cells(CAT, e)}
x0, y0 = X - r + min(x for x, y in mine), Y - r + min(y for x, y in mine); x1, y1 = X + r + max(x for x, y in mine), Y + r + max(y for x, y in mine)
lua = f"""local s = game.surfaces['{surface}'] for y = {y0}, {y1} do local o = {{}} for x = {x0}, {x1} do
 o[#o + 1] = s.can_place_entity{{name = 'small-electric-pole', position = {{x + 0.5, y + 0.5}}, force = 'player', build_check_type = defines.build_check_type.ghost_revive}} and '.' or '~' end rcon.print(table.concat(o)) end"""
out = subprocess.run([sys.executable, "-m", "fk", "game", lua, "--sim", "--folder", rf"C:\fk\.game\spine-{bench}"], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": "C:/fk"}).stdout.split("\n")
bad = {(x0 + i, y0 + j) for j, row in enumerate(out[:y1 - y0 + 1]) for i, c in enumerate(row) if c == "~"}
res = sorted((sum((x + a, y + b) in bad for a, b in mine), abs(x - X) + abs(y - Y), x, y) for x in range(X - r, X + r + 1) for y in range(Y - r, Y + r + 1))
print("pieces' cells on bad ground, distance, x, y:", res[:6])
