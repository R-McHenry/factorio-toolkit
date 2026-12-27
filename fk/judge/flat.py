"""The flat design the judge is handed (J7).

Every entity and every route piece of a layout, with each connection's port resolved to the
cells or the edge it stands on, in the layout's own system. Module boundaries change nothing the
judge finds but where a module is read at its ports: a Literal behind ports (``shut``), and a
buffer from outside (``Flat.held``). Nets that meet at a port are one net here
(``Net.joined``), and a port in the
middle of a joined net is a place on a belt, not an end. So are two ports that kiss: a driver
and a consumer of one net on one edge, the driver's items crossing it the way the consumer
takes them (``kissing``; a merge's ports, a module's out port on another's in port).

A connection stands on:

- a **cell port** (``cells``): an inserter outside the module takes from one of those cells or
  drops into one; the machine is whatever entity of the layout stands on them (``machine`` is
  the key the design names, when it names one). At a module read at its ports (``at_port``) the
  connection stands on the port itself, as at a chest, whatever the module has there;
- an **edge port** (``edge``, named from the module's inside cell): a belt or pipe crosses that
  edge. Seen from outside the module (``inner`` false) the route's end is on the cell across the
  edge; seen from inside (``inner`` true: the net is written inside the port's own module) it
  is on the inside cell.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from ..design.model import CELL, CONSUMER, DRIVER, EDGE, LITERAL, STACK
from ..geom import cells as _cells

__all__ = ["FlatConn", "FlatNet", "Flat", "flatten", "givers", "across", "lane_of",
           "meeting_ports", "shut", "read_at_ports", "stops", "held", "within", "crossing",
           "kissing"]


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
    module: str = ""                # the path of the module whose port it is
    at_port: str = ""               # a cell port of a module read at its ports: "buffer" where
                                    # the flow is cut there (M34), else "literal" (J10)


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
    sushi: bool = False             # N7: owes joining only (N10)
    limit: str | None = None        # N8: the text of its `limited`, shown where it is reported
    kissed: tuple = ()              # the ports of its ends that kiss (G14, J7), left out above


@dataclass(frozen=True)
class Flat:
    layout: object                  # fk.layout.Layout
    nets: tuple                     # (FlatNet, ...)
    unit: str = ""                  # when judging one unit alone: its path (A8)
    shut: dict = dataclasses.field(default_factory=dict, compare=False)     # ``shut(design)``
    stops: tuple = dataclasses.field(default=(), compare=False)     # ``stops(design, ...)``
    held: dict = dataclasses.field(default_factory=dict, compare=False)     # ``held(nets)``

    def net(self, name):
        for n in self.nets:
            if n.net == name or name in n.parts:
                return n
        return None

    def canon(self) -> dict:
        """{every part's path: the joined net's path}."""
        return {p: n.net for n in self.nets for p in n.parts}

    def inside(self, a, b) -> bool:
        """Are entities ``a`` and ``b`` (keys) both of one module's Literals behind ports (J10)?"""
        es = self.layout.entities
        if not self.shut or a not in es or b not in es:
            return False
        none = frozenset()
        return bool(self.shut.get(es[a].owner, none) & self.shut.get(es[b].owner, none))


def shut(design) -> dict:
    """{path of a Literal: the paths of the modules whose ports speak for it}, for each Literal
    behind ports (J10): a module round it has a port, and neither that module nor one between
    writes a net, so the ports say what the module takes and gives. A net written in a module
    asks for its inside to be read. (The mates of a Stack's cells are not written.)"""
    # TEST: J10 tests/test_judge_ports.py
    at = design.instances
    ported = {p.instance for p in design.ports.values() if p.kind in (EDGE, CELL)}
    netted = {n.scope for n in design.nets.values()
              if n.scope not in at or at[n.scope].kind != STACK}
    out = {}
    for path, i in at.items():
        if i.kind != LITERAL:
            continue
        mods, up = set(), i.parent or ""
        while up not in netted:
            if up in ported:
                mods.add(up)
            if not up:
                break
            up = (at[up].parent or "") if up in at else ""
        if mods:
            out[path] = frozenset(mods)
    return out


def read_at_ports(design) -> dict:
    """{path of a module: "buffer" | "literal"}: the modules a net outside them is judged at the
    ports of alone. A buffer's flow is cut at its ports, whatever its inside is (M34); a Literal
    behind ports is taken at its ports' word (``shut``, J10). Kept on the design."""
    got = design.__dict__.get("_read_at_ports")
    if got is None:
        got = {m: "literal" for ms in shut(design).values() for m in ms if m}
        got.update({p: "buffer" for p, i in design.instances.items() if i.buffer})
        object.__setattr__(design, "_read_at_ports", got)       # a cache of this value
    return got


def within(owner, module) -> bool:
    """Is an entity's ``owner`` the module at path ``module``, or an instance in it?"""
    return owner == module or owner.startswith(module + "/")


