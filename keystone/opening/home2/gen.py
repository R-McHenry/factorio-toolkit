"""Writes home2.fk (the oil block extended, and the works, on home's supplies), routes and judges it off what stands at
minute 60 (oil/home60.json), holds each good's hand by the network's count, and writes home2.fkp.
    python3.12 keystone/opening/home2/gen.py"""
import collections, dataclasses, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); OP = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(OP))
sys.path.insert(0, ROOT)
from fk.api import *
from fk.facts.catalog import Catalog
CAT = Catalog.load()

# ---- the works: good -> machines of it
BENCH = {"iron-gear-wheel": 3, "copper-cable": 3, "electronic-circuit": 2, "iron-stick": 1, "pipe": 2, "engine-unit": 2,
         "electric-engine-unit": 2, "flying-robot-frame": 3, "construction-robot": 1, "roboport": 1, "gun-turret": 1, "rocket": 2,
         "transport-belt": 1, "fast-transport-belt": 1, "underground-belt": 1, "fast-underground-belt": 1, "splitter": 1, "fast-splitter": 1,
         "inserter": 1, "burner-inserter": 1, "fast-inserter": 1, "electric-mining-drill": 1, "steel-furnace": 1, "stone-furnace": 1,
         "firearm-magazine": 2, "boiler": 1, "steam-engine": 1, "medium-electric-pole": 1, "pipe-to-ground": 1, "offshore-pump": 1, "iron-chest": 1}
MACHINE = {"electric-engine-unit": "assembling-machine-2", "flying-robot-frame": "assembling-machine-2"}
# goods that lie in chests for the bill (limit: the bill's number), three or four to a chest
CHESTS = [["transport-belt", "underground-belt", "splitter"], ["fast-transport-belt", "fast-underground-belt", "fast-splitter"],
          ["inserter", "burner-inserter", "fast-inserter"], ["electric-mining-drill", "steel-furnace", "roboport"],
          ["boiler", "steam-engine", "medium-electric-pole"], ["pipe", "pipe-to-ground", "offshore-pump"],
          ["gun-turret", "rocket"], ["firearm-magazine"], ["construction-robot", "iron-chest"]]
BILL = {"transport-belt": 591, "fast-transport-belt": 307, "rocket": 300, "electric-mining-drill": 120, "medium-electric-pole": 102,
        "construction-robot": 100, "gun-turret": 148, "firearm-magazine": 960, "steam-engine": 86, "fast-inserter": 62, "inserter": 48, "steel-furnace": 48,
        "boiler": 43, "burner-inserter": 43, "pipe": 37, "iron-chest": 14, "underground-belt": 10, "roboport": 10, "pipe-to-ground": 8,
        "splitter": 6, "fast-splitter": 5, "offshore-pump": 3, "fast-underground-belt": 2}
CHEMS = [("hc", "heavy-oil-cracking"), ("lc1", "light-oil-cracking"), ("lc2", "light-oil-cracking"), ("lub", "lubricant"),
         ("acid", "sulfuric-acid"), ("bat", "battery"), ("exp", "explosives")]

# ---- where: a grid south of the oil block
COLS, ROWS = (66, 76, 86, 96, 106, 116, 126), (20, 29, 38, 47, 56, 65, 74, 83, 92, 101)
_g = read_terrain(os.path.join(OP, "ground.txt"))
_off = set(_g.blocking()) | set(_g.cliffs) | {c for v in _g.rocks.values() for c in v}
slots = [(x, y) for y in ROWS for x in COLS if not any((x + i, y + j) in _off for i in range(-2, 3) for j in range(-2, 3))]

def recipe(i): return CAT.recipe(i)
def ingredients(i): return [(g["name"], g["amount"]) for g in recipe(i)["ingredients"]]
def products(i): return [p["name"] for p in recipe(i)["products"]]

