"""Ends: each connection of a net posed as an end of the search (S3, J7, G14, M14, M17, N1, A3).

A cell port is the entity on its cells, met by a hand (M17); a belt end at an edge port is a
connector on the port's edge (``_connector``, M16, pass 55: no tile on either side, nothing
across the edge read), on an edge chosen where none is pinned (G14); a fluid edge port is still
a stand-in pipe across the edge for the length of the call. Where the player's own
belts already feed or empty a machine, the end moves onto them (``_reduce``, S3); a group the
player's belts carry through is cut into parts (``_split``, N1). A fluid end may continue from
the player's pipes (``_pipe_continue``). Each end and item becomes a row of the search's sizing
table (``_ask_table``, A3).
"""
from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass

from ..design.model import CELL, DRIVER, EDGE
from ..geom import cells as C
from ..layout.record import key_owner, owner_kind
from . import standing as st
from .problem import Machine, Owner
from .ground import _choose_edge, _leaf_area_cells, _scope_cells, shut_cells


#: the stand-in carrier of an edge port nothing stands at
_BELT, _PIPE = "transport-belt", "pipe"


#: what the player may stand on a fluid edge port's own cell for the route to join there: a pipe
#: of theirs. Anything else is no end. (A belt end at an edge port is a connector and reads
#: nothing across the edge, ``_connector``.)
_EDGE_CARRIERS = frozenset({"transport-belt", "underground-belt", "splitter", "loader",
                            "loader-1x1", "pipe", "pipe-to-ground", "pump", "storage-tank"})


def _owner_rot(layout, owner):
    rec = layout.insts.get(owner)
    return int(rec.rot) % 4 if rec is not None else 0


@dataclass(frozen=True)
class _Carrier:
    """An end that stands on the player's own carrier: the head of the belts that feed a
    consumer, or the tail of the belts a driver drops on (the router joins the carrier, it never
    replaces it)."""
    role: str
    entity: object                  # project Entity (a 1x1 belt of the layout)
    e_head: int
    items: tuple
    conn: object                    # a FlatConn to read the figure from


_FEED = ("pickup", "drop", "mine")


def _belts_of(g, key, drivers, module=None):
    """The belts of the player's own that feed machine ``key`` through inserters (consumer) or
    that its inserters drop on (driver). ``module``: by no inserter of this module's."""
    from ..judge.flat import within
    out = set()
    if key not in g.nodes:
        return out
    if drivers:
        for ins, via in g.succ.get(key, ()):
            if module and within(g.nodes[ins].owner, module):
                continue
            if via == "mine" and g.nodes[ins].carrier:          # a drill drops on a belt itself
                out.add(ins)
            elif via == "pickup":
                out |= {b for b, v in g.succ.get(ins, ()) if v == "drop" and g.nodes[b].carrier}
    else:
        for ins, via in g.pred.get(key, ()):
            if module and within(g.nodes[ins].owner, module):
                continue
            if via == "drop":
                out |= {b for b, v in g.pred.get(ins, ()) if v == "pickup" and g.nodes[b].carrier}
    return out


def _closure(g, start, forward):
    adj = g.succ if forward else g.pred
    seen, todo = set(start), list(start)
    while todo:
        for k, via in adj.get(todo.pop(), ()):
            if via in _FEED or k in seen or g.nodes[k].kind not in (
                    "transport-belt", "underground-belt", "splitter"):
                continue
            seen.add(k)
            todo.append(k)
    return seen


def _port_cells(design, gs, node):
    """{group name: the inside cells of the edge ports its nets name} in ``node``: where a
    group's belts pass through a module's boundary (used to tell which of a machine's player
    belts is whose, ``_reduce``)."""
    out = {}
    for g in gs:
        cells = set()
        for p in g.parts:
            n = design.nets.get(p)
            for c in (n.connections if n is not None else ()):
                port = design.ports.get(c.port)
                if port is None or port.kind != EDGE or port.edge is None:
                    continue
                try:
                    (x, y), _side = port.edge.in_(node).at(node)
                except Exception:               # noqa: BLE001 - an edge in no node of the tree
                    continue
                cells.add((x, y))
        out[g.name] = cells
    return out


_BELT_KINDS = ("transport-belt", "underground-belt", "splitter")


