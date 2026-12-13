"""The flat design the judge is handed (J7).

Every entity and every route piece of a layout, with each connection's port resolved to the
cells or the edge it stands on, in the layout's own system. Module boundaries change nothing the
judge finds: nets that meet at a port are one net here (``Net.joined``), and a port in the
middle of a joined net is a place on a belt, not an end.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["FlatConn", "FlatNet", "Flat", "flatten"]


@dataclass(frozen=True)
class FlatConn:
    """One connection, resolved: where it stands and what it is owed."""
    net: str
    port: str
    role: str
    items: tuple
    cells: tuple = ()               # a cell port's cells, or the machine's cells behind it
    edge: tuple | None = None       # ((x, y), side) for an edge port, named from the inside cell
    lane: str | None = None
    way: str | None = None
    figure: float = 0.0             # from the ask table (A3)
    intermittent: bool = False
    machine: str | None = None      # the entity key the port stands on
    fluid: bool = False


@dataclass(frozen=True)
class FlatNet:
    net: str                        # the joined net's path
    parts: tuple                    # the paths of the nets that were joined into it
    connections: tuple              # (FlatConn, ...): the outermost ones only
    reach: str | None
    total: float
    fluid: bool = False
    limited: bool = False


@dataclass(frozen=True)
class Flat:
    layout: object                  # fk.layout.Layout
    nets: tuple                     # (FlatNet, ...)
    unit: str = ""                  # when judging one unit alone: its path (A8)


def flatten(design, layout, table, unit: str | None = None) -> Flat:
    """A design, a layout and the ask table -> the flat design.

    With ``unit``, only the nets of that unit, with the unit's own ports as the outermost
    connections; each keeps the figure the ask table gives it, so the basis is the same alone
    and in place (A8).
    """
    # STUB: join nets at ports (Net.joined); resolve each connection (Design.resolved)
    # TEST: J7 judging the flat design of a module tree and of the same entities with no modules
    #       gives the same rows
    # TEST: A8 a unit judged alone and in place gets the same figures
    raise NotImplementedError
