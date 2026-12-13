"""The story's build script: every stage of the iron factory's growth, built in order.

    python -m fk build story/build.py              # every build, its parts, and plan.txt

Each build is the same source (iron.fk) with other parameter values, on the ground the toolkit
read from a game (ground.txt, made by ground.py from setup.lua). The mall's iron route (its
trunk) is laid once for the end flow from the first smelter's mouth, and every build starts from
it and from the routes of the build before it (S2, N6), so what one stage laid stands in the
next. The second line is not in the trunk: when it comes, the player's own belts merge it into
the route as it stands (MERGE). Two patches (B14) run on every build: the smelter's west belts
turn red before the route step, the ore routes express after it. The story has two tracks,
so a build's layout is written in two parts: the iron part (field, smelter, ore route:
out/iN.fkp) and the mall part (the mall, the depot, the iron route: out/mN.fkp). The plan
(plan.txt) is written from the same tables: the first two parts are built at once; every later
one is laid as ghosts that robots build out of what the mall has made.
"""
import os

from fk.api import *  # noqa: F401,F403 - the steps

force(research="all")                   # the planner's lab force: everything researched (F2, K10)

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "iron.fk")
OUT = os.path.join(HERE, "out")

# one speed module in each of an assembling-machine-3's four slots (the blueprint's own form)
SPEED4 = [{"id": {"name": "speed-module"},
           "items": {"in_inventory": [{"inventory": 4, "stack": k} for k in range(4)]}}]
Y, R, B = "transport-belt", "fast-transport-belt", "express-transport-belt"
AM1, AM2, AM3 = "assembling-machine-1", "assembling-machine-2", "assembling-machine-3"

#: the iron track: the field and the smelter grow (parameters of each stage). Ore per second is
#: twice the drill pairs (an electric drill mines 0.5/s); plates are 2.5/s a quad.
IRON_TRACK = (
    dict(cols=1, drills=1, quads=1),        # the seed: 2/s of ore
    dict(cols=1, drills=2, quads=2),        # 4/s
    dict(cols=1, drills=3, quads=3),        # 6/s
    dict(cols=1, drills=5, quads=4),        # 10/s
    dict(cols=1, drills=8, quads=7),        # 16/s
    dict(cols=2, drills=8, quads=10),       # 32/s of ore, 25/s of plates
    # the second line comes: its field and smelter on the second patch, its plates merged into
    # the iron route that stands (MERGE); the first line grows on
    dict(cols=2, drills=8, quads=12, line2=1, drills2=3, quads2=2),   # 32 + 6/s; 30 + 5/s
    dict(cols=2, drills=9, quads=13, line2=1, drills2=7, quads2=5),   # 36 + 14/s; 32.5 + 12.5/s
)
#: The smelter's belts are yellow, but where more than a yellow belt's worth passes: a quad's
#: belts carry what the quads east of it make or melt, 1.25/s a belt a quad, so from 12 quads on
#: the west end's belts turn red (the patch ``red_head``), a few quads a stage, never the whole
#: smelter.
YELLOW = 15.0
PER_QUAD = 1.25
#: The field's collector and the ore route are of the depot's express belts from the start
#: (iron.fk: cbelt; the patch express_ore below), so they never change tier as the field grows.

