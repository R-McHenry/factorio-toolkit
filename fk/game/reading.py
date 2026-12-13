"""A reading: what one read of an area of a game returns (X1, X4, X9).

Every entity in the area in the layout's own form (name, origin cell, direction, attributes,
wires), with its live state: what it holds, what it is doing, and whether it is a ghost or
ordered out. The entities are a ``fk.layout.Layout`` whose keys are ``?/<x>,<y>,<name>`` until
they are matched to a layout (X4); the live state is beside it, by key.
"""
from __future__ import annotations

from dataclasses import dataclass, field

__all__ = ["Seen", "Reading", "STANDING", "GHOST", "ORDERED_OUT"]

STANDING, GHOST, ORDERED_OUT = "standing", "ghost", "ordered-out"


@dataclass(frozen=True)
class Seen:
    """One entity's live state."""
    state: str = STANDING           # STANDING | GHOST | ORDERED_OUT
    holds: tuple = ()               # ((inventory or lane, item, count), ...)
    doing: str = ""                 # the game's status word: working, no-power, item-ingredient-shortage ...
    progress: float | None = None
    key: str | None = None          # the layout key it matched (X4)
    path: str | None = None         # its instance path (X4)
    net: str | None = None          # its declared net (X4) or its found net (X3)
    recorded: bool = False          # the record has it: it is the toolkit's (X17)


@dataclass(frozen=True)
class Reading:
    """One read of an area."""
    area: tuple                     # the box read (G5)
    tick: int
    surface: str
    layout: object                  # fk.layout.Layout: the entities and their wires, in cells
    seen: object = field(default_factory=dict)      # key -> Seen
    nets: tuple = ()                # the found nets (X3), filled by fk.game.found

# TEST: X1 a reading lists every entity of the area in the layout's form with its live state
