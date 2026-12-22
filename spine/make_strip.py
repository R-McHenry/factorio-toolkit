from base import *
d, lay = district("strip", pole=WOOD, box=(139, 161, 139, 211))
for n in (1, 2):
    part(f"strip{n}", d, lay, [f"s{n}"])
