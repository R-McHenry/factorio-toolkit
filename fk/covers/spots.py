"""Where a cover tool may place an entity (Z5, S3, Q3).

A spot is free when no entity of the layout or of the cover so far stands on its cells and none
of its cells is one to stay off. Ties between equal spots are broken by distance from the
targets' centroid first, which turns with the design, and then in the layout's own system (G26).

Besides ``Spots`` this module holds the two small tools every cover shares: ``BoxIndex``, which
finds the boxes near an area, and ``lazy_greedy``, which places entities one at a time, each the
free spot of the most gain.
"""
from __future__ import annotations

import heapq

from ..geom import cells as C

__all__ = ["Spots", "BoxIndex", "centroid2", "rank", "lazy_greedy", "window"]


_OFFSETS = {}                 # (size, direction) -> the offsets of its cells from the origin


class Spots:
    """The free cells of a layout for one cover call.

    ``keep_off``: cells nothing is placed on (Z5). ``within``: a box (first and last cell) nothing
    is placed outside of, or None.
    """

    def __init__(self, layout, catalog, keep_off=frozenset(), within=None):
        taken = set()
        for e in layout.entities.values():
            try:
                taken |= layout.cells(catalog, e)
            except (KeyError, ValueError):
                taken.add(tuple(layout.xy(e)))
        self.taken = taken
        self.keep_off = frozenset((int(x), int(y)) for x, y in keep_off)
        self.within = None if within is None else tuple(within)
        self.placed = set()

    def cells_of(self, cell, size, d=0):
        """The cells an entity of ``size`` at origin ``cell`` facing ``d`` would cover."""
        key = (tuple(size), (d or 0) if tuple(size) != (1, 1) else C.N)
        offs = _OFFSETS.get(key)
        if offs is None:
            b = C.footprint((0, 0), key[0], key[1])
            offs = _OFFSETS[key] = tuple((x, y) for y in range(b[1], b[3] + 1)
                                         for x in range(b[0], b[2] + 1))
        x0, y0 = cell
        return [(x0 + dx, y0 + dy) for dx, dy in offs]

    def free(self, cell, size, d=0) -> bool:
        w = self.within
        taken, off, placed = self.taken, self.keep_off, self.placed
        for t in self.cells_of(cell, size, d):
            if t in taken or t in off or t in placed:
                return False
            if w is not None and not (w[0] <= t[0] <= w[2] and w[1] <= t[1] <= w[3]):
                return False
        return True

    def take(self, cell, size, d=0):
        """Mark the cells of an entity as used by the cover."""
        self.placed.update(self.cells_of(cell, size, d))


class BoxIndex:
    """Boxes (first and last cell) by key, found by the area they stand near."""

    def __init__(self, step=16):
        self.step = step
        self.buckets = {}
        self.boxes = {}

    def add(self, key, box):
        self.boxes[key] = box
        s = self.step
        for j in range(box[1] // s, box[3] // s + 1):
            for i in range(box[0] // s, box[2] // s + 1):
                self.buckets.setdefault((i, j), []).append(key)

    def near(self, area):
        """The keys of boxes that may overlap ``area``; the caller makes the exact test."""
        s = self.step
        out = set()
        for j in range(area[1] // s, area[3] // s + 1):
            for i in range(area[0] // s, area[2] // s + 1):
                out.update(self.buckets.get((i, j), ()))
        return out


def centroid2(points2):
    """The mean of doubled points, or (0, 0) for none."""
    pts = list(points2)
    if not pts:
        return (0.0, 0.0)
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def rank(c2, origin, centre):
    """The order of equal spots: nearest the targets' centroid (the same under a quarter turn
    of the whole design), then north to south and west to east in the layout's own system."""
    # TEST: G26 spots at equal distance from the centroid are broken in layout coordinates
    return ((c2[0] - centre[0]) ** 2 + (c2[1] - centre[1]) ** 2, origin[1], origin[0])


def window(box, margin):
    """A box grown by ``margin`` cells on every side."""
    return (box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin)


def lazy_greedy(spots, size, candidates, gain, pick, centre2_of, centre):
    """Place entities of ``size`` one at a time, each on the free spot of the most gain.

    ``candidates``: origin cells to try. ``gain(origin)``: how much the entity there would serve
    now, an integer (serving only ever falls as the cover grows, which is what lets a stale
    figure stand until it is looked at again). ``pick(origin)``: called when one is placed.
    ``centre2_of(origin)``: twice its centre; ``centre``: the tie-break point (``rank``).
    Returns the origins placed, in order.
    """
    heap = []
    for o in sorted(set(candidates)):
        if not spots.free(o, size):
            continue
        g = gain(o)
        if g > 0:
            heap.append((-g, rank(centre2_of(o), o, centre), o))
    heapq.heapify(heap)
    placed = []
    while heap:
        ng, rk, o = heapq.heappop(heap)
        if not spots.free(o, size):
            continue
        g = gain(o)
        if g <= 0:
            continue
        if g < -ng:
            heapq.heappush(heap, (-g, rk, o))
            continue
        spots.take(o, size)
        placed.append(o)
        pick(o)
    return placed

# TEST: Z5 no cover entity stands on a cell to stay off
# TEST: G26 a cover of a design at turns 0-3 is the same cover turned
