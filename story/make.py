"""The story's make script: every stage of the iron factory's growth, built in order.

    python -m fk compile story/make.py              # every compile, its parts, and plan.txt

Each compile is the same source (iron.fk) with other parameter values, on the ground the toolkit
read from a game (ground.txt, made by ground.py from setup.lua), with the ore nets the script
adds (they change when the field outgrows one belt: ``ore_nets``). The mall's iron route (its
trunk) is placed once for the end flow from the trunk's head, and every compile starts from it and
from the routes of the compile before it (S2, N6), so what one stage placed stands in the next. The
second line's plates come into the trunk's head (iron.fk: ``tap``), which stands from the seed,
so nothing of the first line is taken up when they come. One patch (B14) runs on every compile:
the smelter's west belts turn red before the route step. The story has two tracks, so a
compile's layout is written in two parts: the iron part (fields, smelters, ore routes, the second
line's plates to the trunk's head: out/iN.fkp) and the mall part (the mall, the depot, the trunk:
out/mN.fkp). The plan (plan.txt) is written from the same tables: the first two parts are built
at once; every later one is pasted as ghosts that robots construct out of what the mall has
made, and what a stage takes up robots carry to storage (``decon --dropped``).
"""
import os

from fk.api import *  # noqa: F401,F403 - the steps

force(research="all")                   # the planner's lab force: everything researched (F2, K10)

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "iron.fk")
OUT = os.path.join(HERE, "out")

# one speed module in each of an assembling-machine-3's four slots (M38)
SPEED4 = [{"id": {"name": "speed-module"},
           "items": {"in_inventory": [{"inventory": 4, "stack": k} for k in range(4)]}}]
Y, R = "transport-belt", "fast-transport-belt"          # red or yellow belts only: no express
AM1, AM2, AM3 = "assembling-machine-1", "assembling-machine-2", "assembling-machine-3"

#: the iron track: the field and the smelter grow (parameters of each stage). Ore per second is
#: twice the drill pairs of a column (an electric drill mines 0.5/s; `drills` pairs on each side
#: of the collector, a side a lane); plates are 2.5/s a quad. A yellow lane carries 7.5/s, a red
#: one 15/s.
IRON_TRACK = (
    dict(drills=1, quads=1),                            # the seed: 2/s of ore
    dict(drills=2, quads=2),                            # 4/s
    dict(drills=3, quads=3),                            # 6/s
    dict(drills=5, quads=4),                            # 10/s
    dict(drills=7, quads=6),                            # 14/s: 7/s a lane, a yellow lane's worth
    # the spine upgrade in two stages. First the spine turns red where it stands (the collector
    # and the ore route: a drop-in upgrade, red belts alone, a few dozen), so it is open before
    # anything waits on it; then the second column comes, its ore running on into the first
    # column's collector, built of the things the yellow stages were built of
    dict(drills=7, quads=6, cbelt=R),                   # 14/s, on a red spine
    dict(drills=7, quads=11, col2=1, cbelt=R),          # 28/s: 14/s a lane of the one red spine
    # the widening: more than a red belt, so the second column's ore leaves on a belt of its
    # own beside the first (its collector's last belt turns; ``ore_nets``), the first column
    # feeding the smelter's north ore belt and the second its south one
    dict(drills=9, quads=14, col2=1, col2kind="DrillHead", cbelt=R, cbelt2=R),            # 18 + 18/s
    # the second line comes: its field and smelter on the second patch, its plates into the
    # trunk's head
    dict(drills=9, quads=14, col2=1, col2kind="DrillHead", cbelt=R, cbelt2=R,
         line2=1, drills2=3, quads2=2),                 # 36 + 6/s of ore; 35 + 5/s of plates
    dict(drills=9, quads=14, col2=1, col2kind="DrillHead", cbelt=R, cbelt2=R,
         line2=1, drills2=5, quads2=4),                 # 36 + 10/s; 35 + 10 = 45/s of plates
)
#: the stage that widens the spine (its pieces taken up are counted: ``dropped``)
WIDEN = next(k for k, s in enumerate(IRON_TRACK) if s.get("col2kind") == "DrillHead")
#: The smelter's belts are yellow, but where more than a yellow belt's worth passes: a quad's
#: belts carry what the quads east of it make or melt, 1.25/s a belt a quad, so from 13 quads on
#: (more than 15/s, not 15 itself) the west end's belts turn red (the patch ``red_head``), a few quads a stage, never the whole
#: smelter.
YELLOW = 15.0
PER_QUAD = 1.25

