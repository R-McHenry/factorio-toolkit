"""Writes keystone/blocks/works2.fk and its hand-placed belts (blocks/ents/works2*.ent): python3.12 keystone/bench/works2_gen.py
The second works: what the rocket silo and a reactor cluster are made of, in the manner of the first (bench/works_gen.py):
belts run east, every third row, below them stand the benches, each taking what it needs by a splitter and a column of its own.
A row begins at its source and ends at its last user (no dead end that fills)."""
import itertools, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.facts.catalog import Catalog
C = Catalog.load()
# the rows, north to south (y = 3 * row). Two items share a row where the first has ended before the second begins.
# The dear things lie lowest, for a branch holds what its length holds: steel, red circuits and processing units have short ones.
ROW = {"iron-plate": 0, "iron-gear-wheel": 1, "pipe": 2, "stone-brick": 3, "iron-ore": 4, "electric-engine-unit": 4, "copper-plate": 5,
       "concrete": 6, "electronic-circuit": 7, "processing-unit": 8, "advanced-circuit": 9, "steel-plate": 10, "water": 11, "lubricant": 12}
FLUIDS = ("water", "lubricant")
FROM_WEST = ["iron-plate", "stone-brick", "iron-ore", "copper-plate", "electronic-circuit", "processing-unit", "advanced-circuit",
             "steel-plate", "water", "lubricant"]
T = 3 * 13                      # the first row of the benches
LIMIT = {"steel-chest": 50, "heat-pipe": 500, "heat-exchanger": 50, "steam-turbine": 90, "centrifuge": 4, "nuclear-reactor": 4,
         "rocket-silo": 1, "pipe-to-ground": 150, "offshore-pump": 4, "pump": 10, "fast-underground-belt": 50, "fast-splitter": 20,
         "long-handed-inserter": 50, "arithmetic-combinator": 10, "decider-combinator": 10, "concrete": 100, "engine-unit": 10,
         "electric-engine-unit": 10, "accumulator": 20}
FULL = ("rocket-silo", "nuclear-reactor", "centrifuge")   # a hand of these also stops while its machine holds one craft of its item
GATED = ("heat-pipe", "heat-exchanger", "steam-turbine", "centrifuge", "nuclear-reactor", "rocket-silo")   # their inputs stop with them

def num(v): return f"{v:.4g}"

