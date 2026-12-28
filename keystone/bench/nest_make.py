"""Compile the caught nest: python3.12 keystone/bench/nest_make.py -> .game/mod/nest.fkp (its copper wires added)."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics,rocket-turret,heating-tower,captivity,military-science-pack,physical-projectile-damage-4")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
for top, module in (("nest", "Nest"), ("nest_guns", "NestGuns")):
    src = os.path.join(ROOT, ".game", "mod", top + "-top.fk")
    open(src, "w").write(f'import {module} from "../../keystone/blocks/nest.fk"\nn = {module} @(0, 0)\n')
    d = elaborate(src); t = asks(d)
    r = route(d, standing_layout(d), t)
    j = judge(d, r.layout, t, routed=r)
    for x in (*d.findings, *j.findings):
        if not x.warning: print("   ERR", x.code, x.where, x.msg[:250])
    w = place_wires(d, r.layout)
    for x in w.findings: print("   wire", x.code, x.msg[:200])
    out = os.path.join(ROOT, ".game", "mod", top + ".fkp")
    write_layout(w.layout, out)
    if top == "nest":
        text = open(out).read().rstrip("\n").split("\n")
        keys = {l.split()[1] for l in text if l.startswith("e ")}
        def key(lab):
            found = [x for x in keys if x.endswith("/" + lab)]
            assert len(found) == 1, (lab, found, sorted(keys)[:5]); return found[0]
        for l in open(os.path.join(ROOT, "keystone", "blocks", "ents", "nest.wires")).read().split("\n"):
            if l: a, b = l.split(); text.append(f"w 0 copper {key(a)} {key(b)}")
        open(out, "w").write("\n".join(text) + "\n")
    print(top, "complete" if j.verdict.complete else j.verdict, len(w.layout.entities), "pieces,", len(w.layout.wires), "circuit wires")