def _split(design, table, layout, cat, g, graph, cellsets, handed=None):
    """A group cut where it passes through the player's own belts (N1, S3, J7): [(carried net
    name, sub-group)], or [(g.name, g)] when it is not cut.

    A port two nets of the group meet at, where a module's own net (written inside the port's
    module) meets a net outside it and the player's belt or splitter stands on the port's inside
    cell, is a place the player's belts carry the net through (a hand-placed balancer, a cell's own belt).
    There the group is cut: the nets outside are routed to that belt (an end each side), the
    nets inside are left to the player's belts. The cut is made only when every part inside is
    carried whole by the player's belts: each of its consumers' belts is reached from a belt
    where items come in, and each driver's belt reaches a belt where they leave. The first
    component keeps the group's name; the others are ``<group>:p<k>``."""
    # TEST: N1 S3 a hand-placed balancer between the design's ends: the router places only the belts
    #       from each end to the balancer's ports, and the net flows through its belts
    from ..judge import flat as fl
    nets = [design.nets[p] for p in g.parts if p in design.nets]
    if len(nets) < 2:
        return [(g.name, g)]
    node = layout.node
    at = {}
    for n in nets:
        for c in n.connections:
            at.setdefault(c.port, []).append((n, c))
    cut = {}                                    # port -> the belt entity on its inside cell
    for p, rows in at.items():
        if len(rows) < 2:
            continue
        port = design.ports.get(p)
        if port is None or port.kind != EDGE or port.edge is None:
            continue
        inner = [n for n, _c in rows if n.scope == port.instance]
        outer = [n for n, _c in rows if n.scope != port.instance]
        if not inner or not outer:
            continue
        try:
            (x, y), _side = port.edge.in_(node).at(node)
        except Exception:                       # noqa: BLE001 - an edge in no node of the tree
            continue
        ent = cellsets.get((x, y))
        if ent is None or owner_kind(ent.owner) != "instance" or ent.key not in graph.nodes:
            continue
        kinds = ("pipe", "pipe-to-ground") if g.fluid else \
            ("transport-belt", "underground-belt", "splitter")
        if not any(ent.name.endswith(k) for k in kinds):
            continue                            # nothing but a belt or a pipe carries across the edge
        cut[p] = ent
    if not cut:
        return [(g.name, g)]
    parent = {n.path: n.path for n in nets}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for p, rows in at.items():
        if len(rows) < 2:
            continue
        port = design.ports.get(p)
        if p in cut:
            for side in (True, False):
                ms = [n for n, _c in rows if (n.scope == port.instance) == side]
                for m in ms[1:]:
                    parent[find(m.path)] = find(ms[0].path)
        else:
            for n, _c in rows[1:]:
                parent[find(n.path)] = find(rows[0][0].path)
    comps = {}
    for n in nets:
        comps.setdefault(find(n.path), []).append(n)
    # each component's ends: the group's own ends of its nets, and an end at each cut port's belt
    out = []
    carried_inside = True
    for root in sorted(comps, key=lambda r: min(n.path for n in comps[r])):
        ms = comps[root]
        paths = {n.path for n in ms}
        own = [c for c in g.conns if c.part in paths]
        cuts = []                               # (FlatConn, belt entity, outside?) at each cut port
        for p, ent in cut.items():
            for n, c in at[p]:
                if n.path in paths:
                    port = design.ports[p]
                    fc = st._conn(design, table, node, g.name, n, c, fl)
                    cuts.append((fc, ent, n.scope != port.instance))
        # J7 G14: ends of the part that kiss on one edge (a merge's ports, a design's input on a
        # module's input) are carried by the crossing alone
        kiss = fl.kissing(own + [fc for fc, _e, _o in cuts])
        if kiss:
            n_own = len(own)
            own = [c for k, c in enumerate(own) if k not in kiss]
            cuts = [x for k, x in enumerate(cuts) if k + n_own not in kiss]
            if not own and not cuts:
                continue                        # nothing but the crossing: carried
        conns = list(own)
        belts = []                              # (role, belt key) of the cut ports, as this side sees them
        hands = []                              # the inside's ends at the player's belts (below)
        inside = True
        for fc, ent, outside in cuts:
            if outside:
                inside = False
                conns.append(dataclasses.replace(fc, inner=False))
            else:
                hands.append((fc, ent))
            belts.append((fc.role, ent.key))
        carried = _carried_fluid if g.fluid else _carried
        if belts and carried(graph, layout, cat, cellsets, own, belts):
            if inside and handed is not None:
                # M16 (pass 57): the inside part reads its own side (the module's belt at each
                # port, and its own machines that load it) and hands it across the connector,
                # for the lane readings of the part outside (``lanes._across``)
                handed.update({fc.port: ent.key for fc, ent in hands})
                drivers = tuple(c for c in own if c.role == DRIVER and c.machine)
                handed.setdefault("@drivers", {}).update({fc.port: drivers for fc, _e in hands})
            continue                            # the player's belts carry it whole
        if inside:
            # S3, M17: the player's belts reach the port but not every end inside it (the hand
            # into a machine is not the player's): the inside is routed as its own part, each cut
            # port's end being the belt of the player's line nearest the part's other ends, which
            # the router reaches with a hand as it reaches any machine.
            # S3 M16 (pass 59): the ends the player's line already carries whole (a machine its
            # own hands take from that line) are no ends of the part; where every other end lacks
            # only the hand, the part is those hands, each from the line
            # TEST: S3 M16 tests/test_p59_hand_standing_line.py one hand from the module's own
            #       belt into the machine beside it, nothing else placed
            ends = []
            missing = [c for c in own
                       if not g.fluid and _hand_missing(graph, layout, cat, cellsets, c)]
            rest = [c for c in own if c not in missing]
            if missing and (not rest or carried(graph, layout, cat, cellsets, rest, belts)):
                ends = [_line_end(graph, layout, cellsets, fc, ent, missing) for fc, ent in hands]
            if not ends or any(e is None for e in ends):
                if all(_boxed(design, fc.port) for fc, _ent in hands):
                    # M14 M16 (pass 57): a boxed module is shut both ways, so its ports are cut
                    # whatever stands inside: an inside part its own pieces do not carry whole is
                    # routed inside the box from each port's connector to its own ends (from
                    # the module's own piece on its near cell where one stands, ``_end``)
                    # TEST: M14 M16 tests/test_router_p57_cut_every_port.py
                    conns.extend(fc for fc, _ent in hands)
                    out.append((ms, tuple(conns), inside))
                    continue
                carried_inside = False
                continue
            conns = list(missing) + ends
            if handed is not None:
                handed.update({fc.port: ent.key for fc, ent in hands})
        out.append((ms, tuple(conns), inside))
    if not carried_inside or not out:
        return [(g.name, g)]
    # the parts outside first: the first part keeps the group's name and is the one placed as a
    # lane pair (F1); an inside part is a hand from the player's belt
    out = [(ms, conns) for ms, conns, _inside in sorted(out, key=lambda r: r[2])]
    # A3 A5: each part is sized by what its own nets carry, not by the whole joined net
    res = []
    for k, (ms, conns) in enumerate(out):
        name = g.name if k == 0 else f"{g.name}:p{k}"
        total, sup, nee = st.sizes(table, ms, conns)
        res.append((name, dataclasses.replace(g, parts=tuple(sorted(n.path for n in ms)),
                                              conns=conns, total=total, supply=sup, need=nee)))
    return res


def _boxed(design, port_path) -> bool:
    """Does the module of edge port ``port_path`` state an area (M14: it is shut both ways)?"""
    port = design.ports.get(port_path)
    inst = design.instances.get(port.instance) if port is not None else None
    return inst is not None and inst.area is not None


