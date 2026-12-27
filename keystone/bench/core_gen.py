"""The joined core's placing and its links: python3.12 keystone/bench/core_gen.py [STEP [OUT]]
STEP 1 circuits, red, plastic, refinery; 2 also the works; 3 also science (default 3, written to keystone/core.fk).
The blocks and taps are compiled by themselves and pasted where PLACE says (the lane blocks do not compose in one design,
keystone/core_repro.fk); core.fk is the bus and the links between their ports, one lane one net."""
import os, sys
KS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD, END = -4, 295
# lane x of each place laid first (PLAN.md, "The bus": groups of four places, two free between); free-supply rate a second a lane
LANES = {"fe": ("iron-plate", [120, 121, 122, 123], 21.5), "cu": ("copper-plate", [126, 127], 21.5),
         "gc": ("electronic-circuit", [132], None), "st": ("steel-plate", [138], 8), "pl": ("plastic-bar", [140], None),
         "rc": ("advanced-circuit", [144], None), "br": ("stone-brick", [150], 30), "co": ("coal", [152], 30), "su": ("sulfur", [156], 30)}
# blocks: name -> (kind, at, step)
BLOCKS = {"circuits": ("circuits", (178, 30), 1), "red": ("red", (178, 70), 1), "works": ("works", (178, 105), 2),
          "plastic": ("plastic", (178, 175), 1), "refinery": ("refinery", (178, 195), 1), "science": ("science", (178, 240), 3)}
# the block ports the links use, relative to the block: all on its west edge
ROWS = {"circuits": {"copper": 0, "iron": 10, "out": 11, "copper2": 21}, "red": {"copper": 0, "green": 9, "plastic": 10, "out": 2},
        "works": {"i0": 0, "i2": 6, "i3": 9, "i4": 12, "i5": 15, "i6": 18, "water": 29, "coal": 35, "sulfur": 37},
        "plastic": {"gas": 0, "out": 5, "coal": 6}, "refinery": {"water": 18, "crude": 20, "gas": 7},
        "science": {"copper": 0, "green": 9, "iron": 18, "steel": 20, "sulfur": 27, "red": 35}}
# taps, north to south in each lane group: lane, user, y of the tap, the user's port, step, E (lanes.fk TapE) or C (CoreTap)
TAPS = [
  ("fe", "circuits", 0, "circuits.iron", 1, "E"), ("cu", "circuits", 6, "circuits.copper", 1, "E"), ("cu", "circuits2", 22, "circuits.copper2", 1, "E"),
  ("cu", "red", 66, "red.copper", 1, "E"), ("gc", "red", 75, "red.green", 1, "E"), ("pl", "red", 79, "red.plastic", 1, "C"),
  ("fe", "works", 101, "works.i0", 2, "E"), ("gc", "works", 107, "works.i2", 2, "E"), ("st", "works", 113, "works.i3", 2, "C"),
  ("cu", "works", 122, "works.i4", 2, "E"), ("rc", "works", 116, "works.i5", 2, "E"), ("br", "works", 122, "works.i6", 2, "C"),
  ("co", "works", 139, "works.coal", 2, "C"), ("su", "works", 138, "works.sulfur", 2, "E"),
  ("co", "plastic", 180, "plastic.coal", 1, "C"),
  ("cu", "science", 236, "science.copper", 3, "E"), ("gc", "science", 245, "science.green", 3, "E"), ("fe", "science", 254, "science.iron", 3, "E"),
  ("st", "science", 259, "science.steel", 3, "C"), ("su", "science", 263, "science.sulfur", 3, "E"), ("rc", "science", 271, "science.red", 3, "E"),
]
MADE = {"gc": "circuits.out", "rc": "red.out", "pl": "plastic.out"}   # lanes whose head is a block of the core

def port_cell(name):
    blk, p = name.split(".")
    x, y = BLOCKS[blk][1]
    return x, y + ROWS[blk][p]

def layout(step):
    """(taps as (name, piece, x, y), links as (name, item, start cell, start edge, end cell, end edge))"""
    taps, links = [], []
    def link(n, item, a, ae, b, be): links.append((n, item, a, ae, b, be))
    for lane, (item, xs, rate) in LANES.items():
        mine = sorted((t for t in TAPS if t[0] == lane and t[4] <= step), key=lambda t: t[2])
        if not mine: continue
        if lane in MADE:
            px, py = port_cell(MADE[lane]); prev = [((px - 1, py), "e")]
        else:
            prev = [((x, HEAD), "n") for x in xs]
        for _, user, y, port, _, kind in mine:
            name = f"{lane}_{user}"; px, py = port_cell(port)
            piece = f"TapE{len(xs)}" if kind == "E" else "CoreTap"
            taps.append((name, piece, xs[0], y))
            for k in range(len(xs) if kind == "E" else 1):
                link(f"{name}_{k}", item, *prev[k], (xs[k], y - 1), "s"); prev[k] = ((xs[k], y + (15 if kind == "E" else 2)), "n")
            start = (xs[0] + 11, y + 4) if kind == "E" else (xs[0] + 2, y + 1)
            link(f"{name}_t", item, start, "w", (px - 1, py), "e")
        for k, x in enumerate(xs):
            link(f"{lane}_end{k}", item, *prev[k], (x, END), "s")
    gx, gy = port_cell("refinery.gas"); px, py = port_cell("plastic.gas")
    link("gas", "petroleum-gas", (gx - 1, gy), "e", (px - 1, py), "e")
    return taps, links

def write(step, out):
    rates = {item: r for item, _, r in LANES.values()}
    taps, links = layout(step)
    o = ["# The joined core's bus and links (west edge of the bus x 120; blocks west edges x 178). Written by bench/core_gen.py;",
         "# change it there. One lane, one net: the taps and blocks are pasted, compiled by themselves, where bench/core_gen.py says."]
    for name, item, a, ae, b, be in links:
        r = rates.get(item) or 12
        o += [f"port {name}_a: in {item} @({a[0]}, {a[1]}, {ae}) rate={r}/s", f"port {name}_b: out {item} @({b[0]}, {b[1]}, {be})",
              f"net {name}: {name}_a -> {name}_b"]
    open(out, "w").write("\n".join(o) + "\n")

if __name__ == "__main__":
    step = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(KS, "core.fk")
    write(step, out); print(out)
