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


def _holders(design) -> set:
    """The instances that hold something to place in: an instance, or a net written in them."""
    return ({i.parent for i in design.instances.values() if i.parent}
            | {n.scope for n in design.nets.values() if getattr(n, "scope", "")})


def _leaf_area_cells(design, node) -> set:
    """The cells of every instance that holds nothing (``_holders``) and states an area (M14)."""
    parents = _holders(design)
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


def shut_cells(design, scope, node) -> set:
    """The cells of every module that states an area and does not hold ``scope``: a net written
    there places nothing on them (M14)."""
    return set().union(*(_area_cells(design, p, node) for p, i in design.instances.items()
                         if i.area is not None and not (scope == p or scope.startswith(p + "/"))))


def _scope_cells(design, scopes, node):
    """The cells the route pieces of nets written in ``scopes`` may stand on (I1, M13): the union
    of each scope's stated area (the nearest enclosing module that states one; the design's own
    box for the top level), in ``node``. None when a scope has no stated area above it: nothing
    bounds that net's pieces."""
    # TEST: I1 M13 a lane pair between two edge ports of the design's box places no piece outside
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


def pose(design, options, node, cat, lay, flat, stand, out):
    """The ground of call ``out`` (``Call``): the cells blocked (Z5, M14), the layout's box
    and the search's bounds, and the cells outside the nets' scopes inside the bounds blocked
    but where an end stands (I1, M13). (``problem.pose``'s ground block.)"""
    out.kept_off = frozenset(options.keep_off) | frozenset(options.obstacles.blocked)
    blocked = set(out.kept_off) | _leaf_area_cells(design, node)
    out.blocked = frozenset(blocked)
    out.no_underground = frozenset(options.obstacles.no_underground)
    out.ug_ends = tuple(options.obstacles.ug_ends)
    box = None
    for e in lay.entities.values():
        b = cat.box(e.name, e.cell, e.dir)
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]),
                                     max(box[2], b[2]), max(box[3], b[3]))
    pts = [p for g in out.groups.values() for c in g.conns for p in (
        [c.cells[0]] if c.cells else ([c.edge[0]] if c.edge else []))]
    # M16 (pass 56): the cells either side of every connector the call ends at (a cut port is no
    # end of the group as written, and a connector stands on nothing to widen the box)
    pts += [tuple(p) for k in sorted(getattr(flat, "connectors", None) or {})
            for p in (flat.connectors[k].src, flat.connectors[k].dst)]
    for x, y in pts:
        box = (x, y, x, y) if box is None else (min(box[0], x), min(box[1], y),
                                                max(box[2], x), max(box[3], y))
    box = box or (0, 0, 0, 0)
    lay.box = tuple(box)
    out.bounds = (box[0] - _MARGIN, box[1] - _MARGIN, box[2] + _MARGIN, box[3] + _MARGIN)
    # I1, M13, M14: a route piece is owned by its net, and a net stands in the module it is
    # written in: no piece is placed outside the stated area of that module (the design's own box
    # for a net of the top level). The cells past it inside the search's bounds are ground, all
    # but the cells an end of the call stands on (a machine, a fluid port's stand-in pipe; a belt
    # end at an edge port is a connector and stands on nothing, M16)
    allowed = _scope_cells(design, [g.scope for g in out.groups.values()], node)
    ends_at = set()
    for e in lay.entities.values():
        if e.key in stand or e.key in flat.machines:
            ends_at |= set(C.box_cells(cat.box(e.name, e.cell, e.dir)))
    x0, y0, x1, y1 = out.bounds
    if allowed is not None:
        outside = {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
                   if (x, y) not in allowed and (x, y) not in ends_at}
        out.blocked = frozenset(set(out.blocked) | outside)
    if True:
        # M14 (pass 43, card 0024): a net whose scope states a narrower area than the call's
        # (a net written inside a module, or the inside part of a joined net cut at the module's
        # edge port, ``ends._cut_modules``) has every cell of the bounds outside that area
        # blocked for it alone (the search's ``region_of``), so it is placed inside or not at all
        # TEST: M14 tests/test_router_p43_module_area.py a module with a machine inside: its
        #       net is placed inside its area, or the router says it does not fit
        # M14 (card 0032): a module that states an area is shut both ways: a net written outside
        # it places nothing inside its box (it meets it at its edge ports), nested boxes the same at
        # each level, but where the script names it in ``cross``; a net written inside places
        # nothing outside, but where it names it in ``leave``. (A leaf's area is ground to every
        # net already, above.)
        # TEST: M14 tests/test_router_p46_shut_box.py the outer leg places nothing in the box
        parents = _holders(design)
        boxed = [(p, _area_cells(design, p, node)) for p, i in sorted(design.instances.items())
                 if i.area is not None and p in parents]
        regions, shut = {}, {}
        part_scopes = flat.__dict__.get("_part_scopes", {}) or {}
        for name, fn in flat.nets.items():
            scope = getattr(fn, "scope", "") or ""
            written = part_scopes.get(name) or part_scopes.get(name.split("|")[0]) or {scope}
            cells = set()
            own = _scope_cells(design, [scope], node)
            if own is not None and allowed is not None and not own >= allowed \
                    and not options.may_leave(name, scope):
                cells |= {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
                          if (x, y) not in own and (x, y) not in ends_at}
            for path, area in boxed:
                if any(w == path or w.startswith(path + "/") for w in written):
                    continue                    # a net of it is written inside it
                if options.may_cross(name, scope, path):
                    continue
                add = area - ends_at
                if add:
                    cells |= add
                    shut.setdefault(name, []).append((path, area))
            if cells:
                regions[name] = frozenset(cells)
        flat.__dict__["_shut"] = shut
        flat.__dict__["_regions"] = regions

