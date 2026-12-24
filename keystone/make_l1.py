"""L1, first part: M1's iron onto the old bus. A splitter on M1's first plate row, one hop under the columns M3 will bring down (x 153..155), then west and south to 100,96, where it takes over the old iron trunk with both lanes full."""
from base import *
from trail import trail, belts
L = ["splitter 158,18 W", "underground-belt 157,19 W ug=in", "underground-belt 152,19 W ug=out"]
stands = Stands("m1.json")
bad = HARD | stands.cells | reserved("m3_long", "m3_smelt", "m3_frame", "m2", "m2_ports", "m0", "m4_coal_tap", "m4_frame") | rect(102, -60, 148, 25)      # north of row 26 no roboport reaches there
w = trail((151, 19), (99, 96), bad, "W", "E"); L += belts(w) + ["transport-belt 100,96 S"]
c = next(w[i][0] for i in range(len(w) - 1, 0, -1) if w[i][1] == "E" and w[i - 1][1] == "S")
assert ("transport-belt 149,26 S" in L) and c      # the second plate row comes in from the east there, onto the lane the first leaves empty: 15 a second where one lane gave 7.5
L += ["splitter 162,26 W", "underground-belt 161,26 W ug=in", "underground-belt 159,26 W ug=out", "transport-belt 158,26 W", "underground-belt 157,26 W ug=in", "underground-belt 152,26 W ug=out", "transport-belt 151,26 W", "transport-belt 150,26 W"]
print(len(w), "cells, corners", [w[i][0] for i in range(1, len(w)) if w[i][1] != w[i - 1][1]], "undergrounds", sum(k == "in" for _, _, k in w))
seen = {}
for l in L:
    k = l.split()[1]; print("OVERLAP", seen[k], l) if k in seen else None; seen[k] = l
ent("l1_iron", L)
open(os.path.join(HERE, "l1_iron.fk"), "w").write('# drawn by make_l1.py\nbox (-60, -190) (600, 260)\nline = Literal<file="ents/l1_iron.ent"> @(0, 0)\n')
if __name__ == "__main__":
    district("l1_iron", box=(15, 0, 165, 110), stands=stands, research="logistics", parts={"l1_iron": []}); print("ends", belt_ends("l1_iron"))
    district("l1_labs", box=(84, 150, 114, 164), stands=stands, research="logistics", parts={"l1_labs": []})
