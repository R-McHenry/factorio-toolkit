"""Compile a block of foundry_home.fk:  python3.12 keystone/bench/foundry_make.py iron:M:P:S | copper:M:P ...  -> .game/mod/foundry-KIND-M-P[-S].fkp"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
def build(kind, *n):
    force(research="logistics")
    os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
    name = "-".join([kind, *map(str, n)])
    mod = {"iron": "IronFoundry", "copper": "CopperFoundry"}[kind]
    src = os.path.join(ROOT, ".game", "mod", f"foundry-top-{name}.fk")
    params = ", ".join(f"{k}={v}" for k, v in zip({"iron": "mps", "copper": "mpq"}[kind], n))
    open(src, "w").write(f'import {mod} from "../../keystone/blocks/foundry_home.fk"\nc = {mod}<{params}> @(0, 0)\n')
    d = elaborate(src); t = asks(d)
    r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt"))))
    j = judge(d, r.layout, t, routed=r)
    for x in (*d.findings, *j.findings):
        print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
    w = place_wires(d, r.layout, pole="medium-electric-pole")
    for x in w.findings: print("  wire", x.code, x.msg[:200])
    out = os.path.join(ROOT, ".game", "mod", f"foundry-{name}.fkp")
    write_layout(w.layout, out)
    from collections import Counter
    print(name, "complete" if j.verdict.complete else j.verdict, len(w.layout.entities), "pieces", dict(Counter(e.name for e in w.layout.entities.values())), flush=True)
if __name__ == "__main__":
    for a in sys.argv[1:]:
        k, *n = a.split(":"); build(k, *map(int, n))