class Block:
    def __init__(s, name):
        s.name, s.cells, s.lines, s.fk, s.sets = name, {}, [], [], []
        s.sinks, s.drivers, s.first, s.last, s.taps, s.ups = {}, {}, {}, {}, [], []
        s.n, s.wires = 0, {}
    def put(s, x, y, text, cells=None):
        for c in cells or [(x, y)]:
            assert c not in s.cells, (c, text, s.cells[c]); s.cells[c] = text
        s.lines.append(text)
    def belt(s, x, y, d): s.put(x, y, f"$belt {x},{y} {d}")
    def under(s, x, y, d, end): s.put(x, y, f"$under {x},{y} {d} ug={end}")
    def pipe(s, x, y): s.put(x, y, f"pipe {x},{y}")
    def ptg(s, x, y, d): s.put(x, y, f"pipe-to-ground {x},{y} {d}")
    def hand(s, x, y, d, kind="$hand", gate=None, holds=None):
        name = ""
        if gate or holds:
            s.n += 1; name = f"h{s.n}: "
        if holds:
            machine, item, amount = holds
            s.sets += [f"  set o/h{s.n}: circuit_enabled = true",
                       f"  set o/h{s.n}: circuit_condition = {{first_signal: {{type: item, name: {item}}}, comparator: \"<\", constant: {amount}}}"]
            s.wires.setdefault(machine, []).append(f"o/h{s.n}")
        if gate:
            s.sets += [f"  set o/h{s.n}: connect_to_logistic_network = true",
                       f"  set o/h{s.n}: logistic_condition = {{first_signal: {{type: item, name: {gate}}}, comparator: \"<\", constant: {LIMIT[gate]}}}"]
        s.put(x, y, f"{name}{kind} {x},{y} {d}")
    def machine(s, name, recipe, cx, cy, wet=None):
        if recipe in FULL: s.fk.append(f"  {name} = Read<recipe={recipe}> @({cx}, {cy})")
        elif wet is None: s.fk.append(f"  {name} = Assembler<entity=$m, recipe={recipe}> @({cx}, {cy})")
        else: s.fk.append(f"  {name} = WetMachine<recipe={recipe}> @({cx}, {cy}{', rot 3' if wet == 'W' else ''})")
    def chest(s, name, x, y): s.fk.append(f"  {name} = Provider @({x}, {y})"); assert (x, y) not in s.cells; s.cells[(x, y)] = name
    def use(s, item, sink): s.sinks.setdefault(item, []).append(sink)
    def make(s, item, src): s.drivers.setdefault(item, []).append(src)
    def tap(s, item, x, end):
        """the branch of `item` at splitter column x, its belt running down column x+1 to row `end`"""
        s.taps.append((item, x, end))
    def up(s, item, x, y0):
        """from row y0 up column x into the item's row"""
        s.ups.append((item, x, y0))
    def rows(s):
        """the rows, the taps and the up columns, once every bench has said what it wants"""
        start = {i: 0 for i in FROM_WEST}
        for item, x, y0 in s.ups: start[item] = min(start.get(item, 10**6), x)
        last = {}
        for item, x, end in s.taps: last[item] = max(last.get(item, -1), x)
        for item in FLUIDS:
            if item in s.fluid_drop:
                cols = s.fluid_drop[item]; y = 3 * ROW[item]
                for x in range(0, max(cols) + 1): s.pipe(x, y)
        for item, x, end in s.taps:
            r = 3 * ROW[item]
            if x == last[item]: s.belt(x + 1, r, "S")            # the row's last user: it turns down, no splitter
            else: s.put(x, r + 1, f"$split {x},{r + 1} E", [(x, r), (x, r + 1)])
        for item, x, end in s.taps:
            r = 3 * ROW[item]; bx, y = x + 1, r + 1
            while y <= end:
                if y > r + 1 and y + 1 < T and (y + 1) % 3 == 0 and y + 2 <= end:
                    s.under(bx, y, "S", "in"); s.under(bx, y + 2, "S", "out"); y += 3
                else: s.belt(bx, y, "S"); y += 1
        for item, x, y0 in s.ups:
            r, y = 3 * ROW[item], y0
            while y > r:
                if y < T and (y - 1) % 3 == 0 and y - 1 != r: s.under(x, y, "N", "in"); s.under(x, y - 2, "N", "out"); y -= 3
                else: s.belt(x, y, "N"); y -= 1
            if x == start[item] and item not in FROM_WEST: s.belt(x, r, "E")      # the first maker turns into its row
        for item, x0 in start.items():
            if item in FLUIDS or item not in last: continue
            r = 3 * ROW[item]
            end = last[item]
            taken = {x for i, x, _ in s.taps if i == item}
            for x in range(x0 + (0 if item in FROM_WEST else 1), end + 1):
                if x in taken and x != end: continue          # a splitter stands here
                if x == end: continue                          # the splitter or the corner at x+1 ...
                s.belt(x, r, "E")
            s.belt(end, r, "E")

# ---- benches. Columns from the bench's west edge x: tap/branch/hand
SLOT = {"C": (0, 3, "W", "long-handed-inserter", 1), "A": (1, 3, "W", "$hand", -1),
        "B": (7, 7, "E", "$hand", -1), "D": (8, 7, "E", "long-handed-inserter", 1)}
def assign(items):
    """slots for up to four items: a long hand's branch must pass its fast neighbour's splitter (C below A, D above B)"""
    for names in itertools.permutations("ABDC", len(items)):
        m = dict(zip(names, items))
        if "C" in m and ("A" not in m or ROW[m["C"]] <= ROW[m["A"]]): continue
        if "D" in m and ("B" not in m or ROW[m["D"]] >= ROW[m["B"]]): continue
        yield m

def need_of(b, machine, recipe, item):
    if recipe not in FULL: return None
    return (machine, item, next(i["amount"] for i in C.recipe(recipe)["ingredients"] if i["name"] == item))

