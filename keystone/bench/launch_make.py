"""Compile a launch block: python3.12 keystone/bench/launch_make.py processors|structures|rocketfuel|yard N [PREV.fkp] [TAG]
-> .game/mod/launch-KIND-N.fkp. With PREV the layout that stands is kept and grown (its poles and wires with it)."""
import os, sys, dataclasses
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
MOD = {"processors": "Processors", "structures": "Structures", "rocketfuel": "RocketFuel", "yard": "Yard", "all": "Phase", "gas": "Phase"}
kind, n = sys.argv[1], int(sys.argv[2]); prev = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "-" else None
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", f"launch-top-{kind}.fk")
FROM = f"bench/launch_{kind}" if kind in ("all", "gas") else "blocks/" + kind
open(src, "w").write(f'import {MOD[kind]} from "../../keystone/{FROM}.fk"\nc = {MOD[kind]}{"" if kind in ("all", "gas") else f"<n={n}>"} @(0, 0)\n')
d = elaborate(src); t = asks(d)
opts = Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt")))
r = route(d, standing_layout(d, prev) if prev else standing_layout(d), t, options=opts)
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print("  ", "ERR", x.code, x.where, x.msg[:300])
    elif os.environ.get("WARN"): print("  ", "warn", x.code, x.where, x.msg[:300])
w = place_wires(d, r.layout, pole="medium-electric-pole")
for x in w.findings: print("  ", "wire", x.code, x.msg[:300])
lay = w.layout
out = os.path.join(ROOT, ".game", "mod", f"launch-{kind}-{n}.fkp")
if prev:   # the poles the last compile's cover placed, and every copper wire that stands, stay
    old = read_layout(prev)
    ren = lambda k: k.replace("+power/p", f"+power/kept{n}p")
    ents = dict(lay.entities)
    for k, e in old.entities.items():
        if k.startswith("+power/"):   # moved into this compile's tree (the cover's poles lie at its root, same numbers)
            ents[ren(k)] = dataclasses.replace(e, key=ren(k), piece=type(e.piece)(*e.piece._key(), lay.node))
    lay = lay._replace(entities=ents)
    pairs = {frozenset((x.a, x.b)) for x in lay.wires if x.colour == "copper"}
    stood = []
    for x in old.wires:
        a, b = ren(x.a), ren(x.b)
        if x.colour == "copper" and frozenset((a, b)) not in pairs and a in lay.entities and b in lay.entities: stood.append(type(x)(x.net, x.colour, a, b))
    lay = lay._replace(wires=tuple(lay.wires) + tuple(stood))
c = place_poles(lay, pole="medium-electric-pole", standing=[k for k, e in lay.entities.items() if e.name.endswith("electric-pole")])
lay = merge(lay, c.layout)
for x in (*c.findings, *check_power_budget(lay, ids=power_ids(d, lay))): print("  ", x.code, x.msg[:300])
write_layout(lay, out)
print(kind, n, "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces")
print(power_budget(lay))
