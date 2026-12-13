"""The lane graph of a layout, by the lane physics measured in the game (F1).

A node is one lane of one carrier (a pipe has no lanes); an edge says where that lane's items
go next. Every rule is a lookup of ``fk.physics.lanephys``: nothing here states a lane rule.
Rates of belts and inserters come from the game's data (F2, ``fk.facts.rates``).
"""
from __future__ import annotations

__all__ = ["LaneNode", "LaneEdge", "LaneGraph", "build", "contents", "reach"]


class LaneNode:
    # STUB: carrier key, lane, capacity (items/s), nets
    pass


class LaneEdge:
    # STUB: from, to, capacity, how (carry, side-load, drop, pick-up, mine)
    pass


class LaneGraph:
    # STUB
    pass


def build(carrier_graph, catalog) -> LaneGraph:
    """The lane graph of a carrier graph."""
    # STUB: the prototype's lanes.build
    # TEST: F1 each row of the lane table, as a small layout judged
    raise NotImplementedError


def contents(lane_graph) -> dict:
    """What each lane holds: the items of every net that can reach it (J1 leaks, V4 pictures)."""
    # STUB: lanes.contents
    raise NotImplementedError


def reach(lane_graph, start) -> set:
    """Every lane node items from ``start`` can come to."""
    # STUB: lanes.reach
    raise NotImplementedError