#: the mall track: (parameters, the one belt tier new iron route pieces are placed at (P2: the
#: script names it, the router picks none), what it waits on, how much of the trunk stands red:
#: 0 none, 1 the head's stretch, 2 all). The mall
#: stands whole from the seed on, its iron route with it, so a later stage replaces machines
#: (and belts by a faster tier) where they stand and never cuts the route that feeds the
#: makers of what replaces it. The sinks stand whole from the seed at the end of the iron route:
#: six gear makers on two gear belts, 2 plates/s each at assembling-machine-1, 3 at 2, 5 at 3, 9
#: at 3 with four speed modules. Each stage takes more than the flow the next waits on, so the
#: flow is not held by the mall. The third stage swaps the machines alone (assemblers are free,
#: so it waits on nothing the mall makes); the fourth makes the trunk's head and its first stretch
#: red (the last field, ``trunk``: 1), which a flow of more than two yellow belts needs (RED_ON);
#: the fifth raises the makers' stock; the sixth makes the rest of the trunk and the gear belts
#: red (``trunk``: 2) with the modules. Each waits for an iron stage, so the first red belts go
#: to the spine, which the field's growth waits on, and the trunk's red belts come in two halves,
#: each as the flow needs it.
#: How many of each thing the factory is built of the makers keep in stock (iron.fk: a maker's
#: hand stops there, by circuit), by mall stage: at the seed only what the first stage needs, so
#: the seed's little iron is not held in things the next stage does not use; more as the iron
#: grows, so the makers build ahead while the field waits on something else (the stage that
#: adds the second column takes 14 drills and 40 inserters at once). A paste sets the new limit
#: on the hands where they stand.
STOCK0 = dict(stock_drill=1, stock_hand=2, stock_long=1, stock_belt=40)
STOCK1 = dict(stock_drill=4, stock_hand=8, stock_long=2, stock_belt=60)
STOCK2 = dict(stock_drill=12, stock_hand=24, stock_long=8, stock_belt=100)
MALL_TRACK = (
    (dict(**STOCK0), Y, None, 0),
    (dict(maker=AM2, **STOCK1), Y, "flow iron-plate >= 6/s", 0),             # about 18/s
    (dict(maker=AM3, **STOCK1), Y, "flow iron-plate >= 10/s", 0),            # about 30/s
    # the trunk's head and its first stretch red once the spine stands red: until then the
    # first red belts go to the spine (the second column's collector stays yellow until the
    # widening: ``cbelt2``)
    (dict(maker=AM3, tbelt=R, **STOCK1), R, "built:i5", 1),
    # the makers build ahead for the second line once the field is widened (earlier, their
    # stock took the iron whose red belts the widening waits on: played)
    (dict(maker=AM3, tbelt=R, **STOCK2), R, "built:i7", 1),
    # the rest of the trunk and the sinks' gear belts red with the modules and the beacon, once
    # the field is widened: the sinks' branches carry more than a yellow belt from then on
    # (earlier, their red belts went before the widening's: played)
    (dict(maker=AM3, tbelt=R, gbelt=R, beacons=1, boost=SPEED4, **STOCK2), R, "built:i7", 2),
)
#: the mall stage whose red head and first stretch an iron stage of more than two yellow belts
#: of plates waits for
RED_ON = "m3"
#: The mall's iron route (its trunk) is placed once, for the end flow of 45/s coming from the
#: trunk's head, as if the first line alone made it (an 18-quad smelter fed by a widened field of
#: 12 pairs a side: a design that is never built), so the mall's route stands in one place from
#: the seed on. The second line is not in it: its plates come into the head, which stands from
#: the seed.
TRUNK = dict(drills=12, quads=18, col2=1, col2kind="DrillHead", cbelt=R, cbelt2=R)
#: the compiles, in order: (iron stage, mall stage, the parts written from it). A mall part is
#: built against the iron the field can give by the time the next mall stage comes.
COMPILES = ((0, 0, ("i0",)), (1, 0, ("i1",)), (2, 0, ("i2", "m0")), (3, 1, ("i3",)),
          (4, 1, ("i4", "m1")), (5, 2, ("i5", "m2")), (6, 3, ("i6", "m3")), (7, 4, ("i7", "m4")),
          (8, 5, ("i8",)), (9, 5, ("i9", "m5")))

#: the mall's corridor, where the iron route of every later stage runs: the covers place no
#: roboport or pole on it, nor on the beacon's place
CORRIDOR = frozenset((x, y) for x in range(-64, 0) for y in range(0, 4))
#: where the beacon will stand (iron.fk, beacon): the covers leave it free
BEACON = frozenset((x, y) for x in range(-25, -22) for y in range(-9, -6))
#: behind the mall's two rows of makers (their chests, gear belts and the gaps between them):
#: routes keep off it, so the iron runs in the corridor and the covers have the gaps
BEHIND = frozenset((x, y) for x in range(-64, -9) for y in (*range(-10, -1), *range(5, 11)))

#: what the story ends on: 1.5 red belts of iron, on two red belts
IRON = 45.0

#: the stock a stage's `have` wait reckons with (``plan_text``): a stage is pasted once its things
#: are made or half this stock beyond the stage before is: robots construct the rest as it comes
STOCK = STOCK1
CAP = {"electric-mining-drill": STOCK["stock_drill"], "inserter": STOCK["stock_hand"],
       "long-handed-inserter": STOCK["stock_long"], "transport-belt": STOCK["stock_belt"]}

#: what the mall makes; everything else a later stage is built of must be in the free depot
MALL = {"transport-belt", "fast-transport-belt", "inserter", "long-handed-inserter",
        "electric-mining-drill"}
#: the inserters a route may place. Routes run only in the mall (the field and the smelter carry
#: their own hands), and the mall's hands are its own machinery: plain and long-handed ones it
#: makes, fast ones the depot gives, as it gives the mall's assemblers
HANDS = ("inserter", "long-handed-inserter", "fast-inserter")


