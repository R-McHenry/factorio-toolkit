"""python lab/fed.py [FILE ...]: ribs that stand before their feed does. For every belt that enters a rib from the bus, the first line of spine.plan at which
a way back to a hand or a drill that loads it stands, if that is later than the rib's own (further down, or in another track)."""
import re, sys
sys.path.insert(0, "C:/fk/spine")
from base import *
plan = open(os.path.join(HERE, "spine.plan"), encoding="utf8").read().splitlines()
line = {}
for i, l in enumerate(plan, 1):
    m = re.search(r"paste out/([\w.]+)\.fkp @0,0(?: ghosts)?(?: on ([\w-]+))?", l.split("#")[0])
    if m and not m.group(2):
        line.setdefault(m.group(1), i)
D = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
REACH = {"underground-belt": 5, "fast-underground-belt": 7, "express-underground-belt": 9}
at, ribs = {}, {}
for f in sorted(line, key=line.get):
    l = read_layout(os.path.join(OUT, f + ".fkp"))
    for k, e in l.entities.items():
        if e.name.endswith(("transport-belt", "underground-belt", "splitter")):
            cs = sorted(tuple(c) for c in l.cells(CAT, e))
            for c in cs:
                if c not in at:
                    at[c] = (e.name, l.dir(e) or 0, e.attr("ug"), cs, f)
                if not f.startswith("spine_") and c[0] in (92, 142, 154) and (l.dir(e) or 0) in (4, 12):
                    ribs.setdefault(f, {})[c] = l.dir(e)


def feeders(c):
    name, d, ug, cs, _ = at[c]
    out = []
    if ug == "output" or ug == "out":
        dx, dy = D[d]
        for n in range(1, REACH[name] + 1):
            q = (c[0] - dx * n, c[1] - dy * n)
            if q in at and at[q][0] == name and at[q][1] == d and at[q][2] in ("input", "in"):
                return [q]
        return []
    for q in cs:
        for dx, dy in D.values():
            p = (q[0] - dx, q[1] - dy)
            if p in at and p not in cs and D[at[p][1]] == (dx, dy) and at[p][2] not in ("input", "in") and (dx, dy) != tuple(-v for v in D[d]) and ("splitter" not in name or (dx, dy) == D[d]):
                out.append(p)
    return out


drops = {}                                  # cell: the first line whose paste has a hand or a drill drop on it
for f in sorted(line, key=line.get):
    l = read_layout(os.path.join(OUT, f + ".fkp"))
    for k, e in l.entities.items():
        if "inserter" in e.name or "mining-drill" in e.name:
            x, y = l.xy(e)
            dx, dy = D[l.dir(e) or 0]
            for n in ([-2, -1] if "inserter" in e.name else [2, 3]):
                drops.setdefault((x + dx * n, y + dy * n), line[f])
for f in sys.argv[1:] or sorted(ribs, key=line.get):
    for c, d in sorted(ribs.get(f, {}).items()):
        if c[0] not in (92, 142, 154) or d != (12 if c[0] < 94 else 4):
            continue
        # the earliest line at which a way back to a source stands: a widest path, by the latest file on it
        best, todo, first = {c: line[at[c][4]]}, [c], None
        while todo:
            todo.sort(key=best.get)
            p = todo.pop(0)
            if p in drops:
                first = max(best[p], drops[p])
                break
            for q in feeders(p):
                v = max(best[p], line[at[q][4]])
                if v < best.get(q, 9e9):
                    best[q] = v
                    todo.append(q)
        if first is None or first > line[f]:
            print(f"{f} (line {line[f]}) {c}: fed first by line {first}" + (f" {plan[first - 1].strip()[:60]}" if first else ""))