def design():
    src = ['# Home\'s second half: the oil block extended and the works, on home\'s supplies. Written by gen.py; change it there.',
           'import Pumpjack, Refinery, ChemPlant, Assembler, Chest, Requester from "machines.fk"', 'import OffshorePump from "power.fk"', '']
    oil = open(os.path.join(OP, "oil", "oil.fk")).read()
    mods = oil[oil.index("# a splitter into"):oil.index("\nbox (")]
    src.append(mods.replace('file="tap_cu', 'file="../oil/tap_cu').replace('file="tap_co', 'file="../oil/tap_co'))
    src.append('''# a chest of home's, saying what a hand takes from it
module Source<entity, item> box (0, 0) (0, 0) {
  m = Literal<file="one.ent", entity=$entity> @(0, 0)
  port take: out $item @cells (0, 0)
}''')
    open(os.path.join(HERE, "one.ent"), "w").write("m: $entity 0,0\n")
    src.append('''# the north iron trunk ends in a steel column the home play cuts off at (17,52): from there it goes on to the works
module TapFe2 box (17, 51) (17, 51) {
  l = Literal<file="tap_fe2.ent"> @(0, 0)
  port out: out iron-plate @(17, 51, e)
}''')
    src.append('''module TapFe3 box (22, -13) (23, -12) {
  l = Literal<file="tap_fe3.ent"> @(0, 0)
  port out: out iron-plate @(23, -13, n)
}''')
    open(os.path.join(HERE, "tap_fe3.ent"), "w").write("sp: splitter 23,-12 N output_priority=right\nb: transport-belt 23,-13 N\n")
    open(os.path.join(HERE, "tap_fe.ent"), "w").write("sp: splitter 23,4 N output_priority=right\nb: transport-belt 23,3 N\n")
    # home cuts its steel columns at 850 plates: two of the three are fed again
    src.append("box (-20, -52) (136, 115)\n")
    srcs, sinks = collections.defaultdict(list), collections.defaultdict(list)
    def use(machine, item_in=None, item_out=None):
        for i in item_in or []: sinks[i].append(f"{machine}.feed")
        for i in item_out or []: srcs[i].append(f"{machine}.take")
    # the oil block, as it was, with advanced processing
    for k, x in (("k0", 6), ("k1", 11), ("k2", 16)):
        src.append(f"{k} = Pumpjack @({x}, -10, rot 2)")
    src += ["r1 = Refinery<recipe=advanced-oil-processing> @(72, -16)", "r2 = Refinery<recipe=advanced-oil-processing> @(80, -16)",
            "pl = ChemPlant<recipe=plastic-bar> @(88, -16)", "su = ChemPlant<recipe=sulfur> @(94, -16)",
            "tfe = TapFe @(0, 0)", "tfe2 = TapFe2 @(0, 0)", "tfe3 = TapFe3 @(0, 0)", "tcu = TapCu @(0, 0)", "tco = TapCo @(0, 0)",
            "pump = OffshorePump @(-11, -49, rot 3)"]
    for n, r, x, y in [("cg1", "copper-cable", 72, -4), ("cg2", "copper-cable", 77, -4), ("cg3", "copper-cable", 92, -4),
                       ("cr", "copper-cable", 87, -4), ("g1", "electronic-circuit", 82, -4)] + [(f"a{i + 1}", "advanced-circuit", 70 + 5 * i, 6) for i in range(6)]:
        src.append(f"{n} = Assembler<entity=assembling-machine-1, recipe={r}> @({x}, {y})")
    # chemistry for the robots and the rockets
    logistic = lambda x, y: (abs(x - 75) <= 23 and abs(y - 66) <= 23) or (abs(x - 43) <= 23 and abs(y - 32) <= 23)
    usable = [(x, y) for x, y in slots if not (abs(x - 75) <= 4 and abs(y - 66) <= 4)]
    boxes = [s for s in usable if logistic(*s) and s[1] >= 56][:len(CHESTS) + 1]
    free = iter([s for s in usable if s not in boxes])
    src.append("newport = Literal<file=\"port.ent\"> @(0, 0)")
    open(os.path.join(HERE, "port.ent"), "w").write("p: roboport 75,66\n")
    for n, r in CHEMS:
        x, y = next(free); src.append(f"{n} = ChemPlant<recipe={r}> @({x}, {y})")
    # the works
    benches = {}
    for good, count in sorted(BENCH.items(), key=lambda kv: {"electric-engine-unit": 0, "roboport": 1}.get(kv[0], 2)):
        for i in range(count):
            n = good.replace("-", "_") + (f"_{i}" if count > 1 else "")
            x, y = next(free); m = MACHINE.get(good, "assembling-machine-1")
            if good == "electric-engine-unit":
                src.append(f"{n} = WetAssembler<recipe={good}> @({x}, {y})")
            else:
                src.append(f"{n} = Assembler<entity={m}, recipe={good}> @({x}, {y})")
            benches.setdefault(good, []).append(n)
    chests = []
    for k, goods in enumerate(CHESTS):
        x, y = boxes[k]; src.append(f"box{k} = Chest<entity=passive-provider-chest> @({x}, {y})"); chests.append((x, y))
    rest = list(free); print("slots used", len(slots) - len(rest), "of", len(slots)); free = iter(rest)
    # home's own chests as the sources of steel, brick and stone (a hand takes from them)
    sinks_ = [(1, 44), (1, 45), (5, 44), (5, 45), (18, -21), (19, -21), (19, -17)]
    src += [f"sk{i} = Source<entity=storage-chest, item=iron-plate> @({x}, {y})" for i, (x, y) in enumerate(sinks_)]
    srcs["iron-plate"] += [f"sk{i}.take rate=2/s" for i in range(len(sinks_))]
    src += [f"st0 = Requester<item=steel-plate, count=200> @({boxes[-1][0]}, {boxes[-1][1]})",
            "br = Source<entity=storage-chest, item=stone-brick> @(57, 10)", "stn = Source<entity=passive-provider-chest, item=stone> @(57, -11)"]
    for good, ns in benches.items():
        for n in ns:
            ins = [i for i, _ in ingredients(good) if i not in ("lubricant",)]
            use(n, ins, [good])
    for i in range(3): srcs["copper-cable"]
    own = [("gd0", "iron-gear-wheel"), ("gd1", "iron-gear-wheel"), ("cbd", "copper-cable"), ("ecd", "electronic-circuit")]
    for n, r in own:
        x, y = next(free); src.append(f"{n} = Assembler<entity=assembling-machine-1, recipe={r}> @({x}, {y})")
    first = ["electric_mining_drill", "splitter", "gun_turret"]
    for item in ("iron-gear-wheel", "electronic-circuit"):
        sinks[item] = [x for x in sinks[item] if x.split(".")[0] not in first]
    sinks["iron-plate"] += ["gd0.feed", "gd1.feed", "ecd.feed"]; sinks["copper-plate"] += ["cbd.feed"]
    own_nets = ["net dg: gd0.take, gd1.take -> electric_mining_drill.feed, splitter.feed, gun_turret.feed",
                "net dk: cbd.take -> ecd.feed", "net dc: ecd.take -> electric_mining_drill.feed, splitter.feed"]
    for n in ("lub",): pass
    for good in BENCH:
        if good in ("copper-cable",): continue
    srcs["iron-plate"] += ["tfe2.out rate=8/s", "tfe3.out rate=5/s"]; srcs["copper-plate"] += []
    srcs["steel-plate"] += ["st0.take rate=1/s"]
    srcs["stone-brick"] += ["br.take rate=0.5/s"]; srcs["stone"] += ["stn.take rate=0.5/s"]
    srcs["advanced-circuit"] += [f"a{i}.take" for i in range(1, 7)]
    sinks["iron-plate"] += ["acid.feed", "bat.feed"]; sinks["copper-plate"] += ["bat.feed"]
    sinks["coal"] += ["exp.feed"]; sinks["sulfur"] += ["acid.feed", "exp.feed"]
    srcs["battery"] += ["bat.take"]; srcs["explosives"] += ["exp.take"]; srcs["sulfur"] += ["su.take"]
    nets = ["net crude: k0.out, k1.out, k2.out -> r1.in2, r2.in2",
            "net gas: r1.out3, r2.out3, lc1.out1, lc2.out1 -> pl.in1, su.in2",
            "net light: r1.out2, r2.out2, hc.out1 -> lc1.in2, lc2.in2",
            "net heavy: r1.out1, r2.out1 -> hc.in2, lub.in1",
            "net wa: pump.out -> su.in1, r1.in1, r2.in1, hc.in1, lc1.in1, lc2.in1, acid.in1, exp.in1",
            "net lube: lub.out1 -> " + ", ".join(f"{n}.wet" for n in benches["electric-engine-unit"]),
            "net acidnet: acid.out1 -> bat.in1",
            "net co: tco.out rate=1/s -> pl.feed, exp.feed",
            "net cu: tcu.out rate=8/s -> cg1.feed, cg2.feed, cg3.feed, cr.feed, " + ", ".join(sinks.pop("copper-plate")),
            "net kg: cg1.take rate=1/s, cg2.take rate=1/s, cg3.take rate=1/s -> g1.feed",
            "net kr: cr.take -> " + ", ".join(f"a{i}.feed" for i in range(1, 7)),
            "net gcb: g1.take -> " + ", ".join(f"a{i}.feed" for i in range(1, 7)),
            "net pa: pl.take -> " + ", ".join(f"a{i}.feed" for i in range(1, 7)),
            "net ir1: tfe.out rate=1.2/s -> g1.feed"]
    sinks.pop("coal", None)
    where = {g: f"box{k}" for k, goods in enumerate(CHESTS) for g in goods}
    nets += own_nets
    items = sorted(set(srcs) | set(sinks) | set(where))
    for item in items:
        so, si = srcs.get(item, []), list(sinks.get(item, []))
        if item in where: si.append(f"{where[item]}.fill")
        if not so or not si: continue
        if item == "iron-plate":
            gears = [x for x in si if x.startswith(("iron_gear_wheel", "gd"))]
            si = [x for x in si if x not in gears]
            two = [x for x in so if x.startswith(("tfe3", "sk4", "sk5", "sk6"))]
            so = [x for x in so if x not in two]
            nets.append("net ir2: " + ", ".join(two) + " -> " + ", ".join(gears))
        nets.append(f"net n_{item.replace('-', '_')}: {', '.join(so)} -> {', '.join(si)}")
    wet = '''module WetAssembler<recipe> box (-1, -1) (1, 1) {
  m = Literal<file="wet.ent", recipe=$recipe> @(0, 0)
  port feed: in @cells box (-1, -1) (1, 1)
  port take: out @cells box (-1, -1) (1, 1)
  port wet: in @m.fluid1
}'''
    open(os.path.join(HERE, "wet.ent"), "w").write("m: assembling-machine-2 0,0 recipe=$recipe\n")
    open(os.path.join(HERE, "tap_fe2.ent"), "w").write("b: transport-belt 17,51 E\n")
    open(os.path.join(HERE, "home2.fk"), "w").write("\n".join(src + [""] + [wet, ""] + nets) + "\n")
    return chests, where

