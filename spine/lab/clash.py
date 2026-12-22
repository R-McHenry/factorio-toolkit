"""python lab/clash.py: cells that two different pieces want, over all that spine.plan pastes on Nauvis. A piece written the same in two files (a
pole carried along, the coal belt a column joins) is no clash; one that the plan takes out first is listed with the decon that does it."""
import re, sys
sys.path.insert(0, "C:/fk/spine")
from base import *
plan = open(os.path.join(HERE, "spine.plan"), encoding="utf8").read()
files, outs = [], []
for l in plan.splitlines():
    l = l.split("#")[0]
    m = re.search(r"paste out/([\w.]+\.fkp) @0,0(?: ghosts)?(?: on ([\w-]+))?", l)
    if m and not m.group(2) and m.group(1) not in files:
        files.append(m.group(1))
    m = re.search(r"decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)(?! on)\s*$", l)
    if m:
        outs.append(tuple(map(int, m.groups())))
at, seen = {}, set()
for f in files:
    l = read_layout(os.path.join(OUT, f))
    for k, e in l.entities.items():
        me = (e.name, tuple(l.xy(e)), l.dir(e) or 0)
        for c in l.cells(CAT, e):
            c = tuple(c)
            if c in at and at[c][0] != me and (f, at[c][1]) not in seen and not any(a <= c[0] <= x and b <= c[1] <= y for a, b, x, y in outs):
                seen.add((f, at[c][1]))
                print(c, f, me, "over", at[c][1], at[c][0])
            at[c] = (me, f)
print(len(seen), "pairs of files clash")
