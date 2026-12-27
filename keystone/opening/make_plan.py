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
    "save auto",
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
    "when made small-electric-pole >= 45",
    one(-7, 28), one(-9, 30),
    "at +8s",
    part_at("gearasm"),
    f"recipe {GA} {AM} stone-furnace",
    "request @-10,30 requester-chest stone=100",
    "at +8s",
    part_at("lim_gearfree"),
    "when made stone-furnace >= 108",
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
    "save drill",
    req("u3", "iron-plate=40 electronic-circuit=18"),
    f"recipe {at_q('u3')} {AM} electric-mining-drill",
    one(*hand_at("u3", "qo")),
    "at +8s",
    part_at("lim_u3_drill"),
]


cells = [
    "when research automation",
    P("feed"), P("feed_u2"), P("feed_u3"), P("feed_u1"), P("feed_u4"), P("feed_u5"),
    P("fe4"), P("trunkB4"), P("sinkB"), P("stonepit"),
    P("bus0"), P("coaldrills"),
    "when built fe4 or time >= 24m",
    P("coaldrills2"), P("cu1"), P("trunkC1"), P("sinkC"), P("bus0b"), P("bus1"), P("port_cu"), P("port_w"),
    P("fe3"), P("trunkB3"),
    "when built fe3 and built cu1 or time >= 29m",
    P("fe2"), P("trunkA2"), P("cu0"), P("trunkC0"),
    "when built fe2 or time >= 34m",
    "save half",
] + [one(x, y) for x, r in PITS for y in (r + 3, r + 1)] + [
    "at +30s",
    P("fe1"), P("fe0"), P("trunkA0"), P("trunkA1"),
    "when built fe0 or time >= 40m",
    # the stock for the first district: steel, brick
    P("steelpoles"), P("steel0"), P("steel1"), P("steel2"), P("brick"),
    # the plates' chests come once the steel is in: until then the columns take what the trunks carry
    "when have steel-plate >= 1100 or time >= 47m",
    P("sinkA"), P("sinkB2"),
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

out = ["# written by make_plan.py: the third opening, from the kickoff save `start`; ghosts and the kit's stock only",
       "from start",
       *refuel,
       "on queue repeat 30s when research electric-mining-drill and alert no-research do research steel-processing logistics logistic-science-pack fast-inserter gun-turret stone-wall military repair-pack radar lamp heavy-armor physical-projectile-damage-1 weapon-shooting-speed-1 automation-2 engine toolbelt advanced-material-processing fluid-handling",
       "[", "\n".join("  " + l for l in start), "  (",]
for tr in (works, labs_track, furn, more, revert, ore, drills, cells, pits, power):
    out += ["  [", "\n".join("    " + l for l in tr), "  ]"]
out += ["  )", "]", "end +" + (sys.argv[1] if len(sys.argv) > 1 else "75m")]
open(os.path.join(HERE, "home.plan"), "w").write("\n".join(out) + "\n")
