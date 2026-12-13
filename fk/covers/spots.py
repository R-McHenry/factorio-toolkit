"""Where a cover tool may put an entity (Z5, S3, Q3).

A spot is free when no entity of the layout or of the cover so far stands on its cells and none
of its cells is one to stay off. Ties between equal spots are broken in the layout's own system
in a way that turns with the design (G26).
"""
from __future__ import annotations

__all__ = ["Spots"]


class Spots:
    """The free cells of a layout for one cover call."""

    def __init__(self, layout, catalog, keep_off=frozenset(), within=None):
        # STUB: the prototype's spots.Spots, over cells
        raise NotImplementedError

    def free(self, cell, size, d=0) -> bool:
        raise NotImplementedError

    def take(self, cell, size, d=0):
        raise NotImplementedError

# TEST: Z5 no cover entity stands on a cell to stay off
# TEST: G26 a cover of a design at turns 0-3 is the same cover turned