def _cut_modules(design, table, layout, g, cellsets, own=frozenset(), info=None,
                 options=None):
    """A group cut where its nets cross the edge of a module with a stated area (I1, M13, J7;
    pass 40): [(carried net name, sub-group)], or [(g.name, g)] when it is not cut.

    A port two nets of the group meet at, a net written inside the port's module on one side and
    one outside it on the other, the module stating its area, and nothing standing on the port's
    inside cell (where the player's belt stands, ``_split`` cuts instead), is where the inside
    nets end and the outside ones begin. Each side is placed as its own part: the inside one held
    to the module's area (its scope is the module), each meeting the other at the port's edge as
    at any edge port. A part all of whose ends kiss (a design's input port on the module's input
    edge) is carried by the crossing and placed nothing. Each part keeps its own nets' reach and
    is sized by its own nets (``standing.sizes``). The first part keeps the group's name; the
    others are ``<group>:p<k>``.

    ``own`` (B9, pass 44): the keys of the group's own toolkit pieces standing (a route the
    router is to grow). A port whose inside cell holds one of them is cut too: the inside part
    may stand already (a module routed alone and pasted, ``problem.pose`` keeps it where the
    judge finds it carried) and the outside part ends at the port. A group with seeds of the
    player's is cut as any other (pass 57; its seeds go to the part whose box holds them,
    ``problem.pose``).

    M14 (card 0032): a module that states an area is shut both ways, so the cut is made at
    every such port, whether or not the inside stands, but where the script names the group's
    outer nets in ``options.cross`` for that module (they may place through its box: the group is
    placed whole there, as before). An inside part that ends at the edge port of a module inside
    it (an end of this part already, ``_split``'s belt end, or a port cut here too) is cut as
    any other."""
    # TEST: I1 M13 tests/test_router_p40_bus_parts.py a joined net's inside part is placed
    #       inside its module's box, or fails saying it does not fit
    # TEST: M14 tests/test_router_p46_shut_box.py an outer leg ends at the module's port and places
    #       nothing inside its box; with ``cross`` named it may
    from ..judge import flat as fl
    nets = [design.nets[p] for p in g.parts if p in design.nets]
    if len(nets) < 2:
        return [(g.name, g)]
    node = layout.node
    at = {}
    for n in nets:
        for c in n.connections:
            at.setdefault(c.port, []).append((n, c))
    cut, standing, nested = set(), set(), set()
    for p, rows in at.items():
        port = design.ports.get(p)
        if len(rows) < 2 or port is None or port.kind != EDGE or port.edge is None:
            continue
        inst = design.instances.get(port.instance)
        if inst is None or inst.area is None:
            continue                            # a module with no area (a merge) bounds nothing
        inner = [n for n, _c in rows if n.scope == port.instance]
        outer = [n for n, _c in rows if n.scope != port.instance]
        if not inner or not outer:
            continue
        if options is not None and all(options.may_cross(g.name, n.scope, port.instance)
                                       for n in outer):
            continue                            # M14 (card 0032): ``cross`` named for it
        try:
            (x, y), _side = port.edge.in_(node).at(node)
        except Exception:                       # noqa: BLE001 - an edge in no node of the tree
            continue
        # M14 M16 (pass 57): the cut is made whatever stands inside; a piece of the group's own
        # toolkit route standing on the inside cell is a standing inside part (B9)
        here = cellsets.get((x, y))
        if here is not None and here.key in own:
            standing.add(p)
        cut.add(p)
    if not cut:
        return [(g.name, g)]
    parent = {n.path: n.path for n in nets}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for p, rows in at.items():
        if len(rows) < 2:
            continue
        port = design.ports.get(p)
        if p in cut:
            for side in (True, False):
                ms = [n for n, _c in rows if (n.scope == port.instance) == side]
                for m in ms[1:]:
                    parent[find(m.path)] = find(ms[0].path)
        else:
            for n, _c in rows[1:]:
                parent[find(n.path)] = find(rows[0][0].path)
    comps = {}
    for n in nets:
        comps.setdefault(find(n.path), []).append(n)
    if len(comps) < 2:
        return [(g.name, g)]
    # M14 (pass 43, card 0024): the inside part is held to the module's area whatever it ends
    # at, machines (cells ports) as well as the module's own edge ports. Not cut: a fluid, and
    # an inside part reaching the edge port of a module inside it that states an area of its own
    # (its own cut, not made here)
    # TEST: M14 tests/test_router_p43_module_area.py a module with a machine inside: its net is
    #       placed inside its area and meets the outside at the port, or says it does not fit
    ends_here = {c.port for c in g.conns}
    for p in cut:
        port = design.ports[p]
        for n, _c in at[p]:
            if n.scope != port.instance:
                continue
            for m in comps[find(n.path)]:
                # pass 57: a fluid group is cut as a belt group is (its ends are connectors)
                for c in m.connections:
                    q = design.ports.get(c.port)
                    if q is None:
                        return [(g.name, g)]
                    if q.kind != EDGE:
                        continue                    # a machine's cells port inside
                    qi = design.instances.get(q.instance)
                    if q.instance != port.instance and qi is not None and qi.area is not None:
                        if c.port in cut or c.port in ends_here:
                            continue            # M14 (card 0032): its own cut, or an end here
                        if p not in standing:
                            # M14 (card 0032): the box is shut, so the cut is made: the inside
                            # part holds the nets of the module inside it (its pieces may stand
                            # in that module's box, whose nets it carries)
                            continue
                        # B9 (pass 44): the inside stands at its port: it may be kept whole
                        # (``problem.pose``); placed again, the group is placed whole as before
                        nested.add(find(n.path))
    out = []
    for root in sorted(comps, key=lambda r: min(n.path for n in comps[r])):
        ms = comps[root]
        paths = {n.path for n in ms}
        conns = [c for c in g.conns if c.part in paths]
        for p in sorted(cut):
            for n, c in at[p]:
                if n.path in paths:
                    # each side ends at the edge on its own side (a connector, ``_connector``)
                    conns.append(st._conn(design, table, node, g.name, n, c, fl))
        kiss = fl.kissing(conns)
        if kiss:
            conns = [c for k, c in enumerate(conns) if k not in kiss]
        if not conns:
            continue                            # nothing but the crossing: carried
        scope = min((m.scope for m in ms), key=lambda s: (s.count("/"), s))
        out.append((ms, tuple(conns), scope))
    if not out:
        return [(g.name, g)]
    # the outermost part first (it keeps the group's name)
    out.sort(key=lambda r: (r[2].count("/") if r[2] else -1, min(n.path for n in r[0])))
    res = []
    for k, (ms, conns, scope) in enumerate(out):
        name = g.name if k == 0 else f"{g.name}:p{k}"
        total, sup, nee = st.sizes(table, ms, conns)
        if info is not None and any(find(n.path) in nested for n in ms):
            info.setdefault("nested", set()).add(name)
        res.append((name, dataclasses.replace(
            g, parts=tuple(sorted(n.path for n in ms)), conns=conns, scope=scope,
            reach=next((m.reach for m in ms if m.reach), None), total=total, supply=sup,
            need=nee)))
    return res


def _line_end(graph, layout, cellsets, fc, ent, own):
    """The end of a module's inside part at the player's belt line through its edge port
    (``_split``): ``fc`` (the port as the inside net reads it) moved onto the belt of the line
    from the port (downstream for items coming in, upstream for items going out) nearest the
    part's own ends, as a machine the router places a hand at. None when there is no such belt."""
    line = _closure(graph, {ent.key}, fc.role == DRIVER)
    pts = [x for c in own for x in c.cells]
    for c in own:
        e = layout.entities.get(c.machine) if c.machine else None
        if e is not None:
            pts.extend(cellsets_of(layout, e, cellsets))
    best = None
    for k in sorted(line):
        e = layout.entities.get(k)
        if e is None or not e.name.endswith("transport-belt"):
            continue
        x, y = layout.xy(e)
        d = min((abs(x - px) + abs(y - py) for px, py in pts), default=0)
        if best is None or (d, (x, y)) < best[0]:
            best = ((d, (x, y)), e)
    if best is None:
        return None
    e = best[1]
    return dataclasses.replace(fc, machine=e.key, edge=None, cells=(layout.xy(e),), inner=False)


