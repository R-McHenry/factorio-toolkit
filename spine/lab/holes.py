"""python lab/holes.py: a cut of a few cells in a standing belt or pipe must be filled by the pastes that directly follow it in the plan, before any wait. Else the line
stays open: the fourth iron column once cut the coal at two cells whose splitters lay in another file."""
import re, sys
sys.path.insert(0, "C:/fk/spine")
from base import *
WAY = {"transport-belt", "underground-belt", "splitter", "pipe", "pipe-to-ground"}
lines = [(i + 1, l.split("#")[0].strip()) for i, l in enumerate(open(os.path.join(HERE, "spine.plan"), encoding="utf8"))]
PASTE = re.compile(r"paste out/([\w.]+\.fkp) @0,0(?: ghosts)?(?: on ([\w-]+))?$")
laid, order, n = {}, [], 0


def covers(f):
    lay = read_layout(os.path.join(OUT, f))
    return {tuple(c): e.name for e in lay.entities.values() for c in lay.cells(CAT, e)}


for _, l in lines:
    m = PASTE.search(l)
    if m:
        for c, name in covers(m[1]).items():
            laid.setdefault((m[2] or "nauvis", c), []).append((m[1], name))
for k, (i, l) in enumerate(lines):
    m = re.search(r"decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)(?: on ([\w-]+))?$", l)
    if not m:
        continue
    site, box = m[5] or "nauvis", list(map(int, m.groups()[:4]))
    if (box[2] - box[0] + 1) * (box[3] - box[1] + 1) > 4:       # more is something taken down for good
        continue
    cut = {c for c in rect(*box) if any(name in WAY for _, name in laid.get((site, c), ()))}
    filled = set()
    for _, t in lines[k + 1:]:
        p = PASTE.search(t)
        if p:
            filled |= set(covers(p[1]))
        elif re.match(r"(when|at|\])\b|\]", t):
            break
    if cut - filled:
        n += 1
        print(f"line {i}: {l}: stays open; pieces for it in {sorted({f for c in cut - filled for f, _ in laid[site, c]})}")
print(n, "cuts stay open")
