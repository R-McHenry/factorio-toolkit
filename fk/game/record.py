"""The one record of what the toolkit's writes laid in a game (X17).

Each entity's key, its net, and the paste or call that laid it. It is kept with the game folder
(``<folder>/record.jsonl``) and is the only source for "this is the toolkit's". The record
informs; it removes nothing.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Row", "Record", "load", "save", "update", "dropped"]


@dataclass(frozen=True)
class Row:
    cell: tuple
    name: str
    key: str
    net: str | None
    by: str                         # the paste's name or the call that laid it
    tick: int


@dataclass(frozen=True)
class Record:
    rows: tuple = ()

    def at(self, cell, name) -> Row | None:
        for r in self.rows:
            if r.cell == tuple(cell) and r.name == name:
                return r
        return None


def load(folder: str) -> Record:
    # STUB
    raise NotImplementedError


def save(record: Record, folder: str):
    # STUB
    raise NotImplementedError


def update(record: Record, changed) -> Record:
    """The record after a write: rows added for what it laid, rows dropped for what it
    removed."""
    # STUB: from the prototype's own.update
    raise NotImplementedError


def dropped(record: Record, layout, at=(0, 0, 0)) -> tuple:
    """The rows the record has that the layout no longer holds (X11)."""
    # STUB: own.dropped
    raise NotImplementedError

# TEST: X17 there is one record; an entity is the toolkit's exactly when the record has it
