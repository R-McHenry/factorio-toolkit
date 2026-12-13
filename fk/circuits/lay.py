"""Laying wires: a build step (Y9, Y10, Q9).

It turns each written wire into wire segments between its connectors, each within the reach the
game's data gives, and carries a wire that is too long along poles. It reports each wire it
could not lay and lays nothing in its place.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["Wired", "lay_wires"]


@dataclass(frozen=True)
class Wired(Result):
    layout: object = None           # the input layout with WireRec rows, and any poles laid (=wire/...)
    laid: tuple = ()                # wire net paths laid
    failed: tuple = ()              # wire net paths not laid (Y10)


def lay_wires(design, layout, *, pole="small-electric-pole", keep_off=frozenset(),
              catalog=None) -> Wired:
    """Lay every wire of the design onto a layout."""
    # STUB: for each WireNet a spanning tree over its connectors by distance, each segment
    # within reach (geom.reach.within_wire); a gap is bridged with poles on free spots; poles
    # laid for a wire carry no copper to other poles (Y13)
    # TEST: Y9 every segment is within the game's reach
    # TEST: Y10 a wire that cannot be laid is reported and no part of it is laid
    raise NotImplementedError
