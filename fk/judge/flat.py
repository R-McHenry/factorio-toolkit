"""The flat design the judge is handed (J7).

Every entity and every route piece of a layout, with each connection's port resolved to the
cells or the edge it stands on, in the layout's own system. Module boundaries change nothing the
judge finds: nets that meet at a port are one net here (``Net.joined``), and a port in the
middle of a joined net is a place on a belt, not an end.

A connection stands on:

- a **cell port** (``cells``): an inserter outside the module takes from one of those cells or
  drops into one; the machine is whatever entity of the layout stands on them (``machine`` is
  the key the design names, when it names one);
- an **edge port** (``edge``, named from the module's inside cell): a belt or pipe crosses that
  edge. Seen from outside the module (``inner`` false) the route's end is on the cell across the
  edge; seen from inside (``inner`` true: the net is written inside the port's own module) it
  is on the inside cell.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from ..design.model import CELL, CONSUMER, DRIVER, EDGE
from ..geom import cells as _cells

__all__ = ["FlatConn", "FlatNet", "Flat", "flatten", "across", "lane_of", "lane_plan",
           "meeting_ports"]


@dataclass(frozen=True)
class FlatConn:
    """One connection, resolved: where it stands and what it is owed."""
    net: str
    port: str
    role: str
    items: tuple
    cells: tuple = ()               # a cell port's cells, or the machine's cells behind it
    edge: tuple | None = None       # ((x, y), side) for an edge port, named from the inside cell
    lane: str | None = None
    way: str | None = None
    figure: float = 0.0             # from the ask table (A3)
    intermittent: bool = False
    machine: str | None = None      # the entity key the port stands on
    fluid: bool = False
    inner: bool = False             # the net is written inside the port's own module
    part: str = ""                  # the path of the net (before joining) the connection is in
    source: str = ""                # where the figure came from (ask table row's source)


@dataclass(frozen=True)
class FlatNet:
    net: str                        # the joined net's path
    parts: tuple                    # the paths of the nets that were joined into it
    connections: tuple              # (FlatConn, ...): the outermost ones only
    reach: str | None
    total: float
    fluid: bool = False
    limited: bool = False
    supply: float | None = None     # what its drivers supply (the ask table's); None: unbounded
    need: float | None = None
    scope: str = ""                 # the shallowest scope among its parts
    lanes: dict | None = None       # {"L": items, "R": items} the net's ports put on each lane
    lane_ports: tuple = ()          # ((port, way, inner cell, outer cell), ...) of its two-lane ports
    sushi: bool = False             # N7: owes joining only (N10)
    limit: str | None = None        # N8: the text of its `limited`, shown where it is reported


@dataclass(frozen=True)
class Flat:
    layout: object                  # fk.layout.Layout
    nets: tuple                     # (FlatNet, ...)
    unit: str = ""                  # when judging one unit alone: its path (A8)

    def net(self, name):
        for n in self.nets:
            if n.net == name or name in n.parts:
                return n
        return None

    def canon(self) -> dict:
        """{every part's path: the joined net's path}."""
        return {p: n.net for n in self.nets for p in n.parts}


def across(edge):
    """The cell across an edge named ``((x, y), side)``."""
    (x, y), side = edge
    dx, dy = _cells.side_step(side)
    return (x + dx, y + dy)


def lane_of(text):
    """"L" or "R" from a port's lane word, or None."""
    t = (text or "").strip().lower()
    return {"l": "L", "left": "L", "r": "R", "right": "R"}.get(t)


def _flat_items(items):
    out = []
    for i in items or ():
        if isinstance(i, (tuple, list)):
            out.extend(i)
        else:
            out.append(i)
    return tuple(dict.fromkeys(str(i) for i in out))


def meeting_ports(design, members) -> set:
    """The ports where two nets of ``members`` meet (J7): a place on a belt, not an end. A port
    named by more than one of them is where they meet when it is a driver in one and a consumer
    in another, or seen from inside its module by one and from outside by another. Named by
    several in one role from one side (a design's port `in iron-ore | copper-ore` driving net
    `fe` and net `cu`), it is one end of them all. Before, every port named twice was taken as a
    meeting point, and such a group had no driver at all (router pass 18)."""
    # TEST: N1 J7 tests/test_judge_pass18_shared_end.py
    rows: dict = {}
    for m in members:
        for c in m.connections:
            port = design.ports.get(c.port)
            inner = bool(port is not None and port.instance == m.scope)
            rows.setdefault(c.port, []).append((c.role, inner))
    return {p for p, rs in rows.items() if len(rs) > 1 and len(set(rs)) > 1}


