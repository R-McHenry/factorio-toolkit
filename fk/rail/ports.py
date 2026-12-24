"""fk.rail.ports: the rail ports, rails and areas of a design as joints, pieces and cells in one system."""
from __future__ import annotations

from .track import Joint, Piece
from .track import off_grid as off_piece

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
    x, y, d = centre(e, node, cat)
    return Piece(e.name, int(x), int(y), d)


def centre(e, node, cat):
    """(x, y, direction) of an entity as the game has it."""
    d = e.piece.dir(node) or 0                          # none is written as north
    return *cat.centre_of(e.name, e.piece.xy(node), d), d


def off_grid(layout, cat):
    """[(key, (dx, dy))]: the rails of a layout that are off the two-tile grid, and how far (RL2)."""
    out = []
    for key, e in layout.entities.items():
        if e.piece.node is layout.node and cat.is_rail(e.name):
            by = off_piece(piece_of(e, layout.node, cat))
            if by != (0, 0):
                out.append((key, by))
    return out


def blame(moves):
    """Which instances to move (RL2): ``moves`` is [(instance path, (dx, dy))], what each rail in it asks for, (0, 0)
    where it is right. Of instances inside one another, the outermost all of whose rails ask for one move:
    [(path, move)]; the move is None where the rails of an instance ask for more than one."""
    asks = {}
    for path, by in moves:
        while path:
            asks.setdefault(path, set()).add(by)
            path = path.rsplit("/", 1)[0] if "/" in path else ""
    bad = {p for p, s in asks.items() if s != {(0, 0)}}
    whole = {p for p in bad if len(asks[p]) == 1}
    out = []
    for p in sorted(bad):
        if p in whole:
            if not any(p.startswith(b + "/") for b in whole):
                out.append((p, next(iter(asks[p]))))
        elif not any(b.startswith(p + "/") for b in bad):
            out.append((p, None))
    return out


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
