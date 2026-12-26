"""The wires that join a frame's new poles to the standing grid, and whether a roboport that stands (in READING) reaches both ends: joins.py FRAME READING"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base import *
l, s = read_layout(os.path.join(OUT, sys.argv[1] + ".fkp")), Stands(sys.argv[2]).readings[0].layout
old = {tuple(s.xy(e)) for e in s.entities.values() if is_pole(e)}; ports = [tuple(s.xy(e)) for e in s.entities.values() if e.name == "roboport"]
adj = {}
for w in l.wires:
    if w.colour == "copper":
        a, b = tuple(l.xy(l.entities[w.a])), tuple(l.xy(l.entities[w.b])); adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
joins = sorted((a, b) for a in adj for b in adj[a] if a in old and b not in old); print("joins:", joins)
live, todo = set(old), [a for a in adj if a in old]          # what robots of the standing ports alone can bring to life
while todo:
    for b in adj[todo.pop()]:
        if b not in live and built_from(ports, b): live.add(b); todo.append(b)
new = [a for a in adj if a not in old]; dead = sorted(a for a in new if a not in live and built_from(ports, a))
print(len(new), "new poles;", len([a for a in new if a in live]), "come alive from what stands; within its reach but cut off:", dead[:12])
