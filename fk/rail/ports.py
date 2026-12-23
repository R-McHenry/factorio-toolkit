"""fk.rail.ports: the rail ports, rails and areas of a design as joints, pieces and cells in one system."""
from __future__ import annotations

from .track import Joint, Piece

STEP = {"n": (0, -1), "e": (1, 0), "s": (0, 1), "w": (-1, 0)}


def joints(port, node):
    """[(way, the joint, heading out of the module)] of a rail port, a track each."""
    out = []
    for _lane, way, edges in port.tracks:
        got = [e.in_(node).at(node) for e in edges]
        side = got[0][1]
        x, y = max(c[0] for c, _ in got), max(c[1] for c, _ in got)
        out.append((way, Joint(x + (side == "e"), y + (side == "s"), "nesw".index(side) * 4)))
    return out


def leaves(port, node):
    """The joint a train crosses out of the module, heading out."""
    return next(j for way, j in joints(port, node) if way != "in")


def enters(port, node):
    """The joint a train crosses into the module, heading in."""
    return next(j for way, j in joints(port, node) if way != "out").back


def piece_of(e, node, cat):
    """A rail of a layout as a piece."""
    x, y = cat.centre_of(e.name, e.piece.xy(node), e.piece.dir(node))
    return Piece(e.name, int(x), int(y), e.piece.dir(node))


def within(area, node):
    """The test of a cell of ``node`` against an area."""
    a = area.in_(node)
    if hasattr(a, "tuple"):
        x0, y0, x1, y1 = a.tuple(node)
        return lambda c: x0 <= c[0] <= x1 and y0 <= c[1] <= y1
    held = a.cells(node)
    return lambda c: tuple(c) in held


def cells_of(area, node):
    a = area.in_(node)
    if hasattr(a, "tuple"):
        x0, y0, x1, y1 = a.tuple(node)
        return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    return set(a.cells(node))
