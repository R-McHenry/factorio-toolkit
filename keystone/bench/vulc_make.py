"""Compile a Vulcanus block: python3.12 keystone/bench/vulc_make.py KIND N  -> .game/mod/vulc-KIND-N.fkp
KIND: steam condense copper iron void carbide packs tungsten coal calcite"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
KINDS = {"steam": ("steam", "AcidSteam", ""), "condense": ("steam", "Condense", ""),
         "copper": ("melt", "Melt", ""), "iron": ("melt", "Melt", ", recipe=molten-iron-from-lava, fluid=molten-iron, stone_rate=3.75"), "void": ("melt", "Void", ""),
         "carbide": ("carbide", "Carbide", ""), "packs": ("packs", "Packs", ""),
         "tungsten": ("mine", "BigMine", ", ore=tungsten-ore"), "coal": ("mine", "BigMine", ", ore=coal"), "calcite": ("mine", "BigMine", ", ore=calcite")}
kind, n = sys.argv[1], int(sys.argv[2])
file, mod, extra = KINDS[kind]
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", f"vulc-top-{kind}-{n}.fk")
open(src, "w").write(f'import {mod} from "../../keystone/blocks/vulc_{file}.fk"\nc = {mod}<n={n}{extra}> @(0, 0)\n')
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True))))
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    if not x.warning: print("  ", "ERR", x.code, x.where, x.msg[:250])
w = place_wires(d, r.layout)
for x in w.findings: print("  ", "wire", x.code, x.msg[:200])
lay = w.layout
write_layout(lay, os.path.join(ROOT, ".game", "mod", f"vulc-{kind}-{n}.fkp"))
print(kind, n, "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces")
