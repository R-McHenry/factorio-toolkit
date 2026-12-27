"""Compiles the district's coal line round everything else:  python3.12 link_make.py  -> link.fkp"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
g = read_terrain(os.path.join(ROOT, "keystone", "fields", "east.ground"))
off = set(g.blocking()) | set(g.cliffs) | {c for cells in g.rocks.values() for c in cells}
for f in ("power.fkp", os.path.join(ROOT, ".game", "mod", "iron-east-first.fkp")):
    for line in open(os.path.join(HERE, f)):
        if line.startswith("e "):
            x, y = map(float, line.split(" ")[3].split(",")[:2])
            off |= {(int(x) + i, int(y) + j) for i in range(-2, 3) for j in range(-2, 3)} if ("engine" in line) else {(int(x) + i, int(y) + j) for i in (-1, 0, 1) for j in (-1, 0, 1)} if ("boiler" in line or "drill" in line or "furnace" in line) else {(int(x), int(y))}
off |= {(x, y) for x in range(429, 447) for y in range(-91, -85)}        # the plates' chests
d = elaborate(os.path.join(HERE, "link.fk")); t = asks(d)
off -= set()
r = route(d, standing_layout(d), t, options=Options(keep_off=frozenset(off), effort=Scoped(default=Effort(ground=True, tier="transport-belt"))))
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print(x.code, x.where, x.msg[:300])
print(j.verdict.line())
write_layout(r.layout, os.path.join(HERE, "link.fkp"))
