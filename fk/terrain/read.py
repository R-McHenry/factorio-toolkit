"""A game's map -> a terrain file (Z2).

An area in, a terrain file out. The call changes nothing in the game and generates no chunk:
cells of chunks not yet generated are listed as such (Z1).
"""
from __future__ import annotations

__all__ = ["read_terrain", "lua_read"]


def lua_read(surface: str, box) -> str:
    """The Lua that reads tiles, resources, cliffs, trees, rocks and nests of a box, one chunk
    at a time, skipping chunks that are not generated."""
    # STUB: the prototype's terrain.lua_block, without the generate request
    raise NotImplementedError


def read_terrain(game, area, surface: str = "nauvis"):
    """Read the ground of ``area`` (a box or ``X0,Y0,X1,Y1``) from a game (a ``fk.game.Game``).
    Returns a ``Terrain``."""
    # STUB: the prototype's terrain.read / merge, positions through geom.boundary.cell_of
    # TEST: Z2 the game's state and its generated chunks are the same before and after
    raise NotImplementedError
