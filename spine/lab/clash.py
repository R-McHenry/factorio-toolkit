"""python lab/clash.py: cells that two different pieces want, over all that spine.plan pastes, planet by planet. A piece written the same in two files (a
pole carried along, the coal belt a column joins) is no clash; one that the plan takes out first is left out of the count."""
import re, sys
sys.path.insert(0, "C:/fk/spine")
from base import *
plan = open(os.path.join(HERE, "spine.plan"), encoding="utf8").read()
files, outs, n = {}, {}, 0
for l in plan.splitlines():
    l = l.split("#")[0]
    m = re.search(r"paste out/([\w.]+\.fkp) @0,0(?: ghosts)?(?: on ([\w-]+))?", l)
    if m and m[1] not in files.setdefault(m[2] or "nauvis", []):
        files[m[2] or "nauvis"].append(m[1])
    m = re.search(r"decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)(?: on ([\w-]+))?\s*$", l)
    if m:
        outs.setdefault(m[5] or "nauvis", []).append(tuple(map(int, m.groups()[:4])))
for site, names in files.items():
    at, seen = {}, set()
    for f in names:
        l = read_layout(os.path.join(OUT, f))
        for k, e in l.entities.items():
            me = (e.name, tuple(l.xy(e)), l.dir(e) or 0)
            for c in l.cells(CAT, e):
                c = tuple(c)
                if c in at and at[c][0] != me and (f, at[c][1]) not in seen and not any(a <= c[0] <= x and b <= c[1] <= y for a, b, x, y in outs.get(site, ())):
                    seen.add((f, at[c][1]))
                    print(f"{site} {c} {f} {me} over {at[c][1]} {at[c][0]}")
                at[c] = (me, f)
    n += len(seen)
print(n, "pairs of files clash")