#: The ground (part 20): the toolkit read it from a game made by setup.lua (ground.py) and
#: hands it over as data; what it means is decided here (Z4). The file is read, never a game (B2).
GROUND = read_terrain(os.path.join(HERE, "ground.txt"))
#: A cliff is the cells it occupies (Z1): nothing stands there, no route piece is placed there (an
#: underground may pass beneath: a cliff never refuses the span, Z6), no cover places a pole or a
#: roboport there.
CLIFFS = frozenset(GROUND.cliffs)
#: the cells nothing can be built on: cliffs, and tiles that block building (none on the lab)
UNBUILDABLE = CLIFFS | frozenset(c for cells in GROUND.blocked.values() for c in cells)


def options(tier, params):
    """What the router may spend (P2): one belt tier a net, named here (card 0026). The ore
    crosses under the iron, yellow while one yellow belt carries the field (red from the stage
    that turns the spine red: ``cbelt``); the iron is placed at the mall stage's tier, as many belts
    as its flow needs. The router never changes a standing piece's tier: what turns red where it
    stands is the script's patch (``red_head``, ``red_spine``). Routes keep off the cliffs and from
    behind the mall."""
    ore = Effort(inserters=HANDS, lanes=True, ground=True,
                 tier=R if params.get("cbelt") == R else Y)
    # from the widening the old branch's head stays empty: the splitter standing beside it
    # would put ore onto anything placed there (``widen``)
    head = frozenset((HEAD,)) if params.get("col2kind") == "DrillHead" else frozenset()
    return Options(keep_off=BEHIND | UNBUILDABLE | head, effort=Scoped(
        Effort(inserters=HANDS),
        nets=(("ore", ore), ("ore2", ore),
              # the second field's drills load its collector one lane a side
              # the second line's field: 10/s at most, which one yellow belt carries
              ("line2/0/ore", Effort(inserters=HANDS, lanes=True, ground=True, tier=Y)),
              ("iron", Effort(inserters=HANDS, lanes=True, ground=True, width=True,
                              tier=tier)))))


def ore_nets(d, params, first=False):
    """The first line's ore nets, the script's (B12), since they change at the widening. Before
    it: one net from the first column's collector (and the second's, whose ore runs on into the
    first's: their ports kiss) to the smelter's two ore belts, `any`. From it: the first column to
    the smelter's north ore belt, the second, on a belt of its own, to its south one."""
    if params.get("col2kind") == "DrillHead":
        d = add_net(d, "ore", ["field/0.c_out"], ["smelter/0.n_in"])
        return add_net(d, "ore2", ["field2/0.c_out"], ["smelter/0.s_in"])
    drivers = ["field/0.c_out"] + (["field2/0.c_out"] if params.get("col2") else [])
    d = add_net(d, "ore", drivers, ["smelter/0.n_in", "smelter/0.s_in"], reach="any")
    if not first:                               # it stands from the seed on (``ORE``)
        return d
    return seed(d, "ore", [line.format(b=Y, s="splitter", u="underground-belt") for line in ORE])


#: The first line's ore route up to the widening: the player's own belts (seeds, S4), as the
#: router placed it in pass 41 (later routers, given the mall as it now stands, placed it round the
#: smelter's east end at the seed and down x = -6 later, which the widening's priors do not fit;
#: the ore route is the player's to choose, so it is written here). It leaves the field's spine
#: at -5,-10, runs east along y = -6 into the smelter's north ore belt, and splits at -2,-5 into a
#: branch down x = -1, under the trunk's head, into its south ore belt. Yellow, placed by the seed's
#: compile and standing after it (S2: kept); ``red_spine`` turns it red where it stands.
ORE = ("{b} -5,-10 S", "{b} -5,-9 S", "{b} -5,-8 S", "{b} -5,-7 S", "{b} -5,-6 E", "{b} -4,-6 E",
       "{b} -3,-6 E", "{s} -2,-5 E", "{b} -1,-6 E",
       *(f"{{b}} -1,{y} S" for y in range(-5, -1)), "{u} -1,-1 S ug=in", "{u} -1,4 S ug=out",
       "{b} -1,5 S", "{b} -1,6 S", "{b} -1,7 E")


#: The second line's plates to the trunk's head: the player's own belts (seeds, S4), read off what
#: the router placed when given the line alone. Its two plate belts turn north at x = -3, the first
#: side-loading the second (its east lane: 2.5 + 5 = 7.5/s at the end, a yellow lane's worth), and
#: run up to y = 3 and into the head's third input from the south. Given no prior, the router
#: places the whole iron net again (S2: "placed again", the lane search not joining the new ends to
#: the trunk that stands), and the trunk would be taken up.
LEG = ("{b} -1,24 W", "{b} -2,24 W", "{b} -1,25 W", "{b} -2,25 W", "{b} -3,25 N",
       *(f"{{b}} -3,{y} N" for y in range(4, 25)), "{b} -3,3 E", "{b} -2,3 N")


def line2_net(d, params):
    """The second line's plates into the trunk's head (iron.fk: ``tap.x_in``), once it stands
    (B12, the script's): written in the source, it would be a net of one consumer and no driver
    while the line's Stack is empty. Its belts are the player's (``LEG``)."""
    if not params.get("line2"):
        return d
    d = add_net(d, "iron_line2", ["line2/0.a_out", "line2/0.b_out"], ["tap.x_in"])
    return seed(d, "iron", [line.format(b=Y) for line in LEG])


def design_of(params, first=False):
    return line2_net(ore_nets(elaborate(SOURCE, params), params, first), params)


