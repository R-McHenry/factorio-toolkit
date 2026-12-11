"""fkcore.spots: where a placing tool may put an entity, and what such a tool returns.

The ground a placement searches (:class:`Spots`, cover.py's ``_Ground`` since V1): the frame, the
cells entities take, the keep-out cells, what was placed so far, and a footprint; a **spot** is
the footprint's first cell (its north-west corner), and :meth:`Spots.origin` the origin cell of
the entity standing there (SPEC G11). Poles (``fkcore.cover``, ``fkcore.power``) and roboports
(``fkcore.robots``) search it; nothing here is power's alone.

**Reach in doubled integers** (SPEC G6). An entity's centre is never held: where a reach or a
distance needs it, it is worked out from the origin cell and size as twice the centre
(``cells.centre2``), and every distance it is compared with is doubled too. :func:`overlap` is
the supply-area fit: a box (first and last cells) against the square of half-width ``s`` round
a doubled centre, with positive area.

:class:`Placed` is the result shape every placing tool shares (``power.poles``, ``power.check``,
``robots.ports``): the new entities, what could not be done and why, their bill, and counts. Pure,
stdlib only.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import cells

__all__ = ["Spots", "Placed", "box_of", "overlap"]


@dataclass
class Placed:
    """What a placing tool returns. ``new``: the entities to add (``fkp.Entity``, keys under one
    owner, in the layout's node); the layout it was given is never changed. ``missed``: [(entity
    key, reason)] for what it could not serve. ``bill``: {item: count} of ``new``. ``counts``:
    {name: number}, the tool's own (networks, chests covered, ...). ``set_aside``: keys of the
    layout's entities the tool was told not to keep, laid without (the script takes them out).
    ``cover``: the record (``fkp.Cover``) that owns the new keys, for a layout that has none yet.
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


def box_of(tiles):
    """The box ``(x0, y0, x1, y1)`` round a set of cells: its first and last cells."""
    xs = [t[0] for t in tiles]
    ys = [t[1] for t in tiles]
    return (min(xs), min(ys), max(xs), max(ys))


def overlap(box, x2, y2, s):
    """True when the cells of ``box`` (first and last cells) overlap the square of half-width
    ``s`` (a supply distance, in tiles) round the doubled centre ``(x2, y2)`` with positive
    area."""
    x0, y0, x1, y1 = box
    s2 = 2 * s
    return 2 * x0 < x2 + s2 and 2 * x1 + 2 > x2 - s2 and 2 * y0 < y2 + s2 and 2 * y1 + 2 > y2 - s2


class Spots:
    """Where a new entity of one footprint (``pole_size``, W x H, facing north) may stand: the
    frame, the entities' cells (``taken``, cell -> key), keep_out, what was placed so far
    (``placed``, a cell set placements of several footprints may share). Poles and roboports
    search it. 2.1 (power domains): ``deny``, the boxes of another domain's machines, which a new
    pole's supply square (``supply``) may not reach."""

    def __init__(self, taken, keep_out, size, pole_size, deny=(), supply=0.0):
        self.taken = taken                       # cell -> entity key
        self.keep_out = keep_out
        self.size = size                         # (W, H), an extent box, or None
        # the box new entities stand in, (x0, y0, x1, y1), its first and last cells: the frame
        # (``size`` cells from the origin, or the layout's extent box, which may reach behind
        # the origin), or a sealed unit's (the caller sets ``bounds``)
        self.bounds = None if size is None else \
            tuple(size) if len(size) == 4 else (0, 0, size[0] - 1, size[1] - 1)
        self.pw, self.ph = pole_size
        self.placed = set()
        self.deny = list(deny)
        self.supply = supply

    def box(self, spot):
        """The box the footprint covers standing on ``spot``, its first and last cells."""
        i, j = spot
        return i, j, i + self.pw - 1, j + self.ph - 1

    def spot_cells(self, spot):
        """The footprint's cells standing on ``spot``, north to south, then west to east."""
        return cells.box_cells(self.box(spot))

    def origin(self, spot):
        """The origin cell of the entity whose footprint starts at ``spot`` (SPEC G11)."""
        x0, y0, _x1, _y1 = cells.north_box((self.pw, self.ph))
        return spot[0] - x0, spot[1] - y0

    def spot_of(self, cell):
        """The spot (first cell) of the entity whose origin is ``cell``: :meth:`origin` undone."""
        x0, y0, _x1, _y1 = cells.north_box((self.pw, self.ph))
        return cell[0] + x0, cell[1] + y0

    def centre2(self, spot):
        """Twice the centre of the entity standing on ``spot`` (``cells.centre2``)."""
        return cells.centre2(self.origin(spot), (self.pw, self.ph))

    def why(self, spot):
        """None when the entity fits on ``spot``, else what stops it: frame, entity, keep_out,
        pole."""
        if self.bounds is not None:
            b = self.bounds
            if any(not cells.in_box(b, t) for t in self.spot_cells(spot)):
                return "frame"
        for t in self.spot_cells(spot):
            if t in self.taken:
                return "entity"
        for t in self.spot_cells(spot):
            if t in self.keep_out:
                return "keep_out"
        for t in self.spot_cells(spot):
            if t in self.placed:
                return "pole"
        if self.deny:
            cx2, cy2 = self.centre2(spot)
            if any(overlap(r, cx2, cy2, self.supply) for r in self.deny):
                return "domain"
        return None

    def free(self, spot):
        """``why(spot) is None``, in one pass (2.1.26: the bridge search asks it of every spot
        within wire reach of every pole it walks from, and ``why`` built the cells four times)."""
        i, j = spot
        pw, ph = self.pw, self.ph
        if self.bounds is not None:
            x0, y0, x1, y1 = self.bounds
            if i < x0 or j < y0 or i + pw - 1 > x1 or j + ph - 1 > y1:
                return False
        taken, keep_out, placed = self.taken, self.keep_out, self.placed
        for y in range(j, j + ph):
            for x in range(i, i + pw):
                t = (x, y)
                if t in taken or t in keep_out or t in placed:
                    return False
        if self.deny:
            cx2, cy2 = self.centre2(spot)
            if any(overlap(r, cx2, cy2, self.supply) for r in self.deny):
                return False
        return True

    def place(self, spot):
        self.placed.update(self.spot_cells(spot))

    def lift(self, spot):
        self.placed.difference_update(self.spot_cells(spot))

    def spots_reaching(self, box, s):
        """Every spot (free or not) from which a square of half-width ``s`` round the
        footprint's centre (a pole's supply area) overlaps ``box`` (first and last cells), north
        to south, then west to east."""
        x0, y0, x1, y1 = box
        r = math.ceil(s)                         # scan: a reach in whole cells, the scan's edges
        out = []
        for j in range(y0 - r - self.ph, y1 + r + 2):
            for i in range(x0 - r - self.pw, x1 + r + 2):
                cx2, cy2 = self.centre2((i, j))
                if overlap(box, cx2, cy2, s):
                    out.append((i, j))
        return out

    spots_powering = spots_reaching
