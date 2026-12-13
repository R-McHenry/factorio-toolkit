"""The story's build script: every stage of the iron factory's growth, built in order.

    python -m fk build story/build.py              # every build, its parts, and plan.txt

Each build is the same source (iron.fk) with other parameter values, and starts from the
routes of the build before it (S2, N6). The story has two tracks, so a build's layout is
written in two parts: the iron part (field, smelter, ore route: out/iN.fkp) and the mall part
(the mall, the depot, the iron route: out/mN.fkp). The plan (plan.txt) is written from the
same tables:
the first stage is built at once; every later one is laid as ghosts once the one before it is
built, and robots build it out of what the mall has made. The makers' chests are capped (keep,
hold) so iron passes down the belt; the last stage opens them.
"""
import os
import sys

from fk.api import *  # noqa: F401,F403 - the steps

force(research="none")                  # the force the story is built for: no research (F2)

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "iron.fk")
OUT = os.path.join(HERE, "out")

# one speed module in each of an assembling-machine-3's four slots (the blueprint's own form)
SPEED4 = [{"id": {"name": "speed-module"},
           "items": {"in_inventory": [{"inventory": 4, "stack": k} for k in range(4)]}}]
Y, R, B = "transport-belt", "fast-transport-belt", "express-transport-belt"
AM1, AM2, AM3 = "assembling-machine-1", "assembling-machine-2", "assembling-machine-3"

#: the iron track: the field and the smelter grow (parameters of each stage)
IRON_TRACK = (
    dict(cols=1, drills=1, quads=1),
    dict(cols=1, drills=2, quads=2),
    dict(cols=1, drills=4, quads=4),
    dict(cols=1, drills=8, quads=6, cbelt=R),
    dict(cols=2, drills=8, quads=9, cbelt=B, sbelt=R),
    dict(cols=2, drills=8, quads=12, cbelt=B, sbelt=R),
    dict(cols=3, drills=8, quads=15, cbelt=B, sbelt=R),
    dict(cols=3, drills=8, quads=18, cbelt=B, sbelt=R),
)
#: the mall track: (parameters, belt tiers the iron route may use, what it waits on)
MALL_TRACK = (
    (dict(), (Y,), None),
    # the red belt maker comes once the yellow belts are piling up
    (dict(red=1), (Y,), "made transport-belt >= 300"),
    (dict(red=1, maker=AM2), (Y, R), "flow iron-plate >= 6/s"),
    (dict(red=1, maker=AM3, beacons=1, boost=SPEED4, keep=48, hold=48), (R,),
     "flow iron-plate >= 20/s"),
)
#: the builds, in order: (iron stage, mall stage, the parts written from it). A mall part is
#: built against the iron the field can give by the time the next mall stage comes.
BUILDS = ((0, 0, ("i0",)), (1, 0, ("i1",)), (2, 0, ("i2", "m0")), (3, 1, ("i3", "m1")),
          (4, 2, ("i4",)), (5, 2, ("i5",)), (6, 2, ("i6",)), (7, 2, ("i7", "m2")),
          (7, 3, ("m3",)))

#: what the story ends on: 1.5 red belts of iron, on two red belts
IRON = 45.0

#: what the mall makes; everything else a later stage is built of must be in the free depot
MALL = {"transport-belt", "fast-transport-belt", "inserter", "long-handed-inserter",
        "fast-inserter", "electric-mining-drill"}


def options(tiers):
    """What the router may spend (P2): the ore crosses under the iron; the iron takes the belts
    the mall can make by now, as many as its flow needs."""
    return Options(effort=Scoped(
        Effort(),
        nets=(("ore", Effort(ground=True, tier=(Y, R, B))),
              ("iron", Effort(lanes=True, ground=True, width=True, tier=tuple(tiers))))))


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
    from fk.facts.catalog import Catalog
    from fk.layout import load
    cat, prev = Catalog.load(), load(before)
    taken = {c for e in lay.entities.values() for c in lay.cells(cat, e)}
    keep = {k: e for k, e in prev.entities.items()
            if k.startswith("+") and not (set(prev.cells(cat, e)) & taken)}
    wires = tuple(w for w in prev.wires if w.a.split(".")[0] in keep and w.b.split(".")[0] in keep)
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


def part(lay, iron):
    """The layout's entities of one track, with the wires between them."""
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
    return dataclasses.replace(lay, entities=ents, wires=wires)


