"""Power ports and power net ids (M19, M26, M31).

Every module has one power port, which need not be written; a switch module has two written
power ports, each a copper connector on a named entity (M19). A power net is written only to
reach a switch's port; every other power port is in its parent's power net. The build gives each
power port a net id, and two things are electrically apart exactly when their ids differ (M26).
The power cover takes the ids as input (M31, Q6).
"""
from __future__ import annotations

__all__ = ["assign", "id_of_entity", "ids_of_layout"]


def assign(instances, ports, power_lines):
    """(PowerNet values, {power port path: net id}, findings). Ids are stable: the top level's
    net is 0, and each written power net takes the next id in the order of its path."""
    # STUB: union every unwritten power port with its parent's; a `power` line starts a new net
    # at its target and joins the switch port to it
    # TEST: M26 two things are electrically apart exactly when their ids differ
    # TEST: M19 a module with no written power port has one
    raise NotImplementedError


def ids_of_layout(design, layout) -> dict:
    """{entity key: power net id} for every entity of a layout that belongs to an instance: what
    the power cover takes as input (M31)."""
    from ..layout.record import owner_kind
    return {k: id_of_entity(design, k) for k, e in layout.entities.items()
            if owner_kind(e.owner) == "instance"}


def id_of_entity(design, key: str) -> int:
    """The power net id of an entity of the layout: its instance's power port's id."""
    # STUB: owner path of the key -> the instance -> its power port -> design.power
    raise NotImplementedError