def ground_check(design, layout, terrain):
    """The script's own reading of the ground (Z4): every drill stands on its ore, and nothing
    stands where a cliff refuses it (``cliff_blocks``: the game's own rule) or on a blocked tile."""
    cat = Catalog.load()
    blocked = frozenset(c for cells in terrain.blocked.values() for c in cells)
    for key, e in sorted(layout.entities.items()):
        cells = set(layout.cells(cat, e))
        if cliff_blocks(e.name, tuple(layout.xy(e)), CLIFFS, getattr(e, "dir", 0) or 0) \
                or cells & blocked:
            finding("on-cliff", key, f"{e.name} stands where a cliff or a blocked tile refuses "
                    f"it, about {sorted(cells)[0]}", advice="move it, or keep it off the cliffs")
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
    """Robots can only construct what the mall makes or the depot gives."""
    free = {str(dict(i.params).get("item")) for i in design.instances.values()
            if i.of == "Supply"}
    for name in sorted({e.name for e in layout.entities.values()} - MALL - free):
        if name not in ("infinity-chest", "electric-energy-interface", "storage-chest"):
            finding("no-supply", name, f"{name} is neither made by the mall nor in the depot",
                    advice="add a Supply<item=...> for it in iron.fk")


def carried(lay, before):
    """The poles and roboports the covers placed for the stage before stay where they stand (Q3):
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
    # with their copper wires, between them and to the poles of this layout that stand where
    # they did (the circuit wire is placed afresh on the poles after the cover: place_wires, ride)
    held = set(keep) | {k for k, e in lay.entities.items() if "pole" in e.name}
    wires = tuple(w for w in prev.wires if w.colour == "copper"
                  and w.a.split(".")[0] in held and w.b.split(".")[0] in held)
    lay = merge(lay, dataclasses.replace(prev, entities=keep, insts={}, nets=(), wires=wires))
    return (lay, tuple(k for k, e in keep.items() if "pole" in e.name),
            tuple(k for k, e in keep.items() if e.name == "roboport"))


#: the iron track's own nets' route pieces
IRON_ROUTES = ("~ore/", "~ore2/", "~line2/")


def is_iron(lay, key, e):
    """Which track an entity belongs to: the fields, the smelters and the ore routes are the
    iron track's, and the second line with its ore route and the belts that bring its plates to
    the trunk's head, with the poles and roboports that stand among them; the rest is the mall's
    (the trunk and its head among it)."""
    if key.startswith(("field/", "field2/", "smelter/", "line2/") + IRON_ROUTES):
        return True
    if key.startswith("~iron/"):                # the second line's plates, south of the head
        x, y = lay.xy(e)
        return y >= 3 and x >= -9 and (x, y) not in trunk_cells()
    if key.startswith("+"):
        x, y = lay.xy(e)
        return not (x <= -7 and -9 <= y <= 20)  # the mall and its depot: x <= -7, -9 <= y <= 20
    return False


def part(lay, iron, name=""):
    """The layout's entities of one track, with the wires between them. The route pieces are
    renamed for the part (``~iron/b59`` -> ``~iron/m1.b59``, ``~line2/0/ore/b3`` ->
    ``~line2/0/ore/i6.b3``): each compile numbers its route afresh, and a game holding a standing
    piece of one part and a ghost of another under one key cannot be read (the reading refuses a
    duplicate key)."""
    import dataclasses
    ents = {k: e for k, e in lay.entities.items() if is_iron(lay, k, e) == iron}
    # the game makes no copper wire of its own (Y14): a pole of the other track that one of
    # these is wired to comes along, so the two tracks' grids join whichever is pasted first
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


def robots_check(lay):
    """The logistic check (Q11), less its word on the roboports placed for construction: a roboport
    of the construction cover serves ghosts, not chests, so in the logistic reading it serves nothing."""
    for f in check_robots(lay, "logistic"):
        if f.code == "serves-nothing" and "-construction/" in f.where:
            continue
        finding(f.code, f.where, f.msg)


#: the trunk (TRUNK), built first: its iron route through the mall stands in every compile, so it is
#: in one place from the seed on, and the covers of every compile keep off what it stands on
MALL_ROUTE = {}
#: belts of a slower tier for a compile that may not use the route's own (undergrounds and
#: splitters are the depot's, of every tier)
SLOWER = {R: Y}


def seeded(before, trunk):
    """What a compile starts from (S2): the routes of the compile before, with the mall's iron route
    in place of its own, red as far as ``trunk`` says (0: none, 1: the head's stretch,
    ``first_stretch``; 2: all), yellow elsewhere (the second line's plates' belts are the player's
    seeds, placed again by every compile that has them: ``LEG``). The router keeps those routes where
    they still carry the net (S2: keep), so the mall's route is the same in every part."""
    import dataclasses
    if not MALL_ROUTE:
        return before
    if before:
        prev = read_layout(before)
    else:                                       # the seed: the trunk's own route alone
        prev = dataclasses.replace(MALL_ROUTE["layout"], entities={}, wires=())
    ents = {k: e for k, e in prev.entities.items() if not k.startswith("~iron/")}
    red = set(MALL_ROUTE["pieces"]) if trunk >= 2 else MALL_ROUTE["first"] if trunk else set()
    for k, e in MALL_ROUTE["pieces"].items():
        ents[k] = e if k in red or e.name not in SLOWER else \
            dataclasses.replace(e, name=SLOWER[e.name])
    return dataclasses.replace(prev, entities=ents)


