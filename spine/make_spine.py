"""The spine's table: its groups, and for each rib the row each belt leaves or joins on.

A tap is a staircase of splitters across the group (the far belt first), one row a belt, its stub on
`row`. A line then goes straight to the rib, under every lane between (two free cells beside every group,
so an underground pair always fits). A load is the same staircase backwards, starting on its row.
"""
import sys
from base import *

GROUPS = {                       # name: (first column, belts, first row of each belt)
    "iron": (100, 4, [107, 105, 103, 98]), "copper": (106, 4, [98, 100, 102, 104]), "circuit": (112, 2, [128, 128]),
    "plastic": (116, 1, [160]), "sulfur": (137, 1, [159]), "red": (131, 1, [186]),
    "blue": (134, 1, [247]), "frame": (137, 1, [229]),        # blue circuits; robot frames, where sulfur has ended
    "steel": (119, 1, [155]), "coal": (122, 1, [100]), "stone": (125, 1, [101]), "brick": (128, 1, [102]),
    "fe1": (103, 1, [])}         # the iron belt right under the first column, for the steel column
STRIP = {94, 95, 96, 97}         # the service strip
SPARE = {131, 134, 137}          # kept free for lanes that start further down, from row 108 on
ENDS = {"sulfur": 208, "red": 296, "blue": 296, "frame": 296, "brick": 299}           # lanes that end before the spine does
FAR = {157, 158, 159, 160, 164}                 # rows that run on to x 152, past the steel column
WEST, EAST = 93, 140             # where a rib's line starts or ends
SLOTS = [(97, 139), (140, 163), (164, 187), (188, 211), (212, 235), (236, 259), (260, 283), (284, 319)]   # the first section holds the manifold under the smelters
HEAD = {                         # the smelter columns' outlets and the east strip, each to its lane
    "iron": [[(105, 97), (103, 97), (103, 98)], [(87, 97), (87, 103), (102, 103)], [(75, 97), (75, 105), (101, 105)]],
    "copper": [[(117, 97), (106, 97), (106, 98)], [(129, 97), (129, 99), (107, 99), (107, 100)]],
    "coal": [[(136, 98), (136, 100), (122, 100)]],
    "stone": [[(137, 98), (137, 101), (125, 101)]], "brick": [[(138, 98), (138, 102), (128, 102)]]}
TAPS = [("copper", 116, "W"), ("iron", 126, "W"), ("copper", 137, "W"),                        # circuits
        ("fe1", 106, "E"), ("coal", 108, "E"), ("coal", 157, "E"), ("iron", 158, "E"), ("steel", 164, "E"),   # steel, oil
        ("brick", 104, "E"),                                                                   # concrete
        ("iron", 150, "W"), ("circuit", 151, "W"), ("brick", 153, "W"), ("copper", 161, "W"),
        ("steel", 162, "W"), ("stone", 163, "W"),                                              # mall
        ("copper", 188, "W"), ("iron", 203, "W"), ("circuit", 204, "W"),                       # red and green
        ("copper", 165, "E"), ("circuit", 170, "E"), ("plastic", 172, "E"),                     # red circuits
        ("iron", 194, "E"), ("steel", 199, "E"), ("red", 201, "E"), ("sulfur", 206, "E"),       # blue science
        ("coal", 214, "W"), ("steel", 215, "W"), ("brick", 223, "W"), ("iron", 217, "W"), ("copper", 218, "W"),      # military
        ("steel", 218, "E"), ("circuit", 221, "E"), ("iron", 222, "E"),   # robot frames
        ("circuit", 241, "E"), ("red", 243, "E"), ("iron", 254, "E"), ("copper", 256, "E"),     # blue circuits, batteries
        ("plastic", 262, "E"), ("steel", 264, "E"), ("copper", 269, "E"), ("frame", 271, "E"), ("blue", 274, "E"),   # structures, utility science
        ("stone", 237, "W"), ("steel", 239, "W"), ("brick", 245, "W"), ("iron", 249, "W"), ("red", 251, "W"), ("circuit", 258, "W"),  # production science
        ("steel", 265, "W"), ("circuit", 262, "W"), ("red", 266, "W"), ("iron", 264, "W"), ("blue", 267, "W"), ("copper", 273, "W"), ("brick", 271, "W"),  # second mall
        ("circuit", 297, "W"), ("iron", 299, "W"), ("steel", 300, "W"), ("red", 294, "W"), ("stone", 303, "W"), ("brick", 295, "W"), ("copper", 306, "W")]  # third mall
LOADS = [("circuit", 127, "W"), ("steel", 155, "E"), ("sulfur", 159, "E"), ("plastic", 160, "E"), ("red", 186, "E"),
         ("frame", 229, "E"), ("blue", 247, "E")]
PACKS = [208, 278]                    # rows of packs from an east rib to column 99, where a hand puts them on the labs' loop
LATER = {"plastic", "sulfur", "red", "blue", "frame", "packs", "steel", "coal", "stone", "brick", "fe1"}   # pasted with the east side, after the mall

D = {(0, 1): "S", (0, -1): "N", (1, 0): "E", (-1, 0): "W"}
E = {}                           # cell -> (kind, dir, extra words, group)
now = None                       # the group being drawn


def put(x, y, kind, d, extra="", free=False):
    old = E.get((x, y))
    if old and not free:
        sys.exit(f"spine: {kind} at {x},{y} on {old}")
    E[x, y] = (kind, d, extra, now)


