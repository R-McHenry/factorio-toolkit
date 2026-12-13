"""The views: functions of a reading and, optionally, a layout (X2, X5, X6).

``inspect``, ``walk``, ``compare`` (``fk.game.compare``), ``census`` and ``stock``. No view
makes a game call of its own. A view prints the same lines with and without a layout: with one,
a line names the path and the declared net; without one, the cell and the found net (X5).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["View", "inspect", "walk", "census", "stock", "line_of"]


@dataclass(frozen=True)
class View(Result):
    rows: tuple = ()


def line_of(reading, key: str) -> str:
    """One entity's line: its path and declared net when matched, else its cell and found net
    (X5), then its name, direction, state, what it holds and what it is doing."""
    # STUB: from the prototype's probe.line
    raise NotImplementedError


def inspect(reading, layout=None, **kw) -> View:
    """What stands in the area, one line for each entity."""
    # STUB: probe.lines
    raise NotImplementedError


def walk(reading, net: str, layout=None, **kw) -> View:
    """One net walked from its drivers to its consumers: each carrier in flow order with what
    it holds, and where the flow stops."""
    # STUB: walk.tree / stop_points
    raise NotImplementedError


def census(reading, layout=None, **kw) -> View:
    """Counts by name and state: standing, ghosts, ordered out."""
    # STUB: probe.census
    raise NotImplementedError


def stock(reading, layout=None, **kw) -> View:
    """What the area holds, by item: in chests, in machines, on belts."""
    # STUB
    raise NotImplementedError

# TEST: X2 every view runs on a saved reading with no game
# TEST: X5 a view's lines with and without a layout differ only in the naming columns
# TEST: X6 an unexplained entity appears in every view under its found net
