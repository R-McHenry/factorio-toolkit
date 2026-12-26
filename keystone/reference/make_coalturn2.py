"""The mall's side of the home pit runs dry too (the drills at 45..51,62, about hour 17): its four steel furnaces at 108..114,42 went out, and with them all the steel the robots had.
Row 57 is turned round the rest of its way: a splitter where make_coalturn.py's piece bends into M4's branch, and west to the mall's branch up column 143. Writes out/coal_turn2.fkp."""
from base import *
E = ["s splitter 166,57 W", "a165 transport-belt 165,57 W", "b165 transport-belt 165,58 S"] + [f"a{x} transport-belt {x},57 W" for x in (164, 163, 162, 161)] + ["u1 underground-belt 160,57 W ug=in", "u2 underground-belt 155,57 W ug=out"] + [f"a{x} transport-belt {x},57 W" for x in range(154, 143, -1)] + ["e transport-belt 143,57 N"]
open(os.path.join(OUT, "coal_turn2.fkp"), "w").write("fkp 3 coal_turn2\n" + "".join(f"e {l}\n" for l in E)); print(len(E), "pieces")
# And steel for the robots, whose one hand by the mall gives 50 a minute at best: two on the far steel, which stands full once the floor's first thousand tiles are made, and one on M4's.
lim = lambda n: "connect_to_logistic_network=true logistic_condition='" + '{"comparator":"<","constant":%d,"first_signal":{"name":"steel-plate","type":"item"}}' % n + "'"
open(os.path.join(OUT, "steel_taps.fkp"), "w").write("fkp 3 steel_taps\n" + "".join(f"e h{i} fast-inserter {x},{y} {d} {lim(n)}\ne c{i} passive-provider-chest {a},{b}\n" for i, (x, y, d, a, b, n) in enumerate([(451, -85, "N", 451, -84, 4000), (455, -85, "N", 455, -84, 4000), (134, 121, "W", 135, 121, 1500)])))
# And the three iron lines at x 156..158 shared out: 156, which feeds the northern Processors, hangs on the smelter row whose ore ran out first; its neighbours stand full.
open(os.path.join(OUT, "iron_share.fkp"), "w").write("fkp 3 iron_share\ne a splitter 157,66 S\ne b splitter 156,70 S\n")
