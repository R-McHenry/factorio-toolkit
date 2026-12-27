"""Writes keystone/core.fk and keystone/core_grown.fk (one more red cell, one more green lane): python3.12 keystone/bench/core_gen.py
Change the core here. Places, heads, taps and blocks are the tables below. All cells are the world's (PLAN.md's core cells +
(-48, -255)): the core is pasted at @0,0 on its real ground, fields/middle.ground."""
import os, re
KS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NORTH, SOUTH, WEST, EAST = -255, 281, 66, 422      # the box; nothing west of x 66 (the kit, and the ground kept for later)
# group: item, west place x, lanes laid, how it begins: ("head", y) free supply, or ("join", y) a JoinE whose north row is y
GROUPS = {"fe": ("iron-plate", 72, 4, "head", NORTH, 21.5), "cu": ("copper-plate", 78, 2, "head", NORTH, 30),
          "gc": ("electronic-circuit", 84, 1, "join", -247, None), "st": ("steel-plate", 90, 1, "head", NORTH, 8),
          "pl": ("plastic-bar", 96, 1, "join", -165, None), "rc": ("advanced-circuit", 102, 1, "join", -155, None),
          "br": ("stone-brick", 108, 1, "head", NORTH, 30), "co": ("coal", 114, 1, "head", NORTH, 30),
          "su": ("sulfur", 120, 1, "join", -175, None),
          "ba": ("battery", 126, 1, "join", -105, None)}
# blocks: name -> (instance, west x, north y). Labs takes its first two kinds swapped: science sends red on the north lane
# westward, which is the right lane, and turns round into the labs' west edge still on the right. The labs stand 32 further
# east than the plan drew, clear of the oil wells (168..192, 234..244). Blocks stand off the plan's places where the real ground
# has a rock or a cliff under them or at their ports, and the refinery stands south of the power plant's row (bench/site.py).
BLOCKS = {"circuits": ("Circuits<n=2>", 164, -238), "refinery": ("Refinery<n=2>", 164, -171), "plastic": ("Plastic<n=3>", 168, -149),
          "sulfur": ("Sulfur<n=1>", 172, -121), "red": ("RedCircuits<n=$RED>", 172, -88), "acid": ("Acid<n=1>", 172, -50),
          "lube": ("Lube<n=1>", 172, -38), "battery": ("Battery<n=1>", 176, -30), "robots": ("Robots<n=3>", 172, -6),
          "works": ("GroundWorks", 164, 140), "science": ("Science<n=2>", 164, 185),
          "labs": ("Labs<n=30, p1=logistic-science-pack, p2=automation-science-pack>", 204, 240)}
# The works as one row of benches (blocks/works.fk, `Works`) does not fit between the rocks: here the same benches stand in the
# same order with gaps, x from the works' west edge, and the router carries the trunk across the rocks
WORKS_AT = (0, 16, 24, 32, 40, 48, 56, 64, 72, 80, 93, 103, 113, 123, 133, 143, 153, 163, 173, 183, 193, 203, 213, 231, 241)
# taps: group, user, north row, the ports its taken belt feeds. From the north: batteries, what the acid, battery and robot
# works take (one iron belt for the three), the works, science.
TAPS = [("cu", "circuits", -247, "circuits.copper"), ("fe", "circuits", -231, "circuits.iron"), ("cu", "circuits2", -215, "circuits.copper2"),
        ("co", "plastic", -191, "plastic.coal"),
        ("cu", "red", -145, "red.copper"), ("gc", "red", -129, "red.green"), ("pl", "red", -113, "red.plastic"),
        ("ba", "robots", -81, "robots.battery"), ("fe", "chem", -65, "acid.iron, battery.iron, robots.iron"), ("su", "acid", -49, "acid.sulfur"),
        ("cu", "battery", -33, "battery.copper"), ("st", "robots", -17, "robots.steel"), ("gc", "robots", -1, "robots.green"),
        ("rc", "robots", 15, "robots.red"),
        ("fe", "works", 41, "works.i0"), ("gc", "works", 57, "works.i2"), ("st", "works", 73, "works.i3"), ("cu", "works", 89, "works.i4"),
        ("rc", "works", 105, "works.i5"), ("br", "works", 121, "works.i6"), ("co", "works", 137, "works.coal"), ("su", "works", 153, "works.sulfur"),
        ("cu", "science", 169, "science.copper"), ("gc", "science", 185, "science.green"), ("fe", "science", 201, "science.iron"),
        ("st", "science", 217, "science.steel"), ("su", "science", 233, "science.sulfur"), ("rc", "science", 261, "science.red")]