def _stands(layout, cat, cellsets, c) -> list:
    """The entities end ``c`` stands on: the machine it names, or everything on its port's cells a
    hand can take from or drop into (M17). What the port's module has there comes before what
    else stands there."""
    from ..judge.carriers import HOLDER_TYPES
    from ..judge.flat import within
    ent = layout.entities.get(c.machine) if c.machine else None
    if ent is not None:
        return [ent]
    ents = list({cellsets[x].key: cellsets[x] for x in c.cells if x in cellsets}.values())
    if len(ents) > 1:
        ents = [e for e in ents if within(e.owner, c.module)] or ents
        ents = [e for e in ents if cat.kind(e.name) in HOLDER_TYPES
                or cat.kind(e.name) in _BELT_KINDS] or ents
    return ents


def _hand_belts(graph, layout, cat, cellsets, c) -> set:
    """``_belts_of`` over the entities end ``c`` stands on; on a port of several, by the hands
    from outside its module alone."""
    ents = _stands(layout, cat, cellsets, c)
    out = set()
    for e in ents:
        out |= _belts_of(graph, e.key, c.role == DRIVER, c.module if len(ents) > 1 else None)
    return out


def _meet(design, layout, cat, flat, cellsets, c, g, options) -> list:
    """End ``c`` as the ends the net is met at (M17): a port with several things on its cells (a
    ring of belts, a row of chests) is met at the one nearest the net's other ends that a hand
    has a free cell beside, and at more of them, the figure shared out, where the hands one has
    room for do not carry it."""
    # TEST: M17 tests/test_router_port_cells.py a net off a ring for each of two takers, each met
    #       on its own side; a rate one hand does not carry is met at several belts
    ents = _stands(layout, cat, cellsets, c)
    if len(ents) < 2 or c.fluid or g.fluid:
        return [c]
    from ..facts import rates
    from .search.route import SIZING_RUNGS
    memo = flat.__dict__.setdefault("_shut_cells", {})
    if g.scope not in memo:
        memo[g.scope] = shut_cells(design, g.scope, layout.node) | set(options.keep_off) \
            | set(options.obstacles.blocked)
    shut = memo[g.scope]
    used = flat.__dict__.setdefault("_port_hands", set())       # the cells other ends' hands get
    others = [[tuple(x) for x in o.cells] or [tuple(o.edge[0])]
              for o in g.conns if o.port != c.port and (o.cells or o.edge)]
    rows = []
    for e in ents:
        beside = {(x + dx, y + dy) for x, y in layout.cells(cat, e) if (x, y) in set(c.cells)
                  for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0))}
        free = sorted(t for t in beside if t not in cellsets and t not in shut and t not in used)
        if free:
            far = [(sum(min(abs(t[0] - x) + abs(t[1] - y) for x, y in o) for o in others), t)
                   for t in free]
            rows.append((min(far), e, free))
    if not rows:
        return [dataclasses.replace(c, machine=ents[0].key)]
    rows.sort(key=lambda r: r[0])
    kinds = options.effort.of(g.name, g.scope).inserters or SIZING_RUNGS
    best = {}

    def hand(e):
        onto = True if c.role == DRIVER else e.name if cat.kind(e.name) in _BELT_KINDS else False
        if onto not in best:
            best[onto] = max((rates.inserter_rate(n, onto_belt=onto, cat=cat) or 0.0
                              for n in kinds if cat.has_entity(n)), default=0.0)
        return best[onto]
    out, left = [], float(c.figure)
    for _far, e, free in rows:
        used.update(free)
        room = hand(e) * len(free)
        out.append(dataclasses.replace(c, machine=e.key, figure=min(left, room) if room else left))
        left -= out[-1].figure
        if left <= 1e-6:
            break
    if left > 1e-6:
        out[-1] = dataclasses.replace(out[-1], figure=out[-1].figure + left)
    return out


def _hand_missing(graph, layout, cat, cellsets, c):
    """Is ``c`` a machine end no inserter of the player's serves (``_split``)?"""
    if c.edge is not None:
        return False
    ents = [e for e in _stands(layout, cat, cellsets, c) if e.key in graph.nodes]
    if not ents:
        return False
    adj = graph.succ if c.role == DRIVER else graph.pred
    via = "pickup" if c.role == DRIVER else "drop"
    return not any(v == via for e in ents for _k, v in adj.get(e.key, ()))


def cellsets_of(layout, e, cellsets):
    """The cells entity ``e`` covers, read from ``cellsets`` ({cell: entity})."""
    return [c for c, x in cellsets.items() if x.key == e.key]


def _across(edge):
    from ..judge.flat import across
    return across(edge)


def _carried(graph, layout, cat, cellsets, conns, belts):
    """Do the player's belts carry a part of a group whole: every consumer of it reached from a
    belt where items come in, every driver's belt reaching one where they leave? ``belts`` are
    (role, key) of its cut ports (role as the part's own net reads the port)."""
    come = {k for r, k in belts if r == DRIVER}
    leave = {k for r, k in belts if r != DRIVER}
    reach = _closure(graph, come, True) if come else set()
    fed = set()
    for c in conns:
        if c.edge is not None:
            # an open end owed joining only: carried where a belt of the player's stands at it
            # TEST: N1 S3 tests/test_judge_bare_ports.py an open end with nothing at it is routed
            # the player's own piece there (``graph`` holds no route of the toolkit's): a leg to
            # an end owed joining that stood at the last compile is placed, not read as carried
            # TEST: N6 S2 tests/test_router_grow_bus.py
            at = cellsets.get(tuple(c.edge[0]) if c.inner else _across(c.edge))
            if c.figure <= 0 and at is not None and at.key in graph.nodes:
                continue
            return False
        mine = _hand_belts(graph, layout, cat, cellsets, c)
        if not mine:
            return False
        if c.role == DRIVER:
            line = _closure(graph, mine, True)
            if not (line & leave):
                return False
            fed |= line                     # pass 57: a belt the part's own machines load
        elif not (mine & reach):
            return False
    for k in leave:
        if k not in reach and k not in fed:
            return False
    return True