#: the mall track: (parameters, belt tiers the iron route may use, what it waits on). The mall
#: stands whole from the seed on, its iron route with it, so a later stage replaces machines
#: (and belts by a faster tier) where they stand and never cuts the route that feeds the
#: makers of what replaces it. The sink pairs stand whole from the seed, opened and shut by
#: their circuits (cells.fk, RedPair); they drain the gear makers and the belt maker, which take
#: what iron the factory leaves: 2 plates/s a gear maker at assembling-machine-1, 3 at 2, 5 at
#: 3, 9 at 3 with four speed modules; seven gear makers. Each stage takes more than the flow
#: the next waits on, so the flow is not held by the mall. The second stage makes the iron
#: route red, which the second line's merge side-loads (MERGE_ON).
MALL_TRACK = (
    (dict(), (Y,), None),
    (dict(maker=AM2), (Y,), "flow iron-plate >= 6/s"),                       # about 22/s
    (dict(maker=AM3), (Y, R), "flow iron-plate >= 10/s"),                    # about 37/s
    (dict(maker=AM3, beacons=1, boost=SPEED4), (R,),
     "flow iron-plate >= 25/s"),                                            # about 66/s
)
#: The mall's iron route (its trunk) is laid once, for the end flow of 45/s coming from the first
#: smelter's mouth, as if the first line alone made it (an 18-quad smelter on three columns of
#: drills: a design that is never built), so the mall's route stands in one place from the seed
#: on. The second line is not in it: the route takes the second line's plates as it stands.
TRUNK = dict(cols=3, drills=8, quads=18)
#: the builds, in order: (iron stage, mall stage, the parts written from it). A mall part is
#: built against the iron the field can give by the time the next mall stage comes.
BUILDS = ((0, 0, ("i0",)), (1, 0, ("i1",)), (2, 0, ("i2", "m0")), (3, 1, ("i3",)),
          (4, 1, ("i4", "m1")), (5, 1, ("i5",)), (6, 2, ("i6", "m2")), (7, 3, ("i7", "m3")))

#: the mall's corridor, where the iron route of every later stage runs: the covers lay no
#: roboport or pole on it, nor on the beacon's place
CORRIDOR = frozenset((x, y) for x in range(-60, 0) for y in range(0, 4))
#: where the beacon will stand (iron.fk, beacon): the covers leave it free
BEACON = frozenset((x, y) for x in range(-29, -26) for y in range(-4, -1))
#: behind the mall's two rows of makers (their chests and the gaps between them): routes keep
#: off it, so the iron runs in the corridor and the covers have the gaps
BEHIND = frozenset((x, y) for x in range(-60, -9) for y in (*range(-10, -1), *range(5, 11)))

#: what the story ends on: 1.5 red belts of iron, on two red belts
IRON = 45.0

#: how many of each thing the factory is built of the mall keeps in stock (iron.fk: its makers
#: stop there). A stage is pasted once its things are made or the stock is full: robots build
#: the rest as it comes, and the stock stays small, so the first iron goes where it is needed.
STOCK = dict(stock_drill=4, stock_hand=6, stock_long=2, stock_belt=60)
CAP = {"electric-mining-drill": STOCK["stock_drill"], "inserter": STOCK["stock_hand"],
       "long-handed-inserter": STOCK["stock_long"], "transport-belt": STOCK["stock_belt"]}

#: what the mall makes; everything else a later stage is built of must be in the free depot
MALL = {"transport-belt", "fast-transport-belt", "inserter", "long-handed-inserter",
        "electric-mining-drill"}
#: the inserters a route may lay. Routes run only in the mall (the field and the smelter carry
#: their own hands), and the mall's hands are its own machinery: plain and long-handed ones it
#: makes, fast ones the depot gives, as it gives the mall's assemblers
HANDS = ("inserter", "long-handed-inserter", "fast-inserter")


#: The ground (part 20): the toolkit read it from a game made by setup.lua (ground.py) and
#: hands it over as data; what it means is decided here (Z4). The file is read, never a game (B2).
GROUND = read_terrain(os.path.join(HERE, "ground.txt"))
#: A cliff is a cell in the terrain file, with no word of which way it runs; measured in the
#: game, a cliff covers up to 4 cells by 4 about its cell, off centre by its orientation, so
#: the script keeps 3 cells round each cliff's cell clear: nothing stands there, no route runs
#: there, no cover lays a pole or a roboport there.
CLIFFS = frozenset((x + dx, y + dy) for x, y in GROUND.cliffs
                   for dx in range(-3, 4) for dy in range(-3, 4))