#: the trunk's first splitter on the sinks' side, where the sinks' flow splits in two: the
#: first stretch (``first_stretch``) ends there
SINK_SPLIT = (-33, 0)
#: the cells the trunk's head's outputs run into (iron.fk: tap.a_out, tap.b_out at -4,0 and -4,1)
HEAD_OUT = ((-5, 0), (-5, 1))


def first_stretch(lay):
    """The trunk's pieces that carry more than a yellow belt before the sinks' flow splits: from
    the head's outputs, through the first splitter's sinks' output (``FIRST_SPLIT``: the
    factory's side carries what the makers take, less than a yellow belt), up to the splitter
    where the sinks' flow splits in two (``SINK_SPLIT``), that splitter included. The keys of the
    trunk's own pieces among them."""
    cat = Catalog.load()
    step = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
    at = {}
    for k, e in lay.entities.items():
        if k.startswith("~iron/"):
            for c in lay.cells(cat, e):
                at[tuple(c)] = (k, e)
    got, todo = set(), list(HEAD_OUT)
    while todo:
        c = todo.pop()
        if c not in at or at[c][0] in got:
            continue
        k, e = at[c]
        got.add(k)
        x, y = lay.xy(e)
        dx, dy = step[e.piece.dir(lay.node) or 0]
        if (x, y) == SINK_SPLIT:
            continue
        if (x, y) == FIRST_SPLIT:               # facing west: its right is the north output
            todo.append((x + dx, y + dy))
        elif "splitter" in e.name:
            todo += [(cx + dx, cy + dy) for cx, cy in lay.cells(cat, e)]
        elif e.attr("ug") == "in":              # on to its own exit
            n = 1
            while (x + dx * n, y + dy * n) not in at or at[(x + dx * n, y + dy * n)][1].attr("ug") != "out":
                n += 1
                if n > 10:
                    break
            todo.append((x + dx * n, y + dy * n))
        else:
            todo.append((x + dx, y + dy))
    return got


# -- the patch (B14, B15) -------------------------------------------------------------------------

#: a quad's belts in its own cells (smelt_quad.ent): the ore belts and the plate belts
QUAD_BELTS = tuple((x, y) for y in (-6, 0, 1, 7) for x in range(6))


def red_head(d, lay, quads):
    """Patch "red-head", after the standing layout is made and before the route step: the belts
    of the smelter's west quads turn red, those whose belts carry a yellow belt's worth or
    more (``PER_QUAD`` a quad east of them, themselves counted); the rest stay yellow, so a
    stage turns only a few quads red, not the whole smelter. One patch, its targets named by
    cell in the smelter (quad k's cells are 6k east of the first's). Before routing, so the router
    sees the smelter as it will stand (yellow belts there leave every net short and the router's
    readings slow: NOTES, Routing time)."""
    targets = [((6 * k + x, y), Y) for k in range(quads)
               if PER_QUAD * (quads - k) > YELLOW + 1e-9 for x, y in QUAD_BELTS]
    if not targets:
        return lay
    return patch(lay, d, "red-head", module="smelter", targets=targets, replace=R).layout


#: a yellow piece and its red one (the depot's undergrounds and splitters, the mall's belts)
RED = {Y: R, "underground-belt": "fast-underground-belt", "splitter": "fast-splitter"}


#: the ore route's split (``ORE``): the pieces west of it and it are the spine's trunk
SPLIT_X = -2


def red_spine(d, lay, params):
    """Patch "red-spine", before the route step from the stage that turns the spine red
    (``cbelt``): the yellow pieces of the first line's ore routes as they stand turn red where they
    stand, the drop-in upgrade (the collectors turn red by their own parameter): up to the split
    before the widening, every one from it. The router
    never changes the tier of a standing piece (the owner's rule: the player chooses the tiers for
    each stage), so the script turns them red itself (B14, one patch naming every target; S7: a
    patched piece is the player's, a seed). Its targets are the yellow pieces standing, so a stage
    after the first red one finds none and patches nothing."""
    # (The router never raises the tier of a standing piece, its own kept routes included, nor
    # ascends on its own: the owner's rule, docket card 0023. The tiers are the script's.)
    if params.get("cbelt") != R:
        return lay
    # before the widening only the spine up to its split carries more than a yellow belt (28/s at
    # most); each branch after it carries half, which a yellow belt takes, so it stays yellow
    # until the widening (18/s a branch) and the first red belts go where they are needed
    whole = params.get("col2kind") == "DrillHead"
    for old, new in RED.items():
        targets = [(tuple(lay.xy(e)), old) for k, e in sorted(lay.entities.items())
                   if k.startswith(("~ore/", "~ore2/")) and e.name == old
                   and (whole or lay.xy(e)[0] <= SPLIT_X)]
        if targets:
            lay = patch(lay, d, f"red-spine {old}", module="", targets=targets,
                        replace=new).layout
    return lay


