"""Areas and reaches of covers, from the game's data, worked out when needed (Q4, Q9, G6, F2).

An entity is in a pole's supply area or a beacon's effect area when one of its cells is, and in
a roboport's logistic or construction area when its centre is (the game's tests, Q4).
"""
from __future__ import annotations

__all__ = ["supply_box", "effect_box", "logistic_box2", "construction_box2", "in_supply",
           "in_effect", "in_logistic", "in_construction", "poles_join", "roboports_join",
           "runs_on_electricity", "is_logistic"]


def supply_box(layout, pole, catalog):
    """The box of cells a pole supplies."""
    # STUB: fk.facts.rates.supply_area about the pole's centre
    raise NotImplementedError


def effect_box(layout, beacon, catalog):
    # STUB
    raise NotImplementedError


def logistic_box2(layout, roboport, catalog):
    """A roboport's logistic area, a square, in doubled integers."""
    # STUB
    raise NotImplementedError


def construction_box2(layout, roboport, catalog):
    # STUB
    raise NotImplementedError


def in_supply(layout, entity, pole, catalog) -> bool:
    # STUB: geom.reach.cells_in_area
    raise NotImplementedError


def in_effect(layout, entity, beacon, catalog) -> bool:
    # STUB
    raise NotImplementedError


def in_logistic(layout, entity, roboport, catalog) -> bool:
    # STUB: geom.reach.centre_in_area
    raise NotImplementedError


def in_construction(layout, entity, roboport, catalog) -> bool:
    # STUB
    raise NotImplementedError


def poles_join(layout, a, b, catalog) -> bool:
    """Two poles join when the Euclidean distance between their positions is within the lesser
    of their wire reaches (Q6)."""
    # STUB: geom.reach.within_wire
    raise NotImplementedError


def roboports_join(layout, a, b, catalog) -> bool:
    """Two roboports join when their logistic areas touch or overlap (Q7)."""
    # STUB: geom.reach.squares_touch
    raise NotImplementedError


def runs_on_electricity(entity, catalog) -> bool:
    # STUB: facts.electric_consumer
    raise NotImplementedError


def is_logistic(entity, catalog) -> bool:
    """A logistic chest or a logistic gate (Q4), or an entity whose condition reads the logistic
    network (Y12)."""
    # STUB
    raise NotImplementedError

# TEST: Q4 the cell test for poles and beacons, the centre test for roboports
# TEST: Q9 every area and reach equals the game's data
