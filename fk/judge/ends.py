"""Every end, found and reported (E1).

An end is a cell that at least one inserter takes from into a machine, and that nothing else
leaves except inserters dropping into a sink. What feeds the cell does not matter: a belt, an
underground exit, or an inserter.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["EndRow", "Ends", "find_ends"]


@dataclass(frozen=True)
class EndRow:
    cell: tuple                     # (x, y) in the layout's system
    net: str
    carrier: str                    # the key of the piece on the cell
    takers: tuple                   # the keys of the inserters that take from it
    machines: tuple                 # the keys of the machines they feed


@dataclass(frozen=True)
class Ends(Result):
    rows: tuple = ()


def find_ends(carrier_graph, flat) -> Ends:
    """Every end of a layout."""
    # STUB: the prototype's connect.endpoints / steps.ends
    # TEST: E1 a belt end, an underground exit and an inserter-fed cell are each found
    raise NotImplementedError
