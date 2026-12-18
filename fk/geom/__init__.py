"""fk.geom: geometry in whole cells (SPEC part 2).

- ``cells``     plain integer arithmetic: turns, boxes, footprints, edges (G1-G3, G5, G9, G11,
                G12, G16)
- ``transform`` values that carry their coordinate system: ``Node`` (a system), ``Transform``
                (``@(x, y, rot r)``), ``Cell``, ``Step``, ``Dir``, ``Edge``, ``Box``, ``Cells``,
                ``Piece`` (an entity record) (G8-G10, G13-G15, G17, G18, G20-G24)
- ``frame``     an area as a set of cells: a box or a shape about an origin (G4, G25)
- ``reach``     reach and distance, worked out when needed and never stored (G6)
- ``boundary``  the one conversion between cells and the game (G7, G19, G23)

Rails are left out.
"""
from . import cells, transform, frame
from .transform import (Mismatch, KindError, Transform, IDENTITY, Node, tree, Cell, Step, Dir,
                        Edge, Box, Cells, Piece)

__all__ = ["cells", "transform", "frame", "Mismatch", "KindError", "Transform", "IDENTITY",
           "Node", "tree", "Cell", "Step", "Dir", "Edge", "Box", "Cells", "Piece"]

# TEST: G1 no value of this package holds a half or a fraction
# TEST: G2 +x is east and +y is south: cells.side_step('e') == (1, 0), side_step('s') == (0, 1)
# TEST: G3 G5 an area reads and prints as X0,Y0,X1,Y1 with both ends included
# TEST: G4 a cell is in a shape when its centre is on or inside the polygon (frame.Frame)
# TEST: G8 G9 G10 a rotation leaves the origin put; a quarter turn maps (x, y) to (-y, x)
# TEST: G11 G12 the origins of a 3x3, a 2x2 and a 1x2 entity; a footprint turns about the origin
# TEST: G13 G14 G15 an edge has one name to write; direction comes from the thing's own words
# TEST: G16 cells.same_edge is the one helper that knows a cell's east edge is its neighbour's west
# TEST: G17 G18 placing a layout into another turns every entity record's cell and adds to its direction
# TEST: G20 Cell - Cell is a Step; Cell + Cell raises KindError
# TEST: G21 G22 G24 values of two systems do not combine; numbers are read by naming the system
# TEST: G23 a fraction where a cell is expected raises and is never rounded
# TEST: G25 an origin may stand outside its area; no area is a width and height
# TEST: G26 a design compiled at turns 0-3 gives four layouts that are exact rotations (compile level)
