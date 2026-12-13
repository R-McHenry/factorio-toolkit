"""The story's build script: every stage of the iron factory's growth, built in order.

    python -m fk build story/build.py              # every build, its parts, and plan.txt

Each build is the same source (iron.fk) with other parameter values. The last stage is built
first, and every build starts from its iron route through the mall and from the routes of the
build before it (S2, N6), so what one stage laid stands in the next. The story has two tracks,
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
    dict(cols=2, drills=8, quads=13, sbelt=R),      # 32/s: the smelter's belts red
    dict(cols=3, drills=8, quads=18, sbelt=R),      # 48/s, 45/s of plates
)
#: The field's collector and the ore route are of the depot's express belts from the start
#: (iron.fk: cbelt; express_ore below), so they never change tier as the field grows.

#: the mall track: (parameters, belt tiers the iron route may use, what it waits on). The mall
#: stands whole from the seed on, its iron route with it, so a later stage replaces machines
#: (and belts by a faster tier) where they stand and never cuts the route that feeds the
#: makers of what replaces it. The sink pairs stand idle until the second stage lays their
#: chests, so the first iron all goes into the factory; from then on they drain the gear makers
#: and the belt maker, which take what iron the factory leaves: 2 plates/s a gear maker at
#: assembling-machine-1, 3 at 2, 5 at 3, 9 at 3 with four speed modules; seven gear makers.
#: Each stage takes more than the flow the next waits on, so the flow is not held by the mall.
MALL_TRACK = (
    (dict(), (Y,), None),                                                   # the sink shut
    (dict(maker=AM2, open=1, shut=0), (Y,), "flow iron-plate >= 6/s"),      # about 22/s
    (dict(maker=AM3, open=1, shut=0), (Y, R), "flow iron-plate >= 15/s"),   # about 37/s
    (dict(maker=AM3, open=1, shut=0, beacons=1, boost=SPEED4), (R,),
     "flow iron-plate >= 25/s"),                                            # about 66/s
)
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
STOCK = dict(stock_drill=8, stock_hand=12, stock_long=4, stock_belt=60)
CAP = {"electric-mining-drill": STOCK["stock_drill"], "inserter": STOCK["stock_hand"],
       "long-handed-inserter": STOCK["stock_long"], "transport-belt": STOCK["stock_belt"]}

#: what the mall makes; everything else a later stage is built of must be in the free depot
MALL = {"transport-belt", "fast-transport-belt", "inserter", "long-handed-inserter",
        "electric-mining-drill"}
#: the inserters a route may lay. Routes run only in the mall (the field and the smelter carry
#: their own hands), and the mall's hands are its own machinery: plain and long-handed ones it
#: makes, fast ones the depot gives, as it gives the mall's assemblers
HANDS = ("inserter", "long-handed-inserter", "fast-inserter")


def options(tiers):
    """What the router may spend (P2): the ore crosses under the iron; the iron takes the belts
    the mall can make by now, as many as its flow needs."""
    return Options(keep_off=BEHIND, effort=Scoped(
        Effort(inserters=HANDS),
        nets=(("ore", Effort(inserters=HANDS, ground=True, tier=(B,))),
              ("iron", Effort(inserters=HANDS, lanes=True, ground=True, width=True,
                              tier=tuple(tiers))))))


def ground_check(design, layout, terrain):
    """The script's own reading of the ground (Z4): every drill stands on its ore."""
    if terrain is None:
        return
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
    """The poles and roboports of the stage before stay where they stand (Q3): the layout with
    them added where their cells are still free, and their keys (poles, roboports)."""
    if before is None:
        return lay, (), ()
    import dataclasses
    cat, prev = Catalog.load(), read_layout(before)
    taken = {c for e in lay.entities.values() for c in lay.cells(cat, e)}
    keep = {k: e for k, e in prev.entities.items()
            if k.startswith("+") and not (set(prev.cells(cat, e)) & taken)}
    # the wires between them, and from them to the player's own poles that still stand
    held = set(keep) | {k for k, e in lay.entities.items() if "pole" in e.name}
    wires = tuple(w for w in prev.wires if w.a.split(".")[0] in held and w.b.split(".")[0] in held)
    # a pole whose wired neighbours gave way to this stage stands cut off: only the poles still
    # wired to the largest group stay, and the power cover joins the rest anew
    poles = {k for k, e in keep.items() if "pole" in e.name}
    group = {k: k for k in poles}

    def root(k):
        while group[k] != k:
            k = group[k]
        return k
    for w in wires:
        a, b = w.a.split(".")[0], w.b.split(".")[0]
        if w.colour == "copper" and a in poles and b in poles:
            group[root(a)] = root(b)
    sizes = {}
    for k in poles:
        sizes[root(k)] = sizes.get(root(k), 0) + 1
    if sizes:
        main = max(sizes, key=sizes.get)
        keep = {k: e for k, e in keep.items() if k not in poles or root(k) == main}
        held = set(keep) | {k for k, e in lay.entities.items() if "pole" in e.name}
        wires = tuple(w for w in wires if w.a.split(".")[0] in held and w.b.split(".")[0] in held)
    lay = merge(lay, dataclasses.replace(prev, entities=keep, insts={}, nets=(), wires=wires))
    return (lay, tuple(k for k, e in keep.items() if "pole" in e.name),
            tuple(k for k, e in keep.items() if e.name == "roboport"))


def is_iron(lay, key, e):
    """Which track an entity belongs to: the field, the smelter and the ore route are the iron
    track's, with the poles and roboports that stand among them; the rest is the mall's."""
    if key.startswith(("field/", "smelter/", "~ore/")):
        return True
    if key.startswith("+"):
        x, y = lay.xy(e)
        return not (x <= -7 and y >= -9)
    return False


