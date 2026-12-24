"""M4: rocket parts and the first silo. What stands before it: F6 and M1, as read after the play (m1.json)."""
from base import *
import sys
ent("m4_ports", ["a: roboport 146,118", "b: roboport 168,168", "c: roboport 214,176", "d: roboport 258,176", "e: roboport 302,172", "f: roboport 194,224", "g: roboport 248,140"])
KNOW = ["logistics", "fluid-handling", "oil-gathering", "plastics", "sulfur-processing", "advanced-circuit", "automation-2", "fast-inserter", "advanced-oil-processing", "lubricant", "low-density-structure", "processing-unit",
        "rocket-fuel", "rocket-silo", "advanced-material-processing", "circuit-network", "electric-energy-distribution-1"]
if __name__ == "__main__":
    district("m4", box=(140, 74, 440, 252), stands=Stands("m1.json"), research=KNOW, keep=reserved("m3_long"), hands=("inserter", "long-handed-inserter", "fast-inserter"),
             parts={"m4_ports": ["ports"], "m4_wells": ["w1", "w2", "w3", "w4", "w5", "w6", "w7", "~cr"], "m4_water": ["water_"], "m4": []})
