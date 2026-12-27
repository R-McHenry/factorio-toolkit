"""Writes keystone/core.fk and keystone/core_grown.fk (one more red cell, one more green lane): python3.12 keystone/bench/core_gen.py
Change the core here. Places, heads, taps and blocks are the tables below."""
import os
KS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# group: item, west place x, lanes laid, how it begins: ("head", y) free supply, or ("join", y) a JoinE whose north row is y
GROUPS = {"fe": ("iron-plate", 120, 4, "head", 0, 21.5), "cu": ("copper-plate", 126, 2, "head", 0, 30),
          "gc": ("electronic-circuit", 132, 1, "join", 8, None), "st": ("steel-plate", 138, 1, "head", 70, 8),
          "pl": ("plastic-bar", 144, 1, "join", 74, None), "rc": ("advanced-circuit", 150, 1, "join", 100, None),
          "br": ("stone-brick", 156, 1, "head", 164, 30), "co": ("coal", 162, 1, "head", 0, 30),
          "su": ("sulfur", 168, 1, "join", 80, None),
          "ba": ("battery", 174, 1, "join", 150, None)}
# blocks: name -> (instance, west x, north y). Labs takes its first two kinds swapped: science sends red on the north lane
# westward, which is the right lane, and turns round into the labs' west edge still on the right.
BLOCKS = {"circuits": ("Circuits<n=2>", 212, 20), "refinery": ("Refinery<n=2>", 212, 70), "plastic": ("Plastic<n=3>", 220, 96),
          "sulfur": ("Sulfur<n=1>", 220, 126), "red": ("RedCircuits<n=$RED>", 212, 150), "acid": ("Acid<n=1>", 220, 196),
          "lube": ("Lube<n=1>", 220, 212), "battery": ("Battery<n=1>", 220, 224), "robots": ("Robots<n=3>", 220, 246),
          "works": ("Works", 212, 366), "science": ("Science<n=2>", 212, 426), "labs": ("Labs<n=30, p1=logistic-science-pack, p2=automation-science-pack>", 220, 486)}
# taps: group, user, north row, the ports its taken belt feeds. From the north: batteries, what the acid, battery and robot
# works take (one iron belt for the three), the works, science.
TAPS = [("cu", "circuits", 8, "circuits.copper"), ("fe", "circuits", 24, "circuits.iron"), ("cu", "circuits2", 40, "circuits.copper2"),
        ("co", "plastic", 64, "plastic.coal"),
        ("cu", "red", 110, "red.copper"), ("gc", "red", 126, "red.green"), ("pl", "red", 142, "red.plastic"),
        ("ba", "robots", 174, "robots.battery"), ("fe", "chem", 190, "acid.iron, battery.iron, robots.iron"), ("su", "acid", 206, "acid.sulfur"),
        ("cu", "battery", 222, "battery.copper"), ("st", "robots", 238, "robots.steel"), ("gc", "robots", 254, "robots.green"),
        ("rc", "robots", 270, "robots.red"),
        ("fe", "works", 296, "works.i0"), ("gc", "works", 312, "works.i2"), ("st", "works", 328, "works.i3"), ("cu", "works", 344, "works.i4"),
        ("rc", "works", 360, "works.i5"), ("br", "works", 376, "works.i6"), ("co", "works", 392, "works.coal"), ("su", "works", 408, "works.sulfur"),
        ("cu", "science", 424, "science.copper"), ("gc", "science", 440, "science.green"), ("fe", "science", 456, "science.iron"),
        ("st", "science", 472, "science.steel"), ("su", "science", 488, "science.sulfur"), ("rc", "science", 504, "science.red")]
# ground kept free for the growth of a block, (x0, y0, x1, y1) inclusive: Acid 2, Lube 2, Battery 5, east of each
GROWTH = {"acid 2": (226, 196, 231, 206), "lube 2": (226, 212, 231, 218), "battery 5": (226, 224, 241, 239)}
# the bench's further roboports, cell of the north-west corner: a chain from the works' row of ports up to the robot works, which
# keeps its hands in the logistic network
PORTS = ((238, 266), (238, 314), (238, 360))
# a head at y 0 is on the north edge; one further south comes in from the west edge on its row
# free pipes, from the west edge: name, fluid, the user's port, port cell, rate
PIPES = [("water_ref", "water", "refinery.water", (0, 88), 212), ("water_acid", "water", "acid.water", (0, 196), 100), ("crude", "crude-oil", "refinery.crude", (0, 66), 160),
         ("water_su", "water", "sulfur.water", (0, 128), 60), ("water_works", "water", "works.water", (0, 395), 40)]
