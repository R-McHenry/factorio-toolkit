"""M2: the works for the raid. Compiled on M1's base; M4 keeps off it."""
from base import *
ent("m2_ports", ["a: roboport 146,118", "b: roboport 146,164"])
if __name__ == "__main__":
    district("m2", box=(136, 74, 172, 190), stands=Stands("m1.json"), keep=reserved("m3_long", "m4", "m4_coal_tap"), research=["logistics", "automation-2"], parts={"m2_ports": ["ports"], "m2": []})
