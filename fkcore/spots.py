"""fkcore.spots: where a placing tool may put an entity, and what such a tool returns.

The ground a placement searches (:class:`Spots`, cover.py's ``_Ground`` since V1): the frame, the
tiles entities take, the keep-out tiles, what was placed so far, and a footprint; a **spot** is
the footprint's top-left tile. :func:`rect` and :func:`overlap` are the supply-area fit (a tile
rectangle against a square round a centre, positive area). Poles (``fkcore.cover``,
``fkcore.power``) and roboports (``fkcore.robots``) search it; nothing here is power's alone.

:class:`Placed` is the result shape every placing tool shares (``power.poles``, ``power.check``,
``robots.ports``): the new entities, what could not be done and why, their bill, and counts. Pure,
stdlib only.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

__all__ = ["Spots", "Placed", "rect", "overlap"]


@dataclass
class Placed:
    """What a placing tool returns. ``new``: the entities to add (``fkp.Entity``, keys under one
    owner); the layout it was given is never changed. ``missed``: [(entity key, reason)] for
    what it could not serve. ``bill``: {item: count} of ``new``. ``counts``: {name: number}, the
    tool's own (networks, chests covered, ...). ``set_aside``: keys of the layout's entities the
    tool was told not to keep, laid without (the script takes them out). ``cover``: the record
    (``fkp.Cover``) that owns the new keys, for a layout that has none yet.
    ``layout.with_(result)`` adds ``new``, takes ``set_aside`` out and records ``cover``."""
    new: list = field(default_factory=list)
    missed: list = field(default_factory=list)
    bill: dict = field(default_factory=dict)
    counts: dict = field(default_factory=dict)
    set_aside: list = field(default_factory=list)
    cover: object = None

    @property
    def ok(self):
        """Nothing missed."""
        return not self.missed


def rect(tiles):
    """Half-open tile rectangle ``(x0, x1, y0, y1)`` around a set of tiles."""
    xs = [t[0] for t in tiles]
    ys = [t[1] for t in tiles]
    return (min(xs), max(xs) + 1, min(ys), max(ys) + 1)


def overlap(rect, px, py, s):
    """True when the tile rectangle overlaps the supply square with positive area (v4)."""
    x0, x1, y0, y1 = rect
    return x0 < px + s and x1 > px - s and y0 < py + s and y1 > py - s


class Spots:
    """Where a new entity of one footprint (``pole_size``, W x H) may stand: the frame, the
    entities' tiles (``taken``, tile -> key), keep_out, what was placed so far (``placed``, a tile
    set placements of several footprints may share). Poles and roboports search it.
    2.1 (power domains): ``deny``, the tile rectangles of another domain's machines, which a new
    pole's supply square (``supply``) may not reach."""

    def __init__(self, taken, keep_out, size, pole_size, deny=(), supply=0.0):
        self.taken = taken                       # tile -> entity key
        self.keep_out = keep_out
        self.size = size                         # (W, H), an extent box (5.1), or None
        # 2.1.35: the box new poles stand in, (x0, y0, x1, y1): the frame, or a sealed unit's.
        # 5.1 (ISOTROPY-AUDIT rule 1): ``size`` may be the layout's extent box (``fkp.extent``),
        # which reaches behind the origin
        self.bounds = None if size is None else \
            tuple(size) if len(size) == 4 else (0, 0, size[0], size[1])
        self.pw, self.ph = pole_size
        self.placed = set()
        self.deny = list(deny)
        self.supply = supply

    def tiles(self, spot):
        i, j = spot
        return [(i + dx, j + dy) for dy in range(self.ph) for dx in range(self.pw)]

    def centre(self, spot):
        return spot[0] + self.pw / 2, spot[1] + self.ph / 2

    def why(self, spot):
        """None when a pole fits on ``spot``, else what stops it: frame, entity, keep_out, pole."""
        if self.bounds is not None:
            x0, y0, x1, y1 = self.bounds
            if any(not (x0 <= x < x1 and y0 <= y < y1) for x, y in self.tiles(spot)):
                return "frame"
        for t in self.tiles(spot):
            if t in self.taken:
                return "entity"
        for t in self.tiles(spot):
            if t in self.keep_out:
                return "keep_out"
        for t in self.tiles(spot):
            if t in self.placed:
                return "pole"
        if self.deny:
            cx, cy = self.centre(spot)
            if any(overlap(r, cx, cy, self.supply) for r in self.deny):
                return "domain"
        return None

    def free(self, spot):
        """``why(spot) is None``, in one pass (2.1.26: the bridge search asks it of every spot
        within wire reach of every pole it walks from, and ``why`` built the tiles four times)."""
        i, j = spot
        pw, ph = self.pw, self.ph
        if self.bounds is not None:
            x0, y0, x1, y1 = self.bounds
            if i < x0 or j < y0 or i + pw > x1 or j + ph > y1:
                return False
        taken, keep_out, placed = self.taken, self.keep_out, self.placed
        for y in range(j, j + ph):
            for x in range(i, i + pw):
                t = (x, y)
                if t in taken or t in keep_out or t in placed:
                    return False
        if self.deny:
            cx, cy = i + pw / 2, j + ph / 2
            if any(overlap(r, cx, cy, self.supply) for r in self.deny):
                return False
        return True

    def place(self, spot):
        self.placed.update(self.tiles(spot))

    def lift(self, spot):
        self.placed.difference_update(self.tiles(spot))

    def spots_reaching(self, rect, s):
        """Every spot (free or not) from which a square of half-width ``s`` round the
        footprint's centre (a pole's supply area) overlaps ``rect``."""
        x0, x1, y0, y1 = rect
        out = []
        for j in range(math.floor(y0 - s - self.ph), math.ceil(y1 + s) + 1):
            for i in range(math.floor(x0 - s - self.pw), math.ceil(x1 + s) + 1):
                cx, cy = self.centre((i, j))
                if overlap(rect, cx, cy, s):
                    out.append((i, j))
        return out

    spots_powering = spots_reaching
