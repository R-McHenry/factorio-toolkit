"""The spine's table: its groups of belts, and for each rib the row its line leaves or joins on. This writes a design for every
section (ents/spine_N.fk) from it and compiles that; a = what the first ribs need, b = the lanes that come with the east side.

What stands fast is the convention: every belt keeps its column, every tap its row. A lane is a stack of tiles, a tap or a load a staircase of
splitters (taps.fk), one row a belt; between them, and from a tap to its rib, all is nets, and the router lays the lines under the lanes. What a
line must carry is read off the rib's own port, so a rib without a tap, or a tap without a rib, says so.
"""
import re, sys
from base import *
from make_all import ORDER

GROUPS = {                       # name: (first column, belts, first row of each belt)
    "iron": (100, 4, [108, 105, 103, 98]), "copper": (106, 4, [104, 104, 104, 104]), "circuit": (112, 2, [130, 130]),
    "plastic": (116, 1, [160]), "sulfur": (137, 1, [159]), "red": (131, 1, [186]),
    "blue": (134, 1, [247]), "frame": (137, 1, [229]),        # blue circuits; robot frames, where sulfur has ended
    "steel": (119, 1, [155]), "coal": (122, 1, [100]), "stone": (125, 1, [101]), "brick": (128, 1, [102]),
    "fe1": (103, 1, [])}         # the iron belt right under the first column, for the steel column
STRIP = {94, 95, 96, 97}         # the service strip
SPARE = {131, 134, 137}          # kept free for lanes that start further down, from row 108 on
ENDS = {"sulfur": 208, "red": 296, "blue": 296, "frame": 296, "brick": 299}           # lanes that end before the spine does
FAR = {157, 158, 159, 160, 164}                 # rows that run on to x 152, past the steel column
WEST, EAST = 93, 140             # where a rib's line starts or ends


def east(row):
    return 152 if row in FAR else EAST - 1 if row == 155 else EAST          # the steel column wants a cell more to turn its line in


SLOTS = [(97, 139), (140, 163), (164, 187), (188, 211), (212, 235), (236, 259), (260, 283), (284, 319)]   # the first section holds the manifold under the smelters
HEAD = {"iron": {(105, 97, "n"): [3], (87, 97, "n"): [2], (75, 97, "n"): [1], (100, 107, "w"): [0]},      # the smelter columns' outlets and the east strip, each to its belts
        "copper": {(117, 97, "n"): [0, 1], (129, 97, "n"): [2, 3]}, "coal": {(136, 98, "n"): [0]}, "stone": {(137, 98, "n"): [0]}, "brick": {(138, 98, "n"): [0]}}
TAPS = [("copper", 116, "W"), ("iron", 126, "W"), ("copper", 137, "W"),                        # circuits
        ("fe1", 106, "E"), ("coal", 108, "E"), ("coal", 157, "E"), ("iron", 158, "E"), ("steel", 164, "E"),   # steel, oil
        ("brick", 104, "E"),                                                                   # concrete
        ("iron", 150, "W"), ("circuit", 151, "W"), ("brick", 153, "W"), ("copper", 161, "W"),
        ("steel", 162, "W"), ("stone", 163, "W"),                                              # mall
        ("copper", 188, "W"), ("iron", 203, "W"), ("circuit", 204, "W"),                       # red and green
        ("copper", 166, "E"), ("circuit", 170, "E"), ("plastic", 172, "E"),                     # red circuits
        ("iron", 194, "E"), ("steel", 199, "E"), ("red", 201, "E"), ("sulfur", 206, "E"),       # blue science
        ("coal", 214, "W"), ("steel", 215, "W"), ("brick", 223, "W"), ("iron", 217, "W"), ("copper", 218, "W"),      # military
        ("steel", 218, "E"), ("circuit", 221, "E"), ("iron", 222, "E"),   # robot frames
        ("circuit", 241, "E"), ("red", 243, "E"), ("iron", 254, "E"), ("copper", 256, "E"),     # blue circuits, batteries
        ("plastic", 262, "E"), ("steel", 263, "E"), ("frame", 271, "E"), ("blue", 274, "E"),   # structures, utility science
        ("stone", 237, "W"), ("steel", 239, "W"), ("brick", 245, "W"), ("iron", 249, "W"), ("red", 251, "W"), ("circuit", 258, "W"),  # production science
        ("steel", 265, "W"), ("circuit", 262, "W"), ("red", 266, "W"), ("iron", 264, "W"), ("blue", 267, "W"), ("copper", 273, "W"), ("brick", 271, "W"),  # second mall
        ("circuit", 297, "W"), ("iron", 299, "W"), ("steel", 300, "W"), ("red", 294, "W"), ("stone", 303, "W"), ("brick", 295, "W"), ("copper", 306, "W"),  # third mall
        ("iron", 290, "E")]                                                                     # the freight iron by the silo
