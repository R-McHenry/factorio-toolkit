"""Writes keystone/blocks/ents/gleb_farm_s.ent and _n.ent (one tower of a Gleba farm, its two belts on the south or
the north side) and keystone/blocks/gleb_farm.fk. python3.12 keystone/bench/gleb_farm_gen.py [LIMIT]"""
import os, sys
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 0      # fruit on the whole belt above which the hands stop (0: never)
read = """control_behavior='{"circuit_read_hand_contents":true,"circuit_contents_read_mode":2}'"""
cond = """control_behavior='{"circuit_enabled":true,"circuit_condition":{"first_signal":{"type":"virtual","name":"signal-everything"},"comparator":"<","constant":%d}}'""" % LIMIT
for side, s in (("s", 1), ("n", -1)):
    d_out, d_in = ("N", "S") if s > 0 else ("S", "N")          # a hand faces the side it picks from
    L = ["# written by bench/gleb_farm_gen.py: one agricultural tower, its fruit belt and its seed belt", "t: agricultural-tower 0,0"]
    for x in (-2, -1, 0, 1, 2):
        L.append(f"{'r: ' if x == 2 else ''}fast-transport-belt {x},{3 * s} E" + (f" {read}" if x == 2 and LIMIT else ""))
        L.append(f"fast-transport-belt {x},{4 * s} W")
    for i, x in enumerate((-1, 0)): L.append(f"h{i}: fast-inserter {x},{2 * s} {d_out}" + (f" {cond}" if LIMIT else ""))
    L.append(f"long-handed-inserter 1,{2 * s} {d_in}")        # seeds from the far belt into the tower
    L.append(f"medium-electric-pole -2,{2 * s}")
    open(os.path.join(K, "blocks", "ents", f"gleb_farm_{side}.ent"), "w").write("\n".join(L) + "\n")
mods = []
for side, box, fy, sy in (("s", "(-2, -1) (2, 4)", 3, 4), ("n", "(-2, -4) (2, 1)", -3, -4)):
    wire = "  wire full red: r -> h0, h1\n" if LIMIT else ""
    mods.append(f'''module Tower{side.upper()}<fruit, pip> box {box} {{
  b = Literal<file="ents/gleb_farm_{side}.ent"> @(0, 0)
{wire}  port fruit_i: in $fruit @(-2, {fy}, w)
  port fruit_o: out $fruit @(2, {fy}, e) rate=4/s
  port seed_i: in $pip @(2, {sy}, e)
  port seed_o: out $pip @(-2, {sy}, w)
}}
''')
open(os.path.join(K, "blocks", "gleb_farm.fk"), "w").write('''# A farm of Gleba: one agricultural tower (radius 3 plots of 3 x 3) a piece, the belts beside it on the south (TowerS) or
# the north (TowerN). Fruit runs east through every tower, seeds come the other way. The tower plants and harvests by
# itself wherever its plots lie wholly on the fruit's soil; its two hands hold back when the belt is full''' + (f" (over {LIMIT} fruit)" if LIMIT else "") + '''.
# Written by bench/gleb_farm_gen.py.
''' + "".join(mods))
print("limit", LIMIT)
