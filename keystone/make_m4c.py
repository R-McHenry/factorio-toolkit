"""M4's coal: a tap on M1's near coal line, which the far coal has set free, down to M4's two coal ports. The belt on 163,57 comes out for the splitter."""
from base import *
L = ["splitter 163,58 E"] + line((164, 58), (165, 58), (165, 89)) + ["splitter 165,90 S"] + line((165, 91), (165, 92)) + line((166, 91), (166, 92))
L += line((45, 64), (56, 64))[:-1] + ["transport-belt 56,64 N"]      # three more drills on the near coal, onto the tail of M1's line: it dug 0.8 a second, and plastic wants 1.4
ent("m4_coal", L)
open(os.path.join(HERE, "m4_coal.fk"), "w").write('# drawn by make_m4c.py\nimport Drill from "machines.fk"\nbox (-60, -190) (600, 260)\nk4 = Drill<item=coal> @(51, 62, rot 2)\nk5 = Drill<item=coal> @(48, 62, rot 2)\nk6 = Drill<item=coal> @(45, 62, rot 2)\ntap = Literal<file="ents/m4_coal.ent"> @(0, 0)\n')
if __name__ == "__main__":
    district("m4_coal", box=(40, 40, 200, 100), stands=Stands("m1.json"), research="logistics", keep=reserved("m3_long", "m4"), parts={"m4_coal_tap": []})
    c = cells(read_layout(os.path.join(OUT, "m4_coal_tap.fkp"))); print("on M3 or M4:", c & reserved("m3_long", "m4", "m4_frame", "m4_ports"))
