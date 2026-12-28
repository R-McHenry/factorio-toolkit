"""Writes home.plan (the third opening): python3.12 keystone/opening/make_plan.py, after gen.py has written home/out."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))

def P(name, label=True):
    return (f"{name}: " if label else "") + f"paste home/out/{name}.fkp @0,0 ghosts"

PITS = [(x, 72) for x in (-33, -31, -29, -27, -25)] + [(x, 78) for x in (-31,)]
PITSCU = [(-35, 34), (-33, 34)]
OREFE = [(24 + 2 * i, y) for y in (23, 26) for i in range(4)]
ORECU = [(24 + 2 * i, 29) for i in range(8)]
COALB = [(53, y) for y in (54, 57)]
STONE = [(61, y) for y in (-18, -16, -14)]
UNITS = {"u1": (24, 0), "u2": (24, 8), "u3": (24, -8), "u4": (24, -16), "u5": (24, 16)}
def req(u, items):
    X, Y = UNITS[u]
    return f"request @{X},{Y} requester-chest {items}"
def at_q(u):
    X, Y = UNITS[u]; return f"@{X + 1},{Y + 4}"
def at_p(u):
    X, Y = UNITS[u]; return f"@{X + 3},{Y}"
def one(x, y):
    return f"decon {x},{y},{x},{y}"
def hand_at(u, w):
    X, Y = UNITS[u]
    return {"hp": (X + 1, Y), "hq": (X, Y + 2), "pq": (X + 2, Y + 2), "po": (X + 5, Y), "qo": (X + 3, Y + 4)}[w]
AM = "assembling-machine-1"
RED = "@-7,34"

nature = open(os.path.join(HERE, "home", "nature.txt")).read().split("\n")[:-1]

def block(name_lines):
    return "[\n" + "\n".join("  " + l for l in name_lines) + "\n]"

GA = "@-7,30"
def part_at(name):
    return f"paste home/out/{name}.fkp @0,0 ghosts"
def hands(u, ws):
    return [one(*hand_at(u, w)) for w in ws]

# ---- the mall turns to the science's parts, then the science is pasted, then two benches make circuits for the bill
def gear_to(recipe, request, lim):
    return [one(-7, 28), one(-9, 30), "at +8s", f"recipe {GA} {AM} {recipe}", f"request @-10,30 requester-chest {request}", "at +2s", part_at(lim)]
mall = [
    "when built fe0 and made stone-furnace >= 116",
    # machines first: the third bench's second assembler makes them, then the labs
    req("u3", "iron-plate=60 electronic-circuit=24 transport-belt=12"),
    req("u2", "iron-plate=60"), req("u4", "iron-plate=30 electronic-circuit=16"),
    *hands("u3", ("hq", "pq", "qo")), *hands("u2", ("qo",)), *hands("u4", ("qo",)),
    "at +8s",
    f"recipe {at_q('u3')} {AM} {AM}",
    part_at("lim_u3_am"), part_at("lim_u2_belt"), part_at("lim_u4_ins"),
    "when have assembling-machine-1 >= 20",
    *hands("u3", ("hq", "pq", "qo")), "at +8s",
    f"recipe {at_q('u3')} {AM} lab",
    part_at("lim_u3_lab"),
    "when research fast-inserter",
    *gear_to("splitter", "iron-plate=20 electronic-circuit=20 transport-belt=16", "lim_gear_split"),
    "when have splitter >= 3",
    *gear_to("fast-inserter", "iron-plate=20 electronic-circuit=16 inserter=8", "lim_gear_fast"),
    "when have fast-inserter >= 6",
    *gear_to("small-electric-pole", "wood=40 copper-cable=60", "lim_gear_pole"),
]
science = [
    "when built fe0 and have assembling-machine-1 >= 17 and have lab >= 16 and have inserter >= 40 and have splitter >= 3 and have small-electric-pole >= 36 and have transport-belt >= 250",
    "decon 22,-19,22,-19", "decon 22,-18,22,-18", *open(os.path.join(HERE, "home", "nature_sci.txt")).read().split("\n")[:-1], "at +30s",
    part_at("scitap"), part_at("scicu"), part_at("scilabs"), part_at("sciin"), part_at("scired"), part_at("scigreen"),
]
def circuits(u):
    X, Y = UNITS[u]
    return ["when have lab >= 16",
            req(u, "copper-plate=60 iron-plate=40"), *hands(u, ("hp", "hq", "pq", "qo")), "at +20s",
            f"recipe {at_p(u)} {AM} copper-cable", f"recipe {at_q(u)} {AM} electronic-circuit", part_at(f"lim_{u}_circ")]
# the studies done, nothing more goes to the science: its belt is cut, and the chests get the iron
after = ["when research advanced-material-processing and research electric-energy-distribution-1 and research logistics-2", "decon 22,-21,22,-21"]
# with the studies in, the first piece's own goods are made of what lies in the chests: steel furnaces, belts, hands
pieces = ["when research advanced-material-processing and research electric-energy-distribution-1 and research logistics-2",
          req("u2", "iron-plate=60"), req("u4", "iron-plate=30 electronic-circuit=30"),
          one(*hand_at("u2", "qo")), one(*hand_at("u4", "qo")),
          *gear_to("steel-furnace", "steel-plate=30 stone-brick=40", "lim_gear_furnace"),
          part_at("lim_u2_more"), part_at("lim_u4_more")]
# smoke at the two nearest nests and the farthest smoke from the kit, every five minutes (reading only)
SMOKE = "game --file smoke.lua"
smoke = ["on smoke repeat 5m when time >= 5m do " + SMOKE]
circ3 = circuits("u3")
circ5 = [circuits("u5")[0], P("u5"), P("u5q"), "when built u5q", *circuits("u5")[1:]]

works = [
    P("gearasm"), P("gearout"), P("u1"), P("u1q"),
    "when made stone-furnace >= 40",
    one(-9, 30),
    "at +8s",
    part_at("gearasm"),
    f"recipe {GA} {AM} iron-gear-wheel",
    "request @-10,30 requester-chest iron-plate=30",
]
labs_track = [
    # two labs, by the second assembler of the first pair
    "when made electronic-circuit >= 38 and made iron-gear-wheel >= 30",
    req("u1", "copper-plate=30 iron-plate=20 iron-gear-wheel=20 transport-belt=8 electronic-circuit=20"),
    one(*hand_at("u1", "hq")),
    "at +8s",
    part_at("u1q"),
    f"recipe {at_q('u1')} {AM} lab",
    "at +6s",
    req("u1", "copper-plate=30 iron-plate=20"),        # two labs' worth of circuits lie in the chest, and no more come
    "when have lab >= 2",
    P("labs1"),
    "when built labs1",
    "research automation electric-mining-drill steel-processing",
    one(UNITS["u1"][0] + 1, UNITS["u1"][1] + 4),
    P("redasm"), P("redhand"),
    "when research automation",
    # assemblers: the first pair's cable place makes them (cable stands in stock), until there are ten
    req("u1", "iron-plate=20 iron-gear-wheel=20 electronic-circuit=12 copper-cable=30 copper-plate=20"),
    one(*hand_at("u1", "hp")),
    "at +8s",
    part_at("u1"),
    f"recipe {at_p('u1')} {AM} assembling-machine-1",
    req("u1", "iron-plate=20 iron-gear-wheel=20 electronic-circuit=12 copper-cable=30 copper-plate=20"),
    P("red2"),
    "when built red2",
    part_at("u1q"),
    "when built u1q",
    P("u2"), P("u2q"),
    "when built u2q",
    P("u3"), P("u3q"),
    "when built u3q",
    P("u4"), P("u4q"),
]
furn = [
    # the furnaces of the later rows: the gear place makes them once the stone pit stands
    "when built fe4 and built stonepit",
    one(-7, 28),
    f"recipe {GA} {AM} small-electric-pole",
    "request @-10,30 requester-chest wood=20 copper-cable=40",
    "at +8s",
    part_at("lim_gearfree"),
    "when made small-electric-pole >= 60",
    one(-7, 28), one(-9, 30),
    "at +8s",
    part_at("gearasm"),
    f"recipe {GA} {AM} stone-furnace",
    "request @-10,30 requester-chest stone=100",
    "at +8s",
    part_at("lim_gearfree"),
    "when made stone-furnace >= 116",
    one(-7, 28),
    one(-9, 30),
    "at +8s",
    part_at("gearasm"),
    f"recipe {GA} {AM} iron-gear-wheel",
    "request @-10,30 requester-chest iron-plate=30",
    part_at("gearout"),
]
more = [
    "when built fe4",
    one(*hand_at("u1", "qo")),
    "at +8s",
    part_at("lim_u1free"),
]
revert = [
    "when research automation",
    "at +30s",
    "when made assembling-machine-1 >= 8",
    one(*hand_at("u1", "hp")),
    "at +8s",
    part_at("u1"),
    f"recipe {at_p('u1')} {AM} copper-cable",
    # the second one's hands may hold what its recipe does not want
    one(*hand_at("u1", "hq")), one(*hand_at("u1", "pq")),
    "at +8s",
    part_at("u1q"),
]

drills = [
    "when research electric-mining-drill and built u3q",
    req("u3", "iron-plate=40 electronic-circuit=18"),
    f"recipe {at_q('u3')} {AM} electric-mining-drill",
    one(*hand_at("u3", "qo")),
    "at +8s",
    part_at("lim_u3_drill"),
]


cells = [
    "when research automation",
    P("feed"), P("feed_u2"), P("feed_u3"), P("feed_u1"), P("feed_u4"), P("feed_u5"),
    P("fe4"), P("trunkB4"), P("stonepit"),
    P("bus0"), P("coaldrills"),
    "when built fe4 or time >= 24m",
    P("coaldrills2"), P("cu1"), P("trunkC1"), P("sinkC"), P("bus0b"), P("bus1"), P("port_cu"), P("port_w"),
    P("fe3"), P("trunkB3"),
    "when built fe3 and built cu1 or time >= 29m",
    P("fe2"), P("trunkA2"), P("cu0"), P("trunkC0"),
    "when built fe2 or time >= 34m",
] + [one(x, y) for x, r in PITS for y in (r + 3, r + 1)] + [
    "at +30s",
    P("fe1"), P("fe0"), P("fe5"), P("trunkA0"), P("trunkA1"),
    "when built fe0 or time >= 40m",
    # the plates' chests first, a minute's work for the robots, so that no row stands full while the columns go up
    P("sinkA"), P("sinkF"),
    "when built sinkA and built sinkF or time >= 36m",
    # the stock for the first district: steel, brick
    P("steelpoles"), P("steel0"), P("steel1"), P("steel2"), P("brick"),
    # steel enough for the bill: cut the columns' feed, or thirty furnaces would hoard twelve thousand plates' worth
    "when have steel-plate >= 850",
    "decon 7,52,7,52", "decon 17,52,17,52", "decon 27,54,27,54",
]

start = [
    # the spider's own robots would keep what they take down; hand them and its load to the base
    "game --file spider.lua trash unrequested=yes",
    P("tie"), P("grid"), P("power"),
    "when built power",
    "carry uranium-fuel-cell 3 in @-12,-14",
    "at +60s",
    "carry construction-robot 10 in @8,8",
]

ore = ["at 4m10s", P("orefe"), P("orecu"), "when built orefe and built orecu"] + (
    [f"carry iron-ore 50 in @{x},{y}" for x, y in OREFE] + [f"carry coal 4 in @{x},{y}" for x, y in OREFE] +
    [f"carry copper-ore 50 in @{x},{y}" for x, y in ORECU] + [f"carry coal 4 in @{x},{y}" for x, y in ORECU] +
    ["at +60s"] + [f"carry iron-plate 18 out @{x},{y}" for x, y in OREFE] + [f"carry copper-plate 18 out @{x},{y}" for x, y in ORECU] +
    ["at +60s"] + [f"carry iron-plate 18 out @{x},{y}" for x, y in OREFE] + [f"carry copper-plate 18 out @{x},{y}" for x, y in ORECU] +
    ["at +55s"] + [f"carry iron-plate 14 out @{x},{y}" for x, y in OREFE] + [f"carry copper-plate 14 out @{x},{y}" for x, y in ORECU] +
    ["at +60s"] + [one(x, y) for x, y in OREFE + ORECU])

def fuel(xs, n, dy=0):
    return [f"carry coal {n} in @{x},{y + dy}" for x, y in xs]

pits = (["at 5m", P("port_mid"), P("port_coal"), P("coalpit")] + [f"carry coal 14 in @{x},{y}" for x, y in COALB] + [P("pits1"), P("pitscu"),
         "at +20s"] + nature + ["at +10s"] + fuel(PITS, 8, 3) + fuel(PITS, 5, 1) + fuel(PITSCU, 8, 3) + fuel(PITSCU, 5, 1))
refuel = []
for i, (x, r) in enumerate(PITS):
    refuel.append(f"on fd{i} repeat 3m when time >= 8m do carry coal 6 in @{x},{r + 3}")
    refuel.append(f"on ff{i} repeat 3m when time >= 8m do carry coal 4 in @{x},{r + 1}")
for i, (x, r) in enumerate(PITSCU):
    refuel.append(f"on gd{i} repeat 3m when time >= 8m do carry coal 6 in @{x},{r + 3}")
    refuel.append(f"on gf{i} repeat 3m when time >= 8m do carry coal 4 in @{x},{r + 1}")
for i, (x, r) in enumerate(PITS):
    refuel.append(f"on po{i} repeat 100s when time >= 7m do carry iron-plate 25 out @{x},{r + 1}")
for i, (x, r) in enumerate(PITSCU):
    refuel.append(f"on qo{i} repeat 100s when time >= 7m do carry copper-plate 25 out @{x},{r + 1}")
for i, (x, y) in enumerate(COALB):
    refuel.append(f"on fc{i} repeat 3m when time >= 8m do carry coal 8 in @{x},{y}")
plates = []

power = [
    "when built power",
    "request @-16,-14 requester-chest uranium-fuel-cell=5",
    "at 5m",
    P("port_ne"),
]

ARM = len(sys.argv) > 2 and sys.argv[2] == "arm"      # the arm east: see arm/plan_arm.py
extra = ()
if ARM:
    sys.path.insert(0, os.path.join(HERE, "arm")); import plan_arm
    extra, pieces = plan_arm.tracks(), []
EAST = len(sys.argv) > 2 and sys.argv[2] == "east"    # the eastern iron, fairly: see east/east_plan.py
if EAST:
    sys.path.insert(0, os.path.join(HERE, "east")); import east_plan
    extra, pieces, after = east_plan.tracks(), [], east_plan.AFTER
out = ["# written by make_plan.py: the third opening, from the kickoff save `start`; ghosts and the kit's stock only",
       "from start",
       *refuel,
       *smoke,
       "on queue repeat 30s when research electric-mining-drill and alert no-research do research steel-processing logistics logistic-science-pack fast-inserter advanced-material-processing electric-energy-distribution-1 logistics-2",
       "[", "\n".join("  " + l for l in start), "  (",]
for tr in (works, labs_track, furn, more, revert, ore, drills, cells, pits, power) + (mall, science, after, circ3, circ5, pieces) + extra:
    if tr: out += ["  [", "\n".join("    " + l for l in tr), "  ]"]
out += ["  )", "]", "end +" + (sys.argv[1] if len(sys.argv) > 1 else "85m")]
if ARM:
    out = [l.replace("do research steel-processing logistics logistic-science-pack fast-inserter advanced-material-processing electric-energy-distribution-1 logistics-2",
                     "do research steel-processing gun-turret logistics logistic-science-pack fast-inserter logistics-2 electric-energy-distribution-1 advanced-material-processing") for l in out]
if EAST:
    out = east_plan.finish(out)
open(os.path.join(HERE, "east/east.plan" if EAST else "arm.plan" if ARM else "home.plan"), "w").write("\n".join(out) + "\n")
