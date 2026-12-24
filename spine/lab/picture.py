"""python lab/picture.py OUT.png [SURFACE] [SCALE] [X0,Y0,X1,Y1]: all that spine.plan pastes on a surface, as it stands at the end, a colour a kind.
With --game FOLDER what stands in that game now, ghosts darker."""
import re, subprocess, sys
FOLDER = sys.argv.pop(sys.argv.index("--game") + 1) if "--game" in sys.argv else None
if FOLDER:
    sys.argv.remove("--game")
sys.path.insert(0, "C:/fk/spine")
from base import *
from PIL import Image, ImageDraw
out, surface = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "nauvis"
sc = int(sys.argv[3]) if len(sys.argv) > 3 else 4
KIND = [("transport-belt", (232, 190, 60)), ("underground", (190, 140, 30)), ("splitter", (255, 225, 120)), ("inserter", (90, 160, 90)), ("furnace", (214, 110, 60)), ("foundry", (214, 110, 60)),
        ("assembling", (70, 120, 200)), ("chemical", (150, 90, 190)), ("refinery", (150, 90, 190)), ("electromagnetic", (90, 90, 220)), ("cryogenic", (120, 200, 230)), ("biochamber", (120, 190, 70)),
        ("lab", (235, 235, 245)), ("beacon", (120, 220, 200)), ("pole", (170, 90, 60)), ("substation", (170, 90, 60)), ("pipe", (110, 170, 190)), ("tank", (110, 170, 190)), ("drill", (170, 150, 110)),
        ("chest", (200, 200, 90)), ("roboport", (240, 150, 190)), ("silo", (245, 245, 245)), ("land-mine", (150, 50, 50)), ("turbine", (140, 140, 150)), ("engine", (140, 140, 150)), ("reactor", (90, 230, 90)),
        ("exchanger", (160, 120, 120)), ("wall", (120, 120, 120)), ("turret", (200, 60, 60)), ("solar", (40, 60, 120)), ("accumulator", (90, 110, 140))]
gone, seen = set(), {}
if FOLDER:
    for l in subprocess.run([sys.executable, "-m", "fk", "game", "--file", os.path.join(HERE, "lab", "standing.lua"), surface, "--sim", "--folder", FOLDER], capture_output=True, text=True).stdout.splitlines():
        n, *b = l.split(" ")
        if len(b) == 4:
            seen.update({c: n for c in rect(*map(int, b))})
for l in () if FOLDER else open(os.path.join(HERE, "spine.plan"), encoding="utf8"):
    l = l.split("#")[0]
    m = re.search(r"paste out/([\w.]+)\.fkp @0,0(?: ghosts)?(?: on ([\w-]+))?", l)
    if m and (m.group(2) or "nauvis") == surface:
        lay = read_layout(os.path.join(OUT, m.group(1) + ".fkp"))
        for e in lay.entities.values():
            for c in lay.cells(CAT, e):
                seen[tuple(c)] = e.name
    m = re.search(r"decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)(?: on ([\w-]+))?", l)
    if m and (m.group(5) or "nauvis") == surface:
        for c in rect(*map(int, m.groups()[:4])):
            seen.pop(c, None)
box = list(map(int, sys.argv[4].split(","))) if len(sys.argv) > 4 else [min(c[0] for c in seen) - 2, min(c[1] for c in seen) - 2, max(c[0] for c in seen) + 2, max(c[1] for c in seen) + 2]
im = Image.new("RGB", ((box[2] - box[0] + 1) * sc, (box[3] - box[1] + 1) * sc), (38, 36, 34))
d = ImageDraw.Draw(im)
for (x, y), n in seen.items():
    if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
        col = next((c for k, c in KIND if k in n), (200, 0, 200))
        col = tuple(v // 3 for v in col) if n[0] == "?" else col
        X, Y = (x - box[0]) * sc, (y - box[1]) * sc
        d.rectangle((X, Y, X + sc - 1 - (sc > 3), Y + sc - 1 - (sc > 3)), fill=col)
im.save(out)
print(im.size, box)
