"""M4's coal: a tap on M1's near coal line, which the far coal has set free, down to M4's two coal ports. The belt on 163,57 comes out for the splitter."""
from base import *
L = ["splitter 163,58 E"] + line((164, 58), (165, 58), (165, 89)) + ["splitter 165,90 S"] + line((165, 91), (165, 92)) + line((166, 91), (166, 92))
ent("m4_coal", L)
open(os.path.join(HERE, "m4_coal.fk"), "w").write('# drawn by make_m4c.py\nbox (140, 40) (200, 100)\ntap = Literal<file="ents/m4_coal.ent"> @(0, 0)\n')
if __name__ == "__main__":
    district("m4_coal", box=(140, 40, 200, 100), stands=Stands("m1.json"), research="logistics", keep=reserved("m3_long", "m4"), parts={"m4_coal_tap": []})
    c = cells(read_layout(os.path.join(OUT, "m4_coal_tap.fkp"))); print("on M3 or M4:", c & reserved("m3_long", "m4", "m4_frame", "m4_ports"))