LOADS = [("circuit", 127, "W"), ("steel", 155, "E"), ("steel", 190, "E"), ("sulfur", 159, "E"), ("plastic", 160, "E"), ("red", 186, "E"),
         ("frame", 229, "E"), ("blue", 247, "E")]
PACKS = {208: "chemical-science-pack", 278: "utility-science-pack"}      # rows of packs from an east rib to column 99, where a hand puts them on the labs' loop
LATER = {"plastic", "sulfur", "red", "blue", "frame", "packs", "steel", "coal", "stone", "brick", "fe1"}   # pasted with the east side, after the mall


ITEM = {"iron": "iron-plate", "copper": "copper-plate", "circuit": "electronic-circuit", "plastic": "plastic-bar", "sulfur": "sulfur",
        "red": "advanced-circuit", "blue": "processing-unit", "frame": "flying-robot-frame", "steel": "steel-plate", "coal": "coal",
        "stone": "stone", "brick": "stone-brick", "fe1": "iron-plate"}
RIBS = ["circuits", "mall", "steel", "concrete", "oil", "red", "redgreen", "blue", "military", "robots", "blues", "purple", "yellow", "mall2", "mall3", "steelworks", "freight"]
# ribs that make do with less than their machines could take: green and blue circuits, and structures. Copper is the next thing to widen, but a
# third column wants a patch of its own: the far one gives thirty a second, two columns' worth
LEAN = {("iron", 290, "E"): 8,          # a store by itself asks nothing
        ("copper", 116, "W"): 10, ("copper", 137, "W"): 10, ("circuit", 241, "E"): 5}
end = SLOTS[-1][1]
BEFORE = ORDER[:ORDER.index("spine")]


def wants():
    """{(item, row, side): rate} of every port the ribs turn to the spine."""
    out = {}
    for rib in RIBS:
        d = elaborate(os.path.join(HERE, rib + ".fk"))
        rate = {r.port: r.figure for r in asks(d).rows}
        for name, p in d.ports.items():
            x, y = p.edge.cell().xy(p.edge.node) if name.startswith(".") and p.edge and not p.fluid else (0, 0)
            if x in (92, 93, 140, 141, 153):
                out[p.items[0][0], y, "W" if x < 100 else "E"] = rate[name]
    return out


def span(r, n, load):
    """the rows a tap's (or a load's) staircase takes"""
    return (r, r + 1) if load and n == 1 else (r + 1, r + n) if load else (r - n, r)


def cut(g, y):
    """the row group g's belts are cut at between the section above row y and the one below: y, or above the staircase that lies across it"""
    n = GROUPS[g][1]
    for h, r, s in sorted(TAPS + LOADS, key=lambda t: -t[1]):
        a, b = span(r, 1 if h == "fe1" else n, (h, r, s) in LOADS)
        if (h == g or h == "fe1" and g == "iron") and a <= y <= b:
            y = a - 1
    return y


