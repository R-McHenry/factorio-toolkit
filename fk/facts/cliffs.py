"""The cells a cliff occupies, as read from the game (``data/cliffs.json``, Z1).

``tools/read_cliffs.py`` creates every cliff prototype in each of its orientations in a private
game and keeps the cells round it where the game refuses a 1x1 entity, relative to the cell the
cliff's position falls in (G7: ``floor`` of each coordinate). The game snaps a cliff to a grid of
whole steps, so the offsets hold wherever it stands. A cliff occupies 4 to 14 cells (a crater's up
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


def cells(name, orientation, at) -> frozenset | None:
    """The cells a cliff ``name`` in ``orientation`` whose position falls in cell ``at`` occupies;
    None for a cliff or orientation the file does not hold."""
    row = (load().get(name) or {}).get(orientation)
    if row is None:
        return None
    x, y = at
    return frozenset((x + dx, y + dy) for dx, dy in row["cells"])


def reach() -> int:
    """How far, in cells, any cliff of the file occupies from its position's cell (at least 1)."""
    return max([1] + [max(abs(dx), abs(dy)) for o in load().values() for r in o.values()
                      for dx, dy in r["cells"]])