def stack(b, x, name, machines, items, *, out, gate=None, wetfirst=None, prefer=("A", "B", "C", "D"), double=(), slots=None):
    """A bench: machines stacked top to bottom, each handing to the next. `machines` [(recipe, [items by hand], fluid)];
    `items` {item: rate} what the bench draws; `out` the good, into a chest below; `double` items that get a second fast hand
    (a second tap on the east side)."""
    cx = x + 5
    want = list(items) + [i for i in double]
    best = None
    for m in assign(want):
        if len({s for s, i in m.items()}) != len(want): continue
        # fluid from the west takes the middle row of the west side of that machine
        score = sum((1 if s in "AB" else 0) * items.get(i, 0) for s, i in m.items()) * 100 + sum(prefer.index(s) * -0.01 for s in m)
        if best is None or score > best[0]: best = (score, m)
    assert best, (name, want)
    slots = slots or best[1]
    if os.environ.get("SLOTS"): print(name, {k: (v, items[v]) for k, v in slots.items()})
    deepest = {}
    for k, (recipe, takes, fluid) in enumerate(machines):
        yc = T + 1 + 4 * k
        mname = f"{name}{k}"
        b.machine(mname, recipe, cx, yc, fluid)
        for s, item in slots.items():
            if item not in takes: continue
            col, hcol, side, kind, dy = SLOT[s]
            y = yc + dy
            b.hand(x + hcol, y, side, kind, gate=out if out in GATED and gate is None else gate, holds=need_of(b, mname, recipe, item))
            deepest[s] = max(deepest.get(s, 0), y)
            need = items[item] / max(1, sum(item in t for _, t, _ in machines) * sum(i == item for i in slots.values()))
            b.use(item, f"{mname}.feed rate={num(need)}/s")
        if k: b.hand(cx, yc - 2, "N")        # from the machine above
    for s, item in slots.items():
        col = SLOT[s][0]
        b.tap(item, x + col, deepest[s])
    return cx, T + 1 + 4 * (len(machines) - 1)

def chest_below(b, name, out, cx, yc, rate, gate=None):
    b.hand(cx, yc + 2, "N", gate=gate or out)
    b.chest(f"c_{name}", cx, yc + 3)

def inner_nets(b, name, machines, rates):
    for k in range(1, len(machines)):
        b.fk_nets.append(f"  net {name}{k}in: {name}{k - 1}.take -> {name}{k}.feed rate={num(rates[k - 1])}/s")

def bench(b, x, name, machines, items, out, rate, inner=(), **kw):
    cx, yc = stack(b, x, name, machines, items, out=out, **kw)
    inner_nets(b, name, machines, inner)
    chest_below(b, name, out, cx, yc, rate)
    b.fk_nets.append(f"  net {name}_made: {name}{len(machines) - 1}.take -> c_{name}.fill rate={num(rate)}/s")

def maker(b, x, name, recipe, item, count, items, wet=False):
    """makers of a shared part: stacked, each handing east into the column that goes up into the part's row"""
    want = list(items)
    slots = dict(zip("AC", sorted(want, key=lambda i: ROW[i])))
    deepest = {}
    for k in range(count):
        yc = T + 1 + 4 * k
        mname = f"{name}{k}"
        b.machine(mname, recipe, x + 5, yc, "N" if wet else None)
        for s, it in slots.items():
            col, hcol, side, kind, dy = SLOT[s]
            b.hand(x + hcol, yc + dy, side, kind); deepest[s] = yc + dy
            b.use(it, f"{mname}.feed rate={num(items[it] / count)}/s")
        b.hand(x + 7, yc, "W")
        b.make(item, f"{mname}.take")
    for s, it in slots.items(): b.tap(it, x + SLOT[s][0], deepest[s])
    b.up(item, x + 8, T + 1 + 4 * (count - 1))

def concrete_chest(b, x):
    b.tap("concrete", x + 1, T)
    b.hand(x + 3, T, "W", gate="concrete")
    b.chest("c_concrete", x + 4, T)
    b.use("concrete", "c_concrete.fill rate=0.2/s")