# ground kept free for the growth of a block, (x0, y0, x1, y1) inclusive: Acid 2, Lube 2, Battery 5, east of each
GROWTH = {"acid 2": (178, -50, 183, -40), "lube 2": (178, -38, 183, -32), "battery 5": (182, -30, 197, -15)}
# ... and the further rows of circuits, plastic and red; east of the refinery 4 segments, east of the plastic 5
ROOM = {"circuits row 2": (164, -214, 232, -193), "plastic row 2": (162, -134, 208, -123), "red row 2": (172, -69, 310, -52),
        "refinery +4": (235, -171, 370, -151), "plastic +5": (181, -149, 195, -137), **GROWTH}
# what else stands on this ground, drawn by others and compiled on its own (layouts in world cells, where they have been compiled
# here): the trunks from the fields and the power plant, at its six segments (its fifth and sixth grow west, into what was
# once core ground). The core keeps off every cell of them
NEIGHBOURS = (".game/mod/trunks-east.fkp", ".game/mod/power-6-4.fkp")
# the seven oil wells' pumpjacks (3 x 3 on each, the outermost wells at x 168 and 192, y 234 and 244): no piece of the
# core within
WELLS = (167, 233, 193, 245)
# the bench's roboports, cell of the north-west corner: a chain from the row under the works up to the robot works, which keeps
# its hands in the logistic network
PORTS = ((190, 11), (190, 59), (190, 105), (156, 150)) + tuple((182 + 46 * k, 178) for k in range(6))   # ... and six under the works
# the fluid heads: name, fluid, port cell, side, rate. Water from the north (the lake at 315,-320), crude from the south (the wells)
PIPES = [("water", "water", (250, NORTH), "n", 412), ("crude", "crude-oil", (160, SOUTH), "s", 160)]
# the pumps: a run holds at most 320 cells (N5). name -> (fluid, cell of its south half, rot: 0 drives north, 2 south)
PUMPS = {"water_pump": ("water", 158, -20, 2), "crude_pump": ("crude-oil", 156, 40, 0)}
PIPE_NETS = [("water_pipe", "water -> refinery.water, sulfur.water, acid.water, water_pump.back rate=40/s", "water"),
             ("water_works", "water_pump.front -> works.water", "water_pump"),
             ("crude_south", "crude -> crude_pump.back rate=160/s", "crude_pump"),
             ("crude_north", "crude_pump.front -> refinery.crude", "refinery")]
IMPORTS = {"circuits.fk": "Circuits", "oil.fk": "Refinery", "plastic.fk": "Plastic", "sulfur.fk": "Sulfur", "red.fk": "RedCircuits",
           "works.fk": "Mines, Gears1, Gears, Sticks, Cable, Roboport, Assembler2, Drill, Turret, Rounds, ChemicalPlant, BigPole, "
           "MediumPole, Furnace, Splitter, Underground, FastInserter, Inserter, Pipe, FastBelt, Belt", "science.fk": "Science", "labs.fk": "Labs",
           "acid.fk": "Acid, Lube", "battery.fk": "Battery", "robots.fk": "Robots"}

# module instances routed by themselves before the links (SPEC M15): none needed
UNITS = ()

def end_row(g):
    """the row where the lanes of group g end: just past its last tap. A lane is laid on when the next user comes (PLAN.md:
    a long belt is a store that fills before anybody is served)"""
    for x in os.environ.get("EXTEND", "").split(","):     # a lane laid on further: EXTEND=su=270
        if x.startswith(g + "="): return int(x.split("=")[1])
    mine = [t[2] for t in TAPS if t[0] == g]
    if not mine and GROUPS[g][3] == "join": return GROUPS[g][4] + 22     # a group with no user yet ends with its join
    return max(mine) + 15