def part(lay, iron, name=""):
    """The layout's entities of one track, with the wires between them. The route pieces are
    renamed for the part (``~iron/b59`` -> ``~iron/m1.b59``): each build numbers its route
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
            net, _, piece = k.partition("/")
            return f"{net}/{name}.{piece}"

        def end(text):                          # a wire's end: a key, maybe with a connector
            if text in ents:
                return renamed(text)
            k, _, conn = text.rpartition(".")
            return renamed(k) + "." + conn if k in ents else text
        ents = {renamed(k): dataclasses.replace(e, key=renamed(k)) for k, e in ents.items()}
        wires = tuple(dataclasses.replace(w, a=end(w.a), b=end(w.b)) for w in wires)
    return dataclasses.replace(lay, entities=ents, wires=wires)


def idle_dropped(lay, poles):
    """The layout less the carried poles that serve nothing now (their machines moved)."""
    import dataclasses
    idle = {f.where for f in check_power(lay) if f.code == "serves-nothing"} & set(poles)
    if not idle:
        return lay
    return dataclasses.replace(
        lay, entities={k: e for k, e in lay.entities.items() if k not in idle},
        wires=tuple(w for w in lay.wires
                    if w.a.split(".")[0] not in idle and w.b.split(".")[0] not in idle))


def power_check(d, lay):
    """The power check (Q11), less its word on the depot's own pole: that pole serves the energy
    interface, which gives power rather than draws it, so the check counts it as serving
    nothing."""
    for f in check_power(lay, ids=power_ids(d, lay), switches=power_switches(d)):
        if f.code == "serves-nothing" and f.where == "free/c/feed":
            continue
        finding(f.code, f.where, f.msg)


def robots_check(lay):
    """The logistic check (Q11), less its word on the roboports laid for building: a roboport
    of the build cover serves ghosts, not chests, so in the logistic reading it serves nothing."""
    for f in check_robots(lay, "logistic"):
        if f.code == "serves-nothing" and "-build/" in f.where:
            continue
        finding(f.code, f.where, f.msg)


#: the last stage, built first: its iron route through the mall stands in every build, so it is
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


#: the ore route's pieces, each as the depot's express one
EXPRESS = {"transport-belt": B, "fast-transport-belt": B,
           "underground-belt": "express-underground-belt",
           "fast-underground-belt": "express-underground-belt",
           "splitter": "express-splitter", "fast-splitter": "express-splitter"}


def express_ore(lay):
    """The layout with the ore route laid of express belts (the router lays the slowest tier
    that carries the ore of the stage): the route then never changes tier as the field grows."""
    import dataclasses
    ents = {k: dataclasses.replace(e, name=EXPRESS[e.name])
            if k.startswith("~ore/") and e.name in EXPRESS else e
            for k, e in lay.entities.items()}
    return dataclasses.replace(lay, entities=ents)


def route_cells():
    """The cells of everything the last stage stands on but its covers (its machines, chests
    and routes): the covers of an earlier stage leave them free, so no pole or roboport stands
    where a later stage puts a thing of its own."""
    if not MALL_ROUTE:
        return frozenset()
    if "cells" not in MALL_ROUTE:
        cat, lay = Catalog.load(), MALL_ROUTE["layout"]
        MALL_ROUTE["cells"] = frozenset(c for k, e in lay.entities.items()
                                        if not k.startswith("+") for c in lay.cells(cat, e))
    return MALL_ROUTE["cells"]


def build(name, params, tiers, before, parts):
    """One build of the whole design: (its layout's path, the layout). The parts named are
    written from it."""
    path = os.path.join(OUT, name + ".fkp")
    opts = options(tiers)
    d = elaborate(SOURCE, params)
    t = asks(d)
    standing = standing_layout(d, seeded(before, tiers))
    r = route(d, standing, t, options=opts)
    lay = express_ore(r.layout)
    j = judge(d, lay, t, routed=r, options=opts)
    lay, poles, ports = carried(lay, before)
    for mode in ("logistic", "build"):          # chests the robots serve; ghosts they build
        robots = cover_robots(lay, mode, standing=ports, keep_off=CORRIDOR | BEACON | route_cells(),
                              name=f"robots-{name}-{mode}")
        lay = merge(lay, robots.layout)
        ports += tuple(robots.layout.entities)
    # the depot's own pole (by the energy interface) stands too, so the cover wires the grid to it
    own = tuple(k for k, e in lay.entities.items() if not k.startswith("+") and "pole" in e.name)
    power = cover_power(lay, ids=power_ids(d, lay), standing=poles + own, keep_off=CORRIDOR | BEACON | route_cells(),
                        name=f"power-{name}")
    lay = merge(lay, power.layout)
    lay = idle_dropped(lay, poles)
    checks(d, lay, run=("invariants", "wires"))
    power_check(d, lay)
    robots_check(lay)
    ground = os.path.join(HERE, "ground.txt")
    ground_check(d, lay, read_terrain(ground) if os.path.exists(ground) else None)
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
           "# built of (`have`: made and not used up in a recipe). The mall track opens the",
           "# sink and upgrades the makers as the iron made per second rises. Everything after",
           "# the first two pastes is laid as ghosts that robots build. Each stage keeps what the",
           "# one before it laid and adds to it, or replaces it in place by a faster tier; what a",
           "# stage drops (none does now) robots would take to the storage chest (`decon",
           "# --dropped`, X11). The mall stands whole from the seed on: its stages lay the sink's",
           "# chests and upgrade machines and belts.",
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
        out += [f"      when built:i{k - 1}" + (f" and {have}" if have else ""),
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
    # the mall's iron route, laid once for the last stage: every build starts from it
    _p, last = build("route", {**STOCK, **IRON_TRACK[-1], **MALL_TRACK[-1][0]},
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
