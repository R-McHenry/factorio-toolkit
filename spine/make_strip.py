from base import *
SLOTS = {1: (161, 187), 2: (188, 211), 3: (212, 235), 4: (236, 259), 5: (260, 283)}
for n, (a, b) in SLOTS.items():
    with open(os.path.join(HERE, "ents", f"strip{n}.ent"), "w") as f:
        f.write("# written by make_strip.py\n" + "".join(f"small-electric-pole 139,{y}\n" for y in range(98, b + 1, 7) if a <= y))
d, lay = district("strip", pole=WOOD, box=(139, 161, 139, 283))
for n in SLOTS:
    part(f"strip{n}", d, lay, [f"s{n}"], near=8)