def works(path):
    """module GroundWorks: blocks/works.fk's Works with its benches at WORKS_AT"""
    s = open(path).read(); s = s[s.index("module Works box"):]; s = s[:s.index("\n}\n") + 3]
    at = iter(WORKS_AT)
    s = re.sub(r"^(  \w+ = \w+ @\()\d+, 0\)", lambda m: f"{m[1]}{next(at)}, 0)", s, flags=re.M)
    assert next(at, None) is None, "a bench too few in blocks/works.fk"
    end = WORKS_AT[-1] + 9
    return s.replace("module Works box (0, 0) (239, 37)", f"module GroundWorks box (0, 0) ({end}, 37)").replace("@(239, ", f"@({end}, ")

def write(out, red=2, green=1, only=None, imports="blocks/"):  # only: a part of the core, for finding a fault
    have = lambda ports: only is None or all(p.split(".")[0] in only for p in ports.replace(" ", "").split(","))
    o = ["# The joined core: the bus of PLAN.md and its users, one design. Written by keystone/bench/core_gen.py; change it there."]
    o += [f'import {m} from "{imports}{f}"' for f, m in IMPORTS.items()]
    o += ['import TapE1, TapE2, TapE4, JoinE2to1, JoinE2to2 from "' + imports + 'lanes.fk"', 'import Pump from "power.fk"', f"box ({WEST}, {NORTH}) ({EAST}, {SOUTH})", ""]
    for name, (inst, x, y) in BLOCKS.items():
        if only is None or name in only: o.append(f"{name} = {inst.replace('$RED', str(red))} @({x}, {y})")
    o.insert(o.index(""), "\n" + works(os.path.join(KS, "blocks", "works.fk")).rstrip())
    for n, (fluid, x, y, rot) in PUMPS.items(): o.append(f"{n} = Pump<fluid={fluid}> @({x}, {y}, rot {rot})")
    nets = []
    for g, (item, x, lanes, how, y, rate) in GROUPS.items():
        if g == "gc": lanes = green
        if how == "join":
            o.append(f"{g}_join = JoinE2to{lanes}<item={item}> @({x - 4}, {y})")
            prev = [f"{g}_join.p{k}" for k in range(lanes)]
            last = y + 22          # the join's own south edge, where a group with no user ends
        else:
            prev = []
            for k in range(lanes):
                o.append(f"port {g}_head{k}: in {item} @({x + k}, {y}, n) rate={rate}/s"); prev.append(f"{g}_head{k}")
            last = y + 1
        for _, user, ty, port in sorted((t for t in TAPS if t[0] == g and have(t[3])), key=lambda t: t[2]):
            tap = f"{g}_{user}"
            o.append(f"{tap} = TapE{lanes}<item={item}> @({x}, {ty})")
            for k in range(lanes):
                nets.append(f"net {g}{k}_to_{user}: {prev[k]} -> {tap}.i{k}"); prev[k] = f"{tap}.o{k}"
            nets.append(f"net {tap}_taken: {tap}.tap -> {port}")
            last = ty + 15
        for k in range(lanes):
            o.append(f"port {g}_end{k}: out {item} @({x + k}, {end_row(g) if only is None else last}, s) rate=0/s")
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
    for n, fluid, (x, y), side, rate in PIPES:
        o.append(f"port {n}: in {fluid} @({x}, {y}, {side}) rate={rate}/s")
    nets += [f"net {n}: {body}" for n, body, _ in PIPE_NETS]
    open(out, "w").write("\n".join(o + [""] + nets) + "\n")

# ---- core3, phase one and a half: the standing core grown into one that launches. Grown in four stages, each laid on the last:
# a processing units, b the second works, c low density structures, d rocket fuel and the yard, e a third segment in the refinery's row. All of it lies south of the
# core's users, for a new tap stands only past the end of a standing lane; the box grows south, the heads stay where they are.
SOUTH3 = 420
STAGES = "abcde"
JOINS3 = {"pu": ("processing-unit", 138, 1, "join", 292, None),     # the table's batteries' place: ba stands on the units'
          "ld": ("low-density-structure", 132, 1, "join", 262, None)}
# name: stage, module, file, x, y, width, height
BLOCKS3 = {"proc": ("a", "Processors<n=6>", "processors.fk", 185, 288, 18, 9),
           "w2": ("b", "Works2", "works2.fk", 157, 356, 201, 52),
           "lds": ("c", "Structures<n=9>", "structures.fk", 170, 261, 29, 9),
           "rf": ("d", "RocketFuel<n=5>", "rocketfuel.fk", 169, 335, 80, 10),
           "yard": ("d", "Yard<n=2>", "yard.fk", 205, 289, 31, 17)}