def lane_plan(design, parts):
    """The lanes the ports of a joined net state (F1, M20): ``({"L": frozenset of items, "R":
    frozenset of items}, [clash text])``. A port written ``in a | b`` puts a on the left lane and
    b on the right, looking along the flow, whichever way the flow runs through the port. The
    plan is the union over every port of the net, a port in the middle of a joined net
    included. It is None where no port of the net states two lanes; a clash (an item the ports
    put on both lanes) says which ports and gives no plan."""
    left, right, who = {}, {}, {}
    for path in sorted(parts):
        net = design.nets.get(path)
        if net is None:
            continue
        for c in net.connections:
            port = design.ports.get(c.port)
            if port is None or port.fluid or port.kind not in (EDGE, CELL) \
                    or len(port.items or ()) != 2:
                continue
            lo, hi = _flat_items(port.items[:1]), _flat_items(port.items[1:])
            if not lo or not hi or set(lo) & set(hi):
                continue
            for item in lo:
                left.setdefault(item, set()).add(c.port)
            for item in hi:
                right.setdefault(item, set()).add(c.port)
    if not left and not right:
        return None, []
    clash = [f"{item} is on the left lane at {', '.join(sorted(left[item]))} and on the right "
             f"lane at {', '.join(sorted(right[item]))}" for item in sorted(set(left) & set(right))]
    if clash:
        return None, clash
    return {"L": frozenset(left), "R": frozenset(right)}, []


def lane_ports(design, parts, node):
    """((port path, way, inner cell, outer cell), ...): the edge ports of a joined net that state
    two lanes, with the cell of the module's own edge cell and the cell across the edge, where
    the belt of the net stands (F1, M20)."""
    out, seen = [], set()
    for path in sorted(parts):
        net = design.nets.get(path)
        if net is None:
            continue
        for c in net.connections:
            port = design.ports.get(c.port)
            if port is None or c.port in seen or port.fluid or port.kind != EDGE \
                    or len(port.items or ()) != 2:
                continue
            lo, hi = _flat_items(port.items[:1]), _flat_items(port.items[1:])
            if not lo or not hi or set(lo) & set(hi):
                continue
            v = design.resolved(c.port)
            if v is None:
                continue
            edge = v.in_(node).at(node)
            seen.add(c.port)
            out.append((c.port, port.way, edge[0], across(edge)))
    return tuple(out)


def _in_unit(path, unit):
    return path == unit or path.startswith(unit + "/")


