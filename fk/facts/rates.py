"""fk.facts.rates: the figures SPEC F2/Q9 name, each read from the data (thin; one place to ask)."""
from __future__ import annotations

import math

from . import catalog as _catalog
from . import facts as _facts

__all__ = ["belt_lane_rate", "inserter_rate", "onto_busy_lane", "lane_room_for", "pump_rate", "wire_reach", "supply_area",
           "logistic_radius", "construction_radius", "beacon_effect_area", "ROTATION",
           "PUMPING_SPEED", "power_output", "power_draw", "POWER_OUTPUT_W", "SOLAR_DAY_SHARE"]

#: Turns per tick (2.0.77), for a catalog row without ``rotation_speed``.
ROTATION = {"burner-inserter": 0.013, "inserter": 0.014, "long-handed-inserter": 0.02,
            "fast-inserter": 0.04, "bulk-inserter": 0.04, "stack-inserter": 0.04}
_OWN_HAND = {"stack-inserter": 4}
_BULK = frozenset({"bulk-inserter", "stack-inserter"})
#: Dropping onto a moving belt: each item past the first two waits a quarter tile of belt travel.
_ITEM_TILES = 0.25
_SLOWEST_BELT = "transport-belt"
_SLOWEST_SPEED = 0.03125

_DEFAULT = None


def _cat(cat):
    global _DEFAULT
    if cat is not None:
        return cat
    if _DEFAULT is None:
        _DEFAULT = _catalog.Catalog.load()
    return _DEFAULT


def belt_lane_rate(name, cat=None):
    """Items/s one lane of a belt, underground or splitter of ``name`` carries."""
    return float(_cat(cat).entity(name)["belt_speed"]) * 60 * 4


def _belt_speed(cat, onto_belt):
    name = onto_belt if isinstance(onto_belt, str) else _SLOWEST_BELT
    if cat.has_entity(name) and cat.entity(name).get("belt_speed"):
        return float(cat.entity(name)["belt_speed"])
    return _SLOWEST_SPEED


#: Picking from a moving belt: the hand meets the items this share of a turn early, measured in
#: the oracle (2.1.27, hand 1): basic inserter belt to chest 0.917/s and belt to assembler
#: 0.933/s against 0.857 chest to chest; fast inserter belt to chest 2.717/s against 2.5.
_BELT_PICKUP_TURN = 0.075


def inserter_rate(name, hand=None, bulk_hand=None, onto_belt=False, cat=None, turn=0.5,
                  from_belt=False):
    """Items/s an inserter moves: one hand per swing. ``onto_belt``: the drop is onto a moving
    belt, of this name (True: the slowest belt). ``hand``: non-bulk hand size (1 + the force's
    inserter bonus), ``bulk_hand``: the bulk one, both by default the stated force's (``fk.force.hands``: none stated is an error); a stack inserter adds its own 4. ``turn``: the
    share of a full turn from pickup to drop. ``from_belt``: it picks from a moving belt.
    None for an inserter of unknown rotation speed."""
    if hand is None or bulk_hand is None:                      # the force's hands (F2, C5)
        from .. import force as _force
        h, b = _force.hands()
        hand = h if hand is None else hand
        bulk_hand = b if bulk_hand is None else bulk_hand
    cat = _cat(cat)
    row = cat.entity(name) if cat.has_entity(name) else {}
    rot = row.get("rotation_speed", ROTATION.get(name))
    if rot is None:
        return None
    bulk = bool(row.get("bulk", name in _BULK))
    own = int(row.get("stack_size_bonus", _OWN_HAND.get(name, 0)) or 0)
    n = (bulk_hand if bulk else hand) + own
    swing = max(2, 2 * math.floor(turn / rot + 1e-9))
    if from_belt:
        # TEST: F2 C5 a basic inserter from a moving belt moves 0.93/s, a fast one 2.7/s
        swing = max(2.0, swing - _BELT_PICKUP_TURN / rot)
    if onto_belt:
        swing += max(0, n - 2) * _ITEM_TILES / _belt_speed(cat, onto_belt)
    return 60.0 / swing * n


def onto_busy_lane(rate, lane_cap, load):
    """Items/s an inserter of ``rate`` items/s (its rate onto an empty lane) can deliver onto a
    lane of ``lane_cap`` items/s that already carries ``load`` items/s past its drop (F1): at most
    the lesser of its own rate and the room left on the lane, 0 where none is left. A bound that
    follows from the belt alone (the owner, 2026-12-13: "I don't think the judge should use
    statistical estimate"); how far below it a drop falls in a game depends on the traffic's
    pattern, which the judge does not estimate. The measured cases are data in
    ``tools/measurements/lanes`` and nothing reads them."""
    # TEST: F1 C5 tests/test_judge_busy_lane.py: the plain minimum of the rate and the room
    if rate is None:
        return None
    free = float(lane_cap) - float(load)
    if free <= 1e-9 or rate <= 0:
        return 0.0
    return min(float(rate), free)