# group, user (the tap's name), north row, {stage: the ports its taken belt feeds from that stage on}
TAPS3 = [("fe", "works2", 282, {"b": "w2.p_iron_plate"}), ("br", "works2", 298, {"b": "w2.p_stone_brick"}),
         ("cu", "works2", 314, {"b": "w2.p_copper_plate", "c": "lds.copper"}),
         ("gc", "works2", 330, {"a": "proc.green", "b": "w2.p_electronic_circuit"}),
         ("rc", "works2", 346, {"a": "proc.red", "b": "w2.p_advanced_circuit"}),
         ("st", "works2", 362, {"b": "w2.p_steel_plate", "c": "lds.steel"}),
         ("pu", "works2", 320, {"b": "w2.p_processing_unit", "d": "yard.units"}),
         ("pl", "lds", 266, {"c": "lds.plastic"}), ("ld", "yard", 284, {"d": "yard.structures"})]
# name: stage, fluid, cell, rot
PUMPS3 = {"acid_pump": ("a", "sulfuric-acid", 160, 100, 2), "water_pump2": ("b", "water", 147, 196, 2),
          "lube_pump": ("b", "lubricant", 148, 120, 2), "light_pump": ("d", "light-oil", 154, 80, 2),
          "gas_pump": ("d", "petroleum-gas", 151, 80, 2)}
NETS3 = {"a": ["units_made: proc.out -> pu_join.a0", "acid_south: acid.out -> acid_pump.back", "acid_proc: acid_pump.front -> proc.acid"],
         "b": ["water_w2b: water_pump2.front -> w2.p_water",
               "lube_w2: lube_pump.front -> w2.p_lubricant", "ore_w2: ore.out -> w2.p_iron_ore"],
         "c": ["structures_made: lds.out -> ld_join.a0"],
         "d": ["light_south: refinery.light_oil -> light_pump.back", "light_fuel: light_pump.front -> rf.light",
               "gas_south: refinery.gas -> gas_gauge.fill, gas_pump.back", "gas_fuel: gas_pump.front -> rf.petroleum", "fuel_made: rf.out -> yard.fuel",
               "space: yard.space -> space_out"],
         "e": []}             # the refinery's own row grown by a segment (write3): its gas goes where sulfur and plastic want it
GAUGE = (151, 75)            # the tank that reads the northern gas, beside the pump that lets it south
ORE_HAND = (150, 402)        # the requester chest and hand that put robots' iron ore on a belt for the works' concrete
SPACE_OUT = (192, 313)
# roboports, north-west cells: a chain from the works' ports down the growth's west side, five under the second works
PORTS3 = {"a": ((184, 276), (184, 227), (184, 324)), "b": ((179, 372), (167, 412), (207, 414), (247, 414), (287, 414), (327, 414)),
          "c": ((236, 276),), "d": ((236, 324),), "e": ()}

def rooms3():
    """every box the growth will stand in, all stages: no route of an earlier stage runs through them"""
    out = [(x, y, x + w - 1, y + h - 1) for _, _, _, x, y, w, h in BLOCKS3.values()]
    out += [(x, y, x + 3, y + 3) for v in PORTS3.values() for x, y in v]
    out += [(GAUGE[0] - 1, GAUGE[1] - 1, GAUGE[0] + 1, GAUGE[1] + 1)]
    out += [(ORE_HAND[0], ORE_HAND[1] - 2, ORE_HAND[0], ORE_HAND[1])]
    return out

def use3(stage):
    """the tables as stage `stage` has them"""
    upto = STAGES[:STAGES.index(stage) + 1]
    have = {n for n, b in BLOCKS3.items() if b[0] in upto}
    if "c" in upto: GROUPS["ld"] = JOINS3["ld"]
    GROUPS["pu"] = JOINS3["pu"]
    for g, user, y, ports in TAPS3:
        port = ", ".join(v for s, v in sorted(ports.items()) if s in upto)
        if port: TAPS.append((g, user, y, port))
    return have, upto

