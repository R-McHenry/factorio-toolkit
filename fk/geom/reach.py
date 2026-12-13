"""Reach and distance between things, worked out from cell, size and direction when needed (G6).

Nothing here is stored or passed on: each answer is computed from the two entity records and
the game's data (Q9). Distances are kept in doubled integers so no half appears (G1).
"""
from __future__ import annotations

from . import cells as C

__all__ = ["centre2", "dist2_sq", "within_wire", "box_gap", "squares_touch", "cells_in_area",
           "centre_in_area"]


def centre2(cell, size=(1, 1), d=C.N):
    """Twice an entity's centre, in integers."""
    return C.centre2(cell, size, d)


def dist2_sq(a2, b2) -> int:
    """The square of twice the straight-line distance between two doubled centres."""
    return (a2[0] - b2[0]) ** 2 + (a2[1] - b2[1]) ** 2


def within_wire(a2, b2, reach_a: float, reach_b: float) -> bool:
    """Do two poles (or connectors) join: is the Euclidean distance within the lesser of their
    wire reaches (Q6, Y9)?"""
    r = min(reach_a, reach_b)
    return dist2_sq(a2, b2) <= (2 * r) ** 2


def box_gap(a, b):
    """The gap between two boxes along x and along y, in cells (0 when they touch or overlap)."""
    gx = max(0, max(a[0], b[0]) - min(a[2], b[2]) - 1)
    gy = max(0, max(a[1], b[1]) - min(a[3], b[3]) - 1)
    return gx, gy


def squares_touch(a, b) -> bool:
    """Do two square areas touch or overlap: is the gap zero along x and along y (Q7)?"""
    return box_gap(a, b) == (0, 0)


def cells_in_area(footprint, area) -> bool:
    """Is one of an entity's cells in the area: the test for a pole's supply area and a beacon's
    effect area (Q4)?"""
    return not (footprint[2] < area[0] or footprint[0] > area[2]
                or footprint[3] < area[1] or footprint[1] > area[3])


def centre_in_area(centre2_, area2) -> bool:
    """Is an entity's centre in the area: the test for a roboport's logistic and construction
    areas (Q4)? Both in doubled integers."""
    return area2[0] <= centre2_[0] <= area2[2] and area2[1] <= centre2_[1] <= area2[3]

# TEST: G6 no record type in fk holds a reach, a distance or a centre