def write(path, y0, y1, need):
    """The section of rows y0 to y1 as a design. What its belts carry on is what the ribs below ask."""
    pieces, ports, nets = [], [], []

    def edge(name, way, item, x, y, side, rate):
        ports.append(f"port {name}: {way} {item} @({x}, {y}, {side}) rate={round(rate, 2)}/s")

    def below(g, y):
        """what each belt of group g carries past row y: what the ribs further down ask, as far as it is there"""
        ask, got = ({True: 0, False: 0} for _ in range(2))
        for h, r, s in TAPS + LOADS:
            if ITEM[h] == ITEM[g]:
                (got if (h, r, s) in LOADS else ask)[r >= y] += need.get((ITEM[g], r, s), 1)
        return max(0.1, min(ask[True] - got[True], 15 * len(HEAD.get(g, ())) + got[False] - ask[False]) / GROUPS[g][1])

    for g, (x0, n, tops) in GROUPS.items():
        if g == "fe1":
            continue
        item, top, last = ITEM[g], cut(g, y0), min(ENDS.get(g, end), cut(g, y1 + 1) - 1)
        starts = {(h, r): s for h, r, s in LOADS if h == g and r <= min(tops)}          # a load above the belts is where they begin
        mine = sorted([(r, "Load" if (h, r, s) in LOADS else "Tap", s, [3] if h == "fe1" else list(range(n))) for h, r, s in TAPS + LOADS
                       if (h == g or h == "fe1" and g == "iron") and (h, r) not in starts])
        rows, first = [[max(t + (n == 1 and (g, t) in starts), top), None] for t in tops], []        # a belt's next free row, and the port its last piece ends in
        if min(t for t, _ in rows) > last:
            continue

        def lane(k, to):
            """tiles on belt k down to the row before `to`"""
            y, o = rows[k]
            assert to >= y, (g, k, y, to)
            if to > y:
                name = f"{g}{k}_{y}"
                pieces.append(f"{name} = Stack<cell=Lane, item={item}, n={to - y}> @({x0 + k}, {y}, rot 1)")
                nets.append(f"net {name}: {o} -> {name}[0].i") if o else first.append((k, f"{name}[0].i"))
                rows[k] = [to, f"{name}[-1].o"]
        for r, what, s, ks in mine:
            a, b = span(r, len(ks), what == "Load")
            if not top <= a <= last:
                continue
            name = f"{g}_{r}"
            for k in ks:
                lane(k, a)
            pieces.append(f"{name}t = {what}{len(ks)}{s}<item={item}> @({x0 + ks[0]}, {a})")
            for i, k in enumerate(ks):
                nets.append(f"net {name}_{i}: {rows[k][1]} -> {name}t.i{i}") if rows[k][1] else first.append((k, f"{name}t.i{i}"))
                rows[k] = [b + 1, f"{name}t.o{i}"]
            if (item, r, s) not in need:
                print(f"  no rib turns to {g} at row {r} {s}")
            edge(name, "in" if what == "Load" else "out", item, WEST if s == "W" else east(r), r, s.lower(), need.get((item, r, s), 1))
            nets.append(f"net {name}: {name} -> {name}t.load" if what == "Load" else f"net {name}: {name}t.tap -> {name}")
        for k in range(n):
            if rows[k][0] <= last:
                lane(k, last + 1)
            edge(f"{g}{k}_on{last}", "out", item, x0 + k, last, "s", below(g, last + 1))
            nets.append(f"net {g}{k}_on{last}: {rows[k][1]} -> {g}{k}_on{last}")
        for k, i in first:                                      # where a belt comes from: the rows above, a rib, or a smelter
            t = tops[k]
            if t < top:
                edge(f"{g}{k}_at{top}", "in", item, x0 + k, top, "n", below(g, top))
                nets.append(f"net {g}{k}_at{top}: {g}{k}_at{top} -> {i}")
        for (x, y, s), ks in HEAD.get(g, {}).items():
            if min(tops) >= top:
                edge(f"{g}_from{x}", "in", item, x, y, s, 15)
                nets.append(f"net {g}_from{x}: {g}_from{x} -> {', '.join(i for k, i in first if k in ks)}")
        if starts and min(tops) >= top:
            (_, r), s = next(iter(starts.items()))
            edge(f"{g}_{r}", "in", item, WEST if s == "W" else east(r), r, s.lower(), need.get((item, r, s), 1))
            nets.append(f"net {g}_{r}: {g}_{r} -> {', '.join(i for _, i in first)}")
    for row, it in PACKS.items():
        if y0 <= row <= y1:
            edge(f"packs_{row}", "in", it, EAST, row, "e", need.get((it, row, "E"), 1))
            edge(f"packs_{row}_", "out", it, 99, row, "w", 0.1)
            nets.append(f"net packs_{row}: packs_{row} -> packs_{row}_")
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write(f"# Rows {y0} to {y1} of the spine, written by make_spine.py from its table: a tap or a load for each line a rib takes or gives, the lanes\n"
                "# between them, and the nets that join them. The lanes stand as cells; the lines to the ribs are the router's.\n"
                'import Lane from "../lanes.fk"\nimport Tap4W, Tap4E, Tap2W, Tap2E, Tap1W, Tap1E, Load2W, Load1E from "../taps.fk"\n\n'
                + "\n".join(pieces + [""] + ports + [""] + nets) + "\n")


