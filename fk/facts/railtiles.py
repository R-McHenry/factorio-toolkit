"""The tiles a rail piece takes (2.1.32). The catalog gave a curve its bounding box in one
orientation (curved-rail-b 2x2, curved-rail-a 2x4, a diagonal straight 2x2), so the router
placed belts on tiles a curve takes, the game refused the curve, and a station column lost its
turn onto the lane. Measured on the lab (2.1.24): each piece in each direction, every tile
within 6 of it a transport belt cannot be placed on. Elevated rails take no ground tile."""
from fk.geom import boundary     # the game's positions meet cells only there (G7)

#: 2.1.32: the tiles a rail piece takes, measured on 2.1.24 (a belt can't stand on them),
#: by its direction (16-way, as the game stores it), relative to the floor of its centre
RAIL_TILES = {
    'curved-rail-a': {
        0: ((-2, -3), (-2, -2), (-2, -1), (-1, -4), (-1, -3), (-1, -2), (-1, -1), (-1, 0), (-1, 1), (0, -2), (0, -1), (0, 0), (0, 1)),
        2: ((-1, -2), (-1, -1), (-1, 0), (-1, 1), (0, -4), (0, -3), (0, -2), (0, -1), (0, 0), (0, 1), (1, -3), (1, -2), (1, -1)),
        4: ((-2, -1), (-2, 0), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0), (1, -2), (1, -1), (1, 0), (2, -2), (2, -1), (3, -1)),
        6: ((-2, -1), (-2, 0), (-1, -1), (-1, 0), (0, -1), (0, 0), (0, 1), (1, -1), (1, 0), (1, 1), (2, 0), (2, 1), (3, 0)),
        8: ((-1, -2), (-1, -1), (-1, 0), (-1, 1), (0, -2), (0, -1), (0, 0), (0, 1), (0, 2), (0, 3), (1, 0), (1, 1), (1, 2)),
        10: ((-2, 0), (-2, 1), (-2, 2), (-1, -2), (-1, -1), (-1, 0), (-1, 1), (-1, 2), (-1, 3), (0, -2), (0, -1), (0, 0), (0, 1)),
        12: ((-4, 0), (-3, 0), (-3, 1), (-2, -1), (-2, 0), (-2, 1), (-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 0), (1, -1), (1, 0)),
        14: ((-4, -1), (-3, -2), (-3, -1), (-2, -2), (-2, -1), (-2, 0), (-1, -2), (-1, -1), (-1, 0), (0, -1), (0, 0), (1, -1), (1, 0)),
    },
    'curved-rail-b': {
        0: ((-3, -2), (-2, -3), (-2, -2), (-2, -1), (-2, 0), (-1, -2), (-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 0), (0, 1), (0, 2), (1, 0), (1, 1)),
        2: ((-2, 0), (-2, 1), (-1, -1), (-1, 0), (-1, 1), (-1, 2), (0, -2), (0, -1), (0, 0), (0, 1), (1, -3), (1, -2), (1, -1), (1, 0), (2, -2)),
        4: ((-3, 0), (-2, -1), (-2, 0), (-2, 1), (-1, -2), (-1, -1), (-1, 0), (-1, 1), (0, -2), (0, -1), (0, 0), (1, -3), (1, -2), (1, -1), (2, -2)),
        6: ((-3, -1), (-2, -2), (-2, -1), (-2, 0), (-1, -2), (-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 0), (0, 1), (1, 0), (1, 1), (1, 2), (2, 1)),
        8: ((-2, -2), (-2, -1), (-1, -3), (-1, -2), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0), (0, 1), (1, -1), (1, 0), (1, 1), (1, 2), (2, 1)),
        10: ((-3, 1), (-2, -1), (-2, 0), (-2, 1), (-2, 2), (-1, -2), (-1, -1), (-1, 0), (-1, 1), (0, -3), (0, -2), (0, -1), (0, 0), (1, -2), (1, -1)),
        12: ((-3, 1), (-2, 0), (-2, 1), (-2, 2), (-1, -1), (-1, 0), (-1, 1), (0, -2), (0, -1), (0, 0), (0, 1), (1, -2), (1, -1), (1, 0), (2, -1)),
        14: ((-3, -2), (-2, -3), (-2, -2), (-2, -1), (-1, -2), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0), (0, 1), (1, -1), (1, 0), (1, 1), (2, 0)),
    },
    'half-diagonal-rail': {
        0: ((-2, -2), (-2, -1), (-1, -2), (-1, -1), (-1, 0), (-1, 1), (0, -2), (0, -1), (0, 0), (0, 1), (1, 0), (1, 1)),
        2: ((-2, 0), (-2, 1), (-1, -2), (-1, -1), (-1, 0), (-1, 1), (0, -2), (0, -1), (0, 0), (0, 1), (1, -2), (1, -1)),
        4: ((-2, -1), (-2, 0), (-2, 1), (-1, -1), (-1, 0), (-1, 1), (0, -2), (0, -1), (0, 0), (1, -2), (1, -1), (1, 0)),
        6: ((-2, -2), (-2, -1), (-2, 0), (-1, -2), (-1, -1), (-1, 0), (0, -1), (0, 0), (0, 1), (1, -1), (1, 0), (1, 1)),
    },
    'straight-rail': {
        0: ((-1, -1), (-1, 0), (0, -1), (0, 0)),
        2: ((-2, 0), (-1, -1), (-1, 0), (-1, 1), (0, -2), (0, -1), (0, 0), (1, -1)),
        4: ((-1, -1), (-1, 0), (0, -1), (0, 0)),
        6: ((-2, -1), (-1, -2), (-1, -1), (-1, 0), (0, -1), (0, 0), (0, 1), (1, 0)),
    },
}


def corner(direction):
    """A rail's game position is a corner of its origin cell, and which corner turns with it: the cell's
    north-west one facing north to east-north-east, then clockwise. So a rail turns with its module as
    everything else does (G8, G11)."""
    return ((0, 0), (1, 0), (1, 1), (0, 1))[int(direction or 0) % 16 // 4]


def shape(name, direction):
    """The cells ``name`` facing ``direction`` takes, as steps from its record cell (the cell of
    its game position), or None for a piece not measured."""
    shape = RAIL_TILES.get(name)
    if shape is None:
        return None
    d = int(direction or 0) % 16
    d -= d % 2
    if d not in shape:
        d %= 8
    return shape[d]


def cells_at(name, cell, direction):
    """The cells ``name`` with record ``cell`` (its game position, whole numbers) facing
    ``direction`` takes, or None for a piece not measured."""
    steps = shape(name, direction)
    if steps is None:
        return None
    x, y = cell
    return {(x + dx, y + dy) for dx, dy in steps}


def tiles(name, x, y, direction):
    """The tiles ``name`` at game position (x, y) facing ``direction`` takes, or None for a piece
    not measured: the router's form, from the cell under the position (``boundary.cell_of``, G7)."""
    return cells_at(name, boundary.cell_of(x, y), direction)
