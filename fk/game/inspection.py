"""Offline queries on one Reading. Coordinates are inclusive toolkit cells."""
from collections import defaultdict
from dataclasses import replace

from .compare import _catalog, _direction_counts, compare
from .match import placed
from .reading import STANDING, GHOST
from ..layout.text import split_end


def intention(layout, *, at=(0, 0, 0), catalog=None):
    """Strict construction targets. -1 means direction is immaterial."""
    cat = _catalog(catalog)
    lay = placed(layout, at)
    return tuple(sorted((tuple(lay.xy(e)), e.name, int(lay.dir(e) or 0)
                         if _direction_counts(cat, e, cat.kind(e.name)) else -1)
                        for e in lay.entities.values()))


def construction(reading, layout, *, at=(0, 0, 0), change=None, catalog=None):
    """One row per intended entity. Keep paste acceptance separate from current state."""
    diff = compare(reading, layout, at=at, catalog=catalog)
    fields = {(d.cell, d.name): d.fields for d in diff.differs}
    accepted = {(tuple(c), n) for c, n, *_ in change.pasted} if change is not None else None
    lay = reading.layout
    seen = defaultdict(list)
    for k, e in lay.entities.items():
        seen[tuple(lay.xy(e)), e.name].append(reading.seen[k].state)
    rows = []
    for c, n, d in intention(layout, at=at, catalog=catalog):
        states = seen[c, n]
        delta = fields.get((c, n), ())
        state = ("outside" if not _inside(c, reading.area) else
                 "ghost" if GHOST in states else "missing" if not states else
                 "incorrect" if delta or STANDING not in states else "built")
        rows.append(dict(cell=c, name=n, direction=d, state=state, differences=delta,
                         accepted=None if accepted is None else (c, n) in accepted))
    return rows


def _inside(cell, area):
    x, y = cell
    return area[0] <= x <= area[2] and area[1] <= y <= area[3]


def occupancy(reading, *, catalog=None):
    """Cell -> occupying keys, including ghosts and pending removals. Excludes terrain."""
    cat = _catalog(catalog)
    lay = reading.layout
    cells = defaultdict(list)
    for k, e in sorted(lay.entities.items()):
        for c in cat.cells(e.name, lay.xy(e), lay.dir(e)):
            cells[tuple(c)].append(k)
    return {c: tuple(keys) for c, keys in cells.items()}


def section(reading, area, *, exclude=(), catalog=None):
    """Origin selection, crossing wires, and straddling footprints in either direction."""
    x, y, u, v = area
    if x > u or y > v or not all(_inside(c, reading.area) for c in ((x, y), (u, v))):
        raise ValueError("section must be within the captured area")
    lay = reading.layout
    excluded = set(exclude)
    unknown = excluded.difference(lay.entities)
    if unknown:
        raise ValueError(f"unknown entity {min(unknown)}")
    ents = {k: e for k, e in lay.entities.items() if k not in excluded and _inside(lay.xy(e), area)}
    links, crossing = [], []
    for w in lay.wires:
        count = sum(split_end(end)[0] in ents for end in (w.a, w.b))
        if count == 2:
            links.append(w)
        elif count:
            crossing.append(w)
    edge = {k for c, keys in occupancy(reading, catalog=catalog).items()
            for k in keys if k not in excluded and (k in ents) != _inside(c, area)}
    part = replace(reading, area=tuple(area), nets=(), seen={k: reading.seen[k] for k in ents},
                   layout=replace(lay, entities=ents, wires=tuple(links)))
    return part, tuple(crossing), tuple(sorted(edge))


def lane_graph(reading, *, hand, bulk_hand, catalog=None):
    """Judge's lane graph over physical carriers. Give the force's hand sizes explicitly."""
    from ..judge.carriers import graph
    from ..judge.lanes import build
    cat = _catalog(catalog)
    lay = reading.layout
    standing = {k: e for k, e in lay.entities.items() if reading.seen[k].state != GHOST}
    return build(graph(replace(lay, entities=standing), cat), cat, hand=hand, bulk_hand=bulk_hand)


def closed_lanes(reading, *, catalog=None):
    """Underground side feeds masked by geometry. Counts are instantaneous, not rates."""
    # Hand capacities have no bearing on whether a belt enters the closed side.
    lanes = lane_graph(reading, hand=1, bulk_hand=1, catalog=catalog)
    lay = reading.layout
    for (key, side), target in sorted(lanes.closed):
        label = "lane1" if side == "L" else "lane2"
        held = tuple((n, q) for inv, n, q in reading.seen[key].holds if inv == label)
        yield dict(key=key, cell=lay.xy(lay.entities[key]), lane=side, held=held,
                   target=target, underground=lay.xy(lay.entities[target]))


def locations(reading, item):
    """Inventory observations only. Network membership does not imply supply."""
    lay = reading.layout
    for k, s in sorted(reading.seen.items()):
        for inv, name, count in s.holds:
            if name == item:
                e = lay.entities[k]
                yield dict(key=k, entity=e.name, cell=tuple(lay.xy(e)), inventory=inv,
                           count=count, network=s.network, state=s.state)


def hands(reading, *, catalog=None):
    """Resolve observed inserter targets to keys. Preserve out-of-area game positions."""
    from ..geom.boundary import to_game
    from .found import _recipe_items
    cat = _catalog(catalog)
    lay = reading.layout
    targets = {(e.name, *to_game(lay.xy(e), cat.size(e.name), lay.dir(e) or 0)): k
               for k, e in lay.entities.items() if reading.seen[k].state == STANDING}
    for k, s in sorted(reading.seen.items()):
        if cat.kind(lay.entities[k].name) != "inserter":
            continue
        dest = targets.get(s.drop)
        recipe = lay.entities[dest].attr("recipe") if dest else None
        ingredients = _recipe_items(cat, recipe, "ingredients")
        held = tuple((n, q) for i, n, q in s.holds if i == "hand")
        yield dict(key=k, status=s.doing, held=held,
                   outside_recipe=tuple(n for n, _ in held if n.split("@")[0] not in ingredients)
                   if ingredients else None,
                   source=targets.get(s.pickup), destination=dest, pickup=s.pickup, drop=s.drop,
                   recipe=recipe)