def stops(design, node, closed, edges=None) -> tuple:
    """((cells, inside cells or None, lane or None, buffer or None), ...): where items are
    followed no further. Where a net's items come to an ``in`` port of a Literal behind ports
    (``closed``: ``shut``, J10): at an edge port, from the cell outside onto the one inside; at a
    cell port, from its cells on into the module (None). At an edge port of a buffer nothing is
    followed either way (M34): from the cell outside onto the one inside and back."""
    mods = {m for ms in closed.values() for m in ms}
    out = []
    for n in design.nets.values():
        for c in n.connections:
            port = design.ports.get(c.port)
            if port is None:
                continue
            buf = design.buffer_of(c.port)
            if buf is None and (c.role != CONSUMER or port.instance not in mods):
                continue
            fc = _conn(design, node, n.path, n, c, None, edges)
            if fc.edge is not None:
                a, b = (across(fc.edge),), (tuple(fc.edge[0]),)
                out.append((a, b, fc.lane, buf))
                if buf is not None:
                    out.append((b, a, fc.lane, buf))
            elif fc.cells and buf is None:
                out.append((fc.cells, None, fc.lane, None))
    return tuple(dict.fromkeys(out))


def held(nets) -> dict:
    """{cell: {module path: "buffer" | "literal"}}: the cells of the cell ports that nets outside
    end at, of the modules read at their ports. A belt of the module's there is what a chest is
    to a hand from outside: it takes what is put in and gives what the port says (``lanes``)."""
    out: dict = {}
    for fn in nets:
        for c in fn.connections:
            if c.at_port and not c.fluid:
                for x in c.cells:
                    out.setdefault(x, {})[c.module] = c.at_port
    return out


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
    several parts in one role from one side, it is one end of them all, not a place they meet:
    taking every port named twice as a meeting point left such a group with no driver at all
    (router pass 18)."""
    # TEST: N1 J7 tests/test_judge_pass18_shared_end.py
    rows: dict = {}
    for m in members:
        for c in m.connections:
            port = design.ports.get(c.port)
            inner = bool(port is not None and port.instance == m.scope)
            rows.setdefault(c.port, []).append((c.role, inner))
    return {p for p, rs in rows.items() if len(rs) > 1 and len(set(rs)) > 1}


def crossing(conn):
    """The way items cross an edge connection: ``(from cell, to cell)``, or None for a cell port
    or an edge not yet chosen. An ``out`` port hands items across its edge from its inside cell,
    an ``in`` port takes them across from the cell outside (G13, G15), whichever side the net is
    written on."""
    if conn.edge is None or conn.way not in ("in", "out"):
        return None
    inside = tuple(conn.edge[0])
    out = across(conn.edge)
    return (inside, out) if conn.way == "out" else (out, inside)


def _lanes(conn):
    return {conn.lane} if conn.lane else {"L", "R"}


def kissing(conns) -> set:
    """The indices of ``conns`` (one net's) that kiss (G14, J7): a driver and a consumer on one
    edge, the driver's items crossing it the way the consumer takes them, are joined by that
    crossing alone, with nothing standing between them: a place on a belt, not two ends. Every
    driver and consumer crossing one edge one way kiss when the drivers' lanes are the
    consumers' (a lane each into a whole belt; a whole belt into a whole belt; a lane into the
    same lane); where they are not, they stay ends and are judged as they stand."""
    # TEST: J7 G14 tests/test_merge_p39_kiss.py an in and an out port on one edge route with no piece
    by = {}
    for k, c in enumerate(conns):
        x = crossing(c)
        if x is not None:
            by.setdefault(x, []).append(k)
    out = set()
    for ks in by.values():
        d = [conns[k] for k in ks if conns[k].role == DRIVER]
        c = [conns[k] for k in ks if conns[k].role == CONSUMER]
        if not d or not c:
            continue
        if set().union(*map(_lanes, d)) == set().union(*map(_lanes, c)):
            out |= set(ks)
    return out


def _in_unit(path, unit):
    return path == unit or path.startswith(unit + "/")


#: the flat designs made last (``flatten``), by the objects they were made from: a design, a table
#: and a node are values (each change makes a new object), and a flat design reads of the layout
#: only its node, so one flattening serves every layout of that node (pass 46: the router asks the
#: judge about one net at a time; the flattening of a 300-net design was 0.3 s a question)
_FLAT: dict = {}
_FLAT_MAX = 8


def flatten(design, layout, table, unit: str | None = None, edges=None, nets=None) -> Flat:
    """A design, a layout and the ask table -> the flat design (``_flatten``), made once for the
    same design, table and node objects, unit and nets, where no chosen edges are given."""
    if edges:
        return _flatten(design, layout, table, unit, edges, nets)
    node = layout.node if layout.node is not None else design.root
    key = (id(design), id(table), id(node), unit or "",
           None if nets is None else frozenset(nets))
    got = _FLAT.get(key)
    if got is None or got[0] is not design or got[1] is not table or got[2] is not node:
        base = _flatten(design, layout, table, unit, None, nets)
        got = (design, table, node, base)
        _FLAT[key] = got
        while len(_FLAT) > _FLAT_MAX:
            _FLAT.pop(next(iter(_FLAT)))
    base = got[3]
    out = dataclasses.replace(base, layout=layout)
    object.__setattr__(out, "_base", base)      # where readings of it keep what they derive
    return out


def _flatten(design, layout, table, unit: str | None = None, edges=None, nets=None) -> Flat:
    """A design, a layout and the ask table -> the flat design.

    With ``unit``, only the nets of that unit, with the unit's own ports as the outermost
    connections; each keeps the figure the ask table gives it, so the basis is the same alone
    and in place (A8).

    ``edges`` ({port path: Edge}) are the edges the router chose for unpinned ports (G14,
    ``RouteRec.edges``): an unpinned port stands on the edge chosen for it.

    ``nets`` (a set of net paths): only those nets, joined among themselves; a port where one
    of them meets a net left out is an end (the router's reading of one part of a joined net,
    ``calls.part_carried``).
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
        if nets is not None and path not in nets:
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
                conn = _conn(design, node, name, m, c, table, edges)
                k = shared.get(c.port)
                if k is not None:
                    # N1, J7: one port that two parts of this joined net name in one role from
                    # one side is one end of the joined net: one connection, its items and
                    # figures summed
                    was = conns[k]
                    conns[k] = dataclasses.replace(
                        was, items=tuple(dict.fromkeys(was.items + conn.items)),
                        figure=was.figure + conn.figure,
                        intermittent=was.intermittent and conn.intermittent)
                    continue
                shared[c.port] = len(conns)
                conns.append(conn)
        # J7 G14: a driver and a consumer kissing on one edge are a place on a belt
        kiss = kissing(conns)
        kissed = tuple(sorted(conns[k].port for k in kiss))
        if kiss:
            conns = [c for k, c in enumerate(conns) if k not in kiss]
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
            supply=supply, need=need,
            sushi=any(getattr(m, "sushi", False) for m in members),
            limit=next((m.limit for m in members if getattr(m, "limit", None) is not None), None),
            scope=min((m.scope for m in members), key=lambda s: (s.count("/"), s)),
            kissed=kissed))
    closed = shut(design)
    return Flat(layout, tuple(nets), unit or "", closed, stops(design, node, closed, edges),
                held(nets))


