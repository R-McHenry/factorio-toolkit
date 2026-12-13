"""Where an offshore pump may stand, as read from the game (``data/pump_rule.json``,
``tools/read_pump_rule.py``; Z1, Z4).

Measured in 2.1.27 with the check a player's hand gets: an offshore pump (one cell) stands on a
land cell (a tile with the ``ground_tile`` layer and not ``water_tile``) with water on the six
cells ahead of it: the three cells in front across its width and the three beyond those
(``water_tile`` layer: every water, deep, green, shallow, mud, wetland, lava, oil and ammonia
tile measured). Facing north (0) from cell (x, y): water at (x-1..x+1, y-1) and (x-1..x+1, y-2).
The same as the prototype's ``tile_buildability_rules``. Fitted on 29,636 placements round
straight shores, corners, inlets, ponds and blobs; checked on 4,700 placements of shores it was
not fitted on, no disagreement. So a one-tile inlet, a pond narrower than three cells or shallower
than two, and a diagonal shore take no pump.

Pure, stdlib only.
"""
from __future__ import annotations

import json
import os

from . import pack as _pack

__all__ = ["PATH", "load", "rule", "water_tiles", "water_cells", "may_stand", "places"]

PATH = _pack.path("pump_rule.json")
DIRS = (0, 4, 8, 12)
_CACHE = {}


def load(path=None) -> dict:
    """The facts file as read; {} where it is missing."""
    path = os.path.abspath(path or PATH)
    if path not in _CACHE:
        try:
            with open(path, encoding="utf-8") as fh:
                _CACHE[path] = json.load(fh)
        except FileNotFoundError:
            _CACHE[path] = {}
    return _CACHE[path]


def rule(d: int) -> tuple:
    """(water cells, land cells) relative to a pump facing ``d`` (0 4 8 12)."""
    r = (load().get("rule") or {})[str(int(d) % 16)]
    return (tuple(tuple(c) for c in r["water"]), tuple(tuple(c) for c in r["land"]))


def water_tiles() -> frozenset:
    """The tile names a pump reads as water (the ``water_tile`` layer without ``ground_tile``)."""
    return frozenset(n for n, t in (load().get("tiles") or {}).items()
                     if t.get("water") and not t.get("ground"))


def water_cells(terrain) -> frozenset:
    """The cells of a ``Terrain`` (``fk.terrain``) whose tile is water to a pump."""
    names = water_tiles()
    out = set()
    for name, cells in (terrain.blocked or {}).items():
        if name in names:
            out.update(cells)
    return frozenset(out)


def may_stand(cell, d: int, water, land=None) -> bool:
    """Whether the game lets a player build an offshore pump at ``cell`` facing ``d``: ``cell``
    not water (and in ``land`` where given: the cells known to be buildable ground) and every
    cell of the rule's water cells in ``water``."""
    x, y = cell
    wet, dry = rule(d)
    if any((x + dx, y + dy) in water for dx, dy in dry):
        return False
    if land is not None and any((x + dx, y + dy) not in land for dx, dy in dry):
        return False
    return all((x + dx, y + dy) in water for dx, dy in wet)


def places(water, *, land=None, box=None) -> list:
    """Every (cell, d) where a pump may stand by ``water`` (a set of cells), sorted; ``land``
    the cells of buildable ground where known (else every cell not water), ``box`` (x0, y0, x1,
    y1) limits the cells tried."""
    water = water if isinstance(water, (set, frozenset)) else set(water)
    near = set()
    for x, y in water:
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                near.add((x + dx, y + dy))
    out = []
    for c in sorted(near - water, key=lambda c: (c[1], c[0])):
        if box is not None and not (box[0] <= c[0] <= box[2] and box[1] <= c[1] <= box[3]):
            continue
        for d in DIRS:
            if may_stand(c, d, water, land):
                out.append((c, d))
    return out


# TEST: Z1 tests/test_facts_p30_cliffs_pumps.py (the rule on shapes), tests/test_game_live_p30.py
# (a generated shore against the game)
