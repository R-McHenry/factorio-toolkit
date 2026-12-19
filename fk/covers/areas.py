"""Areas and reaches of covers, from the game's data, worked out when needed (Q4, Q9, G6, F2).

An entity is in a pole's supply area or a beacon's effect area when one of its cells is, and in
a roboport's logistic or construction area when its centre is (the game's tests, Q4).

Every figure comes from ``fk.facts.rates``; every distance is kept in doubled integers, so no
half appears (G1). Two forms are given for each area: ``*_at`` takes a name and an origin cell
(for a spot a tool is still choosing), and the layout forms take an entity of a layout.
"""
from __future__ import annotations

import functools
import math
import re

from ..facts import rates as _rates
from ..geom import cells as C
from ..geom import reach as R

__all__ = ["supply_box", "effect_box", "logistic_box2", "construction_box2", "in_supply",
           "in_effect", "in_logistic", "in_construction", "poles_join", "roboports_join",
           "runs_on_electricity", "feeds_electricity", "makes_power", "on_the_grid", "is_logistic", "entity_box", "entity_centre2", "centre2_at",
           "box_at", "supply_box_at", "effect_box_at", "square2_at", "box2_cells", "natkey",
           "is_pole", "is_roboport", "is_beacon", "pole_reach", "kind_of", "touch2"]


@functools.lru_cache(maxsize=None)
def natkey(text):
    """A key that orders ``p2`` before ``p10``."""
    return tuple((0, int(t), "") if t.isdigit() else (1, 0, t)
                 for t in re.split(r"(\d+)", text) if t != "")


# -- an entity's place --------------------------------------------------------------------------

def _size(catalog, name):
    return catalog.size(name) if catalog.has_entity(name) else (1, 1)


def box_at(catalog, name, cell, d=0):
    """The cells an entity of ``name`` occupies at origin ``cell``: first and last cell."""
    if not catalog.has_entity(name):
        return (cell[0], cell[1], cell[0], cell[1])
    return catalog.box(name, cell, d)


def centre2_at(catalog, name, cell, d=0):
    """Twice the centre of an entity of ``name`` at origin ``cell`` facing ``d``."""
    size = _size(catalog, name)
    return R.centre2(cell, size, (d or 0) if size != (1, 1) else C.N)


def entity_box(layout, e, catalog):
    return box_at(catalog, e.name, layout.xy(e), layout.dir(e))


def entity_centre2(layout, e, catalog):
    return centre2_at(catalog, e.name, layout.xy(e), layout.dir(e))


def kind_of(catalog, name) -> str:
    return catalog.kind(name) if catalog.has_entity(name) else ""


def is_pole(catalog, name) -> bool:
    return kind_of(catalog, name) == "electric-pole"


def is_roboport(catalog, name) -> bool:
    return kind_of(catalog, name) == "roboport"


def is_beacon(catalog, name) -> bool:
    return kind_of(catalog, name) == "beacon"


# -- areas from a name and an origin ------------------------------------------------------------

def box2_cells(box2):
    """The cells a doubled box overlaps with positive area: a cell is the doubled interval
    [2x, 2x+2]."""
    return (math.floor(box2[0] / 2), math.floor(box2[1] / 2),
            math.ceil(box2[2] / 2) - 1, math.ceil(box2[3] / 2) - 1)


def square2_at(c2, radius):
    """The doubled square of ``radius`` tiles round a doubled centre."""
    r2 = int(round(2 * radius))
    return (c2[0] - r2, c2[1] - r2, c2[0] + r2, c2[1] + r2)


def supply_box_at(catalog, name, cell, d=0):
    """The cells a pole of ``name`` at ``cell`` supplies: a square of the supply distance round
    its centre (Q9)."""
    s = _rates.supply_area(name, catalog)
    return box2_cells(square2_at(centre2_at(catalog, name, cell, d), s))


def effect_box_at(catalog, name, cell, d=0):
    """The cells a beacon at ``cell`` affects: its box and the effect distance beyond it."""
    s = _rates.beacon_effect_area(name, catalog)
    b = box_at(catalog, name, cell, d)
    r2 = int(round(2 * s))
    return box2_cells((2 * b[0] - r2, 2 * b[1] - r2, 2 * b[2] + 2 + r2, 2 * b[3] + 2 + r2))


def pole_reach(catalog, name) -> float:
    return _rates.wire_reach(name, catalog)


# -- areas of an entity of a layout -------------------------------------------------------------

def supply_box(layout, pole, catalog):
    """The box of cells a pole supplies."""
    return supply_box_at(catalog, pole.name, layout.xy(pole), layout.dir(pole))


