"""What stands: owners, seeds, hold and unroute, and what becomes of each standing route
(S1-S7, H2, H4, U1).

The committed layout, with the routes that stand in it, is an input of the route step (U1, S2).
Before the router searches, this module sorts every net into one of:

- **skip**: the script left it alone (S6);
- **discard**: ``unroute`` was said; its toolkit pieces are removed, the player's stay (S3, S4);
- **held**: ``hold``; the whole route is the player's and is completed only when it does not
  connect (S5);
- **keep**: the toolkit's route, judged against the net as it is now, still satisfies it (S2);
- **grow**: it no longer satisfies the net, or the net gained a connection (N6): the route is
  completed around what stands, or laid again when that fails (S2);
- **seeded**: the player's pieces stand and the toolkit completes the route around them (S4);
- **fresh**: nothing stands.

The toolkit never moves, changes or removes a player's piece (S3). A patched piece is seeded
(S7). A seeded piece on a shared belt is fixed for both nets (H4). A change to a host sends its
riders through this sort again (H2).
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Plan", "plan", "standing_layout", "apply_seeds", "discard", "hold_route", "unhold_route", "seed_pieces",
           "SKIP", "DISCARD", "HELD", "KEEP", "GROW", "SEEDED", "FRESH"]

SKIP, DISCARD, HELD, KEEP, GROW, SEEDED, FRESH = ("skip", "discard", "held", "keep", "grow",
                                                  "seeded", "fresh")


@dataclass(frozen=True)
class Plan:
    """What the router is to do with each net, and the layout it starts from."""
    layout: object                  # the standing layout with seeds laid and discards removed
    nets: tuple                     # ((net path, one of the words above, reason), ...)


def standing_layout(design, committed=None):
    """The layout a route step starts from (S2, U1): the design's own entities as they are now,
    with the routes that stand in the committed layout (a ``Layout``, a ``.fkp`` path, or None
    for nothing standing). A route piece of a net the design no longer has is left out; a
    player's entity is taken from the design, never from the committed file (S3)."""
    # STUB: design.layout + the ~net entities (and their host attrs) of the committed layout
    # whose net is in design.nets
    raise NotImplementedError


def apply_seeds(layout, design):
    """The layout with every seed of the design standing as the player's piece (S4)."""
    # STUB: an Entity ~net/seedN own=player for each design.seeds row; a seed that collides with
    # an entity is a finding (J3: a seed in the way is design-bound)
    raise NotImplementedError


def discard(layout, net: str):
    """The layout without the toolkit's pieces of a net (S4 unroute). The player's stay (S3)."""
    return layout.with_entities(remove=[e.key for e in layout.route_of(net)
                                        if e.owned_by != "player"])


def hold_route(layout, net: str):
    """The layout with a net's whole current route marked the player's (S5)."""
    return layout.with_entities(add=[e.with_attrs(own="player") for e in layout.route_of(net)])


def unhold_route(layout, net: str):
    """The layout with a net's route given back to the toolkit (S5). Seeds stay the player's."""
    return layout.with_entities(add=[e.with_attrs(own=None) for e in layout.route_of(net)
                                     if not e.attr("seed")])


def seed_pieces(layout, keys):
    """The layout with the pieces ``keys`` names made seeds (S7: patching a piece the toolkit
    laid seeds that piece)."""
    return layout.with_entities(add=[layout.entities[k].with_attrs(own="player", seed="1")
                                     for k in keys])


def plan(design, layout, table, options, judge_net) -> Plan:
    """Sort every net of the design (see the module docstring). ``judge_net`` is the judge's
    call for one net: a standing route is kept only when the judge says it connects, leaks
    nothing and meets the net's current asks (S2)."""
    # STUB
    # TEST: S2 a route that no longer satisfies its net is grown or laid again
    # TEST: S3 no call of the toolkit moves, changes or removes an entity with own=player
    # TEST: S5 a held route is completed only when it does not connect
    # TEST: S6 a skipped net's pieces are the same before and after
    # TEST: S7 a patched toolkit piece is a seed on the next build
    # TEST: H2 a change to a host sends its riders to be judged again
    # TEST: H4 a seeded piece on a shared belt is fixed for both nets
    # TEST: U1 the plan depends on the standing layout only through its content
    raise NotImplementedError