def _conn(design, node, name, m, c, table=None, edges=None) -> FlatConn:
    """Connection ``c`` of net ``m``, a part of the joined net ``name``, resolved on ``node``."""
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
    items = _flat_items(c.items or (row.items if row else ()) or (port.items if port else ()))
    figure = float(row.figure) if row is not None else float(c.rate or 0.0)
    inter = bool(c.intermittent or (row is not None and row.intermittent))
    return FlatConn(
        net=name, port=c.port, role=c.role, items=items, cells=cells, edge=edge,
        lane=lane_of(port.lane) if port else None,
        way=port.way if port else None, figure=figure, intermittent=inter,
        machine=port.machine if port else None,
        fluid=bool(m.fluid or (port.fluid if port else False)),
        inner=bool(port is not None and port.instance == m.scope),
        part=m.path, source=row.source if row is not None else "",
        module=port.instance if port is not None else "",
        at_port=read_at_ports(design).get(port.instance, "") if port is not None
        and port.kind == CELL and port.instance != m.scope else "")


def givers(design, flat, edges=None) -> list:
    """Every place items come onto a net of ``flat``, as connections: each driver of each part of
    a joined net, those at the ports its parts meet at too, and the belt on the inside of a
    driver's edge with it (a module that is one belt and its ``out`` port). For a unit judged
    alone (A8), its own ``in`` ports besides: what stands outside it hands items in there."""
    # TEST: J9 A8 tests/test_judge_offnet.py a unit alone reads its belts on a net as in place
    node = flat.layout.node if flat.layout.node is not None else design.root
    out = [_conn(design, node, fn.net, design.nets[p], c, None, edges)
           for fn in flat.nets if not fn.fluid for p in fn.parts
           for c in design.nets[p].connections if c.role == DRIVER]
    out += [dataclasses.replace(c, inner=True) for c in out if c.edge is not None and not c.inner]
    if flat.unit:
        for path, port in design.ports.items():
            if port.instance == flat.unit and port.way == "in" and port.kind == EDGE \
                    and not port.fluid and design.resolved(path) is not None:
                out.append(FlatConn(
                    net=path, port=path, role=DRIVER, items=_flat_items(port.items),
                    edge=design.resolved(path).in_(node).at(node), lane=lane_of(port.lane),
                    way=port.way, inner=True))
    return out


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
    from .flow import open_head
    drivers = [c for c in steady if c.role == DRIVER]
    # an open head beside drivers that state what they give brings nothing (N6, P1; flow._ends)
    supply = [c.figure for c in [d for d in drivers if not open_head(d)] or drivers]
    if any(f > 0 for f in need):
        total = min(total, sum(need))
    if supply and all(f > 0 for f in supply):      # a driver of 0 is unbounded
        total = min(total, sum(supply))
    return total