def fast(y0, y1):
    """cells no line of a section stands on (it may pass under): the service strip, columns kept for lanes that start further down, the ribs' own
    ground, the poles of the east strip, and the lanes and staircases of the sections above and below"""
    out = {(x, y) for y in range(max(y0, 108), y1 + 1) for x in STRIP} | {(x, y) for y in range(max(y0, 108), y1 + 1) for x in SPARE}
    out |= {(x, y) for y in range(y0, y1 + 1) for x in range(141, 153) if y not in FAR}
    out |= {(139, y) for y in range(98, y1 + 1, 7)}                                      # the east strip's poles
    out |= {(x0 + k, y) for g, (x0, n, tops) in GROUPS.items() for k, t in enumerate(tops) for y in range(t, ENDS.get(g, end) + 1)}
    for g, r, s in TAPS + LOADS:
        x0, n, _ = GROUPS[g]
        a, b = span(r, n, (g, r, s) in LOADS)
        out |= {(x0 - 1 if s == "W" else x0 + n, y) for y in ((a,) if (g, r, s) in LOADS else (b - 1, b))}
    return {(x, y) for x, y in out if y0 <= y <= y1}


if __name__ == "__main__":
    force(research=HANDS)
    need = wants() | {(ITEM[g], r, s): q for (g, r, s), q in LEAN.items()}
    known = {(ITEM[g], r, s) for g, r, s in TAPS + LOADS} | {(it, r, "E") for r, it in PACKS.items()}
    for k in sorted(set(need) - known, key=str):
        print("  no tap for", k, need[k])
    for g in GROUPS:
        ask = sum(need.get((ITEM[h], r, s), 1) for h, r, s in TAPS if ITEM[h] == ITEM[g])
        got = 15 * len(HEAD.get(g, ())) or sum(need.get((ITEM[h], r, s), 1) for h, r, s in LOADS if h == g)
        if g != "fe1":
            print(f"  {g}: the ribs ask {ask:.1f}/s, {got:.1f} comes in, {GROUPS[g][1] * 15} is what its belts carry")
    whole = None
    for i, (y0, y1) in enumerate(SLOTS):
        if sys.argv[1:] and str(i) not in sys.argv[1:]:
            continue
        src = os.path.join("ents", f"spine_{i}.fk")
        write(os.path.join(HERE, src), y0, y1, need)
        above = os.path.join(OUT, f"spine_{i - 1}.fkp")
        d, lay = district(f"spine_{i}", box=(93 if i else 74, y0 - 9, 152, y1), src=src, pole=None, keep=fast(y0 - 9, y1) | (cells(read_layout(above)) if os.path.exists(above) else set()), quiet=True,
                          before=BEFORE, effort=Effort(inserters=(), lanes=False, ground=True, tier="transport-belt"), options=dict(cross=Scoped(("*",))))
        for side in "abm" if i == 2 else "ab":
            has = lambda name: ("m" if i == 2 and name.startswith("steel") else "b" if re.match("[a-z]+", name).group(0) in LATER else "a") == side      # m: the mall's steel
            part(f"spine_{side}{i}", d, lay, [k for k in d.instances if "/" not in k and has(k)], nets=[n for n in d.nets if has(n)])
