"""Whole-layout operations: paste, turn, select (G17, G18, G26, B4)."""
from __future__ import annotations

__all__ = ["paste", "turned", "select", "merge"]


def paste(into, layout, x: int, y: int, rot: int = 0, prefix: str = ""):
    """``layout`` pasted into ``into`` at ``@(x, y, rot r)`` (G17): the design's cell (0, 0) on
    cell (x, y), the design turned about it. Each entity record's cell turns and its direction
    adds (G18)."""
    # STUB: a child node of into.node at (x, y, rot); every piece .in_(into.node)
    raise NotImplementedError


def turned(layout, rot: int):
    """A layout turned ``rot`` quarter turns about its origin (G26)."""
    # STUB
    # TEST: G26 turned(build(d), r) == build(d at rot r) for r in 1, 2, 3
    raise NotImplementedError


def select(layout, design, paths, *, covers=(), nets=None):
    """The layout holding only the instances a script names by path (B4, M3, K15): their
    entities, the routes of the nets whose every connection is inside them (or the nets named),
    and the covers named."""
    # STUB
    # TEST: B4 a script writes any number of layouts from one routed design
    raise NotImplementedError


def merge(base, other):
    """``other``'s rows added to ``base`` (Q2: a cover added to a factory's layout)."""
    # STUB
    raise NotImplementedError