#: the cells nothing can be built on: cliffs, and tiles that block building (none on the lab)
UNBUILDABLE = CLIFFS | frozenset(c for cells in GROUND.blocked.values() for c in cells)


def options(tiers, merged=False):
    """What the router may spend (P2): the ore crosses under the iron; the iron takes the belts
    the mall can make by now, as many as its flow needs. Routes keep off the cliffs. Once the
    second line's plates are merged by the player's own belts (``merged``), the iron net is the
    player's to keep and the router leaves it alone (S6): see MERGE."""
    return Options(keep_off=BEHIND | UNBUILDABLE, skip=("iron",) if merged else (),
                   effort=Scoped(
        Effort(inserters=HANDS),
        nets=(("ore", Effort(inserters=HANDS, ground=True, tier=(B,))),
              # the second field's drills load its collector one lane a side
              ("line2/0/ore", Effort(inserters=HANDS, lanes=True, ground=True, tier=(B,))),
              ("iron", Effort(inserters=HANDS, lanes=True, ground=True, width=True,
                              tier=tuple(tiers))))))


#: The second line's plates, merged into the iron route that stands, by the player's own belts
#: (seeds, S4). The router does not do it: given the new drivers it lays the whole iron route
#: again through the mall (S2's "laid again"), held it fails to complete the route, and with
#: every standing piece seeded its belt-width count refuses it (NOTES, story pass 27). So the
#: player lays the merge as one would in a game, onto the trunk between the smelter's mouth and
#: its splitter: the line's belt a runs north up x=-3 and side-loads the trunk's south belt from
#: the south; belt b runs north up x=-4, under the trunk, and side-loads its north belt from the
#: north. Each side-loaded lane then carries a quarter of the first line's plates and half the
#: second's: 32.5/4 + 12.5/2 = 14.4/s at the end, under a red lane's 15. The iron net is then
#: skipped by the router (S6) and judged as it stands.
MERGE = (
    "transport-belt -1,24 W", "transport-belt -2,24 W",
    *(f"transport-belt -3,{y} N" for y in range(2, 25)),
    "transport-belt -1,25 W", "transport-belt -2,25 W", "transport-belt -3,25 W",
    *(f"transport-belt -4,{y} N" for y in range(3, 26)),
    "underground-belt -4,2 N ug=in", "underground-belt -4,-1 N ug=out",
    "transport-belt -4,-2 E", "transport-belt -3,-2 S", "transport-belt -3,-1 S",
)
#: where the second line will stand, at its end size, with its ore route and its merge: the
#: covers of the builds before it leave it free (a player leaves room for what comes next; the
#: route that merges it is not laid before it comes)
LINE2 = frozenset((x, y) for x in range(-6, 31) for y in range(16, 45))
MERGE_CELLS = frozenset(tuple(int(v) for v in line.split()[1].split(",")) for line in MERGE)
#: the mall stage whose red route the merge side-loads: the second line waits for it
MERGE_ON = "m2"
LINE2 = LINE2 | MERGE_CELLS


