"""The home coal pit is dug out at about hour 13. It fed M1's smelter first, along row 57 and up column 196; since M3 the far coal comes down column 191 and only M4's branch (165,58) still hangs on the pit.
So row 57 is turned round: a splitter on column 191 at its lower end, under the ore row, back west along the same belts into M4's branch. The pit keeps the home side. Writes out/coal_turn.fkp."""
from base import *
E = ["s splitter 191,47 S"] + [f"a{x} transport-belt {x},48 E" for x in (192, 193, 194)] + ["b transport-belt 195,48 S", "u1 underground-belt 195,49 S ug=in", "u2 underground-belt 195,53 S ug=out"] + [f"c{y} transport-belt 195,{y} S" for y in (54, 55, 56)] + [f"r{x} transport-belt {x},57 W" for x in range(195, 165, -1)] + ["e transport-belt 165,57 S"]
open(os.path.join(OUT, "coal_turn.fkp"), "w").write("fkp 3 coal_turn\n" + "".join(f"e {l}\n" for l in E)); print(len(E), "pieces")