def engines(b, x):
    """engine machine over the electric engine machine; lubricant by pipe on the west of the lower one. The electric engines go
    south, east and up into their row; a few stay here in chests."""
    items = {"steel-plate": 0.08, "iron-gear-wheel": 0.08, "pipe": 0.15, "electronic-circuit": 0.15}
    cx, yc = stack(b, x, "eng", [("engine-unit", ["steel-plate", "iron-gear-wheel", "pipe"], None),
                                 ("electric-engine-unit", ["electronic-circuit"], "W")],
                   {k: v for k, v in items.items()}, out="electric-engine-unit", slots={"A": "iron-gear-wheel", "C": "steel-plate", "B": "electronic-circuit", "D": "pipe"})
    b.fk_nets.append("  net eng_in: eng0.take -> eng1.feed rate=0.075/s")
    # engines: a chest north of the upper machine
    b.hand(cx, T - 1, "S", gate="engine-unit"); b.chest("c_engine", cx, T - 2)
    b.fk_nets.append("  net eng_stock: eng0.take -> c_engine.fill rate=0.01/s")
    # electric engines: down, east, up -- only while no silo is in stock, else the way to it fills with some 200 of them
    b.hand(cx, yc + 2, "N", gate="rocket-silo")
    y = yc + 3
    for xx in range(cx, x + 10): b.belt(xx, y, "E")
    b.up("electric-engine-unit", x + 10, y)
    b.hand(x + 7, y + 1, "N", gate="electric-engine-unit"); b.chest("c_electric", x + 7, y + 2)
    b.make("electric-engine-unit", "eng1.take")
    b.use("electric-engine-unit", "c_electric.fill rate=0.01/s")
    b.drop("lubricant", x + 3, T + 5)

def silo(b, x):
    """five things: four by the sides and the fifth from the north, down the middle"""
    items = {"steel-plate": 0.4, "concrete": 0.4, "electric-engine-unit": 0.07, "pipe": 0.04}
    cx, yc = stack(b, x, "silo", [("rocket-silo", list(items), None)], items, out="rocket-silo")
    b.tap("processing-unit", x + 4, T - 2)
    b.hand(cx, T - 1, "N", gate="rocket-silo", holds=need_of(b, "silo0", "rocket-silo", "processing-unit"))
    b.use("processing-unit", "silo0.feed rate=0.07/s")
    chest_below(b, "silo", "rocket-silo", cx, yc, 0.0004)
    b.fk_nets.append("  net silo_made: silo0.take -> c_silo.fill rate=0.0004/s")