def ground_check(design, layout, terrain):
    """The script's own reading of the ground (Z4): every drill stands on its ore, and nothing
    stands on a cliff or a blocked tile."""
    cat = Catalog.load()
    for key, e in sorted(layout.entities.items()):
        hit = set(layout.cells(cat, e)) & UNBUILDABLE
        if hit:
            finding("on-cliff", key, f"{e.name} stands on {len(hit)} cells by a cliff, such as "
                    f"{sorted(hit)[0]}", advice="move it, or keep the cover off the cliffs")
    for key, e in sorted(layout.entities.items()):
        ore = e.attr("resource")
        if ore is None:
            continue
        x, y = layout.xy(e)
        cells = {(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        if not cells & set(terrain.resources.get(ore, {})):
            finding("no-ore", key, f"the drill stands on no {ore}",
                    advice="move the field onto the ore, or read the terrain again")


def depot_check(design, layout):
    """Robots can only build what the mall makes or the depot gives."""
    free = {str(dict(i.params).get("item")) for i in design.instances.values()
            if i.of == "Supply"}
    for name in sorted({e.name for e in layout.entities.values()} - MALL - free):
        if name not in ("infinity-chest", "electric-energy-interface", "storage-chest"):
            finding("no-supply", name, f"{name} is neither made by the mall nor in the depot",
                    advice="add a Supply<item=...> for it in iron.fk")


def carried(lay, before):
    """The poles and roboports the covers laid for the stage before stay where they stand (Q3):
    the layout with them added, each where its cells are still free, and their keys (poles,
    roboports). They go into this stage's covers as standing buildings, like any other; the
    covers add what more is needed."""
    if before is None:
        return lay, (), ()
    import dataclasses
    cat, prev = Catalog.load(), read_layout(before)
    taken = {c for e in lay.entities.values() for c in lay.cells(cat, e)}
    keep = {k: e for k, e in prev.entities.items()
            if k.startswith("+") and not (set(prev.cells(cat, e)) & taken)}
    # with their wires: between them, and to the poles of this layout that stand where they did
    held = set(keep) | {k for k, e in lay.entities.items() if "pole" in e.name}
    wires = tuple(w for w in prev.wires if w.a.split(".")[0] in held and w.b.split(".")[0] in held)
    lay = merge(lay, dataclasses.replace(prev, entities=keep, insts={}, nets=(), wires=wires))
    return (lay, tuple(k for k, e in keep.items() if "pole" in e.name),
            tuple(k for k, e in keep.items() if e.name == "roboport"))


def is_iron(lay, key, e):
    """Which track an entity belongs to: the field, the smelter and the ore route are the iron
    track's, and the second line with its ore route and its merge, with the poles and roboports
    that stand among them; the rest is the mall's."""
    if key.startswith(("field/", "smelter/", "~ore/", "line2/", "~line2/")):
        return True
    if key.startswith("~iron/") and tuple(lay.xy(e)) in MERGE_CELLS:
        return True
    if key.startswith("+"):
        x, y = lay.xy(e)
        return not (x <= -7 and -9 <= y <= 20)        # the mall and its depot: x <= -7, -9 <= y <= 20
    return False


def part(lay, iron, name=""):
    """The layout's entities of one track, with the wires between them. The route pieces are
    renamed for the part (``~iron/b59`` -> ``~iron/m1.b59``, ``~line2/0/ore/b3`` -> ``~line2/0/ore/i6.b3``): each build numbers its route
    afresh, and a game holding a standing piece of one part and a ghost of another under one key
    cannot be read (the reading refuses a duplicate key)."""
    import dataclasses
    ents = {k: e for k, e in lay.entities.items() if is_iron(lay, k, e) == iron}
    # the game makes no copper wire of its own (Y14): a pole of the other track that one of
    # these is wired to comes along, so the two tracks' grids join whichever is laid first
    for w in lay.wires:
        if w.colour == "copper":
            ka, kb = w.a.split(".")[0], w.b.split(".")[0]
            for own, other in ((ka, kb), (kb, ka)):
                if own in ents and is_iron(lay, own, lay.entities[own]) == iron \
                        and other not in ents:
                    ents[other] = lay.entities[other]
    wires = tuple(w for w in lay.wires if w.a.split(".")[0] in ents and w.b.split(".")[0] in ents)
    if name:
        def renamed(k):
            if not k.startswith("~"):
                return k
            net, _, piece = k.rpartition("/")
            return f"{net}/{name}.{piece}"

        def end(text):                          # a wire's end: a key, maybe with a connector
            if text in ents:
                return renamed(text)
            k, _, conn = text.rpartition(".")
            return renamed(k) + "." + conn if k in ents else text
        ents = {renamed(k): dataclasses.replace(e, key=renamed(k)) for k, e in ents.items()}
        wires = tuple(dataclasses.replace(w, a=end(w.a), b=end(w.b)) for w in wires)
    return dataclasses.replace(lay, entities=ents, wires=wires)


def power_check(d, lay):
    """The power check (Q11), less its word on the poles that carry a circuit wire: lay_wires
    lays them with no copper wire (Y13), and the check counts each as a part of the power net
    that serves nothing (NOTES, story pass 27)."""
    for f in check_power(lay, ids=power_ids(d, lay), switches=power_switches(d)):
        if f.code == "serves-nothing" and f.where.startswith("="):
            continue
        if f.code == "not-one-network":         # "3 parts: {+power/p0, ...}; {=stock/p1}; ..."
            parts = f.msg.split(": ", 1)[-1].split("; ")
            if sum(not p.startswith("{=") for p in parts) <= 1:
                continue
        finding(f.code, f.where, f.msg)


def robots_check(lay):
    """The logistic check (Q11), less its word on the roboports laid for building: a roboport
    of the build cover serves ghosts, not chests, so in the logistic reading it serves nothing."""
    for f in check_robots(lay, "logistic"):
        if f.code == "serves-nothing" and "-build/" in f.where:
            continue
        finding(f.code, f.where, f.msg)


#: the trunk (TRUNK), built first: its iron route through the mall stands in every build, so it is
#: in one place from the seed on, and the covers of every build keep off what it stands on
MALL_ROUTE = {}
#: belts of a slower tier for a build that may not use the route's own (undergrounds and
#: splitters are the depot's, of every tier)
SLOWER = {R: Y}


def seeded(before, tiers):
    """What a build starts from (S2): the routes of the build before, with the mall's iron route
    in place of its own, its belts of the build's tier. The router keeps that route where it
    still carries the net (S2: keep), so the mall's route is the same in every part."""
    import dataclasses
    if not MALL_ROUTE:
        return before
    prev = read_layout(before) if before else MALL_ROUTE["layout"]
    ents = {k: e for k, e in prev.entities.items() if not k.startswith("~iron/")}
    for k, e in MALL_ROUTE["pieces"].items():
        ents[k] = e if e.name in tiers or e.name not in SLOWER else \
            dataclasses.replace(e, name=SLOWER[e.name])
    return dataclasses.replace(prev, entities=ents)


# -- patches (B14, B15) ---------------------------------------------------------------------------
# Two patches, each a list of targets named by cell in the enclosing module with the kind
# expected there; each target is patched on every build, and one that finds nothing or something
# else is reported by name (B15).

#: the express piece of each kind of belt piece
EXPRESS = {"transport-belt": B, "underground-belt": "express-underground-belt",
           "splitter": "express-splitter"}
#: The ore routes as the router lays them (the routes `~ore` and `~line2/0/ore` of every build):
#: each piece's cell in its module (the top; the second line, whose origin is 0,24) and kind,
#: B a belt, U an underground, S a splitter.
ORE_ROUTE = """-5,-10B -5,-9B -5,-8B -5,-7B -5,-6B -4,-6B -3,-6B -2,-5S -1,-6B -1,-5B -1,-4B -1,-3B
-1,-2B -1,-1U -1,4U -1,5B -1,6B -1,7B"""
LINE2_ORE = """-5,10B -5,11B -5,12B -4,10B -3,10B -2,-6B -2,-5B -2,-4B -2,-3U -2,2U -2,3B -2,4B -2,5B
-2,6B -2,7B -2,10B -1,-6B -1,7B -1,8S -1,9B -1,10B"""
_KIND = {"B": "transport-belt", "U": "underground-belt", "S": "splitter"}


def _targets(text):
    return tuple((tuple(int(v) for v in w[:-1].split(",")), _KIND[w[-1]]) for w in text.split())


def express_ore(d, lay, merged):
    """Patch "express-ore", after the route step: every piece of the ore routes becomes the
    depot's express piece of its kind. The router lays the lowest tier that carries the ore of
    the stage (Effort.tier names the tiers allowed beyond the lowest, never instead of it), so
    a route meant to carry the end's ore from the seed on would change tier as the field
    grows; patched, it is laid once (S7: a patched piece of the router's is the player's)."""
    for module, text in (("", ORE_ROUTE), ("line2/0", LINE2_ORE if merged else "")):
        for cell, kind in _targets(text):
            p = patch(lay, d, f"express-ore {module or 'top'} {cell[0]},{cell[1]}", module=module,
                      cell=cell, expect=kind, replace=EXPRESS[kind])
            lay = p.layout
    return lay


#: a quad's belts in its own cells (smelt_quad.ent): the ore belts and the plate belts
QUAD_BELTS = tuple((x, y) for y in (-6, 0, 1, 7) for x in range(6))


def red_head(d, lay, quads):
    """Patch "red-head", after the standing layout is made and before the route step: the belts
    of the smelter's west quads turn red, those whose belts carry a yellow belt's worth or
    more (``PER_QUAD`` a quad east of them, themselves counted); the rest stay yellow, so a
    stage turns only a few quads red, not the whole smelter. Before routing, so the router sees
    the smelter as it will stand (yellow belts there leave every net short and the router's
    readings slow: NOTES, Routing time)."""
    for k in range(quads):
        if PER_QUAD * (quads - k) < YELLOW - 1e-9:
            continue
        for cell in QUAD_BELTS:
            lay = patch(lay, d, f"red-head {k} {cell[0]},{cell[1]}", module=f"smelter/{k}",
                        cell=cell, expect=Y, replace=R).layout
    return lay


def route_cells():
    """The cells of everything the trunk's build stands on but its covers (its machines, chests
    and routes): the covers of an earlier stage leave them free, so no pole or roboport stands
    where a later stage puts a thing of its own."""
    if not MALL_ROUTE:
        return frozenset()
    if "cells" not in MALL_ROUTE:
        cat, lay = Catalog.load(), MALL_ROUTE["layout"]
        MALL_ROUTE["cells"] = frozenset(c for k, e in lay.entities.items()
                                        if not k.startswith("+") for c in lay.cells(cat, e))
    return MALL_ROUTE["cells"]


def line2_cells():
    """The cells the second line's own entities stand on at its end size (its field and its
    smelter, as the source places them): the covers of every build leave them free, so no pole
    of an earlier stage stands where the line grows (its routes are not in it)."""
    if "cells" not in LINE2_END:
        cat = Catalog.load()
        d = elaborate(SOURCE, {**STOCK, **IRON_TRACK[-1]})
        lay = standing_layout(d, None)
        LINE2_END["cells"] = frozenset(c for k, e in lay.entities.items() if k.startswith("line2/")
                                       for c in lay.cells(cat, e))
    return LINE2_END["cells"]


LINE2_END = {}


def build(name, params, tiers, before, parts):
    """One build of the whole design: (its layout's path, the layout). The parts named are
    written from it."""
    path = os.path.join(OUT, name + ".fkp")
    merged = bool(params.get("line2"))
    opts = options(tiers, merged)
    d = elaborate(SOURCE, params)
    if merged:                                  # the player's merge of the second line
        d = seed(d, "iron", MERGE)
    t = asks(d)
    # the smelter's west belts turn red before the route step, so the router sees the smelter
    # as it will stand (yellow belts there leave every net short and every reading slow)
    standing = red_head(d, standing_layout(d, seeded(before, tiers)), int(params.get("quads", 1)))
    r = route(d, standing, t, options=opts)
    lay = express_ore(d, r.layout, merged) if name != "route" else r.layout
    j = judge(d, lay, t, routed=r, options=opts)
    off = CORRIDOR | BEACON | UNBUILDABLE | route_cells() | line2_cells() | \
        (frozenset() if merged else LINE2)
    # the circuit wires as written (Y9): the stock wire from the free roboport to every maker's
    # hand, and the sinks' own; a pole carries a wire too long for one span
    lay = lay_wires(d, lay, keep_off=off).layout
    lay, poles, ports = carried(lay, before)
    for mode in ("logistic", "build"):          # chests the robots serve; ghosts they build
        robots = cover_robots(lay, mode, standing=ports, keep_off=off,
                              name=f"robots-{name}-{mode}")
        lay = merge(lay, robots.layout)
        ports += tuple(robots.layout.entities)
    power = cover_power(lay, ids=power_ids(d, lay), standing=poles, keep_off=off,
                        name=f"power-{name}")
    lay = merge(lay, power.layout)
    checks(d, lay, run=("invariants", "wires"))
    power_check(d, lay)
    robots_check(lay)
    if name != "route":                         # the trunk's build stands nowhere
        ground_check(d, lay, GROUND)
    depot_check(d, lay)
    write_layout(lay, path)
    for p in parts:
        write_layout(part(lay, p.startswith("i"), p), os.path.join(OUT, p + ".fkp"))
    by = {n.net: n for n in t.nets}
    say(f"build {name}: {j.verdict.line() if hasattr(j.verdict, 'line') else j.verdict}")
    say(f"build {name}: ore {by['ore'].total:.2f}/s, iron {by['iron'].total:.2f}/s of {IRON:g}/s")
    return path, lay


def need_of(lay):
    """How many of each thing the mall makes a layout part holds."""
    out = {}
    for e in lay.entities.values():
        if e.name in MALL:
            out[e.name] = out.get(e.name, 0) + 1
    return out


def dropped(before, after):
    """What a part drops of the part before it: (the (cell, name) pairs it takes down, the
    (cell, name) pairs it upgrades in place). The plan takes down by `decon --dropped`, which
    would take an entity being upgraded for a dropped one (it compares names), so a stage that
    does both is a finding."""
    cat = Catalog.load()

    def at(lay):
        return {tuple(lay.xy(e)): e.name for e in lay.entities.values()}
    a, b = at(before), at(after)
    taken = {(c, n) for c, n in a.items() if b.get(c) != n}
    up = {(c, n) for c, n in taken if c in b and cat.kind(b[c]) == cat.kind(n)}
    return taken - up, up


def plan_text(iron):
    """plan.txt, from the tracks. ``iron``: the iron track's parts, in order."""
    out = ["# The story, played. Written by build.py from its tracks: edit that, not this.",
           "#",
           "# Two tracks run side by side. The iron track grows the field and the smelter; each",
           "# of its stages waits until the mall has made the drills, inserters and belts it is",
           "# built of (`have`: made and not used up in a recipe); the second line's stage also",
           "# waits for the mall's red route its merge side-loads. The mall track upgrades the",
           "# makers as the iron made per second rises; circuits start and stop every maker and",
           "# open the sink while the factory's makers are full. Everything after",
           "# the first two pastes is laid as ghosts that robots build. Each stage keeps what the",
           "# one before it laid and adds to it, or replaces it in place by a faster tier; what a",
           "# stage drops (none does now) robots would take to the storage chest (`decon",
           "# --dropped`, X11). The mall stands whole from the seed on: its stages upgrade",
           "# machines and belts. setup.lua makes the ground: the ore patches and the cliffs.",
           f"# The play ends once {IRON:g}/s of iron is being made ({0.99 * IRON:.2f}/s: less the "
           "toolkit's 1%).",
           "from start", "end 8h", "",
           "[ game --file setup.lua",
           "  ( i0: paste out/i0.fkp @0,0",
           "    m0: paste out/m0.fkp @0,0 )",
           "  ( ["]
    base = need_of(iron[0])
    for k in range(1, len(iron)):
        need, before = need_of(iron[k]), need_of(iron[k - 1])
        # what the stage is built of, made since the seed; no more than half the stock beyond
        # what the stage before stands on (a maker may stop short of its limit: the long-handed
        # inserter maker holds inserters in its chest, and they count as used once made into
        # long-handed ones). Red belts are left out: the sink makes them by
        # the thousand, so a count of them says nothing of the ones the factory is built of
        wait = {n: min(c, before.get(n, 0) + CAP.get(n, c) // 2) - base.get(n, 0)
                for n, c in need.items() if n != "fast-transport-belt"}
        have = " and ".join(f"have {n} >= {c}" for n, c in sorted(wait.items())
                            if c > 0 and c > before.get(n, 0) - base.get(n, 0))
        # the second line's merge side-loads the red route: it waits for that mall stage
        comes = IRON_TRACK[k].get("line2") and not IRON_TRACK[k - 1].get("line2")
        out += [f"      when built:i{k - 1}" + (f" and built:{MERGE_ON}" if comes else "")
                + (f" and {have}" if have else ""),
                f"      i{k}: paste out/i{k}.fkp @0,0 ghosts"]
        gone, up = dropped(iron[k - 1], iron[k])
        if gone:                    # robots take down what this stage drops (most drop nothing)
            out += [f"      when built:i{k}", f"      decon --dropped out/i{k}.fkp @0,0 --of i"]
            if up:
                finding("decon-upgrade", f"i{k}", f"i{k} takes {len(gone)} pieces down and "
                        f"upgrades {len(up)} in place; decon --dropped would take those too")
    out += ["    ]", "    ["]
    for k in range(1, len(MALL_TRACK)):
        out += [f"      when built:m{k - 1} and {MALL_TRACK[k][2]}",
                f"      m{k}: paste out/m{k}.fkp @0,0 ghosts"]
    out += ["    ] )",
            f"  when built:i{len(iron) - 1} and built:m{len(MALL_TRACK) - 1} and "
            f"flow iron-plate >= {0.99 * IRON:.2f}/s",
            f'  stop "{IRON:g}/s of iron leaves the smelter on two red belts"', "]", ""]
    return "\n".join(out)


def clash_check(parts):
    """The tracks run on their own, so an iron part may meet any mall part in the game: no two
    may want one cell for different things. The seed parts (i0, m0) are pasted first, so a later
    part of the other track only ever replaces them (a boundary pole the field grows over)."""
    cat = Catalog.load()
    cells = {n: {c: e.name for e in lay.entities.values() for c in lay.cells(cat, e)}
             for n, lay in parts.items()}
    for a in sorted(n for n in parts if n.startswith("i")):
        for b in sorted(n for n in parts if n.startswith("m")):
            if (a == "i0") != (b == "m0"):
                continue
            both = {c for c in set(cells[a]) & set(cells[b]) if cells[a][c] != cells[b][c]}
            if both:
                finding("clash", f"{a}+{b}", f"{len(both)} cells are wanted by both parts, "
                        f"such as {sorted(both)[:4]}")


if __name__ == "__main__":
    # the mall's iron route, laid once for the end flow from the first smelter's mouth: every
    # build starts from it (the second line is not in it: its merge comes when it does)
    _p, last = build("route", {**STOCK, **TRUNK, **MALL_TRACK[-1][0]},
                     MALL_TRACK[-1][1], None, ())
    MALL_ROUTE.update(layout=last, pieces={k: e for k, e in last.entities.items()
                                           if k.startswith("~iron/")})
    before, parts = None, {}
    for i, m, names in BUILDS:
        params, tiers, _wait = MALL_TRACK[m]
        before, lay = build(f"i{i}m{m}", {**STOCK, **IRON_TRACK[i], **params}, tiers, before, names)
        for n in names:
            parts[n] = part(lay, n.startswith("i"))
    clash_check(parts)
    with open(os.path.join(HERE, "plan.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(plan_text([parts[f"i{k}"] for k in range(len(IRON_TRACK))]))