def _carried_fluid(graph, layout, cat, cellsets, conns, belts):
    """``_carried`` for a fluid group: do the player's pipes carry a part whole, every consumer's
    fluid box reached from a pipe where the fluid comes in, every driver's box reaching one where
    it leaves? (N1, S3: the player's pipes up to a machine's connection are the route there.)"""
    def boxes(key):
        return {nid for nid in graph.boxes if nid[0] == key}
    come = set().union(*(boxes(k) for r, k in belts if r == DRIVER))
    leave = set().union(*(boxes(k) for r, k in belts if r != DRIVER))

    def machine(c):
        return next(iter(_stands(layout, cat, cellsets, c)), None)

    # M41: the box of a machine that is one of the part's own ends passes the part's fluid on to
    # what its other connections join (boilers side by side share their water)
    # TEST: M41 M42 tests/test_library_power.py the steam set behind a module's own inlet pipe
    own = set()
    for c in conns:
        ent = machine(c)
        if ent is not None:
            own |= {nid for nid in boxes(ent.key)
                    if graph.boxes[nid].fluid is None or graph.boxes[nid].fluid in c.items}

    def ok(nid):
        return graph.nodes[nid[0]].carrier or nid in own

    reach = set(graph.fluid_reach(come, ok)) if come else set()
    # drivers first: the fluid a part's own machines give reaches its consumers as what comes in
    # does (a refinery segment whose tank and port are fed by its own refineries alone)
    # TEST: N1 S3 tests/test_router_carried_fluid.py
    for c in sorted(conns, key=lambda c: c.role != DRIVER):
        ent = machine(c)
        if ent is None:
            if c.edge is not None and c.figure <= 0:
                continue                        # an open end owed joining only
            return False
        mine = boxes(ent.key)
        if not mine:
            return False
        if c.role == DRIVER:
            line = graph.fluid_reach(mine, ok)
            if not (line & leave):
                return False
            reach |= set(line)
        elif not (mine & reach):
            return False
    return all(b in reach for b in leave)


def _unjoined(design, g, graph, layout, cat, cellsets) -> list:
    """The ends of ``g`` less the open edge ports of its own modules that owe joining only and
    stand on a belt line of the module's own with another end of the net on it already: a cell
    line's leftovers at its last cell's edge. What feeds the line reaches the port, and nothing
    is left to place there."""
    def piece(c):
        port = design.ports.get(c.port)
        if c.edge is None or not c.inner or port is None:
            return None
        return _module_piece(layout, cat, cellsets.get(tuple(c.edge[0])), port.instance)

    if g.fluid or not any(c.inner and c.figure <= 0 for c in g.conns):
        return list(g.conns)
    on = {}                                     # the module's belts each end is on already
    for c in g.conns:
        own = piece(c)
        ent = layout.entities.get(c.machine) if c.machine else None
        on[id(c)] = {own.key} if own is not None else \
            _belts_of(graph, ent.key, c.role == DRIVER) if ent is not None else set()

    def joined(c):
        own = piece(c)
        if own is None:
            return False
        line = _closure(graph, {own.key}, c.role == DRIVER)
        return any(line & on[id(o)] for o in g.conns if o is not c and (o.figure > 0 or not o.inner))
    return [c for c in g.conns if not (c.inner and c.figure <= 0 and joined(c))]