def flatten(design, layout, table, unit: str | None = None, edges=None) -> Flat:
    """A design, a layout and the ask table -> the flat design.

    With ``unit``, only the nets of that unit, with the unit's own ports as the outermost
    connections; each keeps the figure the ask table gives it, so the basis is the same alone
    and in place (A8).

    ``edges`` ({port path: Edge}) are the edges the router chose for unpinned ports (G14,
    ``RouteRec.edges``): an unpinned port stands on the edge chosen for it.
    """
    # TEST: J7 judging the flat design of a module tree and of the same entities with no modules
    #       gives the same rows
    # TEST: A8 a unit judged alone and in place gets the same figures
    node = layout.node if layout.node is not None else design.root
    groups: dict = {}
    for path in sorted(design.nets):
        n = design.nets[path]
        if unit and not _in_unit(n.scope, unit):
            continue
        groups.setdefault(n.joined or n.path, []).append(n)
    nets = []
    for name in sorted(groups):
        members = groups[name]
        meets = meeting_ports(design, members)
        conns = []
        shared = {}                               # a port two parts share as one end: its conn
        for m in members:
            for c in m.connections:
                if c.port in meets:
                    continue                      # a port two parts meet at: a place on a belt
                port = design.ports.get(c.port)
                row = table.of(m.path, c.port) if table is not None else None
                if row is None and table is not None and name != m.path:
                    row = table.of(name, c.port)
                cells = ()
                edge = None
                if port is not None:
                    v = design.resolved(c.port) if (port.kind in (EDGE, CELL)) else None
                    if v is not None:
                        v = v.in_(node)
                        if port.kind == EDGE:
                            edge = v.at(node)
                        else:
                            cells = tuple(sorted(v.cells(node)))
                    elif port.kind == EDGE and edges and edges.get(c.port) is not None:
                        # G14 J1: an unpinned port, on the edge the router chose for it
                        edge = edges[c.port].at(node)
                items = _flat_items(c.items or (row.items if row else ()) or
                                    (port.items if port else ()))
                figure = float(row.figure) if row is not None else float(c.rate or 0.0)
                inter = bool(c.intermittent or (row is not None and row.intermittent))
                conn = FlatConn(
                    net=name, port=c.port, role=c.role, items=items, cells=cells, edge=edge,
                    lane=lane_of(port.lane) if port else None,
                    way=port.way if port else None, figure=figure, intermittent=inter,
                    machine=port.machine if port else None,
                    fluid=bool(m.fluid or (port.fluid if port else False)),
                    inner=bool(port is not None and port.instance == m.scope),
                    part=m.path, source=row.source if row is not None else "")
                k = shared.get(c.port)
                if k is not None:
                    # N1, J7: one end of two parts (a design's port `in a | b` driving two nets):
                    # one connection, its items and figures summed
                    was = conns[k]
                    conns[k] = dataclasses.replace(
                        was, items=tuple(dict.fromkeys(was.items + conn.items)),
                        figure=was.figure + conn.figure,
                        intermittent=was.intermittent and conn.intermittent)
                    continue
                shared[c.port] = len(conns)
                conns.append(conn)
        total = _total(table, members, conns)
        asks = [table.net(m.path) for m in members] if table is not None else []
        asks = [a for a in asks if a is not None]
        supply = None
        need = None
        if asks:
            sup = [a.supply for a in asks]
            nee = [a.need for a in asks]
            supply = None if any(s is None for s in sup) else max(sup)
            need = None if any(s is None for s in nee) else max(nee)
        nets.append(FlatNet(
            net=name, parts=tuple(sorted(m.path for m in members)), connections=tuple(conns),
            reach=next((m.reach for m in members if m.reach), None), total=total,
            fluid=any(m.fluid for m in members), limited=any(m.limited for m in members),
            supply=supply, need=need, lanes=lane_plan(design, [m.path for m in members])[0],
            lane_ports=lane_ports(design, [m.path for m in members], node),
            sushi=any(getattr(m, "sushi", False) for m in members),
            limit=next((m.limit for m in members if getattr(m, "limit", None) is not None), None),
            scope=min((m.scope for m in members), key=lambda s: (s.count("/"), s))))
    return Flat(layout, tuple(nets), unit or "")


def _total(table, members, conns):
    """The joined net's total: the largest of its parts' (a flow passes every part in series);
    without an ask table, what its consumers ask."""
    got = []
    if table is not None:
        for m in members:
            a = table.net(m.path)
            if a is not None:
                got.append(float(a.total))
    if not got:
        return sum(c.figure for c in conns if c.role == CONSUMER and not c.intermittent)
    total = max(got)
    # P1, J7: a joined net owes all its connections together no more than its own ends draw and
    # give: across a module crossing whose two ports state different figures (A5), the larger
    # part's total is not the flat net's. Over-building a module (its port written above what
    # the outer consumers take, or its input above what the outer drivers give) costs nothing
    # (the owner, 2026-12-13: "There ideally should not be friction in overdelivering at each
    # point")
    # TEST: A4 P1 a module port written above the outer consumer's draw leaves the net complete
    steady = [c for c in conns if not c.intermittent]
    need = [c.figure for c in steady if c.role == CONSUMER]
    supply = [c.figure for c in steady if c.role == DRIVER]
    if any(f > 0 for f in need):
        total = min(total, sum(need))
    if supply and all(f > 0 for f in supply):      # a driver of 0 is unbounded (an open head)
        total = min(total, sum(supply))
    return total
