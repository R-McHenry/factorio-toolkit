"""A reading's entities matched to a layout's (X4, L2).

Each entity of the reading is matched to a layout entity by cell and name, never by the game's
unit numbers, and then carries its key, its instance path and its net.

``placed`` is the one helper that places a layout where it was pasted (G17): used here, by the
comparison, the record and the writes, so each reads the same cells.
"""
from __future__ import annotations

import dataclasses

from ..geom import Node, cells as _cells
from ..layout import Layout, key_owner
from ..layout.record import owner_kind
from .reading import Seen, with_seen

__all__ = ["match", "placed", "footprint", "cells_of", "path_of", "net_of"]


def placed(layout, at=(0, 0, 0)) -> Layout:
    """``layout`` as it stands once pasted at ``at`` = (x, y, rot): the design's cell (0, 0) on
    cell (x, y), turned ``rot`` quarter turns about it; each entity's cell turns and its
    direction adds (G17, G18). A new layout in a node of its own; the keys are unchanged."""
    x0, y0 = int(at[0]), int(at[1])
    rot = int(at[2]) % 4 if len(at) > 2 else 0
    if (x0, y0, rot) == (0, 0, 0):
        return layout
    out = Layout(name=layout.name, node=Node("placed"), insts=layout.insts, nets=layout.nets,
                 covers=layout.covers, wires=layout.wires)
    ents = {}
    for k, e in layout.entities.items():
        x, y = layout.xy(e)
        d = layout.dir(e)
        x, y = _cells.turn(x, y, rot)
        if d is not None or rot:
            d = ((d or 0) + rot * _cells.QUARTER) % _cells.DIR_STEPS
        ents[k] = out.entity(k, e.name, x + x0, y + y0, d, e.attrs)
    return dataclasses.replace(out, entities=ents)


def footprint(lay, e, catalog) -> tuple:
    """The box of cells an entity covers. The game may stand a piece facing another way than it
    was pasted (a furnace, a roboport: always north), and the origin cell of one with an even
    side moves with its direction. The box does not."""
    return tuple(catalog.box(e.name, lay.xy(e), lay.dir(e)))


def cells_of(layout, catalog, at=(0, 0, 0)) -> dict:
    """{(origin cell, name): entity key} of a layout pasted at ``at``."""
    lay = placed(layout, at)
    return {(tuple(lay.xy(e)), e.name): k for k, e in lay.entities.items()}


def path_of(key: str) -> str | None:
    """The instance path of a key: its owner when it is an instance's (L2), else None."""
    owner = key_owner(key)
    return owner if owner and owner_kind(owner) == "instance" else None


def net_of(key: str, entity=None) -> str | None:
    """The declared net of a key: the net of a route piece's owner (``~a|b`` names two), or the
    entity's own ``net`` attribute."""
    owner = key_owner(key)
    if owner.startswith("~"):
        return owner[1:]
    if entity is not None:
        return entity.attr("net")
    return None


def match(reading, layout, *, at=(0, 0, 0), record=None, catalog=None):
    """The reading with each ``Seen`` given the key, path and net of the layout entity on its
    cell with its name. ``at`` is where the layout was pasted (G17). ``record`` (X17) marks the
    entities the toolkit pasted."""
    want = placed(layout, at)
    by_cell = {}
    for k, e in want.entities.items():
        by_cell.setdefault((tuple(want.xy(e)), e.name), []).append(k)
    rl = reading.layout
    seen = {}
    for k, e in rl.entities.items():
        s = reading.seen.get(k, Seen())
        cell = tuple(rl.xy(e))
        got = by_cell.get((cell, e.name))
        key = path = net = None
        if got:
            key = got[0]
            ent = want.entities[key]
            path, net = path_of(key), net_of(key, ent)
        recorded = bool(record is not None and record.at(cell, e.name) is not None)
        seen[k] = dataclasses.replace(s, key=key, path=path, net=net or s.net, recorded=recorded)
    return with_seen(reading, seen)
