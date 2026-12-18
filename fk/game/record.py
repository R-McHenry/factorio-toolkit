"""The one record of what the toolkit's writes pasted in a game (X17).

Each entity's key, its net, and the paste or call that pasted it. It is kept with the game folder
(``<folder>/record.jsonl``) and is the only source for "this is the toolkit's". The record
informs; it removes nothing.

A row is keyed by its surface, origin cell and name (L2): a later write over the same cell and
name on the same surface takes the row over, a removal drops it. Each write keeps to the rows of
its own surface (``game.surface``), and a reader asks for one surface's (``Record.on``): a paste on
a space platform and one on the planet below at the same cells are two rows. A row written
before rows carried a surface has none, and counts on whichever surface asks.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

from ..layout import key_owner
from .match import placed
from .swaps import upgrades_in_place

__all__ = ["Row", "Record", "load", "save", "update", "renamed", "dropped", "FILE"]

FILE = "record.jsonl"


@dataclass(frozen=True)
class Row:
    cell: tuple
    name: str
    key: str
    net: str | None
    by: str                         # the paste's name or the call that pasted it
    tick: int
    surface: str | None = None      # the surface it was pasted on; None: written before rows
                                    # carried one (it counts on any surface)


@dataclass(frozen=True)
class Record:
    rows: tuple = ()

    def on(self, surface) -> "Record":
        """The rows of one surface (and the rows that carry none). ``None``: every row."""
        if surface is None:
            return self
        return Record(tuple(r for r in self.rows if r.surface in (surface, None)))

    def _index(self) -> dict:
        idx = self.__dict__.get("_idx")
        if idx is None:
            idx = {(r.cell, r.name): r for r in self.rows}
            object.__setattr__(self, "_idx", idx)       # a cache of this value, not a field
        return idx

    def at(self, cell, name) -> Row | None:
        return self._index().get((tuple(cell), name))

    def keys(self) -> tuple:
        return tuple(r.key for r in self.rows)


def load(folder: str) -> Record:
    """The record of a game folder; empty when there is none."""
    path = os.path.join(folder, FILE)
    if not os.path.exists(path):
        return Record()
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            rows.append(Row(tuple(d["cell"]), d["name"], d["key"], d.get("net"), d.get("by", ""),
                            int(d.get("tick", 0)), d.get("surface")))
    return Record(tuple(rows))


def save(record: Record, folder: str):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, FILE), "w", encoding="utf-8", newline="\n") as f:
        for r in sorted(record.rows, key=lambda r: (r.surface or "", r.cell[1], r.cell[0],
                                                    r.name)):
            d = {"cell": list(r.cell), "name": r.name, "key": r.key, "net": r.net, "by": r.by,
                 "tick": r.tick}
            if r.surface is not None:
                d["surface"] = r.surface
            f.write(json.dumps(d, sort_keys=True) + "\n")


def _net(key: str) -> str | None:
    owner = key_owner(key)
    return owner[1:] if owner.startswith("~") else None


def _split(record: Record, surface):
    """(the rows of ``surface`` and those with none, every other row)."""
    if surface is None:
        return list(record.rows), []
    mine = [r for r in record.rows if r.surface in (surface, None)]
    return mine, [r for r in record.rows if r.surface not in (surface, None)]


def update(record: Record, changed, surface: str | None = None) -> Record:
    """The record after a write on ``surface``: rows added for what it pasted, rows dropped for
    what it removed, rows of other surfaces untouched. A row on a cell where the write pasted an
    upgrade of it (``swaps``: the game swaps the one for the other in place) is taken over by
    the new row: the cell holds one entity."""
    mine, others = _split(record, surface)
    rows = {(r.cell, r.name): r for r in mine}
    for cell, name in changed.removed:
        rows.pop((tuple(cell), name), None)
    by_cell = {}
    for (c, n) in rows:
        by_cell.setdefault(c, []).append(n)
    now = {(tuple(c), n) for c, n, _k in changed.pasted}
    for cell, name, key in changed.pasted:
        cell = tuple(cell)
        for old in by_cell.get(cell, ()):
            if (cell, old) not in now and upgrades_in_place(old, name):
                rows.pop((cell, old), None)
        rows[(cell, name)] = Row(cell, name, key, _net(key),
                                 getattr(changed, "by", "") or changed.call, changed.tick,
                                 surface)
    return Record(tuple(others) + tuple(rows.values()))


def renamed(record: Record, cell, old: str, new: str, tick: int,
            surface: str | None = None) -> Record:
    """The record after an upgrade of ``old`` on ``cell`` of ``surface`` to ``new`` was ordered
    (X13, X17): the row keeps its key, its net and the paste that pasted it, and goes under the new
    name, as a paste that marks an upgrade takes the old row over (``update``). No row, no
    change."""
    cell = tuple(cell)
    mine, others = _split(record, surface)
    r = Record(tuple(mine)).at(cell, old)
    if r is None or old == new:
        return record
    rows = [x for x in mine if (x.cell, x.name) not in ((cell, old), (cell, new))]
    rows.append(Row(cell, new, r.key, r.net, r.by, tick, surface if surface else r.surface))
    return Record(tuple(others) + tuple(rows))


def dropped(record: Record, layout, at=(0, 0, 0), of: str | None = None,
            surface: str | None = None) -> tuple:
    """The rows the record has on ``surface`` (every surface when None) that the layout no
    longer holds (X11): rows pasted by a paste of
    this layout's name or by a paste standing where the layout stands (a paste with a row on a
    cell the layout holds), never what a paste elsewhere pasted (every row when the layout has no
    name; with ``of``, the rows of pastes
    whose name starts with it) whose cell and name the layout, pasted at ``at``, no longer
    has. A row whose cell the layout fills with an upgrade of it (``swaps``: assembling-machine-2
    over -1, a red belt over a yellow one) is not dropped: a paste of the layout swaps it in
    place, and ordering it out would take it away instead (X11)."""
    record = record.on(surface)
    lay = placed(layout, at)
    have = {(tuple(lay.xy(e)), e.name) for e in lay.entities.values()}
    names_at = {}
    for c, n in have:
        names_at.setdefault(c, set()).add(n)

    def kept(r):
        return (r.cell, r.name) in have or any(upgrades_in_place(r.name, n)
                                               for n in names_at.get(r.cell, ()))
    if of is not None:
        scope = lambda r: str(r.by or "").startswith(of)        # noqa: E731
    elif layout.name:
        # pastes of this layout's name, and pastes at the same place: a paste is one `by`, and
        # it stood where this layout stands when any of its rows is on a cell the layout holds
        cells = {c for c, _n in have}
        here = {r.by for r in record.rows if r.cell in cells}
        scope = lambda r: r.by == layout.name or r.by in here        # noqa: E731
    else:
        scope = lambda r: True                                       # noqa: E731
    return tuple(r for r in record.rows if scope(r) and not kept(r))

# TEST: X17 there is one record; an entity is the toolkit's exactly when the record has it