#: The widening's priors (the player's, read off what the router placed before it: S4, S7). Up to
#: the widening the first line's ore route leaves the field's spine at -5,-10, runs east along
#: y = -6 into the smelter's north ore belt and splits at -2,-5 into a branch down x = -1, under
#: the trunk's head, into its south ore belt. From the widening the first column feeds only the
#: north belt and the second column, on a belt of its own, only the south one. So the branch's
#: head is taken up and the rest of the branch is the second column's belt's last stretch, as it
#: stands (seeds of ``ore2``): the router places only the new belt from the second column's side to
#: the branch. The splitter stays: with nothing on its second output it passes all it takes to the
#: north belt (taken up, the belt that replaced it would be a ghost waiting for a red belt while
#: the whole first line stood still: the play deadlocked so, the sinks making no red belt).
BRANCH = tuple((-1, y) for y in range(-4, 8))
#: the branch's head, fed from the splitter's side: taken up, so the new belt comes into the
#: branch round a turn (both lanes kept) and not onto its side (one lane, half a belt)
HEAD = (-1, -5)


def widen(d, lay, params):
    """At the widening and after: the old ore route's branch head taken up and the rest of the
    branch given to the second column's net as seeds (``HEAD``, ``BRANCH``): (design, layout). It finds what
    to take by what stands there, so a later stage, where the branch is ``ore2``'s already,
    changes nothing."""
    import dataclasses
    import shlex
    if params.get("col2kind") != "DrillHead":
        return d, lay
    split = [k for k, e in lay.entities.items() if k.startswith("~ore/")
             and tuple(lay.xy(e)) == HEAD]
    branch = {k: e for k, e in lay.entities.items() if k.startswith("~ore/")
              and tuple(lay.xy(e)) in BRANCH}
    if not split and not branch:
        return d, lay
    sub = dataclasses.replace(lay, entities=branch)
    lines = []
    for text in seed_lines(sub, "ore"):         # "seed ore: NAME X,Y D net=ore ..."
        words = shlex.split(text.split(": ", 1)[1])
        lines.append(" ".join(words[:3] + [w for w in words[3:] if w.startswith("ug=")]))
    lay = lay.with_entities(remove=split + list(branch))
    return seed(d, "ore2", lines), lay


#: The trunk's first splitter (the router's, at the corridor's east end): one output runs on to
#: every maker of the factory's things, the other to the sinks alone. Left to split evenly, half
#: the seed's iron went to fill the sinks' branch belts (about 210 plates at 4 minutes, played)
#: while the belt maker and the long-handed inserter maker stood short. Its output priority goes
#: to the factory's side, so the sinks take only what the makers leave, as the design says.
FIRST_SPLIT = (-9, 1)
#: That holds while the factory needs most of the iron. From the mall stage ``EVEN_FROM`` (at
#: 10/s) the makers need about half of it, and the priority only starved the sinks
#: until every maker stood at its stock, so the red belts the trunk and the widening wait for
#: came in late bursts (played): from then on it splits evenly (patch "even-split"), the makers
#: taking up to half and the sinks making red belts all along from the rest.
EVEN_FROM = 2


def factory_first(d, lay):
    """Patch "factory-first" on the trunk as the router placed it: its first splitter's output
    priority to the side that runs on to the factory's makers (``FIRST_SPLIT``; facing west, its
    left is the south output). A setting of the player's on a piece that stands (B14), so it is in
    every compile that starts from the trunk."""
    # GAP: the judge reads a splitter's priority from the attribute `config` (as the game reads
    # it back), the blueprint codec writes only the field `output_priority`; both are set here
    # (story47 gaps/g_priority_attr)
    import json
    return patch(lay, d, "factory-first", module="", targets=[(FIRST_SPLIT, "splitter")],
                 set={"output_priority": "left",
                      "config": json.dumps({"output_priority": "left"},
                                           separators=(",", ":"))}).layout


def trunk_cells():
    """The cells of the trunk's own iron route pieces."""
    if not MALL_ROUTE:
        return frozenset()
    if "trunk" not in MALL_ROUTE:
        cat, lay = Catalog.load(), MALL_ROUTE["layout"]
        MALL_ROUTE["trunk"] = frozenset(c for k, e in MALL_ROUTE["pieces"].items()
                                        for c in lay.cells(cat, e))
    return MALL_ROUTE["trunk"]


def route_cells():
    """The cells of everything the trunk's layout stands on but its covers (its machines, chests
    and routes): the covers of an earlier stage leave them free, so no pole or roboport stands
    where a later stage puts a thing of its own."""
    if not MALL_ROUTE:
        return frozenset()
    if "cells" not in MALL_ROUTE:
        cat, lay = Catalog.load(), MALL_ROUTE["layout"]
        MALL_ROUTE["cells"] = frozenset(c for k, e in lay.entities.items()
                                        if not k.startswith("+") for c in lay.cells(cat, e))
    return MALL_ROUTE["cells"]


def end_cells():
    """The cells the iron track's own entities stand on at their end size (both fields and both
    smelters, as the source places them): the covers of every compile leave them free, so no pole
    of an earlier stage stands where a field or a smelter grows (their routes are not in it)."""
    if "cells" not in END:
        cat = Catalog.load()
        d = design_of({**STOCK, **IRON_TRACK[-1]})
        lay = standing_layout(d, None)
        END["cells"] = frozenset(c for k, e in lay.entities.items()
                                 if k.startswith(("field/", "field2/", "smelter/", "line2/"))
                                 for c in lay.cells(cat, e))
    return END["cells"]