def build():
    b = Block("Works2")
    b.fk_nets = []
    b.fluid_drop = {}
    def drop(item, col, yc):
        """from the fluid's row south into a machine: under what lies between"""
        r = 3 * ROW[item]
        b.fluid_drop.setdefault(item, []).append(col)
        if item == "water":        # into the north box of the machine whose middle is at yc+1
            b.ptg(col, r + 1, "N"); b.ptg(col, T - 1, "S")
        else:                      # into the west box of the machine at row yc: down column col, past the upper machine's hands
            b.ptg(col, r + 1, "N"); b.ptg(col, yc - 1, "S"); b.pipe(col, yc)
    b.drop = drop
    x = 0
    maker(b, x, "gear", "iron-gear-wheel", "iron-gear-wheel", 3, {"iron-plate": 6.0}); x += 9
    maker(b, x, "pipe", "pipe", "pipe", 2, {"iron-plate": 2.4}); x += 9
    for k in range(2):
        maker(b, x, f"conc{k}", "concrete", "concrete", 1, {"stone-brick": 0.375, "iron-ore": 0.075}, wet=True)
        b.drop("water", x + 5, T + 1); x += 9
    concrete_chest(b, x); x += 5
    engines(b, x); x += 11
    silo(b, x); x += 10
    bench(b, x, "reactor", [("nuclear-reactor", ["copper-plate", "steel-plate", "advanced-circuit", "concrete"], None)],
          {"copper-plate": 0.7, "steel-plate": 0.7, "advanced-circuit": 0.7, "concrete": 0.7}, "nuclear-reactor", 0.0015); x += 10
    bench(b, x, "centri", [("centrifuge", ["steel-plate", "iron-gear-wheel", "advanced-circuit", "concrete"], None)],
          {"steel-plate": 0.07, "iron-gear-wheel": 0.14, "advanced-circuit": 0.14, "concrete": 0.14}, "centrifuge", 0.0015); x += 10
    bench(b, x, "heatp", [("heat-pipe", ["copper-plate", "steel-plate"], None)],
          {"copper-plate": 2.5, "steel-plate": 1.25}, "heat-pipe", 0.12, double=("copper-plate",),
          slots={"A": "copper-plate", "D": "copper-plate", "B": "steel-plate"}); x += 10
    bench(b, x, "exch", [("heat-exchanger", ["copper-plate", "steel-plate", "pipe"], None)],
          {"copper-plate": 1.8, "steel-plate": 0.18, "pipe": 0.18}, "heat-exchanger", 0.017); x += 10
    bench(b, x, "pump", [("engine-unit", ["steel-plate", "iron-gear-wheel", "pipe"], None), ("pump", ["steel-plate", "pipe"], None)],
          {"steel-plate": 0.02, "iron-gear-wheel": 0.01, "pipe": 0.03}, "pump", 0.005, inner=(0.005,)); x += 10
    bench(b, x, "schest", [("steel-chest", ["steel-plate"], None)], {"steel-plate": 0.4}, "steel-chest", 0.05); x += 10
    bench(b, x, "turb", [("steam-turbine", ["copper-plate", "iron-gear-wheel", "pipe"], None)],
          {"copper-plate": 1.6, "iron-gear-wheel": 1.6, "pipe": 0.6}, "steam-turbine", 0.03); x += 10
    bench(b, x, "ptg", [("pipe-to-ground", ["iron-plate", "pipe"], None)], {"iron-plate": 0.3, "pipe": 0.6}, "pipe-to-ground", 0.1); x += 10
    bench(b, x, "offsh", [("offshore-pump", ["iron-gear-wheel", "pipe"], None)],
          {"iron-gear-wheel": 0.02, "pipe": 0.03}, "offshore-pump", 0.01); x += 10
    bench(b, x, "fug", [("transport-belt", ["iron-plate", "iron-gear-wheel"], None), ("underground-belt", ["iron-plate"], None),
                        ("fast-underground-belt", ["iron-gear-wheel"], None)],
          {"iron-plate": 0.4, "iron-gear-wheel": 0.8}, "fast-underground-belt", 0.04, inner=(0.1, 0.04)); x += 10
    bench(b, x, "fsplit", [("transport-belt", ["iron-plate", "iron-gear-wheel"], None),
                           ("splitter", ["iron-plate", "electronic-circuit"], None),
                           ("fast-splitter", ["iron-gear-wheel", "electronic-circuit"], None)],
          {"iron-plate": 0.2, "iron-gear-wheel": 0.3, "electronic-circuit": 0.3}, "fast-splitter", 0.02, inner=(0.08, 0.02)); x += 10
    bench(b, x, "longh", [("inserter", ["iron-plate", "iron-gear-wheel", "electronic-circuit"], None),
                          ("long-handed-inserter", ["iron-plate", "iron-gear-wheel"], None)],
          {"iron-plate": 0.2, "iron-gear-wheel": 0.2, "electronic-circuit": 0.1}, "long-handed-inserter", 0.05, inner=(0.05,)); x += 10
    for k, good in enumerate(("arithmetic-combinator", "decider-combinator")):
        bench(b, x, f"comb{k}", [("copper-cable", ["copper-plate"], None), (good, ["electronic-circuit"], None)],
              {"copper-plate": 0.1, "electronic-circuit": 0.1}, good, 0.02, inner=(0.1,)); x += 10
    b.width = x
    b.rows()
    return b

