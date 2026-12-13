"""Ground: the cells the routes may not take, and the cells they may (M14, I1, M13, Z5, G14).

Leaf areas (an instance with no instance inside it that states an area) are ground nothing else
may take (M14); a net's pieces stand inside the stated area of the module it is written in (I1,
M13); an unpinned edge port's edge is chosen on its side of the instance's area (G14).
"""
from __future__ import annotations

from ..geom import cells as C


#: how far past everything the search may wander
_MARGIN = 8


def _unit_cells(layout, cat, owners_in):
    return [layout.cells(cat, e) for e in layout.entities.values() if owners_in(e)]


def _leaf_area_cells(design, node) -> set:
    """The cells of every instance that has no instance inside it and states an area (M14)."""
    parents = {i.parent for i in design.instances.values() if i.parent}
    out = set()
    for p, inst in design.instances.items():
        if p in parents or inst.area is None:
            continue
        a = inst.area.in_(node)
        if hasattr(a, "tuple"):
            out |= set(C.box_cells(a.tuple(node)))
        else:
            out |= set(a.cells(node))
    return out


def _area_cells(design, path, node):
    inst = design.instances.get(path)
    if inst is None or inst.area is None:
        return set()
    a = inst.area.in_(node)
    return set(C.box_cells(a.tuple(node))) if hasattr(a, "tuple") else set(a.cells(node))


def _scope_cells(design, scopes, node):
    """The cells the route pieces of nets written in ``scopes`` may stand on (I1, M13): the union
    of each scope's stated area (the nearest enclosing module that states one; the design's own
    box for the top level), in ``node``. None when a scope has no stated area above it: nothing
    bounds that net's pieces."""
    # TEST: I1 M13 a lane pair between two edge ports of the design's box lays no piece outside
    #       the box (tests/test_router_box.py)
    out = set()
    for scope in set(scopes):
        path, cells = scope, None
        while path:
            inst = design.instances.get(path)
            if inst is not None and inst.area is not None:
                cells = _area_cells(design, path, node)
                break
            path = inst.parent if inst is not None and inst.parent else ""
        if cells is None and not path:
            area = getattr(design, "area", None)
            if area is None:
                return None
            a = area.in_(node)
            cells = set(C.box_cells(a.tuple(node))) if hasattr(a, "tuple") else set(a.cells(node))
        out |= cells
    return out


def _choose_edge(design, layout, cat, conn, anchor, taken, cellsets=None):
    """An unpinned edge port's edge (G14): the cell of the instance's area on the port's side,
    with the cell across it free, nearest ``anchor`` (the other ends' centre; the area's centre
    with none), ties by cell. Returns ((x, y), side) or None."""
    port = design.ports[conn.port]
    side = (port.side or "")[:1]
    if side not in "nesw" or not side:
        return None
    area = _area_cells(design, port.instance, layout.node)
    if not area:
        return None
    dx, dy = C.side_step(side)
    best = None
    ax, ay = anchor if anchor is not None else (
        sum(c[0] for c in area) / len(area), sum(c[1] for c in area) / len(area))
    for c in sorted(area):
        out = (c[0] + dx, c[1] + dy)
        if out in area or out in taken or c in taken:
            continue
        here = (cellsets or {}).get(c)
        if here is not None and cat.size(here.name) != (1, 1):
            continue                      # the carried form meets a one-cell carrier only
        d = (abs(out[0] - ax) + abs(out[1] - ay), c)
        if best is None or d < best[0]:
            best = (d, c)
    return None if best is None else (best[1], side)
