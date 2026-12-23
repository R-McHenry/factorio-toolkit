from base import *
import re
# two benches of F2 stand where two of F1 stood: the second source holds one set, the first the other
src = open(os.path.join(HERE, "opening.fk")).read()
open(os.path.join(HERE, "opening2.fk"), "w").write(re.sub(r"(?m)^(bench|red) = .*\n", "", src))
open(os.path.join(HERE, "opening1.fk"), "w").write(re.sub(r"(?m)^(hands|belts) = .*\n", "", src))
district("opening", src="opening1.fk", box=(-52, -34, 54, 78), stands=Stands("kit.json"), ground=False, keep=reserved("shelf_fe", "shelf_cu", "shelf2_fe", "shelf2_cu", "coalpit"), parts={
    "ports": ["ports"],
    "plant": ["plant", "pump", "~water"], "coal": ["fuel"], "pit1": ["fe1"], "pit2": ["cu1"], "pit3": ["fe2"], "pit4": ["fe3"],
    "hub": ["hub"], "kiln": ["kiln"], "cable": ["cable"], "circuit": ["circuit"], "gear": ["gear"], "hub2": ["hub2"],
    "bench": ["bench"], "red": ["red"], "maker": ["maker"], "drill": ["drill"], "lab": ["packs", "lab"]})
district("benches", src="opening2.fk", box=(-52, -34, 54, 78), stands=Stands("kit.json"), ground=False, keep=reserved("shelf_fe", "shelf_cu", "shelf2_fe", "shelf2_cu", "coalpit"), parts={"hands": ["hands"], "belts": ["belts"], "rest": []})
