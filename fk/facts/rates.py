"""fk.facts.rates: the figures SPEC F2/Q9 name, each read from the data (thin; one place to ask)."""
from __future__ import annotations

import math

from . import catalog as _catalog
from . import facts as _facts

__all__ = ["belt_lane_rate", "inserter_rate", "onto_busy_lane", "BUSY_LANE_P", "LOCK_SHARE", "lane_room_for",
           "from_moving_lane", "MOVING_LANE_C", "pump_rate", "wire_reach", "supply_area",
           "logistic_radius", "construction_radius", "beacon_effect_area", "ROTATION",
           "PUMPING_SPEED"]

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


#: Dropping onto a lane that already carries items: the inserter waits at the drop for a gap, so
#: what it delivers is a smooth minimum of its own rate ``r`` and the lane's free room ``f`` (its
#: capacity less what reaches the drop from upstream): ``(r**-p + f**-p) ** (-1/p)``. Measured in
#: the oracle (2.1.27), an inserter dropping across a basic belt onto a lane loaded upstream by
#: other inserters working at full pace (basic and fast, hands of research none and all), 72
#: cases: p = 4 gives an rms error of 12% (the plain minimum: 16%, every case read high). The
#: spread is the traffic's pattern, not noise: a fast inserter (hand 1) onto a lane at 4.2-4.3/s
#: delivers 1.71/s behind five basic inserters and 2.5/s behind a fast and two basic ones; a
#: lane filled by a loader in runs (items packed, then a gap) leaves less room than this rule
#: (fast inserter, hand 1, 3.75/s on the lane: 1.5/s). NOTES "An inserter dropping onto a busy
#: lane" holds the table.
#:
#: **Locked traffic** (``locked``): where every hand loading the lane upstream is of the dropper's
#: own kind and works at or near its full rate (``LOCK_SHARE`` of it), the hands' equal periods
#: lock the drops into the gaps and the drop takes the plain minimum of its rate and the room.
#: Measured (2.1.27, research none): a fast inserter behind two fast ones at 2.5/s delivers 2.5/s
#: onto a lane at 5.0 (the table's row; smelter-stack's third ore hand, 2.5/s at round 2), behind
#: two at 2.4/s 2.4/s (j16 f3), behind fast ones at 2.4 and 2.0/s 2.4/s (j16 h2); a basic one
#: behind 1-7 basic ones its full 0.856/s; research all, a fast one behind a fast one at 6.0/s
#: 1.489/s (room 1.5). Behind hands of its kind well below their rate (hourglass-uneven's p0
#: behind fast ones metered at 2.0, 1.6 and 1.2/s: 2.2/s) the traffic is irregular and the smooth
#: minimum holds. Not locked although the rule would say so: research all, a basic inserter (hand
#: 4) behind two basic ones at 2.8/s delivers 1.4/s against a room of 1.9 (the smooth minimum
#: 1.81). A fit the owner has not reviewed: this function is its one place.
BUSY_LANE_P = 4.0
#: the least share of its own rate an upstream hand of the dropper's kind must work at for the
#: lane's traffic to count as locked (``onto_busy_lane``): 2.0 of 2.5/s was (j16 h2), 1.6 was not
LOCK_SHARE = 0.75


def onto_busy_lane(rate, lane_cap, load, locked=False):
    """Items/s an inserter of ``rate`` items/s (its rate onto an empty lane) delivers onto a lane
    of ``lane_cap`` items/s that already carries ``load`` items/s past its drop (F1, measured):
    the smooth minimum of its rate and the room left, 0 where none is left; the plain minimum
    where the traffic is ``locked`` (every hand upstream on the lane of the dropper's kind and
    at ``LOCK_SHARE`` of its rate or more)."""
    # TEST: F1 C5 a fast inserter (hand 1) onto a basic belt's lane carrying 4.8/s delivers 2.2/s;
    #       onto an empty lane its full rate; behind two fast ones at full pace the room
    if rate is None:
        return None
    free = float(lane_cap) - float(load)
    if free <= 1e-9 or rate <= 0:
        return 0.0
    if load <= 1e-9:
        return float(rate)
    if locked:
        return min(float(rate), free)
    p = BUSY_LANE_P
    return (float(rate) ** -p + free ** -p) ** (-1.0 / p)


def lane_room_for(rate, load, locked=False):
    """The lane capacity a drop of ``rate`` items/s onto a lane already carrying ``load`` needs
    to deliver all but 1% of its rate (``onto_busy_lane`` solved for the capacity; F1, P2): the
    router's reading of the same rule."""
    # TEST: F1 P2 three fast hands at full pace onto one lane need 7.5/s; unlocked, more
    if rate is None or rate <= 0:
        return float(load)
    if load <= 1e-9 or locked:
        return float(load) + float(rate)
    p, want = BUSY_LANE_P, 0.99 * float(rate)
    # want**-p = rate**-p + free**-p
    free = (want ** -p - float(rate) ** -p) ** (-1.0 / p)
    return float(load) + free


#: Picking from a moving lane, one whose items pass on (a consumer that is not the last on its
#: belt, in a net its route cannot carry whole, so nothing backs up): the hand waits for an item
#: to come by, so it takes ``R * l / (l + c)`` of the ``l`` items/s that pass it, ``R`` its rate
#: from a belt. Measured (2.1.27, research none; NOTES "judge pass 16"): 14 small hourglasses fed
#: short (one belt, fast-inserter drivers metered, chest consumers capped at their asks: long
#: hands asked 0.6, 0.8 and 1.15/s, fast ones 2.0 and 2.2/s), 54 consumer figures: the mean
#: error 0.033/s, the largest 0.15/s (first come first served, each consumer taking what passes
#: up to its ask: 0.055/s and 0.30/s). Long hands asked 1.15/s take 1.0-1.15/s where 1.2-4.4/s
#: pass and 0.8-0.9/s where 0.9-1.1/s pass (the traffic's pattern locks them to whole periods: the
#: spread is not noise); a hand asked well below its rate takes its ask. c = 0.52/s puts
#: hourglass-uneven's c5, c6, c7 within 3-4% of the game's 1.15, 1.0, 1.1/s (0.45: the small
#: designs a little closer, c6 and c7 7% off). The last consumer of the belt (at its end, where
#: the items stop) takes what reaches it. A fit the owner has not reviewed.
MOVING_LANE_C = 0.52


def from_moving_lane(rate, passing):
    """Items/s a hand of ``rate`` (its rate from a belt) takes from a lane on which ``passing``
    items/s come by and pass on (F1, C5, measured): ``rate * passing / (passing + c)``, never
    more than passes."""
    # TEST: F1 C5 a long hand (1.3/s) with 2.1/s passing takes 1.0/s, as hourglass-uneven's c6
    if rate is None:
        return None
    if passing <= 1e-9:
        return 0.0
    return min(float(passing), float(rate) * float(passing) / (float(passing) + MOVING_LANE_C))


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
