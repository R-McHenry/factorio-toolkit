"""Dump what the pair-port rewrite (``pair_rewrite.py``) reads of a design, elaborated by the
toolkit as it was before pass 37 (two lanes of one edge were one port then).

    PYTHONPATH=<old fk> python pair_dump.py OUT.json DESIGN.fk ...

For each design: every edge port of two lanes (its path, source line, lane items, the module it
is a port of), every net (source line, scope, joined name, connections with their items) and
every instance (path, module). Pass 37 (G14, J7): the rewrite sorts each pair port into a whole
belt or two ports by how its nets are written and used.
"""
import json
import sys

from fk import api
from fk.design.model import EDGE, CELL

out = {}
for path in sys.argv[2:]:
    d = api.elaborate(path)
    ports = {}
    for p, port in d.ports.items():
        if port.kind not in (EDGE, CELL):
            continue
        ports[p] = {"line": port.line, "name": port.name, "instance": port.instance,
                    "kind": port.kind, "way": port.way,
                    "items": [list(map(str, ln)) for ln in port.items],
                    "machine": port.machine}
    nets = {}
    for n, net in d.nets.items():
        nets[n] = {"line": net.line, "scope": net.scope, "joined": net.joined,
                   "conns": [[c.port, c.role, list(map(str, c.items))] for c in net.connections]}
    insts = {p: {"of": i.of, "kind": i.kind, "line": i.line, "params": [[k, str(v)] for k, v in i.params]}
             for p, i in d.instances.items()}
    out[path] = {"ports": ports, "nets": nets, "insts": insts}
json.dump(out, open(sys.argv[1], "w"), indent=0)
print(f"dumped {len(out)} designs")
