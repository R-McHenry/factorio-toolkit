"""Writes keystone/blocks/works.fk and its hand-placed belts (blocks/ents/works_*.ent): python3.12 keystone/bench/works_gen.py
The tables below are the works: what a bench makes, how many a minute it must keep up, what is made just above it, its stock limit."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.facts.catalog import Catalog
C = Catalog.load()
# the trunk, north to south, one belt every third row; the first seven of TRUNK but gear come from the bus
TRUNK = ["iron-plate", "iron-gear-wheel", "electronic-circuit", "steel-plate", "copper-plate", "advanced-circuit", "stone-brick", "iron-stick", "copper-cable"]
MADE = ["iron-gear-wheel", "iron-stick", "copper-cable"]
T = 27                      # the first row under the trunk
P, F = 28, 32               # middle rows of the upper and lower machine
# (module, good, a minute, made above it, stock limit)
BENCHES = [      # west to east: a tap takes up to half of what reaches it, so what is made in small numbers stands before what is made in bulk
    ("Roboport", "roboport", 1.5, None, 15), ("Assembler2", "assembling-machine-2", 4, "assembling-machine-1", 30), ("Drill", "electric-mining-drill", 5, None, 30),
    ("Turret", "gun-turret", 1, None, 20), ("Rounds", "piercing-rounds-magazine", 5, "firearm-magazine", 100), ("ChemicalPlant", "chemical-plant", 1, "pipe", 10),
    ("BigPole", "big-electric-pole", 3, None, 30), ("MediumPole", "medium-electric-pole", 10, None, 100), ("Furnace", "steel-furnace", 6, None, 40),
    ("Splitter", "splitter", 5, "transport-belt", 40), ("Underground", "underground-belt", 10, "transport-belt", 60), ("FastInserter", "fast-inserter", 15, "inserter", 100),
    ("Inserter", "inserter", 30, None, 150), ("Pipe", "pipe", 60, None, 300), ("FastBelt", "fast-transport-belt", 20, "transport-belt", 200), ("Belt", "transport-belt", 120, None, 600),
]
MINES = 2000
def recipe(item):
    r = C.recipe(item)
    return {i["name"]: i["amount"] for i in r["ingredients"]}, next((p.get("amount", 1) for p in r["products"] if p["name"] == item), 1)

class Art:
    """Cells of one module's Literal; a second thing on a cell is a fault of the generator."""
    def __init__(s): s.cells, s.lines = set(), []
    def put(s, x, y, text, cells=None):
        for c in cells or [(x, y)]:
            assert c not in s.cells, (c, text); s.cells.add(c)
        s.lines.append(text)
    def belt(s, x, y, d): s.put(x, y, f"$belt {x},{y} {d}")
    def under(s, x, y, d, end): s.put(x, y, f"$under {x},{y} {d} ug={end}")
    def hand(s, x, y, d, kind="$hand", name=""): s.put(x, y, f"{name}{kind} {x},{y} {d}")
    def pole(s, x, y): s.put(x, y, f"$pole {x},{y}")
    def tap(s, x, r, end):
        """A splitter on the trunk at column x, row r; its branch runs down column x+1 under the belts below to row `end`."""
        s.put(x, r + 1, f"$split {x},{r + 1} E", [(x, r), (x, r + 1)]); s.split.add((x, r))
        x, y = x + 1, r + 1
        while y <= end:
            if y > r + 1 and y + 1 < T and (y + 1) % 3 == 0: s.under(x, y, "S", "in"); s.under(x, y + 2, "S", "out"); y += 3
            else: s.belt(x, y, "S"); y += 1
    def up(s, x, r):
        """From the row under the trunk up column x into the trunk belt of row r, from below."""
        y = T
        while y > r:
            if y < T and (y - 1) % 3 == 0 and y - 1 != r: s.under(x, y, "N", "in"); s.under(x, y - 2, "N", "out"); y -= 3
            else: s.belt(x, y, "N"); y -= 1
def trunk(a, width, rows, starts=None):
    """The straight trunk of a module: every row in `rows` across the whole width; a row that starts here begins at the column it is fed at."""
    for r in rows:
        for x in range(starts[1] if starts and starts[0] == r else 0, width):
            if (x, r) not in a.split: a.belt(x, r, "E")