def write(b):
    open(os.path.join(ROOT, "keystone", "blocks", "ents", "works2.ent"), "w").write("\n".join(b.lines) + "\n")
    xs = max(x for x, y in b.cells); ys = max(y for x, y in b.cells)
    W, H = xs, ys
    o = ["# The second works: concrete, engines, electric engines, what a reactor cluster is made of, the rocket silo and the odd",
         "# parts nothing else makes. Written by keystone/bench/works2_gen.py; change it there.",
         "# Rows of belts and two pipes run east from the west edge; below them the benches, each making one good into a chest the",
         "# robots take from until the network holds the limit. All it takes comes in on the west edge (rows):",
         "#   " + ", ".join(f"{i} {3 * ROW[i]}" for i in FROM_WEST),
         'import Assembler, Provider from "machines.fk"', 'import WetMachine from "robots.fk"', "",
         "# a machine that says on its wire what it holds, what is being crafted included",
         "module Read<recipe> box (-1, -1) (1, 1) {",
         '  m = Literal<file="ents/robots_machine.ent", entity=assembling-machine-2, recipe=$recipe> @(0, 0)',
         "  set m: read_contents = true",
         "  set m: include_in_crafting = true",
         "  port feed: in @cells box (-1, -1) (1, 1)",
         "  port take: out @cells box (-1, -1) (1, 1)",
         "  port c: wire m.circuit",
         "}", "",
         f"module Works2<belt = fast-transport-belt, under = fast-underground-belt, split = fast-splitter, hand = fast-inserter, m = assembling-machine-2> box (0, 0) ({W}, {H}) {{",
         '  o = Literal<file="ents/works2.ent", belt=$belt, under=$under, split=$split, hand=$hand> @(0, 0)']
    o += b.sets + b.fk
    o += [f"  wire has{k} red: {m}.c -> {', '.join(h)}" for k, (m, h) in enumerate(b.wires.items())]
    for item in FROM_WEST:
        o.append(f"  port {pname(item)}: in {item} @(0, {3 * ROW[item]}, w)")
    nets = []
    for item in ROW:
        srcs = ([pname(item)] if item in FROM_WEST else []) + b.drivers.get(item, [])
        dst = b.sinks.get(item, [])
        if item == "water": dst = ["conc00.wet rate=10/s", "conc10.wet rate=10/s"]
        if item == "lubricant": dst = ["eng1.wet rate=1.2/s"]
        if dst: nets.append(f"  net n_{pname(item)}: {', '.join(srcs)} -> {', '.join(dst)}")
    o += nets + b.fk_nets + ["}", ""]
    o += ["# accumulators stand apart, by the battery works: iron plate and battery come in on the west edge",
          "module Accumulators box (0, 0) (5, 7) {",
          '  o = Literal<file="ents/works2_accu.ent", belt=fast-transport-belt, hand=fast-inserter> @(0, 0)',
          '  set o/h1: connect_to_logistic_network = true',
          '  set o/h1: logistic_condition = {first_signal: {type: item, name: accumulator}, comparator: "<", constant: 20}',
          "  a = Assembler<entity=assembling-machine-2, recipe=accumulator> @(4, 4)",
          "  c = Provider @(4, 7)",
          "  port iron: in iron-plate @(0, 0, w)",
          "  port battery: in battery @(0, 5, w)",
          "  net i: iron -> a.feed rate=0.15/s",
          "  net b: battery -> a.feed rate=0.375/s",
          "  net made: a.take -> c.fill rate=0.075/s", "}", ""]
    open(os.path.join(ROOT, "keystone", "blocks", "works2.fk"), "w").write("\n".join(o))
    # accumulator art: iron down column 1, battery straight in from the west
    acc = ["$belt 0,0 E", "$belt 1,0 S", "$belt 1,1 S", "$belt 1,2 S", "$belt 1,3 S", "$hand 2,3 W",
           "$belt 0,5 E", "$belt 1,5 E", "$hand 2,5 W", "h1: $hand 4,6 N"]
    open(os.path.join(ROOT, "keystone", "blocks", "ents", "works2_accu.ent"), "w").write("\n".join(acc) + "\n")
    print("width", W + 1, "height", H + 1)

def pname(item): return "p_" + item.replace("-", "_")

if __name__ == "__main__":
    write(build())