IMPORTS = {"circuits.fk": "Circuits", "oil.fk": "Refinery", "plastic.fk": "Plastic", "sulfur.fk": "Sulfur", "red.fk": "RedCircuits",
           "works.fk": "Works", "science.fk": "Science", "labs.fk": "Labs",
           "acid.fk": "Acid, Lube", "battery.fk": "Battery", "robots.fk": "Robots"}
WIDTH, HEIGHT = 470, 536

# module instances routed by themselves before the links (SPEC M15): none needed
UNITS = ()

def write(out, red=2, green=1, only=None, imports="blocks/"):  # only: a part of the core, for finding a fault
    have = lambda ports: only is None or all(p.split(".")[0] in only for p in ports.replace(" ", "").split(","))
    o = ["# The joined core: the bus of PLAN.md and its users, one design. Written by keystone/bench/core_gen.py; change it there."]
    o += [f'import {m} from "{imports}{f}"' for f, m in IMPORTS.items()]
    o += ['import TapE1, TapE2, TapE4, JoinE2to1, JoinE2to2 from "' + imports + 'lanes.fk"', f"box (0, 0) ({WIDTH}, {HEIGHT})", ""]
    for name, (inst, x, y) in BLOCKS.items():
        if only is None or name in only: o.append(f"{name} = {inst.replace('$RED', str(red))} @({x}, {y})")
    nets = []
    for g, (item, x, lanes, how, y, rate) in GROUPS.items():
        if g == "gc": lanes = green
        if how == "join":
            o.append(f"{g}_join = JoinE2to{lanes}<item={item}> @({x - 4}, {y})")
            prev = [f"{g}_join.p{k}" for k in range(lanes)]
            last = y + 22
        else:
            prev = []
            for k in range(lanes):
                at = f"({x + k}, 0, n)" if y == 0 else f"(0, {y + k}, w)"
                o.append(f"port {g}_head{k}: in {item} @{at} rate={rate}/s"); prev.append(f"{g}_head{k}")
            last = y
        for _, user, ty, port in sorted((t for t in TAPS if t[0] == g and have(t[3])), key=lambda t: t[2]):
            tap = f"{g}_{user}"
            o.append(f"{tap} = TapE{lanes}<item={item}> @({x}, {ty})")
            for k in range(lanes):
                nets.append(f"net {g}{k}_to_{user}: {prev[k]} -> {tap}.i{k}"); prev[k] = f"{tap}.o{k}"
            nets.append(f"net {tap}_taken: {tap}.tap -> {port}")
            last = ty + 16
        for k in range(lanes):
            o.append(f"port {g}_end{k}: out {item} @({x + k}, {HEIGHT}, s) rate=0/s")
            nets.append(f"net {g}{k}_end: {prev[k]} -> {g}_end{k}")
    # one maker to a join: its belt feeds one way in
    nets += ["net green_made: circuits.out -> gc_join.a0", "net plastic_made: plastic.out -> pl_join.a0",
             "net red_made: red.out -> rc_join.a0", "net sulfur_made: sulfur.out -> su_join.a0", "net battery_made: battery.out -> ba_join.a0",
             "net gas: refinery.gas -> plastic.gas, sulfur.gas", "net heavy: refinery.heavy_oil -> lube.heavy",
             "net acid: acid.out -> battery.acid", "net lubricant: lube.out -> robots.lube",
             "net packs_r: science.rp -> labs.p2", "net packs_g: science.gp -> labs.p1", "net packs_b: science.bp -> labs.p3"]
    if only is not None:
        nets = [n for n in nets if all(w.split(".")[0] not in BLOCKS or w.split(".")[0] in only for w in n.replace(",", " ").split()[2:])]
        drop = [g for g, v in GROUPS.items() if v[3] == "join" and {"gc": "circuits", "pl": "plastic", "rc": "red", "su": "sulfur", "ba": "battery"}[g] not in only]
        nets = [n for n in nets if not any(f"{g}_join" in n for g in drop)]
        o = [l for l in o if not any(l.startswith(f"{g}_join =") or l.startswith(f"port {g}_end") for g in drop)]
        nets = [n for n in nets if not any(f" {g}_end" in n or f"-> {g}_end" in n for g in drop)]
    for n, fluid, port, (x, y), rate in PIPES:
        if only is not None and port.split(".")[0] not in only: continue
        o.append(f"port {n}: in {fluid} @({x}, {y}, w) rate={rate}/s"); nets.append(f"net {n}_pipe: {n} -> {port}")
    open(out, "w").write("\n".join(o + [""] + nets) + "\n")

if __name__ == "__main__":
    write(os.path.join(KS, "core.fk"))
    write(os.path.join(KS, "core_grown.fk"), red=3, green=2)
