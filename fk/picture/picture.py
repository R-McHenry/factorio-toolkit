"""``fk picture LAYOUT`` and the ``picture`` call (V1, V3-V9).

The picture shows every entity of the layout at its origin cell and direction, with the
attributes the game draws (recipe, filters, wires, modules), on open ground; with a terrain
file the ground is the terrain file's, and a tree, rock or nest where the layout builds is left
out (V3). No time passes: every net's belts are drawn full of the net's items, each lane with
the items the design puts on it, and its pipes full of its fluid, unless the player asks for
empty nets; where a net's items are not known its carriers are drawn empty and the result says
how many (V4). A picture larger than the game draws in one piece (16384 pixels a side) is drawn
in tiles and joined; the zoom is never lowered without the player asking (V6).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["Picture", "picture", "MAX_SIDE", "DEFAULT_ZOOM", "DEFAULT_MARGIN"]

MAX_SIDE = 16384        # V6
DEFAULT_ZOOM = 64       # V5: pixels per cell, the sprites' own resolution
DEFAULT_MARGIN = 2      # V5


@dataclass(frozen=True)
class Picture(Result):
    """What the call returns (V1). ``drawn`` is False when the viewer could not start, with the
    reason in ``why`` (V8)."""
    drawn: bool = False
    path: str = ""
    size: tuple = (0, 0)            # pixels
    box: tuple = (0, 0, 0, 0)       # the cells shown (G5)
    zoom: int = DEFAULT_ZOOM
    empty_carriers: int = 0         # carriers drawn empty because their net's items are not known (V4)
    why: str = ""


def lane_items(layout, design=None) -> dict:
    """{carrier key: (left items, right items)} for V4: what the design puts on each lane."""
    # STUB: fk.judge.lanes.contents over the layout; a carrier of a net with unknown items is
    # left out and counted
    raise NotImplementedError


def picture(layout, path: str, *, design=None, box=None, zoom: int = DEFAULT_ZOOM,
            margin: int = DEFAULT_MARGIN, terrain=None, empty: bool = False,
            catalog=None) -> Picture:
    """Draw a layout and write an image file.

    ``box``: the cells to show (default: the layout's box plus ``margin``, V5). ``terrain``: a
    ``fk.terrain.Terrain`` for the ground (V3). ``empty``: draw the nets empty (V4). A build
    script may call this between steps on any layout it holds (V7); it never raises because the
    viewer cannot start (V8, B16).
    """
    # STUB: the prototype's picture.picture: blueprint of the layout through fk.layout.blueprint,
    # ground and terrain, build, paint lanes, screenshot in tiles, join, clear
    # TEST: V1 the call returns path, pixel size, box of cells and zoom
    # TEST: V3 every entity is at its origin cell and direction; terrain is drawn; cleared trees are left out
    # TEST: V4 belts are full of the net's items lane by lane; nothing moves; unknown nets are counted
    # TEST: V5 the defaults are the layout's box plus 2 cells and 64 pixels per cell
    # TEST: V6 a picture over 16384 pixels a side is tiled and joined at the asked zoom
    # TEST: V7 calling picture between steps changes no step's result
    # TEST: V8 with no game installed the call returns drawn=False and a reason
    # TEST: V9 the step wrapper does not save pictures
    raise NotImplementedError