def write(name, a):
    open(os.path.join(ROOT, "keystone", "blocks", "ents", f"works_{name}.ent"), "w").write("\n".join(a.lines) + "\n")
def art(): a = Art(); a.split = set(); return a
def num(v): return f"{v:.4g}"
HEAD = "<belt = fast-transport-belt, under = fast-underground-belt, split = fast-splitter, hand = fast-inserter, pole = medium-electric-pole, m = assembling-machine-2>"
LIT = 'belt=$belt, under=$under, split=$split, hand=$hand, pole=$pole'
def ports(width, ins, outs):
    return [f"  port i{r}: in {TRUNK[r]} @(0, {3 * r}, w)" for r in ins] + [f"  port o{r}: out {TRUNK[r]} @({width - 1}, {3 * r}, e)" for r in outs]
def limit(hand, good, n):
    return [f"  set o/{hand}: connect_to_logistic_network = true", f"  set o/{hand}: logistic_condition = {{first_signal: {{type: item, name: {good}}}, comparator: \"<\", constant: {n}}}"]

out = []
def maker(module, item, width, first, feed_rate):
    """A maker of a shared part: takes its plate off the trunk and puts the part back into its own belt of the trunk."""
    r_in = TRUNK.index(next(iter(recipe(item)[0]))); r_out = TRUNK.index(item)
    through = [r for r, t in enumerate(TRUNK) if t not in MADE or MADE.index(t) < MADE.index(item)]
    a = art()
    a.tap(0, 3 * r_in, T + 1)
    a.hand(2, T, "W"); a.hand(2, T + 1, "W")
    a.hand(6, T, "W"); a.up(7, 3 * r_out)
    a.pole(0, 29); a.pole(6, 30)
    rows = [3 * r for r in through] + [3 * r_out]
    trunk(a, width, rows, (3 * r_out, 7) if first else None)
    write(module.lower(), a)
    ins = through + ([] if first else [r_out])
    o = [f"module {module}{HEAD} box (0, 0) ({width - 1}, {T + 8}) {{",
         f'  o = Literal<file="ents/works_{module.lower()}.ent", {LIT}> @(0, 0)',
         f"  g = Assembler<entity=$m, recipe={item}> @(4, {T + 1})"]
    o += ports(width, ins, sorted(set(through + [r_out])))
    for r in sorted(set(through + [r_out])):
        src = ([f"i{r}"] if r in ins else []) + (["g.take"] if r == r_out else [])
        dst = [f"o{r}"] + ([f"g.feed rate={num(feed_rate)}/s"] if r == r_in else [])
        o.append(f"  net t{r}: {', '.join(src)} -> {', '.join(dst)}")
    out.extend(o + ["}", ""])

def bench(module, good, rate, pre, lim):
    need, made = recipe(good); crafts = rate / 60 / made
    final = {k: v * crafts for k, v in need.items()}
    above = {}
    if pre:
        pn, pm = recipe(pre)
        above = {k: v * final[pre] / pm for k, v in pn.items()}
    items = sorted((set(final) | set(above)) - {pre}, key=TRUNK.index)
    assert len(items) <= 4, (good, items)
    slots = dict(zip({1: "A", 2: "AB", 3: "ABC", 4: "ADCB"}[len(items)], items))
    # split column, hand column, pickup side, hand kind, row of the machine it serves
    SLOT = {"A": (1, 3, "W", "$hand", 0), "C": (0, 3, "W", "long-handed-inserter", 1), "B": (7, 7, "E", "$hand", 0), "D": (8, 7, "E", "long-handed-inserter", 1)}
    a = art()
    for s, item in slots.items():
        col, hcol, side, kind, dy = SLOT[s]
        rows = ([P - 1 + dy] if item in above else []) + ([F - 1 + dy] if item in final else [])
        if kind != "$hand" and final.get(item, 0) > 0.9: rows.append(F + 1)      # a long hand takes 1.2 a second: two
        a.tap(col, 3 * TRUNK.index(item), max(rows))
        for y in rows: a.hand(hcol, y, side, kind)
    if pre: a.hand(5, T + 3, "N")
    a.hand(5, T + 7, "N", name="h: ")
    a.pole(0, 30); a.pole(7, 30); a.pole(7, 35)
    trunk(a, 10, [3 * r for r in range(len(TRUNK))])
    write(module.lower(), a)
    o = [f"module {module}<belt = fast-transport-belt, under = fast-underground-belt, split = fast-splitter, hand = fast-inserter, pole = medium-electric-pole, m = assembling-machine-2, limit = {lim}> box (0, 0) (9, {T + 8}) {{",
         f'  o = Literal<file="ents/works_{module.lower()}.ent", {LIT}> @(0, 0)']
    o += limit("h", good, "$limit")
    if pre: o.append(f"  p = Assembler<entity=$m, recipe={pre}> @(5, {P})")
    o += [f"  a = Assembler<entity=$m, recipe={good}> @(5, {F})", f"  c = Provider @(5, {T + 8})"]
    o += ports(10, range(len(TRUNK)), range(len(TRUNK)))
    for r, item in enumerate(TRUNK):
        dst = [f"o{r}"] + ([f"p.feed rate={num(above[item])}/s"] if item in above else []) + ([f"a.feed rate={num(final[item])}/s"] if item in final else [])
        o.append(f"  net t{r}: i{r} -> {', '.join(dst)}")
    if pre: o.append(f"  net mid: p.take -> a.feed rate={num(final[pre])}/s")
    o.append(f"  net made: a.take -> c.fill rate={num(rate / 60)}/s")
    out.extend(o + ["}", ""])

