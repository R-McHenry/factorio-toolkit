"""The terrain file (Z1, Z3).

Data about the ground of a game over a box of cells. Every position in it is a cell. The file
is plain text a player may read directly::

    terrain 1 <surface> <x0>,<y0>,<x1>,<y1>
    blocked <tile name> <x>,<y>+<run> ...        cells that block building, as runs along x
    resource <name> <x>,<y>=<amount> ...
    cliff <x>,<y> ...
    tree <x>,<y> ...
    rock <name> <x>,<y> ...
    nest <name> <x>,<y> ...
    ungenerated <x>,<y>+<run> ...
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Terrain", "loads", "dumps", "load", "save"]


@dataclass(frozen=True)
class Terrain:
    """The contents of a terrain file, as documented data (Z3, B18). Cells are ``(x, y)``
    tuples in the game's cells (G7: cell (x, y) is tile (x, y))."""
    surface: str
    box: tuple                      # (x0, y0, x1, y1)
    blocked: object                 # {tile name: frozenset of cells}: water and other tiles
    resources: object               # {resource name: {cell: amount}}
    cliffs: frozenset = frozenset()
    trees: frozenset = frozenset()
    rocks: object = None            # {name: frozenset of cells}
    nests: object = None            # {name: frozenset of cells}
    ungenerated: frozenset = frozenset()

    def blocking(self) -> frozenset:
        """Every cell a tile blocks. A convenience for a script; what to stay off is still the
        script's decision (Z4)."""
        out = set()
        for cells in self.blocked.values():
            out |= cells
        return frozenset(out)


def loads(text: str) -> Terrain:
    # STUB
    raise NotImplementedError


def dumps(terrain: Terrain) -> str:
    # STUB
    # TEST: Z1 every position written is a whole cell
    # TEST: Z3 loads(dumps(t)) == t
    raise NotImplementedError


def load(path: str) -> Terrain:
    """One call gives a terrain file's contents as documented data (Z3)."""
    with open(path, encoding="utf-8") as f:
        return loads(f.read())


def save(terrain: Terrain, path: str) -> str:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(terrain))
    return path
