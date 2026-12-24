"""python lab/idle.py: hands that take from an empty cell or drop into one, over all that spine.plan pastes, a surface at a time; and drills whose mouth is over
nothing. A platform's hub and a planet's own landing pad count as standing."""
import re, sys
sys.path.insert(0, "C:/fk/spine")
from base import *
plan = open(os.path.join(HERE, "spine.plan"), encoding="utf8").read().splitlines()
D = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
on = {}
for l in plan:
    m = re.search(r"paste out/([\w.]+)\.fkp @0,0(?: ghosts)?(?: on ([\w-]+))?", l.split("#")[0])
    if m and m.group(1) not in on.setdefault(m.group(2) or "nauvis", []):
        on[m.group(2) or "nauvis"].append(m.group(1))
bad = 0
for surface, fs in on.items():
    at, hands = {}, []
    for f in fs:
        l = read_layout(os.path.join(OUT, f + ".fkp"))
        for k, e in l.entities.items():
            if "inserter" in e.name:
                hands.append((f, k, e.name, tuple(l.xy(e)), l.dir(e) or 0))
            if "mining-drill" in e.name:
                x, y = l.xy(e)
                dx, dy = D[l.dir(e) or 0]
                hands.append((f, k, e.name, (x, y), l.dir(e) or 0))
            for c in l.cells(CAT, e):
                at.setdefault(tuple(c), e.name)
    if surface.startswith("platform"):
        at |= {c: "hub" for c in rect(-4, -4, 3, 3)}
    for f, k, n, (x, y), d in hands:
        dx, dy = D[d]
        r = 2 if n.startswith("long") else 1
        cs = [("drops", (x + dx * v, y + dy * v)) for v in ([3] if n.startswith("big") else [2])] if "drill" in n else [("takes from", (x + dx * r, y + dy * r)), ("drops into", (x - dx * r, y - dy * r))]
        for what, c in cs:
            a = at.get(c, "nothing")
            if a == "nothing" or a.endswith(("pole", "inserter", "pipe", "lamp", "combinator", "beacon", "land-mine", "to-ground", "substation", "solar-panel")):
                bad += 1
                print(f"{surface} {f} {k} {n} at {x},{y} {what} {c[0]},{c[1]}: {a}")
print(bad, "idle")