def effect_box(layout, beacon, catalog):
    """The box of cells a beacon's effect reaches."""
    return effect_box_at(catalog, beacon.name, layout.xy(beacon), layout.dir(beacon))


def logistic_box2(layout, roboport, catalog):
    """A roboport's logistic area, a square, in doubled integers."""
    return square2_at(entity_centre2(layout, roboport, catalog),
                      _rates.logistic_radius(roboport.name, catalog))


def construction_box2(layout, roboport, catalog):
    return square2_at(entity_centre2(layout, roboport, catalog),
                      _rates.construction_radius(roboport.name, catalog))


def in_supply(layout, entity, pole, catalog) -> bool:
    return R.cells_in_area(entity_box(layout, entity, catalog), supply_box(layout, pole, catalog))


def in_effect(layout, entity, beacon, catalog) -> bool:
    return R.cells_in_area(entity_box(layout, entity, catalog),
                           effect_box(layout, beacon, catalog))


def in_logistic(layout, entity, roboport, catalog) -> bool:
    return R.centre_in_area(entity_centre2(layout, entity, catalog),
                            logistic_box2(layout, roboport, catalog))


def in_construction(layout, entity, roboport, catalog) -> bool:
    return R.centre_in_area(entity_centre2(layout, entity, catalog),
                            construction_box2(layout, roboport, catalog))


def poles_join(layout, a, b, catalog) -> bool:
    """Two poles join when the Euclidean distance between their positions is within the lesser
    of their wire reaches (Q6)."""
    return R.within_wire(entity_centre2(layout, a, catalog), entity_centre2(layout, b, catalog),
                         pole_reach(catalog, a.name), pole_reach(catalog, b.name))


def touch2(a2, ra, b2, rb) -> bool:
    """Two logistic squares (doubled centres, radii) touch or overlap: the gap is zero along x
    and along y (Q7). Equal to ``reach.squares_touch`` of their cells."""
    return (abs(a2[0] - b2[0]) <= 2 * (ra + rb)) and (abs(a2[1] - b2[1]) <= 2 * (ra + rb))


def roboports_join(layout, a, b, catalog) -> bool:
    """Two roboports join when their logistic areas touch or overlap (Q7)."""
    ba = box2_cells(logistic_box2(layout, a, catalog))
    bb = box2_cells(logistic_box2(layout, b, catalog))
    return R.squares_touch(ba, bb)


def runs_on_electricity(entity, catalog) -> bool:
    """The entity draws power from the grid: an electric consumer by the game's data."""
    name = entity if isinstance(entity, str) else entity.name
    if not catalog.has_entity(name):
        return False
    try:
        return bool(catalog.is_electric(name))
    except (KeyError, ValueError):
        return False


_CONSUMER_PRIORITIES = ("primary-input", "secondary-input", "lamp")


def feeds_electricity(entity, catalog) -> bool:
    """The entity is a source or a store of the grid (Q4, decided: NOTES "Power sources"): a
    generator, a steam turbine, a solar panel, an accumulator, an energy interface, a lightning
    attractor (an electric energy source that is not a consumer), or a burner generator (it
    burns fuel and puts out electricity)."""
    name = entity if isinstance(entity, str) else entity.name
    if not catalog.has_entity(name):
        return False
    try:
        en = catalog.entity(name).get("energy") or {}
    except (KeyError, ValueError):
        return False
    if en.get("source") == "electric":
        return en.get("priority") not in _CONSUMER_PRIORITIES and not runs_on_electricity(
            name, catalog)
    return bool(en.get("output_w")) and kind_of(catalog, name) == "burner-generator"


def makes_power(entity, catalog) -> bool:
    """The entity is a source of power (Q14): it feeds the grid and is no accumulator, which
    only gives back what the grid gave it."""
    name = entity if isinstance(entity, str) else entity.name
    return feeds_electricity(name, catalog) and kind_of(catalog, name) != "accumulator"


def on_the_grid(entity, catalog) -> bool:
    """The entity is part of an electric network when a pole supplies it: it draws power from
    the grid or feeds it (Q4). Poles and switches are the network itself, not on it."""
    return runs_on_electricity(entity, catalog) or feeds_electricity(entity, catalog)


_LOGISTIC_ATTRS = ("logistic", "logistic_condition", "connect_to_logistic_network")


def is_logistic(entity, catalog) -> bool:
    """A logistic chest or a logistic gate (Q4), or an entity whose condition reads the logistic
    network (Y12)."""
    if kind_of(catalog, entity.name) == "logistic-container":
        return True
    return any(entity.attr(a) not in (None, "", "0", "false", "False") for a in _LOGISTIC_ATTRS)

# TEST: Q4 the cell test for poles and beacons, the centre test for roboports
# TEST: Q9 every area and reach equals the game's data
