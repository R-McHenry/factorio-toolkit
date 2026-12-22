"""Offline queries on one Reading. Coordinates are inclusive toolkit cells."""
from collections import defaultdict
from dataclasses import replace

from .compare import _catalog, _direction_counts, compare, kept_direction, stands_north
from .match import footprint, placed
from .reading import STANDING, GHOST
from ..layout.text import split_end


def _targets(layout, at, cat) -> list:
    """(cell it is pasted on, name, direction or -1, cell it will stand on, footprint) of each
    entity. The origin cell of a piece with an even side moves with its direction, so a furnace
    pasted facing east and stood facing north by the game is on another cell, over the same
    ones."""
    lay = placed(layout, at)
    rows = []
    for e in lay.entities.values():
        kind, cell, box = cat.kind(e.name), tuple(lay.xy(e)), footprint(lay, e, cat)
        d = kept_direction(kind, lay.dir(e)) if _direction_counts(cat, e, kind) else -1
        stands = cell
        if stands_north(cat, e, kind):
            north = cat.box(e.name, (0, 0), 0)
            stands = (box[0] - north[0], box[1] - north[1])
        rows.append((cell, e.name, d, stands, box))
    return sorted(rows)


def intention(layout, *, at=(0, 0, 0), catalog=None):
    """Strict construction targets: (cell the piece will stand on, name, direction the game
    keeps). -1 means direction is immaterial."""
    return tuple(sorted((stands, n, d) for _c, n, d, stands, _b in
                        _targets(layout, at, _catalog(catalog))))


def moved(layout, *, at=(0, 0, 0), catalog=None):
    """(cell the piece will stand on, name, cell it is pasted on) of the strict targets where
    the two differ: its ghost is on the second until it is built."""
    return tuple(sorted((stands, n, c) for c, n, _d, stands, _b in
                        _targets(layout, at, _catalog(catalog)) if stands != c))


def construction(reading, layout, *, at=(0, 0, 0), change=None, catalog=None):
    """One row per intended entity. Keep paste acceptance separate from current state."""
    cat = _catalog(catalog)
    diff = compare(reading, layout, at=at, catalog=cat)
    lay = reading.layout
    boxes = {(tuple(lay.xy(e)), e.name): footprint(lay, e, cat) for e in lay.entities.values()}
    fields = {(boxes[d.cell, d.name], d.name): d.fields for d in diff.differs}
    accepted = {(tuple(c), n) for c, n, *_ in change.pasted} if change is not None else None
    seen = defaultdict(list)
    for k, e in lay.entities.items():
        seen[boxes[tuple(lay.xy(e)), e.name], e.name].append(reading.seen[k].state)
    rows = []
    for c, n, d, _stands, box in _targets(layout, at, cat):
        states = seen[box, n]
        delta = fields.get((box, n), ())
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
