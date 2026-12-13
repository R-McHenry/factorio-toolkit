"""What a machine needs and makes at nominal speed (A2, M20).

Nominal speed is the machine's full speed with its modules and beacons, times ``duty=`` where
the player wrote one. The machine is an entity of a Literal: its recipe, its modules and the
beacons that reach it are read from the design's layout and the game's data.
"""
from __future__ import annotations

__all__ = ["machine_rates", "beacon_effect", "port_rate"]


def beacon_effect(layout, entity, catalog):
    """The speed and productivity the layout's beacons give an entity (Q4, Q9)."""
    # STUB: the prototype's elaborate.beacon_bonus / beacon_effect, over layout entities
    raise NotImplementedError


def machine_rates(layout, entity, catalog, duty: float | None = None) -> dict:
    """{item: items per second}, negative for what the machine takes and positive for what it
    makes, at nominal speed (A2). A machine with no recipe gives {}."""
    # STUB: crafting speed x module and beacon effects x recipe amounts / recipe time x duty;
    # drills, furnaces, labs, boilers and pumps as the prototype's templates.machine does
    # TEST: A2 full speed with modules and beacons, times duty
    raise NotImplementedError


def port_rate(design, port, catalog) -> float | None:
    """A port's own figure where it stands on a machine (M20): the machine's rate of the port's
    items. None where it stands on no machine."""
    # STUB
    raise NotImplementedError