def write3(out, stage, imports="blocks/"):
    """core3 as stage `stage` stands. Changes the module's tables: once a process"""
    have, upto = use3(stage)
    if "e" in upto:
        BLOCKS["refinery"] = ("Refinery<n=3>",) + BLOCKS["refinery"][1:]
        PIPES[1] = PIPES[1][:4] + (240,)
        PIPE_NETS[:] = [(n, b.replace("rate=160/s", "rate=240/s"), u) for n, b, u in PIPE_NETS]
    write(out, red=2, green=1, imports=imports)
    head, nets = open(out).read().split("\nnet ", 1)
    head = head.split("\n"); nets = ["net " + nets.strip("\n")]
    at = next(i for i, l in enumerate(head) if l.startswith("box "))
    head[at] = f"box ({WEST}, {NORTH}) ({EAST}, {SOUTH3})"
    mods = {}
    for n in sorted(have): mods.setdefault(BLOCKS3[n][2], []).append(BLOCKS3[n][1].split("<")[0])
    imp = [f'import {", ".join(sorted(m))} from "{imports}{f}"' for f, m in sorted(mods.items())]
    imp += ['import NetTaker from "stock.fk"'] if "b" in upto else []
    head[1:1] = imp
    body = [f"{n} = {BLOCKS3[n][1]} @({BLOCKS3[n][3]}, {BLOCKS3[n][4]})" for n in BLOCKS3 if n in have]
    body += [f"{n} = Pump<fluid={f}> @({x}, {y}, rot {r})" for n, (s, f, x, y, r) in PUMPS3.items() if s in upto]
    if "b" in upto: body.append(f"ore = NetTaker<item=iron-ore, count=100, belt=fast-transport-belt> @({ORE_HAND[0]}, {ORE_HAND[1]})")
    body += [f"port{s}{i} = Literal<file=\"{imports.replace('blocks/', '')}fields/roboport.ent\"> @({x + 2}, {y + 2})"
             for s in upto for i, (x, y) in enumerate(PORTS3[s])]
    if "d" in upto: body.append(f"port space_out: out space-science-pack @({SPACE_OUT[0]}, {SPACE_OUT[1]}, w) rate=0/s")
    if "d" in upto:     # gas goes south to rocket fuel only while it stands high in the north: a pump lets nothing back, and
        # without the gate it takes the gas that plastic and sulfur are waiting for into the southern pipes first
        at = next(i for i, l in enumerate(head) if l.startswith("import Pump "))
        head[at] = 'import Pump, Tank from "power.fk"'
        rel = imports.replace("blocks/", "")
        gate = ["", "module GasGate box (0, -1) (0, 0) {", f'  m = Literal<file="{rel}fields/gas_pump.ent"> @(0, 0)',
                "  set m: circuit_enabled = true",
                '  set m: circuit_condition = {first_signal: {type: fluid, name: petroleum-gas}, comparator: ">", constant: 20000}',
                "  port back: in petroleum-gas @cells box (0, -1) (0, 0)", "  port front: out petroleum-gas @cells box (0, -1) (0, 0)",
                "  port gate: wire m.circuit", "}"]
        body = [l for l in body if not l.startswith("gas_pump =")]
        body += [f"gas_pump = GasGate @({PUMPS3['gas_pump'][2]}, {PUMPS3['gas_pump'][3]}, rot 2)",
                 f"gas_gauge = Tank<fluid=petroleum-gas> @({GAUGE[0]}, {GAUGE[1]})", "wire spare red: gas_gauge.read -> gas_pump.gate"]
        head += gate
    extra = [f"net {n}" for s in upto for n in NETS3[s]]
    if "b" in upto:     # works2's water and lubricant are further takers of the standing nets, each through a pump of its own
        for name, taker in (("water_works", "water_pump2.back"), ("lubricant", "lube_pump.back")):
            assert f"net {name}: " in nets[0]
            nets[0] = re.sub(rf"(?m)^(net {name}: .*)$", rf"\1, {taker}", nets[0])
    open(out, "w").write("\n".join(head + body + [""] + nets + extra) + "\n")

if __name__ == "__main__":
    write(os.path.join(KS, "core.fk"))
    write(os.path.join(KS, "core_grown.fk"), red=3, green=2)