def lane_room_for(rate, load):
    """The lane capacity a drop of ``rate`` items/s onto a lane already carrying ``load`` needs
    to deliver its whole rate by the bound of ``onto_busy_lane`` (F1, P2): the load and the rate,
    the router's reading of the same bound."""
    # TEST: F1 P2 three hands of 2.5/s onto one lane need 7.5/s
    if rate is None or rate <= 0:
        return float(load)
    return float(load) + float(rate)


#: ``pumping_speed`` (fluid per tick) of the pumps, read from the game's prototypes (2.1.27, the
#: oracle's game: ``prototypes.entity[name].pumping_speed``). The measured data files carry none.
PUMPING_SPEED = {"offshore-pump": 20.0, "pump": 20.0}


def pump_rate(name, cat=None):
    """Fluid per second a pump of ``name`` moves (F2): its ``pumping_speed`` per tick, from the
    catalog row when the catalog carries it, else the game's own table ``PUMPING_SPEED``. An
    offshore pump gives 1200/s of its fluid, and so does a pump. A name that is no pump raises
    ``NotImplementedError``, which the ask table reads as no rate of its own."""
    row = _cat(cat).entity(name) if _cat(cat).has_entity(name) else {}
    speed = row.get("pumping_speed", PUMPING_SPEED.get(name))
    if speed is None:
        raise NotImplementedError(f"{name} has no pumping speed")
    return float(speed) * 60.0


#: W a source of power makes at most where its catalog row carries no ``output_w``, read from the
#: game's prototypes (2.1.28: ``prototypes.entity[name].get_max_energy_production()`` a tick,
#: times 60). A solar panel's is its output at noon (a panel measured at noon made 60000 W); an
#: energy interface's is what it makes when nothing sets its ``power_production``.
POWER_OUTPUT_W = {"solar-panel": 60000.0, "fusion-generator": 50000000.0,
                  "electric-energy-interface": 500e9}
#: The share of its noon output a solar panel makes over one whole day of nauvis: all of it from
#: dawn to dusk, none from evening to morning, a straight ramp between (the surface's dusk 0.25,
#: evening 0.45, morning 0.55, dawn 0.75; a panel measured over 25000 of a day's 25200 ticks
#: made 41856 W, the 200 ticks left being full day: 42 kW over the day).
SOLAR_DAY_SHARE = 0.7


def power_output(name, cat=None):
    """W a source of power of ``name`` makes at most at normal quality (F2): its catalog row's
    ``output_w``, else the game's own table ``POWER_OUTPUT_W``; None where neither holds a figure
    (a lightning rod). A solar panel's is its output at noon."""
    c = _cat(cat)
    row = (c.entity(name).get("energy") or {}) if c.has_entity(name) else {}
    w = row.get("output_w") or POWER_OUTPUT_W.get(name)
    return None if w is None else float(w)


def power_draw(name, cat=None):
    """(W an electric consumer of ``name`` uses at full work, W it draws besides whether it works
    or not) from its catalog row (F2): ``usage_w`` and ``drain_w``. An entity whose drain is its
    whole use (a beacon, a roboport standing idle) draws that one figure: (use, 0). An
    assembling-machine-1 gives (75000, 2500); a beacon (480000, 0), which is what one measured
    on a network drew."""
    c = _cat(cat)
    row = (c.entity(name).get("energy") or {}) if c.has_entity(name) else {}
    use, drain = float(row.get("usage_w") or 0.0), float(row.get("drain_w") or 0.0)
    return (use, drain) if drain < use else (max(use, drain), 0.0)


def wire_reach(name=None, cat=None):
    """How far a wire reaches from entity ``name`` (a pole's max_wire_distance, else the
    entity's circuit wire_reach); with no name, the game's usual circuit reach."""
    if name is None:
        return _facts.wire_reach()
    row = _cat(cat).entity(name)
    if row.get("max_wire_distance") is not None:
        return float(row["max_wire_distance"])
    return float(((row.get("circuit") or {}).get("wire_reach")) or _facts.wire_reach())


def supply_area(name, cat=None):
    """The supply area distance of an electric pole (tiles from its centre)."""
    return float(_cat(cat).pole_supply(name))


def logistic_radius(roboport="roboport", cat=None):
    return float(_cat(cat).entity(roboport).get("logistic_radius") or 0)


def construction_radius(roboport="roboport", cat=None):
    return float(_cat(cat).entity(roboport).get("construction_radius") or 0)


def beacon_effect_area(name="beacon", cat=None):
    """Tiles a beacon's effect reaches beyond its own box (supply_area_distance)."""
    row = _cat(cat).entity(name)
    d = row.get("supply_area_distance")
    return float(d if d is not None else _facts.entity(name)["supply_area_distance"])
