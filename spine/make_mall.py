import re
from base import *
X0, X1, T, B = 46, 86, 147, 153          # the loop's corners
READ = (X1, 149)                         # the tile that counts it
with open(os.path.join(HERE, "ents", "mallbelts.ent"), "w") as f:
    f.write("# written by make_mall.py: the loop (clockwise), and the two product belts\n")
    loop = [(x, T, "E") for x in range(X0, X1)] + [(X1, y, "S") for y in range(T, B)] \
        + [(x, B, "W") for x in range(X1, X0, -1)] + [(X0, y, "N") for y in range(B, T, -1)]
    for x, y, d in loop:
        if (x, y) != READ:
            f.write(f"$belt {x},{y} {d}\n")
    for y in (T - 6, B + 6):
        for x in range(X0 + 1, X1 + 1):
            f.write(f"$product {x},{y} E\n")
    # the lines off the bus: iron (row 150), circuits (151), copper (161)
    for x in range(89, 93):
        f.write(f"$belt {x},150 W\n$belt {x},151 W\n")
    for y in range(147, 151):
        f.write(f"$belt 88,{y} N\n")
    f.write("$belt 88,151 S\n$belt 88,152 S\n")
    for x in range(85, 93):
        f.write(f"$belt {x},161 W\n")
    f.write("$belt 84,161 N\nunderground-belt 84,160 N ug=in\nunderground-belt 84,158 N ug=out\n")
    for y in (157, 156, 155):
        f.write(f"$belt 84,{y} N\n")
with open(os.path.join(HERE, "ents", "mallbelts2.ent"), "w") as f:
    f.write("# written by make_mall.py: the lines of the later parts: brick (row 153), steel (162), stone (163)\n")
    for x in range(88, 93):
        f.write(f"$belt {x},153 W\n")
    for col, row in ((82, 162), (80, 163)):
        for x in range(col + 1, 93):
            f.write(f"$belt {x},{row} W\n")
        for y in range(row, 160, -1):
            f.write(f"$belt {col},{y} N\n")
        f.write(f"underground-belt {col},160 N ug=in\nunderground-belt {col},158 N ug=out\n")
        for y in (157, 156, 155):
            f.write(f"$belt {col},{y} N\n")
d, lay = district("mall", pole=WOOD, box=(44, 140, 93, 163))
part("mall1", d, lay, [p for p in d.instances if "/" not in p and p not in ("outs", "late", "st", "br", "so", "rc", "i9") and not re.fullmatch("s[0-9]+", p)])