TAPS = {(22, 4), (23, 4), (10, -45), (10, -44), (48, 36), (49, 36), (17, 51), (22, -12), (23, -12)}
MEND = {(7, 52), (27, 54), (7, 51)}
ROBO = [(8, 8), (14, 38), (33, -9), (43, 32), (-36, 20), (75, 66)]          # the west port at -44,66 is moved east

def compile_():
    chests, where = design()
    force(research="all")
    g = read_terrain(os.path.join(OP, "ground.txt"))
    off = set(g.blocking()) | set(g.cliffs) | {c for v in g.rocks.values() for c in v} | set(g.trees)
    stand = read_reading(os.path.join(OP, "oil", "home60.json")).layout
    taken = {tuple(c) for e in stand.entities.values() for c in stand.cells(CAT, e)} - TAPS
    off |= MEND
    off |= {(x, y) for x in range(-30, 160) for y in range(-60, 120) if not any(max(abs(x - a), abs(y - b)) <= 54 for a, b in ROBO)}
    T = time.time()
    d = elaborate(os.path.join(HERE, "home2.fk"))
    for f in d.findings:
        if not f.warning: print("design", f.code, f.where, f.msg[:300])
    t = asks(d)
    base = standing_layout(d)
    mine = {tuple(c) for e in base.entities.values() for c in base.cells(CAT, e)}
    print("own pieces on standing", sorted(mine & taken)[:8], "on blocked", sorted(mine & off)[:8])
    opts = Options(keep_off=frozenset((off | taken) - mine), effort=Scoped(default=Effort(lanes=True, ground=True, tier="transport-belt", inserters=("inserter", "long-handed-inserter", "fast-inserter"))))
    r = route(d, base, t, options=opts)
    print("routed in", round(time.time() - T), [x.net for x in r.routes if x.state != "routed"])
    for f in r.findings:
        if not f.warning: print("route", f.code, f.where, f.msg[:250])
    return d, t, r, chests, where, off, taken

