"""R1: the robot works, compiled on M1's base with L1's line. Its three taps are splitters set into standing belts: 140,27 (L1's iron), 30,34 (copper), 142,57 (coal); the belts there come out first."""
from base import *
ent("r1_ports", ["a: roboport 95,0", "b: roboport 136,30"])
ent("r1_taps", ["splitter 139,27 W", "transport-belt 138,26 N", "splitter 30,34 S", "transport-belt 31,35 E", "splitter 142,57 E", "transport-belt 143,56 N"])
if __name__ == "__main__":
    district("r1", box=(14, -60, 166, 60), stands=Stands("m1.json"), keep=reserved("l1_iron", "m3_long", "m0", "m0_hop"), research=["logistics", "fluid-handling", "automation-2", "fast-inserter", "sulfur-processing", "engine", "electric-engine", "battery", "robotics", "construction-robotics", "lubricant",
        "advanced-oil-processing", "circuit-network", "advanced-material-processing"], hands=("inserter", "long-handed-inserter", "fast-inserter"), parts={"r1_ports": ["ports"], "r1_taps": ["taps"], "r1": []})
