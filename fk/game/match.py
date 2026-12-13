"""A reading's entities matched to a layout's (X4, L2).

Each entity of the reading is matched to a layout entity by cell and name, never by the game's
unit numbers, and then carries its key, its instance path and its net.
"""
from __future__ import annotations

__all__ = ["match"]


def match(reading, layout, *, at=(0, 0, 0), record=None, catalog=None):
    """The reading with each ``Seen`` given the key, path and net of the layout entity on its
    cell with its name. ``at`` is where the layout was pasted (G17). ``record`` (X17) marks the
    entities the toolkit laid."""
    # STUB
    # TEST: X4 matching is by cell and name; an entity moved one cell is unmatched
    raise NotImplementedError
