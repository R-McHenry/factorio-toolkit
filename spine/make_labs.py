from base import *
END, READS = 211, [195, 208]                 # the strip's south end; the rows of the counting tiles
ENDS = [195]                             # rows where a science rib's belt ends beside the strip
N = 6                                    # lab columns, four labs each
TOP = 175
W = 91 - 3 * (N - 1) - 2                 # the loop turns back just past the last column
with open(os.path.join(HERE, "ents", "labbelts.ent"), "w") as f:
    f.write("# written by make_labs.py: the loop, and the ends of the science ribs' belts\n")
    pts = [(96, y, "S") for y in range(TOP + 1, END)] + [(96, END, "E")] + [(97, y, "N") for y in range(END, TOP, -1)] \
        + [(x, TOP, "W") for x in range(97, W, -1)] + [(W, TOP, "S")] + [(x, TOP + 1, "E") for x in range(W, 96)]
    for x, y, d in pts:
        if W < x < 93 and y <= TOP + 1:       # inside the lab cells
            continue
        if (x, y) not in [(96, r) for r in READS]:
            f.write(f"transport-belt {x},{y} {d}\n")
    for r in ENDS:
        f.write(f"transport-belt 94,{r} S\ntransport-belt 94,{r + 1} S\n")
with open(os.path.join(HERE, "ents", "labpoles.ent"), "w") as f:
    f.write("# written by make_labs.py: the pole trunk down the strip\n")
    for y in (157, 165, 173, 181, 189, 197, 205):
        f.write(f"medium-electric-pole 94,{y}\n")
d, lay = district("labs", pole=WOOD, box=(45, 157, 98, END), params={"n": N})