END = {}
#: where the second line and the belts that bring its plates to the trunk's head will run: the
#: covers of the compiles before it leave it free (a player leaves room for what comes next)
LINE2 = frozenset((x, y) for x in range(-9, 31) for y in range(3, 45)
                  if y >= 16 or x <= 0)
#: where the second column's own belt will run beside the first, from the field to the smelter's
#: south ore belt: the covers of the compiles before the widening leave it free
SPINE2 = frozenset((x, y) for x in range(-5, 0) for y in range(-19, 9))


def compile(name, params, tier, before, parts, trunk=0, even=False):
    """One compile of the whole design: (its layout's path, the layout). The parts named are
    written from it. ``trunk``: how much of the trunk stands red (``MALL_TRACK``); ``even``: the
    trunk's first splitter splits evenly (``EVEN_FROM``)."""
    path = os.path.join(OUT, name + ".fkp")
    opts = options(tier, params)
    d = design_of(params, first=before is None and name != "route")
    t = asks(d)
    # the smelter's west belts turn red before the route step, so the router sees the smelter
    # as it will stand (yellow belts there leave every net short and every reading slow)
    standing = red_head(d, standing_layout(d, seeded(before, trunk)),
                        int(params.get("quads", 1)))
    standing = red_spine(d, standing, params)
    if even:
        standing = patch(standing, d, "even-split", module="", targets=[(FIRST_SPLIT, "splitter")],
                         set={"output_priority": "none", "config": "{}"}).layout
    d, standing = widen(d, standing, params)
    r = route(d, standing, t, options=opts)
    lay = r.layout
    j = judge(d, lay, t, routed=r, options=opts)
    off = CORRIDOR | BEACON | UNBUILDABLE | route_cells() | end_cells() | \
        (frozenset() if params.get("line2") else LINE2) | \
        (frozenset() if params.get("col2kind") == "DrillHead" else SPINE2)
    lay, poles, ports = carried(lay, before)
    for mode in ("logistic", "construction"):          # chests the robots serve; ghosts they construct
        robots = place_roboports(lay, mode, standing=ports, keep_off=off,
                              name=f"robots-{name}-{mode}")
        lay = merge(lay, robots.layout)
        ports += tuple(robots.layout.entities)
    power = place_poles(lay, ids=power_ids(d, lay), standing=poles, keep_off=off,
                        name=f"power-{name}")
    lay = merge(lay, power.layout)
    # the circuit wires as written (Y9): the stock wire from the free roboport to every maker's
    # hand and the sinks' own, carried on the power poles (Y18, ride)
    lay = place_wires(d, lay, keep_off=off, ride=True).layout
    checks(d, lay, run=("invariants", "wires"))
    for f in check_power(lay, ids=power_ids(d, lay), switches=power_switches(d)):   # Q11
        finding(f.code, f.where, f.msg)
    robots_check(lay)
    if name != "route":                         # the trunk's layout stands nowhere
        ground_check(d, lay, GROUND)
    depot_check(d, lay)
    write_layout(lay, path)
    for p in parts:
        write_layout(part(lay, p.startswith("i"), p), os.path.join(OUT, p + ".fkp"))
    by = {n.net: n for n in t.nets}
    say(f"compile {name}: {j.verdict.line() if hasattr(j.verdict, 'line') else j.verdict}")
    ore = sum(by[n].total for n in ("ore", "ore2") if n in by)
    say(f"compile {name}: ore {ore:.2f}/s, iron {by['iron'].total:.2f}/s of {IRON:g}/s")
    return path, lay


def need_of(lay):
    """How many of each thing the mall makes a layout part holds."""
    out = {}
    for e in lay.entities.values():
        if e.name in MALL:
            out[e.name] = out.get(e.name, 0) + 1
    return out


def dropped(before, after):
    """What a part drops of the part before it, as the plan's ``decon --dropped`` reads it
    (X11, by cell and name): (the (cell, name) pairs it takes up, the (cell, name) pairs it
    upgrades in place, the cells whose piece it turns where it stands)."""
    # GAP: the plan's own rule for a swap in place (X11: one fast-replace group, one box) is not
    # in fk.api, and a script takes nothing from outside it; read here as one kind and one size,
    # which is the rule for every piece the story swaps (belts, undergrounds, splitters,
    # assemblers) (story41 gaps/g_swaps.py)
    cat = Catalog.load()

    def upgrades_in_place(old, new):
        return cat.kind(old) == cat.kind(new) and cat.size(old) == cat.size(new)
    a = {tuple(before.xy(e)): e for e in before.entities.values()}
    b = {tuple(after.xy(e)): e for e in after.entities.values()}
    taken, up, turned = set(), set(), set()
    for c, e in a.items():
        f = b.get(c)
        if f is not None and f.name == e.name:
            if f.piece.dir(after.node) != e.piece.dir(before.node):
                turned.add(c)
        elif f is not None and upgrades_in_place(e.name, f.name):
            up.add((c, e.name))
        else:
            taken.add((c, e.name))
    return taken, up, turned