def build(name, params, tiers, before, parts):
    """One build of the whole design: (its layout's path, the layout). The parts named are
    written from it."""
    path = os.path.join(OUT, name + ".fkp")
    opts = options(tiers)
    d = elaborate(SOURCE, params)
    t = asks(d)
    standing = standing_layout(d, path if os.path.exists(path) else before)
    r = route(d, standing, t, options=opts)
    lay = r.layout
    j = judge(d, lay, t, routed=r, options=opts)
    lay, poles, ports = carried(lay, before)
    for mode in ("logistic", "build"):          # chests the robots serve; ghosts they build
        robots = cover_robots(lay, mode, standing=ports, name=f"robots-{name}-{mode}")
        lay = merge(lay, robots.layout)
        ports += tuple(robots.layout.entities)
    power = cover_power(lay, ids=power_ids(d, lay), standing=poles, name=f"power-{name}")
    lay = merge(lay, power.layout)
    checks(d, lay)
    ground = os.path.join(HERE, "ground.txt")
    ground_check(d, lay, read_terrain(ground) if os.path.exists(ground) else None)
    depot_check(d, lay)
    write_layout(lay, path)
    for p in parts:
        write_layout(part(lay, p.startswith("i")), os.path.join(OUT, p + ".fkp"))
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


def plan_text(iron):
    """plan.txt, from the tracks. ``iron``: the iron track's parts, in order."""
    out = ["# The story, played. Written by build.py from its tracks: edit that, not this.",
           "#",
           "# Two tracks run side by side. The iron track grows the field and the smelter; each",
           "# of its stages waits until the mall has made the belts, inserters and drills it is",
           "# built of. The mall track adds the red belt maker once yellow belts pile up, and",
           "# upgrades the makers as the iron made rises. Everything after the first two pastes",
           "# is laid as ghosts that robots build; what a later layout dropped (old route",
           "# belts) is removed once it is built (X11).",
           "# The play ends once 45/s of iron is being made (44.55/s: less the toolkit's 1%).",
           "from start", "end 8h", "",
           "[ game --file setup.lua",
           "  ( i0: paste out/i0.fkp @0,0",
           "    m0: paste out/m0.fkp @0,0 )",
           "  ( ["]
    base = need_of(iron[0])
    for k in range(1, len(iron)):
        need = need_of(iron[k])
        made = " and ".join(f"made {n} >= {c - base.get(n, 0)}" for n, c in sorted(need.items())
                            if c - base.get(n, 0) > 0)
        out += [f"      when built:i{k - 1} and {made}",
                f"      i{k}: paste out/i{k}.fkp @0,0 ghosts",
                f"      when built:i{k}",
                f"      remove --dropped out/i{k}.fkp @0,0 --of i"]
    out += ["    ]", "    ["]
    for k in range(1, len(MALL_TRACK)):
        out += [f"      when built:m{k - 1} and {MALL_TRACK[k][2]}",
                f"      m{k}: paste out/m{k}.fkp @0,0 ghosts",
                f"      when built:m{k}",
                f"      remove --dropped out/m{k}.fkp @0,0 --of m"]
    out += ["    ] )",
            f"  when built:i{len(iron) - 1} and built:m{len(MALL_TRACK) - 1} and "
            f"flow iron-plate >= {0.99 * IRON:.2f}/s",
            '  stop "45/s of iron leaves the smelter on two red belts"', "]", ""]
    return "\n".join(out)


def clash_check(parts):
    """The tracks run on their own, so any iron part may meet any mall part in the game: no
    two may want one cell for different things."""
    from fk.facts.catalog import Catalog
    cat = Catalog.load()
    cells = {n: {c: e.name for e in lay.entities.values() for c in lay.cells(cat, e)}
             for n, lay in parts.items()}
    for a in sorted(n for n in parts if n.startswith("i")):
        for b in sorted(n for n in parts if n.startswith("m")):
            both = {c for c in set(cells[a]) & set(cells[b]) if cells[a][c] != cells[b][c]}
            if both:
                finding("clash", f"{a}+{b}", f"{len(both)} cells are wanted by both parts, "
                        f"such as {sorted(both)[:4]}")


if __name__ == "__main__":
    before, parts = None, {}
    for i, m, names in BUILDS:
        params, tiers, _wait = MALL_TRACK[m]
        before, lay = build(f"i{i}m{m}", {**IRON_TRACK[i], **params}, tiers, before, names)
        for n in names:
            parts[n] = part(lay, n.startswith("i"))
    clash_check(parts)
    with open(os.path.join(HERE, "plan.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(plan_text([parts[f"i{k}"] for k in range(len(IRON_TRACK))]))