def split(x, y, extra):
    """a south-facing splitter over columns x and x+1"""
    for c in (x, x + 1):
        old = E.pop((c, y), None)
        if old and (old[0] != "belt" or old[3] != {"fe1": "iron"}.get(now, now)):
            sys.exit(f"spine: a {now} splitter at {c},{y} on {old}")
    E[x, y] = ("splitter", "S", extra, now)
    E[x + 1, y] = ("half", "", "", now)


def straight(pts):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        while (x0, y0) != (x1, y1):
            put(x0, y0, "belt", D[dx, dy], free=True)
            x0, y0 = x0 + dx, y0 + dy


def held(x, row):
    if 153 > x > 140:
        return False
    return x in STRIP or (x, row) in E or (x in SPARE and row >= 108)


def cross(x, row, x1):
    """a line along `row` from column x to x1, under every lane between, as many a dive as fit"""
    s = 1 if x1 > x else -1
    d = "E" if s > 0 else "W"
    while x != x1 + s:
        if held(x + s, row) and x != x1:
            free = [q for q in range(x + 2 * s, x + 6 * s, s) if not held(q, row) and q * s <= x1 * s]
            if not free:
                sys.exit(f"spine: no way out from {x},{row}")
            out = max([q for q in free if not held(q + s, row)] or free[:1], key=lambda q: q * s)
            while not held(out - s, row):
                out -= s
            put(x, row, "underground", d, "ug=in")
            put(out, row, "underground", d, "ug=out")
            x = out + s
        else:
            put(x, row, "belt", d)
            x += s


def east(row):
    return 152 if row in FAR else EAST


def tap(group, row, side):
    x0, n, _ = GROUPS[group]
    even = "" if group == "fe1" else None
    for k in range(n):
        if side == "W":
            split(x0 + n - 2 - k, row - n + k, even if even is not None else "input_priority=left output_priority=right")
        else:
            split(x0 + k, row - n + k, even if even is not None else "input_priority=right output_priority=left")
    x = x0 - 1 if side == "W" else x0 + n
    put(x, row, "belt", side)
    cross(x + (-1 if side == "W" else 1), row, WEST if side == "W" else east(row))


def load(group, row, side):
    x0, n, tops = GROUPS[group]
    if n == 1 and tops[0] == row:                    # the lane starts here
        cross(WEST if side == "W" else east(row), row, x0 - 1 if side == "W" else x0 + 1)
        return
    x = x0 - 1 if side == "W" else x0 + n
    cross(WEST if side == "W" else east(row), row, x - 1 if side == "W" else x + 1)
    put(x, row, "belt", "S")
    for k in range(n):
        if side == "W":
            split(x0 - 1 + k, row + 1 + k, "input_priority=right output_priority=left")
        else:
            split(x0 + n - 1 - k, row + 1 + k, "input_priority=left output_priority=right")


end = SLOTS[-1][1]


def draw():
    global now
    E.clear()
    for now, (x0, n, tops) in GROUPS.items():
        for x, top in zip(range(x0, x0 + n), tops):
            for y in range(top, ENDS.get(now, end) + 1):
                put(x, y, "belt", "S")
    for now, lines in HEAD.items():
        for p in lines:
            straight(p)
    for t in TAPS:
        now = t[0]
        tap(*t)
    for l in LOADS:
        now = l[0]
        load(*l)
    now = "packs"
    for row in PACKS:
        cross(EAST, row, 99)


def find(words):
    """free rows for new taps: `find("copper W 260 283")` a tap; each is placed before the next is tried"""
    for w in words:
        g, side, a, b = w.split()
        for r in range(int(a), int(b) + 1):
            if side == "E" and (r - 98) % 7 == 0:
                continue
            TAPS.append((g, r, side))
            try:
                draw()
                print(TAPS[-1])
                break
            except SystemExit:
                TAPS.pop()
        else:
            print("no row for", w)


if sys.argv[1:]:                 # python make_spine.py "copper W 260 283" ...
    find(sys.argv[1:])
    sys.exit()
draw()
for (x, y), (k, *_) in E.items():        # a belt turning on the row above would run into the splitter's side
    if k == "splitter" and not any(E.get((c, y - 1), ("",))[0] in ("belt", "splitter", "half") and E[c, y - 1][1] in ("S", "") for c in (x, x + 1)):
        sys.exit(f"spine: nothing runs into the splitter at {x},{y}")
NAME = {"belt": "transport-belt", "underground": "underground-belt", "splitter": "splitter"}
for i, (y0, y1) in enumerate(SLOTS):
    for side, late in (("a", False), ("b", True)):
        with open(os.path.join(HERE, "ents", f"spine_{side}{i}.ent"), "w") as f:
            f.write(f"# written by make_spine.py: the spine's rows {y0} to {y1}, " + ("steel to brick\n" if late else "iron, copper, circuits\n"))
            for (x, y), (k, d, extra, g) in sorted(E.items(), key=lambda t: (t[0][1], t[0][0])):
                if k != "half" and y0 <= y <= y1 and (g in LATER) == late:
                    f.write(f"{NAME[k]} {x},{y} {d} {extra}".rstrip() + "\n")
d, lay = district("spine", box=(74, 96, 153, end), pole=None)
for i in range(len(SLOTS)):
    for side in "ab":
        part(f"spine_{side}{i}", d, lay, [f"{side}{i}"])
