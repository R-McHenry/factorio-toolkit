"""Belt tiers (P2, F1): the tier swap after the search.

The search lays the lowest tier; ``retier`` makes the toolkit's belts, undergrounds and splitters
of a net the slowest tier the effort allows that carries what the net asks of one belt, a lane
pair's or a net laid lane by lane's fuller lane twice over (F1). The player's pieces are never
changed (S3).
"""
from __future__ import annotations

import math

from ..design.model import DRIVER
from ..layout.record import Entity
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
    """What the fuller lane of a lane pair must be able to carry (F1), or None for a group that
    is no pair: each driver's figure shared among its items, summed per lane of
    ``flat.lane_plan``, the last drop given its room by the bound of ``rates.onto_busy_lane``
    (``rates.lane_room_for``: the load before it and its rate). Each item keeps its lane, so the
    item's lane, not the belt, is its room."""
    # TEST: F1 P2 three hands of 2.5/s onto one lane of a pair ask a lane of 7.5/s
    from ..facts import rates
    if design is None:
        return None
    lanes = _lane_group(design, g)[0]
    if lanes is None:
        return None
    shares = {"L": [], "R": []}
    for c in g.conns:
        its = _flat(c.items)
        if c.role != DRIVER or not its or not c.figure or math.isnan(c.figure):
            continue
        for i in its:
            for ln in ("L", "R"):
                if i in lanes[ln]:
                    shares[ln].append(c.figure / len(its))
    out = 0.0
    for ln, xs in shares.items():
        if not xs:
            continue
        top = max(xs)
        if len(xs) == 1:
            out = max(out, top)
            continue
        out = max(out, rates.lane_room_for(top, sum(xs) - top))
    return out


def retier(layout, groups, options, cat, nets, design=None):
    """The layout with the belts, undergrounds and splitters the toolkit laid for ``nets`` made
    the slowest allowed tier that carries what the net asks of one belt (P2: tiers beyond the
    lowest only when the effort names them; S3: the player's pieces are never changed). A lane
    pair's belt must carry its fuller lane twice over (F1: each item keeps its lane)."""
    # TEST: F1 P2 a lane pair whose one lane asks more than a yellow lane gets the next tier
    swaps = []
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
        pre = pick[:-len("transport-belt")]
        for e in layout.route_of(g.name):
            if e.owned_by == "player":
                continue
            kind = next((k for k in ("underground-belt", "splitter", "transport-belt")
                         if e.name.endswith(k)), None)
            if kind is None:
                continue
            name = pre + kind
            if name != e.name and cat.has_entity(name):
                swaps.append(Entity(e.key, name, e.piece, e.attrs))
    return layout.with_entities(add=swaps) if swaps else layout


# at the end: the lane policy reads the tiers, and the tiers read the lane policy
from .crossing import _lane_group, _lines_lane_need  # noqa: E402
