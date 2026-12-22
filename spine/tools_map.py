"""Draws the surveyed ground (lua/ground_rle.lua's file) as an image: python tools_map.py FILE X0 Y0 OUT.png [SCALE]"""
import re, sys
from PIL import Image, ImageDraw
f, x0, y0, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
sc = int(sys.argv[5]) if len(sys.argv) > 5 else 1
C = {'.': (206, 186, 140), '~': (52, 98, 140), '^': (90, 60, 40), 't': (110, 140, 80), 'r': (130, 125, 120), 'i': (40, 90, 200),
     'c': (220, 110, 40), 's': (150, 150, 110), 'o': (20, 20, 20), 'u': (60, 220, 60), 'a': (180, 0, 180), 'E': (230, 20, 20), 'x': (255, 0, 255)}
rows = []
for l in open(f):
    r = []
    for n, c in re.findall(r'(\d+)(\D)', l.rstrip('\n')):
        r += [c] * int(n)
    rows.append(r)
w, h = len(rows[0]), len(rows)
im = Image.new('RGB', (w, h))
im.putdata([C[c] for r in rows for c in r])
im = im.resize((w * sc, h * sc), 0)
d = ImageDraw.Draw(im)
step = 100 if w > 400 else 20
for x in range(-(-x0 // step) * step, x0 + w, step):
    d.line([((x - x0) * sc, 0), ((x - x0) * sc, h * sc)], fill=(255, 255, 255) if x else (255, 0, 0)); d.text(((x - x0) * sc + 2, 2), str(x), fill=(0, 0, 0))
for y in range(-(-y0 // step) * step, y0 + h, step):
    d.line([(0, (y - y0) * sc), (w * sc, (y - y0) * sc)], fill=(255, 255, 255) if y else (255, 0, 0)); d.text((2, (y - y0) * sc + 2), str(y), fill=(0, 0, 0))
im.save(out)
