"""The cells a cliff occupies, as read from the game (``data/cliffs.json``, Z1).

``tools/read_cliffs.py`` creates every cliff prototype in each of its orientations in a private
game and keeps the cells round it where the game refuses a 1x1 entity, relative to the cell the
cliff's position falls in (G7: ``floor`` of each coordinate). The game snaps a cliff to a grid of
whole steps, so the offsets hold wherever it stands; a crater alone stands off the grid (``point``). A cliff occupies 4 to 14 cells (a crater's up
to 60), off its position's cell by up to 4 (a crater's 6), by orientation.

Pure, stdlib only.
"""
from __future__ import annotations

import json
import os

from . import pack as _pack

__all__ = ["PATH", "load", "cells", "reach"]

PATH = _pack.path("cliffs.json")
_CACHE = {}


def load(path=None) -> dict:
    """{cliff prototype: {orientation: {"cells": [[dx, dy], ...], "box": ..., "position": ...}}};
    {} where the file is missing (a pack that has not read it)."""
    path = os.path.abspath(path or PATH)
    if path not in _CACHE:
        try:
            with open(path, encoding="utf-8") as fh:
                _CACHE[path] = json.load(fh).get("cliffs") or {}
        except FileNotFoundError:
            _CACHE[path] = {}
    return _CACHE[path]


def cells(name, orientation, at, point=None) -> frozenset | None:
    """The cells a cliff ``name`` in ``orientation`` whose position falls in cell ``at`` occupies;
    None for a cliff or orientation the file does not hold. ``point`` is the position itself: a
    crater stands off the grid, at any fraction of a cell, and occupies every cell its measured
    shape touches when moved by that fraction."""
    row = (load().get(name) or {}).get(orientation)
    if row is None:
        return None
    x, y = at
    moves = [(0, 0)]
    if point is not None:
        sx, sy = (_off(p, q) for p, q in zip(point, row["position"]))
        moves = [(mx, my) for mx in {0, sx} for my in {0, sy}]
    return frozenset((x + dx + mx, y + dy + my) for dx, dy in row["cells"] for mx, my in moves)


def _off(p, measured) -> int:
    """The side a cliff at ``p`` lies off the place in its cell it was measured at: -1, 0 or 1."""
    d = p % 1 - measured % 1
    return (d > 0) - (d < 0)


def reach() -> int:
    """How far, in cells, any cliff of the file occupies from its position's cell (at least 1)."""
    return max([1] + [max(abs(dx), abs(dy)) for o in load().values() for r in o.values()
                      for dx, dy in r["cells"]])
