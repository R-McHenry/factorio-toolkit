"""Compile one block of Vulcanus's second half (or a home block it uses):
python3.12 keystone/bench/vulc2_make.py KIND N  -> .game/mod/vulc2-KIND-N.fkp   (KIND: see KINDS)"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
CAST = "recipe=casting-{0}, fluid=molten-{1}, item={2}"
KINDS = {  # kind: (file, module, params)
    "steel": ("vulcw_cast", "Cast", CAST.format("steel", "iron", "steel-plate")+", each=1.875"),
    "ironplate": ("vulcw_cast", "Cast", CAST.format("iron", "iron", "iron-plate")+", each=3.75"),
    "copperplate": ("vulcw_cast", "Cast", CAST.format("copper", "copper", "copper-plate")+", each=3.75"),
    "stick": ("vulcw_cast", "Cast", CAST.format("iron-stick", "iron", "iron-stick")+", each=7.2"),
    "brick": ("vulcw_solid", "Brick", ""), "concrete": ("vulcw_solid", "Concrete", ""), "refined": ("vulcw_solid", "Refined", ""),
    "lds": ("vulcw_solid", "Lds", ""),
    "liquefy": ("vulcw_coal", "Liquefy", ""), "heavycrack": ("vulcw_coal", "Crack", ""),
    "lightcrack": ("vulcw_coal", "Crack", "recipe=light-oil-cracking, from=light-oil, to=petroleum-gas"),
    "lube": ("acid", "Lube", ""), "fworks": ("vulcw_works", "FoundryWorks", None), "dworks": ("vulcw_works", "DrillWorks", None),
    "circuits": ("circuits", "Circuits", ""), "red": ("red", "RedCircuits", ""), "plastic": ("plastic", "Plastic", ""),
    "processors": ("processors", "Processors", ""), "rocketfuel": ("rocketfuel", "RocketFuel", "gas=30000"), "yard": ("yard", "Yard", ""),
}
def build(kind, n, out=None):
    file, mod, extra = KINDS[kind]
    force(research="logistics")
    os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
    src = os.path.join(ROOT, ".game", "mod", f"vulc2-top-{kind}-{n}.fk")
    params = "" if extra is None else "<n=%d%s>" % (n, ", " + extra if extra else "")
    open(src, "w").write(f'import {mod} from "../../keystone/blocks/{file}.fk"\nc = {mod}{params} @(0, 0)\n')
    d = elaborate(src); t = asks(d)
    r = route(d, standing_layout(d), t, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt"))))
    j = judge(d, r.layout, t, routed=r)
    for x in (*d.findings, *j.findings):
        if not x.warning: print("  ", "ERR", x.code, x.where, x.msg[:250])
    w = place_wires(d, r.layout, pole="medium-electric-pole")
    for x in w.findings: print("  ", "wire", x.code, x.msg[:200])
    out = out or os.path.join(ROOT, ".game", "mod", f"vulc2-{kind}-{n}.fkp")
    write_layout(w.layout, out)
    print(kind, n, "complete" if j.verdict.complete else j.verdict, len(w.layout.entities), "pieces", flush=True)
if __name__ == "__main__":
    for a in sys.argv[1:]:
        k, n = a.split(":")
        try: build(k, int(n))
        except Exception as e: print(k, n, "FAILED", type(e).__name__, str(e)[:600], flush=True)
