"""python lab/cut.py: every underground pipe and belt of all that spine.plan pastes, planet by planet, with its partner in its own file and the
one it finds when all the files stand together. A piece of another file between the two cuts both lines; no compile sees it."""
import re, sys
sys.path.insert(0, "C:/fk/spine")
from base import *
REACH = {"pipe-to-ground": 10, "underground-belt": 4, "fast-underground-belt": 6, "express-underground-belt": 8}
STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
AXIS = {0: 0, 8: 0, 4: 1, 12: 1}


def pieces(file):
    lay = read_layout(os.path.join(OUT, file))
    for k, e in lay.entities.items():
        if e.name in REACH:
            a = dict(e.attrs or ())
            yield tuple(lay.xy(e)), (e.name, lay.dir(e) or 0, a.get("ug"), file, k)


def partner(at, p, world):
    name, d, ug, file, k = p
    dx, dy = STEP[(d + 8) % 16 if name == "pipe-to-ground" or ug == "out" else d]
    for i in range(1, REACH[name] + 1):
        q = world.get((at[0] + dx * i, at[1] + dy * i))
        if q and q[0] == name and AXIS[q[1]] == AXIS[d]:
            if name == "pipe-to-ground" and q[1] == d:
                continue                          # one that runs the same way is passed by
            return (at[0] + dx * i, at[1] + dy * i), q
    return None, None


plan = open(os.path.join(HERE, "spine.plan"), encoding="utf8").read()
sites = {}
for f, on in re.findall(r"^[^#\n]*paste out/([\w.]+\.fkp) @0,0(?: ghosts)?(?: on ([\w-]+))?", plan, re.M):
    sites.setdefault(on or "nauvis", [])
    if f not in sites[on or "nauvis"]:
        sites[on or "nauvis"].append(f)
bad = 0
for site, files in sites.items():
    if site.startswith("platform") or not files:
        continue
    own = {f: dict(pieces(f)) for f in files}
    world = {}
    for f in files:
        world.update(own[f])
    seen = set()
    for f in files:
        for at, p in own[f].items():
            if world[at][3] != f:
                continue
            mine, all_ = partner(at, p, own[f])[0], partner(at, p, world)
            if mine and all_[0] != mine and all_[1][3] != f and (at, mine) not in seen:
                seen |= {(at, mine), (mine, at)}
                bad += 1
                print(f"{site}: {f} {p[4]} {p[0]} {at} -> {mine} is cut by {all_[1][3]} {all_[1][4]} at {all_[0]}")
print(f"{bad} cut")