VEC = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
def cond(item, n):
    return (("connect_to_logistic_network", "true"), ("logistic_condition", '{"first_signal":{"type":"item","name":"%s"},"comparator":"<","constant":%d}' % (item, n)))

def finish(d, r, chests, off, taken):
    lay = r.layout
    # every hand that drops into one of the works' chests stops when the network holds the bill's number of its good
    held = collections.Counter()
    ents = dict(lay.entities)
    for rec in r.routes:
        if not rec.net.startswith("n_"): continue
        item = rec.net[2:].replace("_", "-")
        if item not in BILL: continue
        for k in rec.keys:
            e = ents.get(k)
            if e is None or "inserter" not in e.name: continue
            x, y = lay.xy(e); n = 2 if e.name == "long-handed-inserter" else 1
            vx, vy = VEC[e.piece._d]
            if (int(x - vx * n), int(y - vy * n)) in chests or (round(x - vx * n), round(y - vy * n)) in chests:
                ents[k] = dataclasses.replace(e, attrs=tuple(e.attrs) + cond(item, BILL[item])); held[item] += 1
    print("hands held:", dict(held))
    print("bill goods with no held hand:", [i for i in BILL if i not in held])
    lay = dataclasses.replace(lay, entities=ents)
    reading = read_reading(os.path.join(OP, "oil", "home60.json"))
    lay2, keys, ports = join_standing(lay, reading)
    cells = {tuple(x) for e in lay2.entities.values() for x in lay2.cells(CAT, e)}
    c = place_poles(lay2, pole="medium-electric-pole", standing=list(keys), keep_off=frozenset(off | taken | cells))
    for f in c.findings:
        if not f.warning: print("poles:", f.code, f.where, f.msg[:200])
    lay2 = merge(lay2, c.layout)
    new = set(lay.entities) | set(c.layout.entities)
    wires = [w for w in lay2.wires if w.a in new or w.b in new]
    partners = {k for w in wires for k in (w.a, w.b)} - new
    wires = [w for w in lay2.wires if w.a in new | partners and w.b in new | partners]
    out = lay2.with_entities(remove=[k for k in lay2.entities if k not in new | partners])
    out = dataclasses.replace(out, wires=tuple(wires))
    write_layout(out, os.path.join(HERE, "home2.fkp"))
    print("written", dict(collections.Counter(lay2.entities[k].name for k in new)))
    g = read_terrain(os.path.join(OP, "ground.txt"))
    nat = set(g.trees) | {c for v in g.rocks.values() for c in v}
    mine = {tuple(x) for k in new for x in lay2.cells(CAT, lay2.entities[k])}
    open(os.path.join(HERE, "nature.txt"), "w").write("".join(f"{x},{y}\n" for x, y in sorted(mine & nat)))

if __name__ == "__main__":
    d, t, r, chests, where, off, taken = compile_()
    j = judge(d, r.layout, t, routed=r)
    for x in j.findings:
        if not x.warning: print("judge", x.code, x.where, x.msg[:200])
    print(j.verdict.line())
    finish(d, r, chests, off, taken)

