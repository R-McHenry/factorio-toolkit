"""python lab/before.py: hands that stand before the machine they serve. A hand that takes from something mixed (a hold, a belt of many) before its machine
is there picks up what lies first and holds it for ever: it wants a filter, a condition, or to come with its machine. Read in the order spine.plan pastes.
Hands the router laid (~net/...) are left out: their belt carries what the net says and nothing else."""
import re, sys
sys.path.insert(0, "C:/fk/spine")
from base import *
plan = open(os.path.join(HERE, "spine.plan"), encoding="utf8").read().splitlines()
D = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
order = {}
for l in plan:
    m = re.search(r"paste out/([\w.]+)\.fkp @0,0(?: ghosts)?(?: on ([\w-]+))?", l.split("#")[0])
    if m and m.group(1) not in order.setdefault(m.group(2) or "nauvis", []):
        order[m.group(2) or "nauvis"].append(m.group(1))
bad = 0
for surface, fs in order.items():
    first, hands = {}, {}
    for i, f in enumerate(fs):
        l = read_layout(os.path.join(OUT, f + ".fkp"))
        for k, e in l.entities.items():
            for c in l.cells(CAT, e):
                first.setdefault(tuple(c), (i, f, e.name))
            if "inserter" in e.name:
                hands.setdefault(tuple(l.xy(e)), (i, f, k, e, l.dir(e) or 0))
    for (x, y), (i, f, k, e, d) in hands.items():
        r = 2 if e.name.startswith("long") else 1
        dx, dy = D[d]
        to = first.get((x - dx * r, y - dy * r))
        off = first.get((x + dx * r, y + dy * r), (0, "", "hub" if surface.startswith("platform") else "nothing"))[2]
        mixed = off.endswith(("belt", "splitter", "to-ground", "chest", "hub", "pad", "nothing"))       # a machine gives one thing only
        told = re.search(r"filter|condition", str(vars(e)) if hasattr(e, "__dict__") else str(e))
        if to and to[0] > i and mixed and not told and not k.startswith("~"):
            bad += 1
            print(f"{surface} {f} {k} {e.name} at {x},{y} takes from {off} for the {to[2]} of {to[1]}, pasted later")
print(bad, "hands before their machine, with no filter")
