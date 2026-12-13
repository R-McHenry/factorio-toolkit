"""The one read of a game: an area in, a reading out (X1, G7).

Every view is a function of what this returns (X2); no view makes a game call of its own. The
Lua lists each entity of the area as a blueprint lists it, plus its live state; positions cross
through ``fk.geom.boundary`` (G7) and nowhere else.
"""
from __future__ import annotations

from .reading import Reading

__all__ = ["read", "lua_read"]


def lua_read(surface: str, box) -> str:
    """The Lua of the one read."""
    # STUB: from the prototype's probe.lua_read, walk.lua_read, settings.lua_read, wires.lua_read
    # and link.lua_snapshot, made one: name, position, direction, blueprint fields, wires
    # (circuit and copper), inventories and belt lanes, status, ghost and deconstruction marks
    raise NotImplementedError


def read(game, area, *, catalog=None) -> Reading:
    """Read an area (a box or ``X0,Y0,X1,Y1``) of a game."""
    # STUB: game.lua(lua_read) -> rows -> fk.layout.blueprint.from_blueprint-style entities with
    # keys ?/<x>,<y>,<name>; Seen for each
    # TEST: X1 there is one read; every reader in fk goes through it
    # TEST: G7 every position of a reading is a whole cell
    raise NotImplementedError
