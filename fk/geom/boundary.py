"""The game boundary: the one conversion between cells and the game (G7).

Used when the toolkit pastes into a game, reads from one, or reads or writes a blueprint (G19),
and nowhere else. There is no offset and no flip. This is also the one place a fractional
position is taken in (G23).

- a game position ``(gx, gy)`` is in cell ``(floor(gx), floor(gy))``;
- cell ``(x, y)`` is game tile ``(x, y)``;
- an entity's game position follows from its origin cell, its size and its direction, and back.

The router holds cells. Where an order it keeps depends on a game centre it works the centre out
of the cell through the catalog (``fk.router.carried.rows.centre_key``): a sort key, not a second
boundary.
"""
from __future__ import annotations

from .cells import N, cell_of, centre_of, origin_of

__all__ = ["cell_of", "to_game", "from_game", "tile_of"]


def to_game(cell, size=(1, 1), d=N):
    """An entity's game position from its origin cell, its north-facing size and its direction."""
    return centre_of(cell, size, d)


def from_game(gx, gy, size=(1, 1), d=N):
    """An entity's origin cell from its game position: the inverse of :func:`to_game`."""
    return origin_of(gx, gy, size, d)


def tile_of(cell):
    """Cell (x, y) is game tile (x, y); blueprint tile (x, y) is cell (x, y) (G19)."""
    return int(cell[0]), int(cell[1])

# TEST: G7 to_game and from_game are inverses for every size and direction in the catalog
# TEST: G7 no module outside fk.game, fk.layout.blueprint, fk.oracle, fk.picture and
#       fk.router.carried calls this module
# TEST: G19 a blueprint's tile (0, 0) is the Literal's origin
