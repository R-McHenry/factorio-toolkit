"""R1: the robot works, compiled on M1's base with L1's line. Its three taps are splitters set into standing belts: 139,27 and 120,27 (L1's iron), 28,34 (copper), 142,57 (coal); the belts there come out first."""
import re
from base import *
ent("r1_ports", ["a: roboport 95,0", "b: roboport 142,-19", "c: roboport 167,-47", "inserter 164,-48 W", "medium-electric-pole 164,-47"])   # c stands at the works' last chest: a hand puts each new robot straight into it
ent("r1_taps", ["splitter 139,26 W", "transport-belt 138,26 N", "splitter 120,27 W", "transport-belt 119,28 S", "splitter 28,34 S", "transport-belt 29,35 E", "splitter 142,57 E", "transport-belt 143,56 N"])
AT = (110, -52)                                     # where out/swarm_works.fkp is pasted
works = {(x + AT[0], y + AT[1]) for x, y in cells(read_layout(os.path.join(OUT, "swarm_works.fkp")))}
hit = works & (stands_cells := Stands("m1.json").cells | HARD | reserved("l1_iron", "m3_long", "m3_smelt")); print("the works on what stands:", sorted(hit)[:6])
if __name__ == "__main__":
    district("r1", box=(14, -60, 172, 60), stands=Stands("m1.json"), others=[(read_layout(os.path.join(OUT, "swarm_works.fkp")), AT)], joins={(49, -30), (19, -12), (52, -29)}, keep=works | reserved("l1_iron", "m3_long", "m0", "m0_hop"), research=["logistics", "fluid-handling", "automation-2", "fast-inserter", "sulfur-processing", "engine", "electric-engine", "battery", "robotics", "construction-robotics", "lubricant",
        "advanced-oil-processing", "circuit-network", "advanced-material-processing"], hands=("inserter", "long-handed-inserter", "fast-inserter"), parts={"r1_ports": ["ports"], "r1_taps": ["taps"], "r1": []})
    mine = {n: read_layout(os.path.join(OUT, n + ".fkp")) for n in ("r1_ports", "r1_taps", "r1_frame", "r1")}; w = read_layout(os.path.join(OUT, "swarm_works.fkp"))
    for n, l in mine.items(): bad = cells(l) & works; print("  the works on", n, "STAND ON EACH OTHER:" if bad else "apart", sorted(bad)[:6])
    at = lambda l, d=(0, 0): [(l.xy(e)[0] + d[0], l.xy(e)[1] + d[1], e.name) for e in l.entities.values() if is_pole(e)]
    _, a, b = min(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2, a, b) for a in at(mine["r1_frame"]) for b in at(w, AT))
    plan = os.path.join(HERE, "r1.plan"); s = open(plan).read()      # the works' own poles to the grid: one wire, wherever the two came to stand
    s = re.sub(r"  wire @.*\n(  wire @.*\n)*", f"  wire @{a[0]},{a[1]} {a[2]} @{b[0]},{b[1]} {b[2]} copper      # the works' own poles to the grid (written by make_r1.py)\n", s); open(plan, "w").write(s)
