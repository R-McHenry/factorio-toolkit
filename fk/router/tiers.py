"""Belt tiers (P2, F1, N2): the tier swap after the search.

The search places the lowest tier; ``retier`` makes the toolkit's belts, undergrounds and splitters
of a net the one tier the script named for it (``Effort.tier``, for a compile, a module or a net;
the lowest where none is named). The router picks no tier (card 0026). The player's pieces are
never changed (S3), nor a piece that stood before the route step and stands as it was (a kept
route's, a grown route's standing part: S2). The pieces placed new are of exactly the tier named,
slower than what stands or not (card 0033, the owner: "It should be easy for the agent to choose
either and be informed if one makes it short"); where the named tier differs from the tier the
net's standing pieces are, the route's row names both (``tier_differs``). A piece two nets share
(a lane pair's belt) is placed at the faster of their two tiers.
"""
from __future__ import annotations

from ..layout.record import Entity, owner_kind


#: the lowest belt tier: what a net is placed at where the script names none (P2)
LOWEST = "transport-belt"


def named(cat, eff) -> str:
    """The belt the effort names for a net (``Effort.tier``), or the lowest (P2, card 0026). A
    name that is no belt of the catalog is ``Misuse``."""
    name = (getattr(eff, "tier", "") or LOWEST)
    if not cat.has_entity(name) or not cat.belt_throughput(name):
        from ..report import Misuse
        raise Misuse(f"Effort.tier is {name!r}, which is no belt of the catalog (P2)",
                     advice="name a belt: transport-belt, fast-transport-belt, "
                            "express-transport-belt or turbo-transport-belt")
    return name


def named_rate(cat, eff) -> float:
    """Items/s one belt of the named tier carries (N2: the width is the ask over it)."""
    return cat.belt_throughput(named(cat, eff))


def underground_of(belt: str) -> str:
    """The underground of a belt's tier (``fast-transport-belt`` -> ``fast-underground-belt``)."""
    return belt[:-len("transport-belt")] + "underground-belt"


def _lane_cap_of(cat, name):
    """Items/s one lane of a belt piece of ``name`` carries (half its throughput)."""
    return cat.belt_throughput(name) / 2.0


def _family(name):
    """The belt of ``name``'s tier (``fast-underground-belt`` -> ``fast-transport-belt``), or
    None for a piece of no belt tier."""
    for kind in ("underground-belt", "splitter", "transport-belt"):
        if name.endswith(kind):
            return name[:-len(kind)] + "transport-belt"
    return None


def _floor(layout, cat, net, stood):
    """The fastest belt tier among ``net``'s own standing route pieces (the player's, or the
    toolkit's that stood before the step as they are now; a module's belts the net passes are
    not its route), or None: the tier the net stands at (P2)."""
    old = [_family(e.name) for e in layout.route_of(net)
           if owner_kind(e.owner) == "net" and (e.owned_by == "player" or stood(e))]
    old = [n for n in old if n is not None and cat.has_entity(n)]
    return max(old, key=cat.belt_throughput) if old else None


def _stood(layout, standing):
    def stood(e):
        if standing is None:
            return False
        s = standing.entities.get(e.key)
        return s is not None and s.name == e.name and standing.xy(s) == layout.xy(e) \
            and standing.dir(s) == layout.dir(e)
    return stood


def retier(layout, groups, options, cat, nets, design=None, standing=None):
    """The layout with the belts, undergrounds and splitters the toolkit placed for ``nets`` made
    the tier the script named for the net (P2, card 0026: ``Effort.tier``, the lowest where
    none is named; the router picks none; S3: the player's pieces are never changed). A piece two
    nets share (a lane pair's belt) is made the faster of their tiers. ``standing``: the layout
    before the route step; a toolkit piece standing in it as it is now keeps its tier. The new
    pieces are the named tier even where it is below the standing tier (card 0033)."""
    # TEST: P2 tests/test_router_p44_named_tier.py every new piece of a net is the named tier,
    #       whatever its ask; the lowest where none is named
    # TEST: P2 S2 tests/test_router_p40_tier_floor.py a seeded or kept piece keeps its tier and
    #       new pieces of its net are the named tier, below it or not (card 0033)
    want = {}
    stood = _stood(layout, standing)
    for g in groups:
        if g.name not in nets:
            continue
        pick = named(cat, options.effort.of(g.name, g.scope))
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


def tier_differs(layout, groups, options, cat, nets, standing=None) -> dict:
    """{net: (the named tier, the standing tier)} for each of ``nets`` with pieces placed new whose
    named tier differs from the tier its standing pieces already are (P2, card 0033): its new
    pieces are placed at the named tier, and its row names both."""
    stood = _stood(layout, standing)
    out = {}
    for g in groups:
        if g.name not in nets:
            continue
        if not any(e.owned_by != "player" and not stood(e) and _family(e.name)
                   for e in layout.route_of(g.name)):
            continue                                # nothing placed new: nothing to say
        pick = named(cat, options.effort.of(g.name, g.scope))
        floor = _floor(layout, cat, g.name, stood)
        if floor is not None and floor != pick:
            out[g.name] = (pick, floor)
    return out


def unchanged(before, after, net) -> bool:
    """Does ``net``'s toolkit route in ``after`` stand exactly as in ``before`` (the same pieces,
    names, cells and directions), with at least one piece?"""
    old = {e.key: e for e in before.route_of(net) if e.owned_by != "player"}
    new = {e.key: e for e in after.route_of(net) if e.owned_by != "player"}
    if not old or set(old) != set(new):
        return False
    return all(new[k].name == o.name and before.xy(o) == after.xy(new[k])
               and before.dir(o) == after.dir(new[k]) for k, o in old.items())


def stands_at(layout, cat, net):
    """The belt tier ``net`` stands at in ``layout``: the fastest belt tier among its route
    pieces, the player's and the toolkit's, or None (P2, card 0033: ``RouteRec.tier``,
    ``fk.api.standing_tier``)."""
    return _floor(layout, cat, net, lambda e: True)


def standing_tier(layout, cat, net):
    """The fastest belt tier among ``net``'s toolkit pieces in ``layout`` and one belt's items/s
    of it, or (None, 0): the tier a net stands at (``RouteRec.tier``, ``fk.api.standing_tier``:
    for a make script to read and name, card 0033)."""
    fams = [_family(e.name) for e in layout.route_of(net) if e.owned_by != "player"]
    fams = [f for f in fams if f is not None and cat.has_entity(f)]
    if not fams:
        return None, 0.0
    top = max(fams, key=cat.belt_throughput)
    return top, cat.belt_throughput(top)

