"""Home's iron field is worked out under its drills by hour twelve (16 of 20 without ore, the rest of the patch thin): from M6 on the far iron feeds the red and green packs' line, by a branch off the line at x 139 along row 135, onto the lane that home's furnaces leave empty."""
from collections import Counter
from base import *
L = ["s splitter 138,134 S"] + [f"a{x} transport-belt {x},135 W" for x in range(138, 108, -1)] + ["u1 underground-belt 108,135 W ug=in", "u2 underground-belt 106,135 W ug=out"]      # under the belt at x 107
L += [f"b{x} transport-belt {x},135 W" for x in (105, 104, 103)] + ["c1 transport-belt 102,135 S", "c2 transport-belt 102,136 S", "d1 transport-belt 102,137 W", "d2 transport-belt 101,137 W"]
open(os.path.join(OUT, "home_iron.fkp"), "w").write("fkp 3 home_iron\n" + "".join(f"e {l}\n" for l in L))
lay = read_layout(os.path.join(OUT, "home_iron.fkp")); n = Counter(tuple(c) for e in lay.entities.values() for c in lay.cells(CAT, e)); print(len(lay.entities), [c for c, k in n.items() if k > 1])