def plan_text(iron):
    """plan.txt, from the tracks. ``iron``: the iron track's parts, in order."""
    out = ["# The story, played. Written by make.py from its tracks: edit that, not this.",
           "#",
           "# Two tracks run side by side. The iron track grows the field and the smelter; each",
           "# of its stages waits until the mall has made the drills, inserters and belts it is",
           "# built of (`have`: made and not used up in a recipe); a stage of more plates than",
           f"# two yellow belts carry also waits for the mall's red trunk ({RED_ON}). The mall",
           "# track upgrades the makers as the iron made per second rises; circuits start and",
           "# stop every maker, and the sinks at the end of the iron route take what the makers",
           "# leave. Everything after the first two pastes becomes ghosts that robots construct.",
           "# Each stage keeps what the one before it pasted and adds to it, or replaces it in",
           "# place by a faster tier; what a stage takes up (the widening of the ore spine)",
           "# robots take to the storage chest (`decon --dropped`, X11). The mall stands whole",
           "# from the seed on: its stages upgrade machines and belts. setup.lua makes the",
           "# ground: the ore patches and the cliffs.",
           f"# The play ends once {IRON:g}/s of iron is being made ({0.99 * IRON:.2f}/s: less the "
           "toolkit's 1%).",
           "from start", "end 8h", "",
           "[ game --file setup.lua",
           "  ( i0: paste out/i0.fkp @0,0",
           "    m0: paste out/m0.fkp @0,0 )",
           "  ( ["]
    base = need_of(iron[0])
    red = False
    done = "i0"
    for k in range(1, len(iron)):
        need, before = need_of(iron[k]), need_of(iron[k - 1])
        # what the stage is built of, made since the seed; no more than half the stock beyond
        # what the stage before stands on (a maker may stop short of its limit: the long-handed
        # inserter maker holds inserters in its chest, and they count as used once made into
        # long-handed ones). Red belts are left out: the sinks make them by
        # the thousand, so a count of them says nothing of the ones the factory is built of
        # Yellow belts are left out too from the stage after the first that turns belts red:
        # the yellow belts the upgrades take up go back to the network, so the belt maker, which
        # stops at its stock, need never make them again, and a count of those made would wait
        # for belts the factory already has (played: i8 waited for ever on `have transport-belt`)
        red_before = any(IRON_TRACK[j].get("cbelt") == R for j in range(k))
        wait = {n: min(c, before.get(n, 0) + CAP.get(n, c) // 2) - base.get(n, 0)
                for n, c in need.items() if n != "fast-transport-belt"
                and not (red_before and n == "transport-belt")}
        have = " and ".join(f"have {n} >= {c}" for n, c in sorted(wait.items())
                            if c > 0 and c > before.get(n, 0) - base.get(n, 0))
        # the first stage of more plates than two yellow belts carry waits for the red trunk
        plates = PER_QUAD * 2 * (IRON_TRACK[k]["quads"] + IRON_TRACK[k].get("quads2", 0)
                                 * IRON_TRACK[k].get("line2", 0))
        comes = plates > 2 * YELLOW and not red
        red = red or comes
        when = f"      when built:{done}" + (f" and built:{RED_ON}" if comes else "") \
            + (f" and {have}" if have else "")
        out += [when, f"      i{k}: paste out/i{k}.fkp @0,0 ghosts"]
        done = f"i{k}"
        gone, up, turned = dropped(iron[k - 1], iron[k])
        if gone:
            # robots take down what this stage drops once it is built (into the storage chest):
            # what it drops is needed by no ghost of it (the widening keeps the branch head's
            # cell empty), and until its new belt stands the old way still carries the ore (taken
            # up first, half the smelter stood idle for a minute: played). A piece the stage turns
            # where it stands needs nothing of the plan: the paste orders it out and pastes it
            # again turned, and `built` holds once it stands turned (X10, K16)
            out += [f"      when built:i{k}", f"      t{k}: decon --dropped out/i{k}.fkp @0,0 --of i"]
            done = f"t{k}"
        say(f"i{k}: takes up {len(gone)}, upgrades {len(up)} in place, turns {len(turned)}"
            + (": " + ", ".join(f"{n} {c[0]},{c[1]}" for c, n in sorted(gone)) if gone else ""))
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
    # the mall's iron route, placed once for the end flow from the trunk's head: every compile
    # starts from it (the second line is not in it: its plates come into the head)
    route_params = {**STOCK, **TRUNK, **MALL_TRACK[-1][0]}
    _p, last = compile("route", route_params, MALL_TRACK[-1][1], None, (), 2)
    last = factory_first(design_of(route_params), last)
    MALL_ROUTE.update(layout=last, pieces={k: e for k, e in last.entities.items()
                                           if k.startswith("~iron/")}, first=first_stretch(last))
    say(f"the trunk's first stretch: {len(MALL_ROUTE['first'])} of {len(MALL_ROUTE['pieces'])} "
        "pieces")
    before, parts = None, {}
    for i, m, names in COMPILES:
        params, tier, _wait, trunk = MALL_TRACK[m]
        before, lay = compile(f"i{i}m{m}", {**STOCK, **IRON_TRACK[i], **params}, tier, before, names,
                            trunk, even=m >= EVEN_FROM)
        for n in names:
            parts[n] = part(lay, n.startswith("i"))
    clash_check(parts)
    with open(os.path.join(HERE, "plan.txt"), "w", encoding="utf-8", newline="\n") as f:
        # the parts as written (read back: the plan pastes those files)
        f.write(plan_text([read_layout(os.path.join(OUT, f"i{k}.fkp"))
                           for k in range(len(IRON_TRACK))]))