def _reduce(design, g, graph, layout, cat, cellsets, port_cells=None):
    """The ends of a group the router has to serve (A3, S3). A cell-port end whose machine the
    player's own inserters already feed (or empty) is replaced by the head of the belts that
    feed it (or the tail of the belts it drops on): the router joins that carrier. A consumer
    every driver already reaches through the player's belts needs nothing. An end owed joining
    only (A9, N10) is an end like any other: it goes the same way, or it is routed to."""
    # TEST: A9 tests/test_router_open_exit.py an exit with no rate beside a rated consumer is
    #       routed to, and no other net takes its cell
    conns = _unjoined(design, g, graph, layout, cat, cellsets)
    info = {}
    for c in conns:
        if c.fluid or g.fluid:
            # a fluid end is the machine's fluid box: the belts and inserters of the player's
            # that feed the same machine items are another net's, never this one's end (S3)
            continue
        if c.cells or c.machine:
            info[id(c)] = _hand_belts(graph, layout, cat, cellsets, c)
    drv_reach = []
    for c in conns:
        if c.role == DRIVER and info.get(id(c)):
            drv_reach.append(_closure(graph, info[id(c)], True))
        elif c.role == DRIVER:
            drv_reach.append(None)
    all_player = bool(drv_reach) and all(r is not None for r in drv_reach)
    out, dropped = [], 0
    seen_end = set()
    for c in conns:
        belts = info.get(id(c), set())
        if not belts:
            out.append(c)
            continue
        if c.role != DRIVER and all_player and all(r & belts for r in drv_reach):
            dropped += 1
            continue
        forward = c.role == DRIVER
        net = _closure(graph, belts, forward)
        adj = graph.succ if forward else graph.pred
        belt_kinds = ("transport-belt", "underground-belt", "splitter")
        ends = sorted(k for k in net if graph.nodes[k].kind == "transport-belt"
                      and not any(v not in _FEED and graph.nodes[b].kind in belt_kinds
                                  for b, v in adj.get(k, ())))
        if not ends:
            out.append(c)
            continue
        if port_cells:
            mine = port_cells.get(g.name, set())
            theirs = set().union(*(v for k, v in port_cells.items() if k != g.name))

            def line(k):
                return {layout.xy(layout.entities[b]) for b in _closure(graph, {k}, not forward)
                        if b in layout.entities}
            if len(ends) > 1:
                # a machine fed by several of the player's belts (two input belts of a cell):
                # the head of the belt line that passes this group's own boundary ports, never
                # one that passes another group's (N1, S3: each belt keeps the net written for it)
                own = [k for k in ends if line(k) & mine]
                ends = own or [k for k in ends if not line(k) & theirs] or ends
            # N1 S3 (pass 44, card 0030): a player's hand taking from a belt line that passes
            # only another net's ports (the machine's other ingredient) is no way into the
            # machine for this net: the router places its own hand
            # TEST: N1 S3 tests/test_router_p44_hand_other_belt.py iron is not placed onto the
            #       gear belt a player's hand takes from
            ends = [k for k in ends if line(k) & mine or not line(k) & theirs]
            if not ends:
                out.append(c)
                continue
        key = ends[0]
        if key in seen_end:
            # several machines fed from one belt of the player's: one end that carries every
            # item they take (a lane pair needs a consumer on each lane, F1)
            k0 = next(i for i, x in enumerate(out) if isinstance(x, _Carrier)
                      and x.entity.key == key and x.conn.role == c.role)
            x = out[k0]
            items = tuple(dict.fromkeys(tuple(x.items) + tuple(c.items)))
            out[k0] = dataclasses.replace(x, items=items)
            continue
        seen_end.add(key)
        node = graph.nodes[key]
        d = (node.dir // 4) % 4
        e_head = d if forward else (d + 2) % 4
        out.append(_Carrier(c.role, layout.entities[key], e_head, c.items, c))
    roles = [x.conn.role if isinstance(x, _Carrier) else x.role for x in out]
    joined = bool(dropped) and all(r == DRIVER for r in roles)
    return out, joined


def _carrier_end(flat, lay, layout, c: _Carrier):
    """Register the player's carrier ``c.entity`` as a named belt end of its owner."""
    ent = c.entity
    owner = key_owner(ent.key)
    x, y = layout.xy(ent)
    _need_inst(flat, lay, layout, owner, at=(x, y))
    rot = _owner_rot(layout, owner) if owner in layout.insts else 0
    m = flat.machines.get(ent.key)
    if m is None:
        m = Machine(ent.key, owner, ent.name)
        m.extra["belt_end"] = True
        m.extra["lit_port"] = C.SIDES[(c.e_head - rot) % 4]
        flat.machines[ent.key] = m
        flat.insts[owner].machines.append(ent.key)
        flat.literal_names.setdefault(owner, {})[ent.key.rsplit("/", 1)[-1]] = ent.key
    return ent.key


def _reach(fn, reach):
    words = (reach or "").split()
    if not words:
        return
    if words[0] == "any":
        fn.any = True
        return
    if words[0] in ("reach", "balance"):
        fn.mode = words[0]
    if words[-1] in ("belt", "lane"):
        fn.level = words[-1]


def _end(design, layout, cat, flat, lay, c, g, anchors, cellsets, taken, stand, options, problems,
         chosen):
    """One connection as an end of the carried net: (machine key, items), or None with a
    problem named."""
    port = design.ports.get(c.port)
    if port is None:
        problems.append(f"{c.port}: no such port")
        return None
    items = tuple(c.items) or tuple(port.items and _flat(port.items) or ())
    if not items:
        problems.append(f"{c.port}: the connection names no item")
        return None
    if port.kind == CELL:
        ent = next(iter(_stands(layout, cat, cellsets, c)), None)
        if ent is None:
            problems.append(f"{c.port}: no entity stands on its cells")
            return None
        if c.fluid or g.fluid:
            alt = _pipe_continue(flat, layout, ent, items, c.role, g, design, options)
            if alt is not None:
                return _pipe_end(flat, lay, layout, alt[0], alt[1], g), items
        _machine_end(flat, lay, layout, ent)
        return ent.key, items
    if port.kind != EDGE:
        problems.append(f"{c.port}: a {port.kind} port is not a route's end")
        return None
    if c.edge is None and c.machine and c.machine in layout.entities \
            and owner_kind(key_owner(c.machine)) == "instance":
        # an edge port's inside end moved onto the player's belt line (``_split``, S3): the belt
        # is an end as a machine is, met by a hand
        _machine_end(flat, lay, layout, layout.entities[c.machine])
        return c.machine, items
    edge = c.edge
    if edge is None:
        pts = [p for p in anchors.get(g.name, ())]
        anchor = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) \
            if pts else None
        edge = _choose_edge(design, layout, cat, c, anchor, taken, cellsets)
        if edge is None:
            problems.append(f"{c.port}: no edge could be chosen on side {port.side!r}")
            return None
        chosen.append((c.port, layout.node.edge(edge[0][0], edge[0][1], edge[1])))
        taken.add(edge[0])
        taken.add((edge[0][0] + C.side_step(edge[1])[0], edge[0][1] + C.side_step(edge[1])[1]))
    (cx, cy), side = edge
    sx, sy = C.side_step(side)
    fluid = bool(c.fluid or g.fluid)
    if not fluid and c.inner:
        # M16 (pass 57): the inside part reads its own side: where the module's own carrier
        # stands on its near cell (a Literal's belt at the port), the part's route goes on from
        # that piece, as from any of the player's belts it joins (S3)
        own = _module_piece(layout, cat, cellsets.get((cx, cy)), port.instance)
        if own is not None:
            d = (int(layout.dir(own)) // 4) % 4
            e_head = d if c.role == DRIVER else (d + 2) % 4
            return _carrier_end(flat, lay, layout, _Carrier(c.role, own, e_head, items, c)), items
    if not fluid:
        return _connector(flat, lay, layout, c, (cx, cy), side), items
    # a fluid edge port (pass 57): a connector too, a pipe on this side's cell by the edge with
    # its one connection across it. Where a pipe of the player's already stands on that cell (this
    # side's own: a module's pipe at its port seen from inside, or a pipe standing outside), the
    # route goes on from it (S3)
    near = (cx, cy) if c.inner else (cx + sx, cy + sy)
    here = cellsets.get(near)
    if here is not None and owner_kind(here.owner) == "instance" \
            and key_owner(here.key) in layout.insts and cat.size(here.name) == (1, 1) \
            and cat.kind(here.name) in _EDGE_CARRIERS and cat.has_fluid_boxes(here.name):
        alt = _pipe_network_end(flat, layout, {here.key}, g, design, options)
        if alt is not None:
            return _pipe_end(flat, lay, layout, alt[0], alt[1], g), items
    return _connector(flat, lay, layout, c, (cx, cy), side, fluid=items[0] if items else True), \
        items


def _module_piece(layout, cat, ent, module):
    """``ent`` where it is a one-cell belt of module ``module``'s own (its Literal's, or a module
    inside it), else None: the piece the module stands on a port's inside cell (M16, S3)."""
    if ent is None or owner_kind(ent.owner) != "instance" or cat.size(ent.name) != (1, 1):
        return None
    owner = key_owner(ent.key)
    if owner not in layout.insts or not (owner == module or owner.startswith(module + "/")):
        return None
    if cat.kind(ent.name) not in ("transport-belt", "underground-belt"):
        return None
    return ent


def _connector(flat, lay, layout, c, cell, side, fluid=None):
    """A belt end at an edge port (M16, pass 55): the port's edge as a ``Connector``, taking no
    tile on either side. The net's route on this side places up to its own cell by the edge (the
    port's inside cell seen from inside the module, the cell across seen from outside): its
    last belt there points across the edge, or its first belt there is fed across. Whatever
    stands across the edge is not read: the far side is that side's own route, or nothing (the
    oracle feeds or drains a loose edge port). The two lane ports of one edge are one connector,
    the one belt that crosses it (G14). -> its key, a machine of the carried netlist."""
    # TEST: M16 tests/test_router_p55_connector.py the one cell between two ports is one belt; a
    #       turn on the first cell outside a port; a lane pair through a port; a zero gap
    from .problem import Connector
    (cx, cy) = cell
    sx, sy = C.side_step(side)
    inside, outside = (cx, cy), (cx + sx, cy + sy)
    near, far = (inside, outside) if c.inner else (outside, inside)
    tag = "#in" if c.inner else ""
    key = f"@{cx},{cy},{side}{tag}/p" if c.lane in ("L", "R") else f"@{c.port}{tag}/p"
    owner = key_owner(key)
    _need_inst(flat, lay, layout, owner, at=far)
    m = flat.machines.get(key)
    if m is None:
        m = Machine(key, owner, _PIPE if fluid else _BELT)
        m.extra["pipe_end" if fluid else "belt_end"] = True
        m.extra["connector"] = (near, far)
        flat.machines[key] = m
        flat.insts[owner].machines.append(key)
        flat.literal_names.setdefault(owner, {})[key.rsplit("/", 1)[-1]] = key
    src, dst = (far, near) if c.role == DRIVER else (near, far)
    flat.connectors[key] = Connector(src, dst, inside, outside, 1 if c.role == DRIVER else 0,
                                     fluid or None)
    flat.__dict__.setdefault("_connector_ports", {}).setdefault(key, set()).add(c.port)
    return key


_PIPES = ("pipe", "pipe-to-ground")


def _pipe_continue(flat, layout, ent, items, role, g, design, options):
    """Where the route of a fluid net meets machine ``ent`` through the player's own pipes
    (S3): the box the net ends at has every connection tile taken, and a pipe of the player's
    (an instance's) on one of them joins it. -> (the pipe entity of that pipe network with a free
    cell beside it, nearest the net's other ends, the heading N E S W = 0..3 to that cell), or
    None where the router may meet the box itself."""
    graph = flat.__dict__.get("_graph")
    if graph is None:
        return None
    want = ("input", "input-output") if role != DRIVER else ("output", "input-output")
    mine = [nid for nid, b in graph.boxes.items() if nid[0] == ent.key
            and (b.fluid is None or b.fluid in items) and b.production in want]
    if not mine:
        return None
    cellsets = flat.__dict__["_cellsets"]
    starts = set()
    for nid in mine:
        free = False
        for c in graph.boxes[nid].conns:
            if c.type != "normal":
                continue
            here = cellsets.get(tuple(c.target))
            if here is None:
                free = True
            elif here.name in _PIPES and owner_kind(here.owner) == "instance":
                starts.add(here.key)
        if free:
            return None                       # the router can join the box at a free tile
    return _pipe_network_end(flat, layout, starts, g, design, options)


def _pipe_network_end(flat, layout, starts, g, design, options):
    """(the pipe of the player's pipe network through ``starts`` with a free cell beside it,
    nearest the net's other ends, the heading N E S W = 0..3 to that cell), or None (S3)."""
    graph = flat.__dict__.get("_graph")
    if graph is None or not starts:
        return None
    node = layout.node
    cellsets = flat.__dict__["_cellsets"]
    # the player's pipe network joined to the box
    adj = {}
    for a, b, _via in graph.joins:
        adj.setdefault(a[0], set()).add(b[0])
        adj.setdefault(b[0], set()).add(a[0])
    seen, todo = set(starts), list(starts)
    while todo:
        for k in adj.get(todo.pop(), ()):
            n = graph.nodes.get(k)
            if k in seen or n is None or n.name not in _PIPES or \
                    owner_kind(layout.entities[k].owner) != "instance":
                continue
            seen.add(k)
            todo.append(k)
    ground = flat.__dict__.get("_ground")
    if ground is None:
        ground = set(options.keep_off) | _leaf_area_cells(design, node)
        flat.__dict__["_ground"] = ground
    allowed = _scope_cells(design, [g.scope], node)
    pts = flat.__dict__.get("_anchors", {}).get(g.name, ())
    ax = sum(p[0] for p in pts) / len(pts) if pts else 0.0
    ay = sum(p[1] for p in pts) / len(pts) if pts else 0.0
    best = None
    for k in sorted(seen):
        e = layout.entities[k]
        if e.name != "pipe":
            continue
        x, y = layout.xy(e)
        for h in range(4):
            dx, dy = C.side_step(C.SIDES[h])
            t = (x + dx, y + dy)
            if t in cellsets or t in ground or (allowed is not None and t not in allowed):
                continue
            d = (abs(t[0] - ax) + abs(t[1] - ay), (x, y), h)
            if best is None or d < best[0]:
                best = (d, e, h)
    return None if best is None else (best[1], best[2])


def _pipe_end(flat, lay, layout, pipe, h, g):
    """Register the player's pipe ``pipe`` as the net's end, met from its side ``h`` (S3)."""
    key, owner = pipe.key, key_owner(pipe.key)
    if key in lay.entities:
        lay.entities[key].attrs.setdefault("net", g.name)
    rot = _owner_rot(layout, owner) if owner in layout.insts else 0
    _need_inst(flat, lay, layout, owner, at=layout.xy(pipe))
    m = flat.machines.get(key)
    if m is None:
        m = Machine(key, owner, pipe.name)
        m.extra["pipe_end"] = True
        m.extra["lit_port"] = C.SIDES[(h - rot) % 4]
        flat.machines[key] = m
        flat.insts[owner].machines.append(key)
        flat.literal_names.setdefault(owner, {})[key.rsplit("/", 1)[-1]] = key
    return key


def _own_seed(e, net):
    """A seed of net ``net`` as the search reads it (S3, S4, H4): a shared belt names its
    lanes ``rider|host``, which the search takes for a lane pair's own belt, not the
    net's, and places the net again beside its seeds. Handed over named by the net alone, the
    route grows from them; the player's piece comes back as it stood (``answer.read``)."""
    # TEST: H4 S3 tests/test_router_pass18_h4_seeds.py
    v = e.attrs.get("net")
    if not isinstance(v, str) or ("|" not in v and "+" not in v):
        return e
    if net not in v.replace("+", "|").split("|"):
        return e
    attrs = dict(e.attrs)
    if "|" in v and "+" not in v:
        # its own lane only: the rider's lane named by no net (a stranger's hand dropping there
        # is no spill onto the net's own lane)
        attrs["net"] = "|".join(net if x == net else "" for x in v.split("|"))
    else:
        attrs["net"] = net
    return dataclasses.replace(e, attrs=attrs)


def _machine_end(flat, lay, layout, ent):
    """Register the layout's entity ``ent`` as a machine of the carried netlist (an end of nets)."""
    owner = key_owner(ent.key)
    _need_inst(flat, lay, layout, owner)
    m = flat.machines.get(ent.key)
    if m is None:
        m = Machine(ent.key, owner, ent.name, ent.attr("recipe"))
        flat.machines[ent.key] = m
        flat.insts[owner].machines.append(ent.key)
        flat.literal_names.setdefault(owner, {})[ent.key.rsplit("/", 1)[-1]] = ent.key
    return m


def _flat(items):
    out = []
    for i in items:
        out.extend(i if isinstance(i, (tuple, list)) else (i,))
    return tuple(dict.fromkeys(str(i) for i in out))


def _need_inst(flat, lay, layout, owner, at=None):
    """The carried instance records of an owner of an end: a flat ``Inst`` and a layout one."""
    from .search import fkp
    if owner in flat.insts:
        return
    rec = layout.insts.get(owner)
    box = (0, 0, 0, 0)
    if rec is not None and isinstance(rec.area, tuple) and len(rec.area) == 4 \
            and all(isinstance(v, int) for v in rec.area):
        box = tuple(rec.area)
    flat.insts[owner] = Owner(owner, box)
    if owner not in lay.insts:
        x, y = (rec.x, rec.y) if rec is not None else (at or (0, 0))
        lay.insts[owner] = fkp.Inst(owner, "Literal", {}, x, y,
                                    int(rec.rot) % 4 if rec is not None else 0, "")


def _ask_table(flat, rows, groups):
    """The project's figures as the carried sizing table (A3): a row for each end and item, a
    total for each net. A connection owed joining only has no figure."""
    from .search import steps
    out, nets = [], {}
    for name, role, key, item, rate, c in rows:
        out.append(steps.AskRow(
            net=name, connection=key, role=role, item=item,
            rate=(rate if rate > 0 else None) if not math.isnan(rate) else None,
            stated=c.source == "written", intermittent=bool(c.intermittent),
            kind="holder", basis=c.source or "recipe", own=c.figure or None))
    for name in flat.nets:
        g = groups.get(name)
        sup = sum(r.rate or 0.0 for r in out if r.net == name and r.role == "driver")
        dem = sum(r.rate or 0.0 for r in out if r.net == name and r.role == "consumer")
        items = {}
        for r in out:
            if r.net != name:
                continue
            s, d = items.get(r.item, (0.0, 0.0))
            items[r.item] = (s + (r.rate or 0.0), d) if r.role == "driver" \
                else (s, d + (r.rate or 0.0))
        if g is None:                           # one lane of a pair: what its own items ask
            nets[name] = steps.AskNet(name, sup or None, dem or None, dem or sup, items)
            continue
        nets[name] = steps.AskNet(name, sup if g.supply is not None or sup else None,
                                  dem if g.need is not None or dem else None,
                                  g.total, items)
    return steps.AskTable(out, nets, "fk.asks table")


def _misaligned(conns, fluid=False) -> list:
    """The refusals of a part whose ends meet on one edge with nothing between them but do not
    line up (M16, pass 55; the owner: "Alignment is only neccesary in the 0 tile gap case"): a
    driver and a consumer of the part on one edge kiss when the items cross it the way the
    consumer takes them on the lanes the driver gives (``judge.flat.kissing``, and the part is
    carried with nothing placed); otherwise there is no cell to place anything on and the part is
    refused, naming both ports. With one cell or more between two ports the route is placed
    whatever their lining up."""
    # TEST: M16 tests/test_router_p55_connector.py two ports on one edge facing the same way
    #       are refused naming both
    from ..judge import flat as fl
    by = {}
    for c in conns:
        if c.edge is None or c.fluid or fluid:
            continue
        cells = frozenset({tuple(c.edge[0]), tuple(fl.across(c.edge))})
        by.setdefault(cells, []).append(c)
    out = []
    for cs in by.values():
        d = sorted({c.port for c in cs if c.role == DRIVER})
        k = sorted({c.port for c in cs if c.role != DRIVER})
        if d and k and fl.kissing(cs) != set(range(len(cs))):
            out.append(f"{', '.join(d)} and {', '.join(k)} meet on one edge with no cell between "
                       "them and do not line up (the items do not cross it the way the consumer "
                       "takes them, or their lanes differ): nothing can be placed there (M16)")
    return out


def pose(design, layout, cat, flat, lay, gs, g, base_graph, cellsets, anchors, taken_by_edges,
         stand, options):
    """The ends of group ``g`` (a part of a cut group, ``_split``) as machines of ``flat``:
    (problems, chosen edges, joined by the player's pieces?, ends [(conn, machine key, items)],
    ids of the ends that are a belt passing the items on, ids of those that are the player's
    belts an end was moved onto). (``problem.pose``'s ends loop.)"""
    problems, chosen = [], []
    problems += _misaligned(g.conns, g.fluid)
    if "_all_port_cells" not in flat.__dict__:
        # every group's ports, not only this call's: a belt line of a net carried as it stands
        # is another net's line too (card 0030)
        every = {x.name: x for x in st.groups(design, None, None)}
        every.update({x.name: x for x in gs})
        flat.__dict__["_all_port_cells"] = _port_cells(design, every.values(), layout.node)
    reduced, is_joined = _reduce(design, g, base_graph, layout, cat, cellsets,
                                 flat.__dict__["_all_port_cells"])
    ends = []                   # (conn, machine key, items)
    belt_ends = set()           # ends that are a belt passing the items on (not a machine)
    carrier_ends = set()        # ... of those, the player's belts an end was moved onto
    for c in reduced:
        if isinstance(c, _Carrier):
            key, items = _carrier_end(flat, lay, layout, c), c.items
            c = c.conn
            belt_ends.add(id(c))
            carrier_ends.add(id(c))
        else:
            if c.edge is not None and not (c.fluid or g.fluid):
                belt_ends.add(id(c))
            for c in [c] if c.edge is not None else _meet(design, layout, cat, flat, cellsets, c,
                                                          g, options):
                got = _end(design, layout, cat, flat, lay, c, g, anchors, cellsets,
                           taken_by_edges, stand, options, problems, chosen)
                if got is not None:
                    ends.append((c, *got))
            continue
        ends.append((c, key, items))
    return problems, chosen, is_joined, ends, belt_ends, carrier_ends
