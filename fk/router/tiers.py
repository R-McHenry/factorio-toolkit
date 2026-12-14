"""Belt tiers (P2, F1): the tier swap after the search.

The search lays the lowest tier; ``retier`` makes the toolkit's belts, undergrounds and splitters
of a net the slowest tier the effort allows that carries what the net asks of one belt, a lane
pair's or a net laid lane by lane's fuller lane twice over (F1). The player's pieces are never
changed (S3), nor a piece that stood before the route step and stands as it was (a kept
route's, a grown route's standing part: S2); and the pieces laid new are never below the tier
the net's standing pieces already are (the tier floor, P2, pass 40).
"""
from __future__ import annotations

import math

from ..design.model import DRIVER
from ..layout.record import Entity, owner_kind
from .ends import _flat


_TIER_PREFIX = ("", "fast-", "express-", "turbo-")


def _tiers(cat, eff):
    """The belts the effort allows, slowest first: the lowest and every ``Effort.tier`` name."""
    names = ["transport-belt"] + [t for t in eff.tier if t != "transport-belt"]
    return sorted(set(names), key=lambda n: cat.belt_throughput(n))


def _top_rate(cat, eff):
    return max(cat.belt_throughput(n) for n in _tiers(cat, eff))


def _lane_cap_of(cat, name):
    """Items/s one lane of a belt piece of ``name`` carries (half its throughput)."""
    return cat.belt_throughput(name) / 2.0


def _lane_need(design, g):
    """What the lane of a net on one lane of a belt must be able to carry (F1), or None for a
    net on no lane: its drivers' figures, the last drop given its room by the bound of
    ``rates.onto_busy_lane`` (``rates.lane_room_for``: the load before it and its rate). The net
    keeps its lane (G14: a lane port), so the lane, not the belt, is its room."""
    # TEST: F1 P2 three hands of 2.5/s onto one lane of a pair ask a lane of 7.5/s
    from ..facts import rates
    if design is None or group_lane(design, g) is None:
        return None
    xs = [c.figure for c in g.conns if c.role == DRIVER and _flat(c.items) and c.figure
          and not math.isnan(c.figure)]
    if not xs:
        return None
    top = max(xs)
    return top if len(xs) == 1 else rates.lane_room_for(top, sum(xs) - top)


def _family(name):
    """The belt of ``name``'s tier (``fast-underground-belt`` -> ``fast-transport-belt``), or
    None for a piece of no belt tier."""
    for kind in ("underground-belt", "splitter", "transport-belt"):
        if name.endswith(kind):
            return name[:-len(kind)] + "transport-belt"
    return None


def retier(layout, groups, options, cat, nets, design=None, standing=None):
    """The layout with the belts, undergrounds and splitters the toolkit laid for ``nets`` made
    the slowest allowed tier that carries what the net asks of one belt (P2: tiers beyond the
    lowest only when the effort names them; S3: the player's pieces are never changed). A lane
    pair's belt must carry its fuller lane twice over (F1: each net keeps its lane): a piece two
    nets share is made the tier the more asking of them needs. ``standing``: the layout before
    the route step; a toolkit piece standing in it as it is now keeps its tier, and with the
    player's pieces of the net it is the floor of the net's new pieces' tier (the slowest
    allowed tier at least as fast as the fastest of them)."""
    # TEST: F1 P2 a lane pair whose one lane asks more than a yellow lane gets the next tier
    # TEST: P2 S2 tests/test_router_p40_tier_floor.py a seeded or kept piece keeps its tier and
    #       new pieces of its net are never below it
    want = {}

    def stood(e):
        if standing is None:
            return False
        s = standing.entities.get(e.key)
        return s is not None and s.name == e.name and standing.xy(s) == layout.xy(e) \
            and standing.dir(s) == layout.dir(e)
    for g in groups:
        if g.name not in nets:
            continue
        eff = options.effort.of(g.name, g.scope)
        if not eff.tier:
            continue
        top = _top_rate(cat, eff)
        belts = max(1, int(math.ceil(g.total / top - 1e-9))) if eff.width else 1
        need = g.total / belts
        lane = _lane_need(design, g)
        if lane is None:
            lane = _lines_lane_need(design, layout, g, options, cat)
        if lane is not None:
            need = max(need, 2 * lane)
        tiers = _tiers(cat, eff)
        pick = next((n for n in tiers if cat.belt_throughput(n) >= need - 1e-9), tiers[-1])
        # P2: the tier floor, what the net's standing pieces already are
        # (the net's own route pieces only: a module's belts the net passes are not its route)
        old = [_family(e.name) for e in layout.route_of(g.name)
               if owner_kind(e.owner) == "net" and (e.owned_by == "player" or stood(e))]
        old = [n for n in old if n is not None and cat.has_entity(n)]
        if old:
            floor = max(cat.belt_throughput(n) for n in old)
            if cat.belt_throughput(pick) < floor - 1e-9:
                pick = next((n for n in tiers if cat.belt_throughput(n) >= floor - 1e-9),
                            tiers[-1])
        for e in layout.route_of(g.name):
            if e.owned_by == "player" or stood(e):
                continue
            was = want.get(e.key)
            if was is None or cat.belt_throughput(pick) > cat.belt_throughput(was):
                want[e.key] = pick
    swaps = []
    for k, pick in want.items():
        e = layout.entities[k]
        pre = pick[:-len("transport-belt")]
        kind = next((x for x in ("underground-belt", "splitter", "transport-belt")
                     if e.name.endswith(x)), None)
        if kind is None:
            continue
        name = pre + kind
        if name != e.name and cat.has_entity(name):
            swaps.append(Entity(e.key, name, e.piece, e.attrs))
    return layout.with_entities(add=swaps) if swaps else layout


def unchanged(before, after, net) -> bool:
    """Does ``net``'s toolkit route in ``after`` stand exactly as in ``before`` (the same pieces,
    names, cells and directions), with at least one piece?"""
    old = {e.key: e for e in before.route_of(net) if e.owned_by != "player"}
    new = {e.key: e for e in after.route_of(net) if e.owned_by != "player"}
    if not old or set(old) != set(new):
        return False
    return all(new[k].name == o.name and before.xy(o) == after.xy(new[k])
               and before.dir(o) == after.dir(new[k]) for k, o in old.items())


def standing_tier(layout, cat, net):
    """The fastest belt tier among ``net``'s toolkit pieces in ``layout`` and one belt's items/s
    of it, or (None, 0)."""
    fams = [_family(e.name) for e in layout.route_of(net) if e.owned_by != "player"]
    fams = [f for f in fams if f is not None and cat.has_entity(f)]
    if not fams:
        return None, 0.0
    top = max(fams, key=cat.belt_throughput)
    return top, cat.belt_throughput(top)


# at the end: the lane policy reads the tiers, and the tiers read the lane policy
from .lanes import group_lane, _lines_lane_need  # noqa: E402
