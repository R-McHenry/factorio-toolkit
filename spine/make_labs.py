from base import *
END, READS = 235, [195, 208, 226]                 # the strip's south end; the rows of the counting tiles
ENDS = [195, 226]                           # rows where a science rib's belt ends beside the strip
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
    for y in range(158, END, 7):
        f.write(f"small-electric-pole 94,{y}\n")
d, lay = district("labs", pole=WOOD, box=(45, 157, 98, END), params={"n": N})
# labs1: the loop closed at row 203, as far south as the robots reach at first; pasting the whole file later opens it
NEAR = 203
far = [k for k, e in lay.entities.items() if lay.xy(e)[1] >= NEAR and lay.xy(e) != (97, NEAR)]
near = lay.with_entities(remove=far, add=[lay.entity("loop/turn", "transport-belt", 96, NEAR, 4)])
near = dataclasses.replace(near, wires=tuple(w for w in near.wires if w.a in near.entities and w.b in near.entities))
write_layout(near, os.path.join(OUT, "labs1.fkp"))
