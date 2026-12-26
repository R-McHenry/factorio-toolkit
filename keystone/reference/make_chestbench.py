"""The bench for provider chests (chestbench.fk)."""
from base import *
ent("chestbench", ["inserter 114,13 E", "a: assembling-machine-2 112,13 recipe=steel-chest", "inserter 112,15 N", "b: assembling-machine-2 112,17 recipe=passive-provider-chest", "inserter 110,16 W", "i: iron-chest 109,16"])
ent("chesttap", ["h: inserter 120,85 S", "passive-provider-chest 120,84"])
ent("chestouts", ["p: inserter 110,18 E", "passive-provider-chest 109,18", "s: inserter 110,13 E", "passive-provider-chest 109,13"])
if __name__ == "__main__":
    district("chestbench", box=(60, 0, 140, 104), pole="medium-electric-pole", stands=Stands("m1.json"), research="all", parts={"chesttap": ["t"], "chestouts": ["o"], "chestbench": []})
    # its poles by hand: from R1's at 107,3 to the bench and the steel tap, and from the roboport works' at 113,88 to the tap on the red circuits (the compile knows neither)
    P = {"r": (107, 3), "a": (111, 10), "b": (111, 15), "q": (113, 88), "t": (121, 85)}
    open(os.path.join(OUT, "chestbench_frame.fkp"), "w").write("fkp 3 chestbench_frame\n" + "".join(f"e {k} medium-electric-pole {x},{y}\n" for k, (x, y) in P.items()) + "w 0 copper r a\nw 0 copper a b\nw 0 copper q t\n")
