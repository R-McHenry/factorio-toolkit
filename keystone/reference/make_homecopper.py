"""Home's copper ore is used up at hour 5.5: from M3 on the far copper feeds the mall, the red and green packs and home's circuits, by a branch into home's own copper line above its splitter at 108,102; and the robots' stock, by a tap."""
from collections import Counter
from base import *
L = ["s splitter 152,87 S"] + [f"a{x} transport-belt {x},88 W" for x in range(152, 117, -1)] + ["u1 underground-belt 117,88 W ug=in", "u2 underground-belt 112,88 W ug=out"] + ["u3 underground-belt 111,88 W ug=in", "u4 underground-belt 107,88 W ug=out"]      # under the pole at 113, the hand at 116, and the end of an iron belt at 110,89 that would run into it
L += ["c transport-belt 106,88 S", "v1 underground-belt 106,89 S ug=in", "v2 underground-belt 106,91 S ug=out"] + [f"d{y} transport-belt 106,{y} S" for y in (92, 93, 94)]
L += ["h fast-inserter 150,89 N connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":1200,\"first_signal\":{\"name\":\"copper-plate\",\"type\":\"item\"}}'", "t passive-provider-chest 150,90"]
open(os.path.join(OUT, "home_copper.fkp"), "w").write("fkp 3 home_copper\n" + "".join(f"e {l}\n" for l in L))
lay = read_layout(os.path.join(OUT, "home_copper.fkp")); n = Counter(tuple(c) for e in lay.entities.values() for c in lay.cells(CAT, e)); print(len(lay.entities), [c for c, k in n.items() if k > 1])
