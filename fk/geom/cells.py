"""cells: the toolkit's integer cells, and the one place they meet the game.

The spec is ``SPEC.md`` part 2.

- **A cell** is ``(x, y)``, two integers, on the game's axes: +x east, +y south. Cell (x, y) is
  the game's tile (x, y).
- **A box** is a closed pair of cells ``(x0, y0, x1, y1)``: columns x0..x1 and rows y0..y1, both
  ends included.
- **A quarter turn clockwise** maps a cell (x, y), relative to the origin cell, to (-y, x).
- **An entity** is an origin cell and a direction. Facing north, one of width w covers columns
  ``-(w // 2) .. (w - 1) // 2`` from its origin, and its rows the same way from its height. At
  any other direction its footprint is that box turned about the origin cell.
- **An edge** is a cell and a side (``n``, ``e``, ``s`` or ``w``). Each edge has two names, one
  from the cell on each side of it; ``same_edge`` is the one helper that knows it.

**The game boundary.** ``cell_of``, ``centre_of`` and ``origin_of`` are the only conversion
between cells and the game's positions. There is no offset and no flip. ``centre2`` gives a
centre in doubled integers, for reach and distance sums; nothing stores one.

Pure, stdlib only.
"""
from __future__ import annotations

import math

DIR_STEPS = 16                       # the game's directions in a full turn
QUARTER = DIR_STEPS // 4
N, E, S, W = 0, QUARTER, 2 * QUARTER, 3 * QUARTER
SIDES = "nesw"                       # a side's index is its quarter turns from north
_STEP = ((0, -1), (1, 0), (0, 1), (-1, 0))

__all__ = ["DIR_STEPS", "QUARTER", "N", "E", "S", "W", "SIDES", "turn", "quarters", "turn_dir",
           "turn_side", "side_step", "side_of_dir", "dir_of_side", "box", "turn_box", "move_box",
           "box_cells", "box_size", "in_box", "union", "area", "area_text", "half_open",
           "from_half_open", "north_box", "footprint", "cell_of",
           "centre2", "centre_of", "origin_of", "other_name", "same_edge", "turn_edge",
           "edge_between", "whole"]


# -- turns ---------------------------------------------------------------------------------------

def turn(x, y, rot=1):
    """Cell or step (x, y) turned ``rot`` quarter turns clockwise about (0, 0)."""
    rot %= 4
    if rot == 0:
        return x, y
    if rot == 1:
        return -y, x
    if rot == 2:
        return -x, -y
    return y, -x


def quarters(d):
    """A direction (None reads as north) -> its quarter turns from north. A direction between
    the compass points has no footprint here (rails are out of scope)."""
    d = 0 if d is None else int(d) % DIR_STEPS
    if d % QUARTER:
        raise ValueError(f"direction {d} is between the compass points")
    return d // QUARTER


def turn_dir(d, rot=1):
    """A 16-way direction turned ``rot`` quarter turns clockwise."""
    return ((0 if d is None else int(d)) + QUARTER * rot) % DIR_STEPS


def turn_side(side, rot=1):
    return SIDES[(SIDES.index(side) + rot) % 4]


def side_step(side):
    """The step out of a cell across its ``side``."""
    return _STEP[SIDES.index(side)]


def side_of_dir(d):
    return SIDES[quarters(d)]


def dir_of_side(side):
    return SIDES.index(side) * QUARTER


# -- boxes ----------------------------------------------------------------------------------------

def box(ax, ay, bx, by):
    """The box holding two cells, in the order a box is written."""
    return min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)


AREA = "X0,Y0,X1,Y1, its first and last cells (X1 >= X0 and Y1 >= Y0)"


def whole(v, what="a cell"):
    """``v`` as an int where a cell, a step, a box or a direction is expected (G23): a whole
    number of any type comes back as an int; a fraction raises ValueError, never rounded."""
    if type(v) is int:
        return v
    try:
        i = int(v)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{what}: {v!r} is not a whole number (G23)") from None
    if i != v:
        raise ValueError(f"{what}: {v!r} is a fraction, which is never rounded (G23)")
    return i


def _whole(text):
    v = float(text)
    if v != int(v):
        raise ValueError(text)
    return int(v)


def area(text):
    """``X0,Y0,X1,Y1`` as a command, a build script or a file writes an area -> the box, its
    first and last cells. ValueError says the form; a fraction is an error."""
    try:
        v = [_whole(p) for p in str(text).split(",")]
    except (ValueError, OverflowError):
        v = ()
    if len(v) != 4 or v[2] < v[0] or v[3] < v[1]:
        raise ValueError(f"an area is {AREA}, got {text}")
    return tuple(v)


