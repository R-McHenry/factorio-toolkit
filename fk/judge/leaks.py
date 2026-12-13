"""Nothing leaks (J1, F1).

Two things are a leak: an item of one net reaching another net's connection, and a lane
carrying items the player did not put together. An inserter taking from a belt with two nets
merges them unless it is filtered or its target takes only one net's items (F1). A net marked
``limited`` says the source limits what each maker puts on it (M24).
"""
from __future__ import annotations

__all__ = ["leaks"]


def leaks(lane_graph, flat) -> dict:
    """{net: (text, ...)}: every leak, by the net whose items go astray."""
    # STUB: the prototype's lanes.foreign_connections and connect's SPILL test
    # TEST: J1 an unfiltered inserter on a two-net belt is a leak; a filtered one is not
    raise NotImplementedError
