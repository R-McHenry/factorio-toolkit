"""What a play records (K18-K23).

The record is data, one row for each interval and one for each action; every table and line a
player reads is made from it afterwards (K22). It covers every item and entity the game has: no
list of watched names is built in (K20).
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["ActionRow", "IntervalRow", "ViewRow", "PlayRecord", "INTERVAL_TICKS", "sample",
           "compare", "table", "load", "save"]

INTERVAL_TICKS = 3600       # K19: one row a game minute


@dataclass(frozen=True)
class ActionRow:
    """One action (K18): when it started, when it was done and what it changed (X16); for a
    paste also when the last of it was built."""
    name: str | None
    line: int
    words: str
    started: int
    done: int | None
    changed: object = None          # fk.game.write.Changed
    built: int | None = None


@dataclass(frozen=True)
class IntervalRow:
    """The game at one interval (K19): what the force made and used of each item, what stands,
    ghosts by kind, robots busy and idle, and research."""
    tick: int
    made: object                    # {item: count}
    used: object                    # {item: count}
    stands: object                  # {entity name: count}
    ghosts: object                  # {entity name: count}
    robots: tuple = (0, 0)          # (busy, idle)
    research: tuple = ()            # (current tech, progress, (done techs...))


@dataclass(frozen=True)
class ViewRow:
    """A view a plan asked for (K21): an area's reading, a walk of a net, a comparison."""
    tick: int
    line: int
    words: str
    result: object


@dataclass(frozen=True)
class PlayRecord:
    actions: tuple = ()
    intervals: tuple = ()
    views: tuple = ()
    undone: tuple = ()              # K9
    ended: int | None = None


def sample(game) -> IntervalRow:
    """Read one interval row from a game: every item and entity it has (K20)."""
    # STUB: from the prototype's runstats.lua_sample, with no list of names
    raise NotImplementedError


def compare(a: PlayRecord, b: PlayRecord) -> tuple:
    """Two plays compared (K23): for each named action, when it was done in each; each item's
    totals at the same game times."""
    # STUB
    raise NotImplementedError


def table(record: PlayRecord, items=None) -> tuple:
    """Lines a player reads, made from the record afterwards (K22)."""
    # STUB: from the prototype's sim.table_lines
    raise NotImplementedError


def load(path: str) -> PlayRecord:
    # STUB
    raise NotImplementedError


def save(record: PlayRecord, path: str):
    # STUB
    raise NotImplementedError

# TEST: K18 K19 the rows a play writes; K20 an item no one named is in the record
# TEST: K21 a view's result is in the record; K22 every table is made from the record alone
# TEST: K23 compare gives each named action's done times and item totals at equal times
