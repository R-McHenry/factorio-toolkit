"""A space platform's ground as data (Z7).

A platform's ground is foundation and empty space. A script hands it over the same way as a
planet's: a ``Terrain``, read from a game (``fk.terrain.read``: the empty space is the blocked
tile ``empty-space``, the surface's properties are read with it) or made here from the cells the
script means to place foundation on, with no game (B2: a build script reads no game).

    ground = fk.api.platform_ground(foundation_cells, box=(-40, -40, 40, 40))
    fk.api.foundation_of(ground)        # the foundation cells back
    fk.api.empty_space_of(ground)       # the empty-space cells

What the ground means for a layout (where a thruster may stand, what may not stand on a
platform at all) is answered by ``fk.facts.platform`` and by the ground check the script calls
(``fk.api.check_ground``, Z9); nothing here concludes anything (Z4).
"""
from __future__ import annotations

import dataclasses

from ..facts import platform as _platform
from .file import Terrain

__all__ = ["ground", "foundation", "empty_space", "with_foundation"]


def ground(foundation_cells, box=None, *, surface: str = "platform",
           hub=None) -> Terrain:
    """A platform's ground: ``foundation_cells`` foundation, every other cell of ``box`` (default:
    the foundation's own box grown by 100 cells, room for a thruster's exhaust) empty space, and
    the platform's surface properties. ``hub``: a hub's origin cell, whose starter-pack
    foundation is added."""
    cells = set(map(tuple, foundation_cells))
    if hub is not None:
        cells |= _platform.starter_foundation(tuple(hub))
    if box is None:
        if not cells:
            raise ValueError("a platform's ground needs a box or some foundation")
        xs = [c[0] for c in cells]
        ys = [c[1] for c in cells]
        box = (min(xs) - 100, min(ys) - 100, max(xs) + 100, max(ys) + 100)
    x0, y0, x1, y1 = (int(v) for v in box)
    empty = {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)} - cells
    return Terrain(surface, (x0, y0, x1, y1), {_platform.EMPTY: empty}, {},
                   properties=_platform.properties(_platform.PLATFORM))
    # TEST: Z7 ground(cells, box) round-trips through dumps/loads with its properties, and
    #       foundation(ground(cells, box)) == cells inside the box


def empty_space(terrain) -> frozenset:
    """The empty-space cells of a terrain (none on a planet)."""
    return frozenset(terrain.blocked.get(_platform.EMPTY, ()))


def foundation(terrain) -> frozenset:
    """The cells of a platform's terrain that are not empty space, not blocked otherwise and
    generated: its foundation. On a planet's terrain it is every buildable cell."""
    x0, y0, x1, y1 = terrain.box
    off = set(terrain.blocking()) | set(terrain.ungenerated)
    return frozenset((x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
                     if (x, y) not in off)


def with_foundation(terrain, cells) -> tuple:
    """The ground after foundation is asked on ``cells`` (a paste's footprint, K26), with no
    game: ``(terrain, islands)``. The cells a chain of cells joins to the foundation already
    there are pasted (no longer empty space); the rest are islands, which a platform never pastes
    (``fk.facts.platform.foundation_pasted``, the rule the paste's ``foundation.lua`` follows).
    A terrain with no empty space (a planet's) comes back as it is, with no island."""
    # TEST: K26 Z7 tests/test_facts_p62_platform.py the ground the paste leaves, islands and all
    empty = empty_space(terrain)
    if not empty:
        return terrain, frozenset()
    asked = frozenset(map(tuple, cells))
    pasted, _had, islands = _platform.foundation_pasted(foundation(terrain), asked)
    blocked = dict(terrain.blocked)
    blocked[_platform.EMPTY] = empty - pasted
    return dataclasses.replace(terrain, blocked=blocked), islands
