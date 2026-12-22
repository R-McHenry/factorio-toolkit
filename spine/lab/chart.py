"""The base from above, a colour a trade: python lab/chart.py X0,Y0,X1,Y1 [FOLDER] [SURFACE] writes %TEMP%/pic/chart.png from what stands"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw
x0, y0, x1, y1 = map(int, sys.argv[1].split(","))
folder = (sys.argv[2:] or [r"C:\fk\.game\spine"])[0]; surface = (sys.argv[3:] or ["nauvis"])[0]
lua = f"""local o = {{}} for _, e in pairs(game.surfaces['{surface}'].find_entities_filtered{{area = {{{{{x0},{y0}}},{{{x1},{y1}}}}}, force = 'player'}}) do
 local b = e.selection_box if e.type ~= 'construction-robot' and e.type ~= 'logistic-robot' then
 o[#o + 1] = string.format('%s,%.0f,%.0f,%.0f,%.0f', e.type == 'entity-ghost' and 'ghost' or e.type, b.left_top.x * 10, b.left_top.y * 10, b.right_bottom.x * 10, b.right_bottom.y * 10) end end rcon.print(table.concat(o, ';'))"""
out = subprocess.run([sys.executable, "-m", "fk", "game", lua, "--sim", "--folder", folder], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": "C:/fk"}).stdout
C = {"transport-belt": (214, 178, 70), "underground-belt": (190, 150, 50), "splitter": (240, 210, 110), "assembling-machine": (70, 130, 190), "furnace": (196, 96, 60), "lab": (170, 110, 200),
     "mining-drill": (120, 100, 70), "inserter": (110, 190, 210), "electric-pole": (150, 150, 150), "roboport": (240, 240, 240), "logistic-container": (90, 200, 120), "container": (130, 110, 90),
     "pipe": (90, 90, 160), "pipe-to-ground": (90, 90, 160), "storage-tank": (60, 60, 150), "fluid-turret": (200, 0, 0), "solar-panel": (30, 50, 110), "accumulator": (60, 90, 140), "boiler": (160, 80, 80),
     "generator": (150, 120, 120), "reactor": (80, 220, 80), "rocket-silo": (220, 220, 200), "ghost": (70, 70, 90), "land-mine": (220, 60, 60), "beacon": (120, 240, 240), "electric-turret": (220, 60, 60),
     "ammo-turret": (220, 60, 60), "spider-vehicle": (255, 80, 255), "spider-leg": (30, 30, 34)}
z = max(2, min(6, 1800 // max(x1 - x0, y1 - y0)))
im = Image.new("RGB", ((x1 - x0) * z, (y1 - y0) * z), (30, 30, 34)); d = ImageDraw.Draw(im)
for r in out.strip().split(";"):
    p = r.rsplit(",", 4)
    if len(p) == 5:
        a, b, c, e = [int(v) / 10 for v in p[1:]]
        d.rectangle([(a - x0) * z, (b - y0) * z, (c - x0) * z - 1, (e - y0) * z - 1], fill=C.get(p[0], (100, 160, 100)))
os.makedirs(os.path.join(os.environ["TEMP"], "pic"), exist_ok=True)
im.save(os.path.join(os.environ["TEMP"], "pic", "chart.png")); print(im.size, out.count(";") + 1)
