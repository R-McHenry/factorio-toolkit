"""python lab/strays.py FOLDER [SURFACE]: what stands in a game and is in no file that spine.plan still wants there at the end: scaffolding left over, by kind and place."""
import re, subprocess, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
folder, surface = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "nauvis"
want = {}
for l in open(os.path.join(HERE, "spine.plan"), encoding="utf8"):
    l = l.split("#")[0]
    m = re.search(r"paste out/([\w.]+)\.fkp @0,0(?: ghosts)?(?: on ([\w-]+))?", l)
    if m and (m.group(2) or "nauvis") == surface:
        lay = read_layout(os.path.join(OUT, m.group(1) + ".fkp"))
        want.update({tuple(c): m.group(1) for e in lay.entities.values() for c in lay.cells(CAT, e)})
    m = re.search(r"decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)(?: on ([\w-]+))?", l)
    if m and (m.group(5) or "nauvis") == surface:
        [want.pop(c, None) for c in rect(*map(int, m.groups()[:4]))]
left = {}
for l in subprocess.run([sys.executable, "-m", "fk", "game", "--file", os.path.join(HERE, "lab", "standing.lua"), surface, "--sim", "--folder", folder], capture_output=True, text=True).stdout.splitlines():
    n, *b = l.split(" ")
    if len(b) == 4 and n[0] != "?" and not rect(*map(int, b)) & set(want):
        left.setdefault(n, []).append((int(b[0]), int(b[1])))
for n, ps in sorted(left.items(), key=lambda a: -len(a[1])):
    print(len(ps), n, *sorted(ps)[:14], "..." if len(ps) > 14 else "")