def area_text(b, sep=","):
    """A box as an area is written: ``x0,y0,x1,y1``."""
    if any(v != int(v) for v in b):
        raise ValueError(f"a box is whole cells, got {tuple(b)}")
    return sep.join(str(int(v)) for v in b)


def half_open(b):
    """A box as the code that is not yet on cells holds it: (x0, y0, x1 + 1, y1 + 1), the last
    column and row left out."""
    return b[0], b[1], b[2] + 1, b[3] + 1


def from_half_open(b):
    """The box of a half-open or fractional tile box (x0, y0, x1, y1): every cell it touches."""
    return math.floor(b[0]), math.floor(b[1]), math.ceil(b[2]) - 1, math.ceil(b[3]) - 1


def turn_box(b, rot=1):
    """A box turned about (0, 0)."""
    return box(*turn(b[0], b[1], rot), *turn(b[2], b[3], rot))


def move_box(b, dx, dy):
    return b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy


def box_cells(b):
    return [(x, y) for y in range(b[1], b[3] + 1) for x in range(b[0], b[2] + 1)]


def box_size(b):
    """(columns, rows) a box holds."""
    return b[2] - b[0] + 1, b[3] - b[1] + 1


def in_box(b, cell):
    return b[0] <= cell[0] <= b[2] and b[1] <= cell[1] <= b[3]


def union(a, b):
    return min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])


# -- entities --------------------------------------------------------------------------------------

def north_box(size):
    """The cells an entity of ``size`` (w, h) covers facing north, about its origin (0, 0)."""
    w, h = size
    if w < 1 or h < 1:
        raise ValueError(f"size {w}x{h}: an entity occupies at least one cell")
    return -(w // 2), -(h // 2), (w - 1) // 2, (h - 1) // 2


def footprint(cell, size, d=N):
    """The box an entity occupies: its origin ``cell``, its ``size`` (w, h) facing north, its
    direction."""
    return move_box(turn_box(north_box(size), quarters(d)), cell[0], cell[1])


def _lean2(size, d):
    """Twice the step from the origin cell's centre to the entity's centre: zero along an odd
    side, half a cell toward -x or -y (facing north) along an even one, turned with it."""
    w, h = size
    return turn(-(1 - w % 2), -(1 - h % 2), quarters(d))


# -- the game boundary -----------------------------------------------------------------------------

def cell_of(gx, gy):
    """A game position (a tile's, a cursor's) -> its cell."""
    return math.floor(gx), math.floor(gy)


def centre2(cell, size=(1, 1), d=N):
    """Twice an entity's game centre, in integers."""
    lx, ly = _lean2(size, d)
    return 2 * cell[0] + 1 + lx, 2 * cell[1] + 1 + ly


def centre_of(cell, size=(1, 1), d=N):
    """An entity's game position: what a blueprint or Lua takes."""
    x2, y2 = centre2(cell, size, d)
    return x2 / 2, y2 / 2


def origin_of(gx, gy, size=(1, 1), d=N):
    """An entity's origin cell from its game position, size and direction: the inverse of
    ``centre_of``. A position the size can't stand at is an error."""
    lx, ly = _lean2(size, d)
    x2, y2 = 2 * gx - 1 - lx, 2 * gy - 1 - ly
    if x2 != math.floor(x2) or y2 != math.floor(y2) or int(x2) % 2 or int(y2) % 2:
        raise ValueError(f"position ({gx}, {gy}) is not a centre of a {size[0]}x{size[1]} entity "
                         f"facing {0 if d is None else d}")
    return int(x2) // 2, int(y2) // 2


# -- edges -----------------------------------------------------------------------------------------

def other_name(edge):
    """An edge ((x, y), side) by its other name: the cell across it and the side facing back."""
    (x, y), side = edge
    dx, dy = side_step(side)
    return (x + dx, y + dy), turn_side(side, 2)


def same_edge(a, b):
    """Do two (cell, side) names name one edge?"""
    a = (tuple(a[0]), a[1])
    b = (tuple(b[0]), b[1])
    return a == b or other_name(a) == b


def turn_edge(edge, rot=1):
    """An edge turned about (0, 0): its cell and its side turn together."""
    (x, y), side = edge
    return turn(x, y, rot), turn_side(side, rot)


def edge_between(a, b):
    """The edge two neighbouring cells share, named from ``a``; None when they don't touch."""
    step = (b[0] - a[0], b[1] - a[1])
    return (tuple(a), SIDES[_STEP.index(step)]) if step in _STEP else None
