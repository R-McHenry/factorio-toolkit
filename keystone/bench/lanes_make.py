"""Compile the lane blocks: python3.12 keystone/bench/lanes_make.py NAME...  -> .game/mod/lanes-NAME.fkp"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
for name in sys.argv[1:]:
    src = os.path.join(ROOT, ".game", "mod", f"lanes-{name}.fk")
    open(src, "w").write(f'import {name} from "../../keystone/blocks/lanes.fk"\nc = {name} @(0, 0)\n')
    d = elaborate(src); t = asks(d)
    r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True)))); j = judge(d, r.layout, t, routed=r)
    write_layout(r.layout, os.path.join(ROOT, ".game", "mod", f"lanes-{name}.fkp"))
    print(name, "complete" if j.verdict.complete else j.verdict, len(r.layout.entities), "pieces")
    for x in (*d.findings, *j.findings):
        print("    ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:200])