def mines():
    """The land mines, with their own explosives: a chemical plant between two mine makers. Water by pipe, coal and sulfur one a lane from the west."""
    through = [r for r, t in enumerate(TRUNK) if t not in MADE]
    st = TRUNK.index("steel-plate"); a = art()
    a.tap(0, 3 * st, 31); a.tap(14, 3 * st, 31)
    a.hand(2, 31, "W"); a.hand(14, 31, "E"); a.hand(6, 31, "E"); a.hand(10, 31, "W")
    a.hand(4, 34, "N", name="h1: "); a.hand(12, 34, "N", name="h2: ")
    a.hand(8, 34, "S", "long-handed-inserter")
    a.put(0, 29, "pipe-to-ground 0,29 W"); a.put(2, 29, "pipe-to-ground 2,29 E")
    for x, y in [(3, 29), (4, 29), (5, 29), (6, 29), (7, 29), (7, 30)]: a.put(x, y, f"pipe {x},{y}")
    for x, y, d in [(0, 35, "E"), (1, 35, "E"), (2, 35, "S"), (0, 37, "E"), (1, 37, "E"), (2, 37, "N")] + [(x, 36, "E") for x in range(2, 9)]: a.belt(x, y, d)
    for x, y in [(2, 30), (6, 30), (10, 30), (14, 30), (6, 35), (10, 35)]: a.pole(x, y)
    trunk(a, 16, [3 * r for r in through]); write("mines", a)
    lim = lambda h: limit(h, "land-mine", "$limit")
    o = [f"module Mines<belt = fast-transport-belt, under = fast-underground-belt, split = fast-splitter, hand = fast-inserter, pole = medium-electric-pole, m = assembling-machine-2, limit = {MINES}> box (0, 0) (15, {T + 10}) {{",
         f'  o = Literal<file="ents/works_mines.ent", {LIT}> @(0, 0)', *lim("h1"), *lim("h2"),
         "  a = Assembler<entity=$m, recipe=land-mine> @(4, 32)", "  b = Assembler<entity=$m, recipe=land-mine> @(12, 32)",
         "  x = ChemPlant<recipe=explosives> @(8, 32)", "  ca = Provider @(4, 35)", "  cb = Provider @(12, 35)"]
    o += ports(16, through, through)
    o += ["  port water: in water @(0, 29, w)", "  port coal: in coal @(0, 35, w)", "  port sulfur: in sulfur @(0, 37, w)"]
    for r in through:
        o.append(f"  net t{r}: i{r} -> o{r}" + (", a.feed rate=0.0834/s, b.feed rate=0.0834/s" if r == st else ""))
    o += ["  net w: water -> x.in1 rate=3.34/s", "  net cl: coal -> x.feed rate=0.167/s", "  net su: sulfur -> x.feed rate=0.167/s",
          "  net ex: x.take -> a.feed rate=0.167/s, b.feed rate=0.167/s", "  net ma: a.take -> ca.fill rate=0.334/s", "  net mb: b.take -> cb.fill rate=0.334/s", "}", ""]
    out.extend(o)

