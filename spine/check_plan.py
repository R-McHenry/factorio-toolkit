"""Walks spine.plan's pastes and decons in the order they are written, on paper, and says where a paste lands on
something else that still stands, and which of a paste's poles would join nothing.
    python check_plan.py"""
import re
from base import *
stand = {}                       # cell -> (name, origin, file)
at = {}                          # (name, origin) -> cells


def put(f):
    lay, hits = read_layout(os.path.join(HERE, "out", f)), {}
    for k, e in lay.entities.items():
        me = (e.name, tuple(lay.xy(e)))
        cs = [tuple(c) for c in lay.cells(CAT, e)]
        for c in cs:
            old = stand.get(c)
            if old and old[:2] != me and not (CAT.size(e.name) == CAT.size(old[0]) and "belt" in e.name + "x" and "belt" in old[0]):
                hits.setdefault((old[2], old[0], e.name), []).append(c)
        for c in cs:
            stand[c] = me + (stand[c][2] if c in stand and stand[c][:2] == me else f,)
        at[me] = cs
    for (src, old, new), cs in hits.items():
        print(f"{f}: {new} on {old} of {src} at {sorted(set(cs))[:4]} ({len(set(cs))} cells)")


def take(x0, y0, x1, y1):
    gone = {stand[c][:2] for c in rect(x0, y0, x1, y1) if c in stand}
    for me in gone:
        for c in at[me]:
            if c in stand and stand[c][:2] == me:
                del stand[c]


put("kit.fkp")
for line in open(os.path.join(HERE, "spine.plan")):
    line = line.split("#")[0]
    for m in re.finditer(r"paste out/(\S+\.fkp)|decon (-?\d+),(-?\d+),(-?\d+),(-?\d+)", line):
        put(m[1]) if m[1] else take(*map(int, m.groups()[1:]))
print(len(at), "entities at the end")
