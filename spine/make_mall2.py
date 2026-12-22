from base import *
X0, X1, T, B = 46, 84, 267, 273          # the loop's corners
with open(os.path.join(HERE, "ents", "mall2belts.ent"), "w") as f:
    f.write("# written by make_mall2.py: the loop (clockwise), and the two product belts\n")
    loop = [(x, T, "E") for x in range(X0, X1)] + [(X1, y, "S") for y in range(T, B)] \
        + [(x, B, "W") for x in range(X1, X0, -1)] + [(X0, y, "N") for y in range(B, T, -1)]
    for x, y, d in loop:
        if (x, y) != (X1, 269):          # the counting tile
            f.write(f"$belt {x},{y} {d}\n")
    for y in (T - 6, B + 6):
        for x in range(X0 + 1, X1 + 1):
            f.write(f"$product {x},{y} E\n")
d, lay = district("mall2", box=(45, 260, 93, 283), hold=["k1/c", "k2/c"])
