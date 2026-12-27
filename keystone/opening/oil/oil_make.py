"""Routes home's oil block (oil.fk) off the home layouts and the ground -> oil.fkp.   python3.12 keystone/opening/oil/oil_make.py"""
import glob, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); OP = os.path.dirname(HERE); sys.path.insert(0, os.path.dirname(os.path.dirname(OP)))
from fk.api import *
force(research="fast-inserter")
CAT = Catalog.load()
g = read_terrain(os.path.join(OP, "ground.txt"))
off = set(g.blocking()) | set(g.cliffs) | {c for v in g.rocks.values() for c in v} | set(g.trees)
# what stands at minute 60 of the home play (fk read, from a save of it)
stand = read_reading(os.path.join(HERE, "home60.json")).layout
taken = {tuple(c) for e in stand.entities.values() for c in stand.cells(CAT, e)}
TAPS = {(22, 4), (23, 4), (10, -45), (10, -44), (48, 36), (49, 36)}
taken -= TAPS
# the router keeps to what a standing roboport can construct (55 either way of each)
ROBO = [(8, 8), (14, 38), (33, -9), (43, 32), (-36, 20), (-44, 66)]
off |= {(x, y) for x in range(-30, 125) for y in range(-60, 50) if not any(max(abs(x - a), abs(y - b)) <= 54 for a, b in ROBO)}
T = time.time()
d = elaborate(os.path.join(HERE, "oil.fk")); t = asks(d)
mine = {tuple(c) for e in standing_layout(d).entities.values() for c in standing_layout(d).cells(CAT, e)}
print("pieces on standing:", sorted(mine & taken)[:8], "on blocked/nature:", sorted(mine & off)[:8])
opts = Options(keep_off=frozenset((off | taken) - mine), effort=Scoped(default=Effort(lanes=True, ground=True, tier="transport-belt", inserters=("inserter", "long-handed-inserter", "fast-inserter"))))
r = route(d, standing_layout(d), t, options=opts)
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print(x.code, x.where, x.msg[:300])
print(j.verdict.line(), time.time() - T)
# poles, joined to the ones that stand; the file lists the new pieces and, for each of their wires, the standing pole at its end
import dataclasses
reading = read_reading(os.path.join(HERE, "home60.json"))
lay, keys, ports = join_standing(r.layout, reading)
c = place_poles(lay, pole="medium-electric-pole", standing=list(keys), keep_off=frozenset(off | taken | {tuple(x) for e in lay.entities.values() for x in lay.cells(CAT, e)}))
for f in c.findings:
    if not f.warning: print("poles:", f.code, f.where, f.msg[:200])
lay = merge(lay, c.layout)
new = set(r.layout.entities) | set(c.layout.entities)
wires = [w for w in lay.wires if w.a in new or w.b in new]
partners = {k for w in wires for k in (w.a, w.b)} - new
# a paste cuts a standing wire between two poles of its file that the file does not list: list those too
wires = [w for w in lay.wires if (w.a in new | partners) and (w.b in new | partners)]
out = lay.with_entities(remove=[k for k in lay.entities if k not in new | partners])
out = dataclasses.replace(out, wires=tuple(wires))
write_layout(out, os.path.join(HERE, "oil.fkp"))
from collections import Counter
print("new pieces", dict(Counter(lay.entities[k].name for k in new)))