mines()
maker("Gears1", "iron-gear-wheel", 8, True, 3)
maker("Gears", "iron-gear-wheel", 8, False, 3)
maker("Sticks", "iron-stick", 8, True, 0.6)
maker("Cable", "copper-cable", 8, True, 0.4)
for b in BENCHES: bench(*b)

# the whole works
row = [("mines", "Mines", 16), ("g1", "Gears1", 8), ("g2", "Gears", 8), ("g3", "Gears", 8), ("g4", "Gears", 8), ("g5", "Gears", 8), ("g6", "Gears", 8), ("sticks", "Sticks", 8), ("cable", "Cable", 8)]
row += [(f"b{k}", b[0], 10) for k, b in enumerate(BENCHES)]
def passes(kind):
    if kind == "Mines": return [r for r, t in enumerate(TRUNK) if t not in MADE], [r for r, t in enumerate(TRUNK) if t not in MADE]
    made = {"Gears1": (0, False), "Gears": (0, True), "Sticks": (1, False), "Cable": (2, False)}
    if kind not in made: return list(range(9)), list(range(9))
    k, has = made[kind]
    o = [r for r, t in enumerate(TRUNK) if t not in MADE or MADE.index(t) <= k]
    return [r for r in o if has or TRUNK[r] != MADE[k]], o
W = sum(w for *_, w in row)
o = ["# The whole works of phase one, west to east. It grows at its east end: a further bench is one more instance there and nine nets.",
     "# The trunk's east end is open for that bench and nothing takes from it: rate=0/s, else its port is owed all the belt carries (P1).",
     f"module Works box (0, 0) ({W - 1}, {T + 10}) {{"]
x = 0
for n, kind, w in row: o.append(f"  {n} = {kind} @({x}, 0)"); x += w
for r, t in enumerate(TRUNK):
    if t not in MADE: o.append(f"  port i{r}: in {t} @(0, {3 * r}, w)")
    o.append(f"  port o{r}: out {t} @({W - 1}, {3 * r}, e)")
o += ["  port water: in water @(0, 29, w)", "  port coal: in coal @(0, 35, w)", "  port sulfur: in sulfur @(0, 37, w)",
      "  net w: water -> mines.water", "  net cl: coal -> mines.coal", "  net su: sulfur -> mines.sulfur"]
for r, t in enumerate(TRUNK):
    prev = None if t in MADE else f"i{r}"
    for n, kind, w in row:
        ins, outs = passes(kind)
        if r in ins and prev: o.append(f"  net n{r}_{n}: {prev} -> {n}.i{r}")
        if r in outs: prev = f"{n}.o{r}"
    o.append(f"  net n{r}_end: {prev} -> o{r}" + (" rate=0.5/s" if t in ("iron-stick", "copper-cable") else " rate=0/s"))
o += ["}", ""]
intro = """# The works that make what the base builds itself and its land out of. Written by keystone/bench/works_gen.py; change it there.
# A trunk of nine belts runs east (a belt every third row: iron, gears, green, steel, copper, red, brick, sticks, cable);
# below it stand the benches, each taking what it needs off the trunk by a splitter and a column of its own, making one good
# into a chest the robots take from, until the robots' network holds `limit` of it. Phase one is `Works`; all it takes comes
# in on its west edge: iron plate 30 a second at most (one fast belt), green circuits 3, steel 3, copper 1, red circuits 1.2, stone brick 1,
# coal and sulfur 0.4, water by pipe.  A further bench: `Bench<good=Splitter> @(east end, 0)`.
import Assembler, ChemPlant, Provider from "machines.fk"

# a bench of any good: `good` names one of the bench modules below; all have the same ports
module Bench<good> box (0, 0) (9, 35) {
  u = $good @(0, 0)
""" + "".join(f"  port i{r}: in {t} @(0, {3 * r}, w)\n  port o{r}: out {t} @(9, {3 * r}, e)\n" for r, t in enumerate(TRUNK)) + "".join(f"  net a{r}: i{r} -> u.i{r}\n  net z{r}: u.o{r} -> o{r}" + (" rate=0.5/s" if TRUNK[r] in ("iron-stick", "copper-cable") else "") + "\n" for r in range(9)) + "}\n"
open(os.path.join(ROOT, "keystone", "blocks", "works.fk"), "w").write(intro + "\n" + "\n".join(out + o))
print("width", W)
