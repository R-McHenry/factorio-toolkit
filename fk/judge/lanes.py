"""The lane graph of a layout, by the lane physics measured in the game (F1).

A node is one lane of one carrier (a pipe has no lanes); an edge says where that lane's items
go next. Every rule is a lookup of ``fk.physics.lanephys``: nothing here states a lane rule.
Rates of belts and inserters come from the game's data (F2, ``fk.facts.rates``).

A **node** is one lane of one belt, underground or splitter, ``(key, "L")`` / ``(key, "R")``
(left and right looking along the flow), or one inserter, ``(key, "")``. A machine (anything an
inserter reaches, a drill) is an endpoint node ``(key, "")``; a route's own chest is a ``hold``
node, a carrier that hands on what it is given. An edge is one way items move from one node into
another, built over ``fk.judge.carriers``' graph with the rules of ``lanephys``:

- ``straight``, ``turn``, ``tunnel``: every item keeps its lane; ``side``: a belt into the side
  of a belt puts both its lanes onto the target's near lane; ``ug_side``: into the side of an
  underground, only the lane on the open side goes through (the other is ``closed``);
- ``pickup``: an inserter picks from both lanes of a belt cell, or from a machine;
- ``drop``: an inserter across a belt fills the far lane, in line the right lane, onto a turning
  belt the lane ``turn_drop_lane`` says; ``mine``: a drill drops onto the near lane;
- a splitter's priorities (its ``input_priority`` and ``output_priority``) rank the edges into and out of its halves;
- a splitter's ``filter`` sorts by item (F1, measured): its item goes out only on the
  ``output_priority`` side (the left where none is set), every other item only on the other side,
  each keeping its lane (``LaneEdge.items``, read by ``lets``). Where the filter's side takes its
  item to no consumer of it, the item waits at the splitter and stops its lane behind it, every
  item on that lane with it; the other lane runs on (``stopped``).

Capacities, in items/s: a belt or underground lane carries ``belt_lane_rate``; a splitter's lane
node stands for both halves (twice that); an inserter moves one hand per swing
(``rates.inserter_rate``). A machine has no capacity of its own.

Where a net's items come to an ``in`` port of a Literal behind ports there is no edge on into the
module (``LaneGraph.stops``, J10). A belt on a cell port of a module read at its ports (a buffer,
M34; a Literal behind ports) has a node ``(key, "")`` of its own beside its lanes, as a chest has:
the hands from outside the module drop into it and take from it, and nothing joins it to the lanes
(``_ports``, ``LaneNode.port``).

Each node also records the nets its carrier names for it (``LaneNode.nets``, the H1 convention:
``a|b`` puts a on the left lane and b on the right; ``a+b`` puts both on one lane), and ``None``
where the carrier names none: such a piece is the player's own belt and any net may use it.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field

from ..facts import arms as armsmod
from ..facts import rates
from ..physics import lanephys as phys
from . import carriers as carriersmod
from .carriers import HOLDER_TYPES, lane_nets, net_names

__all__ = ["LaneNode", "LaneEdge", "LaneGraph", "build", "contents", "reach", "nodes_of",
           "usable", "Usable", "net_items", "lets", "stopped", "boxes_of", "filters_of", "INF",
           "PASS_THROUGH"]

INF = float("inf")
_BELTS = frozenset({"transport-belt", "underground-belt", "splitter"})
_STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
#: Holders that hand on what they are given, unchanged: a chest one inserter fills and another
#: empties.
PASS_THROUGH = frozenset({"container", "logistic-container", "cargo-bay", "cargo-landing-pad",
                          "space-platform-hub"})
_SLOWEST_BELT = "transport-belt"
#: how a belt hands on to a belt, in the carrier graph
_ACROSS = frozenset({"belt", "curve", "ug", "sideload", "ug_sideload"})


@dataclass
class LaneNode:
    id: tuple                      # (key, lane): lane "L" | "R" for a belt carrier, "" otherwise
    kind: str                      # lane | splitter | inserter | machine | hold
    key: str
    lane: str
    cap: float                     # items/s (INF for a machine)
    name: str = ""
    nets: tuple | None = None      # the nets its carrier names for it; None: none named
    port: str = ""                 # a belt as a cell port of a module read at its ports: "buffer"
                                   # | "literal" (``flat.held``)


@dataclass
class LaneEdge:
    src: tuple
    dst: tuple
    via: str                       # straight turn tunnel side ug_side pickup drop mine
    rank: int = 0                  # priority at dst: lower is served first
    cap: float = INF               # items/s the edge carries: one half of a splitter's lane
    first: bool = False            # a splitter's preferred output: served before its other one
    items: tuple | None = None     # a filtered splitter's output: ("only" | "but", item); None: all


@dataclass
class LaneGraph:
    nodes: dict = field(default_factory=dict)     # id -> LaneNode
    out: dict = field(default_factory=dict)       # id -> [LaneEdge]
    inn: dict = field(default_factory=dict)       # id -> [LaneEdge]
    graph: object = None                          # the carriers.Graph under it
    problems: list = field(default_factory=list)
    closed: list = field(default_factory=list)    # [(lane node, underground key)]: a lane that
                                                  # side-loads an underground from its closed side
    catalog: object = None
    flat: object = None
    canon: dict = field(default_factory=dict)     # a net path -> its joined net's path
    stops: dict = field(default_factory=dict)     # {(key, key): lanes}: what comes to a port of
                                                  # a Literal behind ports goes no further (J10)
    _ends: dict = field(default_factory=dict)     # FlatConn -> node ids

    def edges(self):
        for v in self.nodes:
            yield from self.out.get(v, ())

    def add(self, src, dst, via, rank=0, first=False, items=None):
        if src not in self.nodes or dst not in self.nodes or src == dst:
            return
        if self.stops and src[1] in self.stops.get((src[0], dst[0]), ()):
            return
        for e in self.out.get(src, ()):
            if e.dst == dst:
                return
        e = LaneEdge(src, dst, via, rank, first=first, items=items)
        # a splitter's lane node stands for both halves; what goes in or out of one half is one
        # lane of its tier (a splitter passes a lane's rate per side, whatever feeds it)
        for end in (src, dst):
            n = self.nodes[end]
            other = self.nodes[dst if end == src else src]
            if n.kind == "splitter" and other.kind != "inserter" or \
                    n.kind == "splitter" and via == "drop":
                e.cap = min(e.cap, n.cap / 2)
        self.out.setdefault(src, []).append(e)
        self.inn.setdefault(dst, []).append(e)


# -- building ----------------------------------------------------------------------------------
def _halves(n):
    """{"left": cell, "right": cell} of a splitter node, looking along its flow."""
    lx, ly = _STEP[phys.left(n.dir)]
    ts = sorted(n.tiles, key=lambda t: t[0] * lx + t[1] * ly)
    return {"right": ts[0], "left": ts[-1]}


def _half(g, s, other, out):
    """The half of splitter node ``s`` ("left" or "right") that an edge to (``out``) or from
    node ``other`` uses; None where both do."""
    ns, no = g.nodes[s], g.nodes[other]
    if out:
        sx, sy = _STEP[ns.dir]
        hit = [h for h, t in _halves(ns).items() if (t[0] + sx, t[1] + sy) in no.tiles]
    else:
        step = _STEP.get(no.dir)
        if step is None:
            return None
        land = {(t[0] + step[0], t[1] + step[1]) for t in no.tiles}
        hit = [h for h, t in _halves(ns).items() if t in land]
    return hit[0] if len(hit) == 1 else None


def _priorities(g, a, b):
    """(rank at b, first out of a) of a belt edge a -> b, by the splitters' priorities."""
    rank, first = 0, False
    nb, na = g.nodes[b], g.nodes[a]
    if nb.kind == "splitter" and nb.prio and nb.prio[0]:
        half = _half(g, b, a, False)
        rank = 1 if half is not None and half != nb.prio[0] else 0
    if na.kind == "splitter" and na.prio and na.prio[1]:
        first = _half(g, a, b, True) == na.prio[1]
    return rank, first


def _sorts(g, a, b):
    """("only" | "but", item) of a belt edge a -> b out of a filtered splitter ``a``: its item
    only on the ``output_priority`` side (the left where none is set), the rest only on the
    other (F1, measured); None for any other edge."""
    # TEST: F1 tests/test_judge_p62_splitter_filter.py
    na = g.nodes[a]
    item = getattr(na, "sfilt", None)
    if na.kind != "splitter" or not item:
        return None
    half = _half(g, a, b, True)
    if half is None:
        return None
    side = phys.filter_side(na.prio[1] if na.prio else None)
    return ("only" if half == side else "but", item)


def lets(e, items) -> bool:
    """Does edge ``e`` let any of ``items`` through? Every edge does but a filtered splitter's
    output (``LaneEdge.items``); ``items`` None asks for no item in particular."""
    if e.items is None or items is None:
        return True
    kind, item = e.items
    return any((x == item) == (kind == "only") for x in items)


def _belt_speed_name(g, key):
    return g.nodes[key].name


def drops_onto(g, key, cat):
    """The belt inserter ``key`` drops onto (the slowest, of several), or False."""
    names = [g.nodes[b].name for b, via in g.succ.get(key, ())
             if via == "drop" and g.nodes[b].kind in _BELTS]
    if not names:
        return False
    return min(names, key=lambda n: float(cat.entity(n).get("belt_speed") or 1.0))


def _stops(g, flat) -> dict:
    """``flat.stops`` by the entities that stand there: {(key, key into the module): lanes}. Only
    belts and pipes hand on what comes to them: a machine at a port is the end itself."""
    out = {}
    for cells, into, lane, buf in flat.stops:
        for a in dict.fromkeys(g.at[c] for c in cells if c in g.at):
            if into is not None:
                bs = [b for b in dict.fromkeys(g.at[c] for c in into if c in g.at)
                      if g.nodes[b].carrier and (buf is not None or g.nodes[b].owner in flat.shut)]
            else:
                bs = [b for b, _via in g.succ.get(a, ())
                      if g.nodes[a].kind in _BELTS and flat.inside(a, b)]
            for b in bs:
                out.setdefault((a, b), set()).update({lane} if lane else {"L", "R", ""})
    return out


def _ports(g, flat) -> dict:
    """{belt key: ("buffer" | "literal", module paths)}: the belts of modules read at their ports
    that stand on cells of the cell ports (``flat.held``)."""
    from .flat import within
    out = {}
    for cell, mods in flat.held.items():
        key = g.at.get(cell)
        n = g.nodes.get(key)
        if n is None or n.kind not in _BELTS:
            continue
        mine = {m: how for m, how in mods.items() if within(n.owner, m)}
        if mine:
            was = out.get(key, ("", frozenset()))
            how = "buffer" if "buffer" in (*mine.values(), was[0]) else "literal"
            out[key] = (how, was[1] | frozenset(mine))
    return out


def _turn_of(n):
    """The share of a full turn inserter node ``n`` swings: 0.5 but for its own vectors."""
    if not n.arms:
        return 0.5
    v = armsmod.vectors(n.name, n.dir, n.arms)
    return armsmod.turn(*v) if v else 0.5


def build(carrier_graph, catalog, flat=None, hand=None, bulk_hand=None) -> LaneGraph:
    """The lane graph of a carrier graph. ``hand``, ``bulk_hand``: the force's hand sizes, by
    default the stated force's (``fk.force.hands``, the one statement the router and the oracle
    read too); with none stated it stops with ``fk.force.NoForce``."""
    # TEST: F2 C5 the judge's inserter rates follow the stated force; none stated is NoForce
    if hand is None or bulk_hand is None:
        from .. import force as _force
        h, b = _force.hands()
        hand = h if hand is None else hand
        bulk_hand = b if bulk_hand is None else bulk_hand
    # TEST: F1 each row of the lane table, as a small layout judged
    g = carrier_graph
    lg = LaneGraph(graph=g, problems=list(g.problems), catalog=catalog, flat=flat)
    if flat is not None:
        lg.canon = flat.canon()
        lg.stops = _stops(g, flat)
    ports = _ports(g, flat) if flat is not None and flat.held else {}

    def at_port(belt, other):
        """Does ``other`` meet ``belt`` at the port (from outside the module)? How it is read."""
        if belt not in ports:
            return ""
        from .flat import within
        how, mods = ports[belt]
        return "" if all(within(g.nodes[other].owner, m) for m in mods) else how
    belts = {}
    for key, n in g.nodes.items():
        if n.kind in _BELTS:
            if not catalog.entity(n.name).get("belt_speed"):
                lg.problems.append(f"{key}: {n.name} has no belt speed")
                continue
            rate = rates.belt_lane_rate(n.name, catalog)
            kind = "splitter" if n.kind == "splitter" else "lane"
            for lane in ("L", "R"):
                lg.nodes[(key, lane)] = LaneNode((key, lane), kind, key, lane,
                                                 rate * (2 if kind == "splitter" else 1), n.name,
                                                 lane_nets(n.net, lane))
            belts[key] = n
            if key in ports:
                lg.nodes[(key, "")] = LaneNode((key, ""), "machine", key, "", INF, n.name,
                                               port=ports[key][0])
        elif n.kind == "inserter":
            onto = drops_onto(g, key, catalog)
            off = any(via == "pickup" and g.nodes[b].kind in _BELTS
                      for b, via in g.pred.get(key, ()))
            rate = rates.inserter_rate(n.name, hand, bulk_hand, onto_belt=onto, cat=catalog,
                                       turn=_turn_of(n), from_belt=off)
            if rate is None:
                lg.problems.append(f"{key}: {n.name} has no known rotation speed")
                rate = INF
            nets = net_names(n.net)
            lg.nodes[(key, "")] = LaneNode((key, ""), "inserter", key, "", rate, n.name,
                                           nets or None)
        elif n.kind in HOLDER_TYPES:
            hold = key.startswith("~") and n.kind in PASS_THROUGH
            lg.nodes[(key, "")] = LaneNode((key, ""), "hold" if hold else "machine", key, "",
                                           INF, n.name)
    drops = set()
    for a, b, via in g.edges():
        na, nb = g.nodes[a], g.nodes[b]
        if ports and via in _ACROSS and "buffer" in (at_port(a, b), at_port(b, a)):
            # M34: a belt of a buffer's port run onto one outside, or the other way: cut there
            for la in ("",) if at_port(a, b) else ("L", "R"):
                for lb in ("",) if at_port(b, a) else ("L", "R"):
                    lg.add((a, la), (b, lb), "port")
        elif via in ("belt", "curve"):
            if a in belts and b in belts:
                rank, first = _priorities(g, a, b)
                kind = "straight" if via == "belt" else "turn"
                sorts = _sorts(g, a, b)
                for la, lb, _r in phys.moves(kind)[0]:
                    lg.add((a, la), (b, lb), kind, rank, first, sorts)
        elif via == "ug":
            for la, lb, rank in phys.moves("tunnel")[0]:
                lg.add((a, la), (b, lb), "tunnel", rank)
        elif via in ("sideload", "ug_sideload"):
            kind = "side" if via == "sideload" else "ug_side"
            edges, blocked = phys.moves(kind, na.dir, nb.dir, nb.ug)
            for la, lb, rank in edges:
                lg.add((a, la), (b, lb), kind, rank)
            if edges and blocked is not None and (a, blocked) in lg.nodes:
                lg.closed.append(((a, blocked), b))
        elif via == "pickup":
            if at_port(a, b):
                lg.add((a, ""), (b, ""), "pickup", 0)
            elif a in belts:
                for lane in ("L", "R"):
                    lg.add((a, lane), (b, ""), "pickup", 0)
            else:
                lg.add((a, ""), (b, ""), "pickup", 0)
        elif via == "drop":
            drops.add((a, b))
            if at_port(b, a):
                lg.add((a, ""), (b, ""), "drop", 0)
            else:
                _drop(lg, g, belts, a, b)
        elif via == "mine":
            if b in belts and not at_port(b, a):
                lg.add((a, ""), (b, phys.mine_lane(na.dir, nb.dir)), "mine", phys.DROP_RANK)
            else:
                lg.add((a, ""), (b, ""), "mine", 0)
    # an underground exit takes drops from every side (measured)
    for key, n in g.nodes.items():
        if n.kind != "inserter":
            continue
        hand_tiles = g.inserter_tiles(key)
        if hand_tiles is None:
            continue
        b = g.at.get(hand_tiles[1])
        if b is not None and (key, b) not in drops and b in belts \
                and g.nodes[b].kind == "underground-belt" and g.nodes[b].ug == "out":
            if at_port(b, key):
                lg.add((key, ""), (b, ""), "drop", 0)
            else:
                _drop(lg, g, belts, key, b)
    return lg


def _turn(g, b, side):
    """The lane a drop from ``side`` of belt ``b`` fills when ``b`` turns, or None when it runs
    straight."""
    for a, via in g.pred.get(b, ()):
        if via == "curve":
            return phys.turn_drop_lane(g.nodes[a].dir, g.nodes[b].dir, side)
    return None


def _drop(lg, g, belts, a, b):
    na, nb = g.nodes[a], g.nodes[b]
    if b in belts:
        v = armsmod.vectors(na.name, na.dir, na.arms) if na.arms else None
        drop_dir = (armsmod.heading(v[1]) if v else None)
        drop_dir = (na.dir + 8) % 16 if drop_dir is None else drop_dir
        lane = _turn(g, b, (drop_dir + 8) % 16) if nb.kind == "transport-belt" else None
        lane = lane or phys.drop_lane(drop_dir, nb.dir)
        lg.add((a, ""), (b, lane), "drop", phys.DROP_RANK)
    else:
        lg.add((a, ""), (b, ""), "drop", 0)


# -- reading connections -------------------------------------------------------------------------
def _entities_of(lg, conn) -> list:
    """The entities a connection stands on: the one on the cell its belt or pipe end is on (an
    edge port), or the machine the port names, else what its module has on its cells (M17), or
    whatever stands there where the module has nothing on them."""
    # TEST: M17 tests/test_judge_ports.py a machine in the middle of a ring is not the ring's port
    from .flat import across, within
    layout, cat = lg.flat.layout, lg.catalog
    ents = []
    if conn.edge is not None:
        cell = conn.edge[0] if conn.inner else across(conn.edge)
        e = layout.at(cat, cell)
        if e is not None:
            ents.append(e)
    elif conn.machine and conn.machine in layout.entities:
        ents.append(layout.entities[conn.machine])
    else:
        for c in conn.cells:
            e = layout.at(cat, c)
            if e is not None and e not in ents:
                ents.append(e)
        if conn.module and len(ents) > 1:
            ents = [e for e in ents if within(e.owner, conn.module)] or ents
    return ents


def nodes_of(lg, conn) -> tuple:
    """The lane-graph nodes a connection stands on: the lanes of the belt end (or the one lane a
    port names) for a belt, the machine node for a machine; empty where nothing stands there. At
    a cell port of a module read at its ports, a belt's node as the port (``LaneNode.port``); a
    Literal's lanes too, for what it gives is followed on from there (J10)."""
    got = lg._ends.get(conn)
    if got is not None:
        return got
    out = []
    for e in _entities_of(lg, conn):
        as_port = lg.nodes.get((e.key, "")) if conn.at_port else None
        if as_port is not None and as_port.port:
            out.append((e.key, ""))
            if as_port.port == "buffer":
                continue
        lanes = [(e.key, ln) for ln in ("L", "R") if (e.key, ln) in lg.nodes
                 and (conn.lane is None or conn.lane == ln)]
        if lanes:
            out.extend(lanes)
        elif (e.key, "") in lg.nodes:
            out.append((e.key, ""))
    lg._ends[conn] = tuple(out)
    return lg._ends[conn]


def boxes_of(lg, conn) -> tuple:
    """The fluid boxes ``(key, box)`` a fluid connection stands on: every box of a pipe, the box
    of a machine that holds the connection's fluid."""
    g = lg.graph
    out = []
    ents = _entities_of(lg, conn)
    if conn.edge is not None and not conn.inner:
        # Q-facts, G12: a fluid port on a machine's own edge (the machine stands on the port's
        # inside cell) ends at the machine's box. A box's connections are one box in the game (a
        # chemical plant's two input connections on one side hold one fluid), so the net joins
        # it at any of its connections, the port's own or another; the router meets the box so
        inside = lg.flat.layout.at(lg.catalog, conn.edge[0])
        n = g.nodes.get(inside.key) if inside is not None else None
        if n is not None and not n.carrier and any(nid[0] == inside.key for nid in g.boxes):
            ents = [inside]
    for e in ents:
        mine = sorted(nid for nid in g.boxes if nid[0] == e.key)
        n = g.nodes.get(e.key)
        if n is not None and n.carrier:
            out.extend(mine)
            continue
        item = conn.items[0] if conn.items else None
        b = carriersmod.endpoint_box([g.boxes[nid] for nid in mine], item,
                                     "out" if conn.role == "driver" else "in")
        if b is not None:
            out.append((e.key, b.box))
    return tuple(out)


class Usable(set):
    """The nodes a net may ride (``usable``), with the net's items (``items``, a frozenset, or
    None where the flat design does not say): the edges a filtered splitter sorts let through
    only what ``lets`` says."""
    items = None


def net_items(lg, net):
    """The items of net ``net`` (a joined net's path), from the flat design; None without one."""
    flat = lg.flat
    if flat is None:
        return None
    canon = lg.canon
    got = set()
    for fn in flat.nets:
        if canon.get(fn.net, fn.net) == net or fn.net == net:
            for c in fn.connections:
                got |= set(c.items)
    return frozenset(got) if got else None


def usable(lg, net) -> set:
    """The nodes net ``net`` (a joined net's path) may travel on: a lane its carrier names for
    it or names no net for, an inserter that names it or no net, a machine, a hold; never a
    splitter lane a filter stops (``stopped``)."""
    canon = lg.canon
    out = Usable()
    out.items = net_items(lg, net)
    halt = stopped(lg)
    for nid, n in lg.nodes.items():
        if nid in halt:
            continue
        if n.kind in ("machine", "hold") or n.nets is None:
            out.add(nid)
        elif net in {canon.get(x, x) for x in n.nets}:
            out.add(nid)
    return out


def stopped(lg) -> dict:
    """{splitter lane node: item}: the lanes of a filtered splitter its item stops (F1,
    measured): the item comes on that lane from a driver of it, and from the filter's side of
    that lane it comes to nothing that takes it (a consumer of it, or a chest, which takes any
    item: that is a leak, J1, not a stop), so it waits at the splitter and every item behind it
    on the lane waits with it. Cached on the graph."""
    # TEST: F1 tests/test_judge_p62_splitter_filter.py the filter side blocked stops its lane
    got = lg.__dict__.get("_stopped")
    if got is not None:
        return got
    out = {}
    sorting = [(nid, e) for nid, n in lg.nodes.items() if n.kind == "splitter"
               for e in lg.out.get(nid, ()) if e.items is not None and e.items[0] == "only"]
    if sorting and lg.flat is not None:
        drivers, takers = {}, {}
        for fn in lg.flat.nets:
            if fn.fluid:
                continue
            for c in fn.connections:
                for item in c.items:
                    (drivers if c.role == "driver" else takers).setdefault(item, set()).update(
                        nodes_of(lg, c))
        for nid, e in sorting:
            item = e.items[1]
            ahead = reach(lg, [e.dst], items={item})
            if takers.get(item, set()) & ahead or any(_takes_any(lg, v) for v in ahead):
                continue                    # its side takes it somewhere: a consumer, a chest
            if nid in reach(lg, drivers.get(item, ()), items={item}):
                out[nid] = item
    lg.__dict__["_stopped"] = out
    return out


def _takes_any(lg, nid) -> bool:
    """Is node ``nid`` a holder that takes whatever item it is given (a chest, a route's hold, a
    port a belt stands at)?"""
    n = lg.nodes[nid]
    if n.kind == "hold" or n.port:
        return True
    if n.kind != "machine" or lg.catalog is None:
        return False
    try:
        return lg.catalog.kind(n.name) in PASS_THROUGH
    except (KeyError, AttributeError):
        return False


def reach(lg, start, ok=None, items=None) -> set:
    """Every lane node items from ``start`` (nodes) can come to: along every edge, each lane as
    the physics says; a machine takes items in and passes none on (unless it is the start).
    ``ok`` (a set of node ids or a function of one) limits what may be entered; ``items`` (else
    ``ok``'s own, a ``Usable``) limits the edges a filtered splitter sorts (``lets``)."""
    if items is None:
        items = getattr(ok, "items", None)
    if ok is not None and not callable(ok):
        allowed = ok
        ok = allowed.__contains__
    seen, todo = set(), deque()
    for s in start:
        if s in lg.nodes:
            seen.add(s)
            todo.append(s)
    origin = set(seen)
    while todo:
        v = todo.popleft()
        if lg.nodes[v].kind == "machine" and v not in origin:
            continue
        for e in lg.out.get(v, ()):
            if e.dst in seen or (ok is not None and not ok(e.dst)) or not lets(e, items):
                continue
            seen.add(e.dst)
            todo.append(e.dst)
    return seen


def contents(lg, seeds=(), passes=None) -> dict:
    """{node: frozenset(labels)}: every label that can physically reach each node of the lane
    graph from ``seeds`` [(node, label)], moving along every edge by the lane physics: a
    side-load puts both of a belt's lanes onto the near lane, a closed underground lane passes
    nothing, a splitter keeps lanes. A machine takes what reaches it and passes on only what
    it was seeded with; a belt passes on everything. ``passes(edge, label)`` may refuse a move
    (a filtered inserter)."""
    have, todo, origin = {}, deque(), set()
    for node, label in seeds:
        if node in lg.nodes:
            have.setdefault(node, set()).add(label)
            origin.add((node, label))
            todo.append((node, label))
    while todo:
        node, label = todo.popleft()
        if lg.nodes[node].kind == "machine" and (node, label) not in origin:
            continue
        for e in lg.out.get(node, ()):
            if passes is not None and not passes(e, label):
                continue
            got = have.setdefault(e.dst, set())
            if label not in got:
                got.add(label)
                todo.append((e.dst, label))
    return {k: frozenset(v) for k, v in have.items()}


def filters_of(layout) -> dict:
    """{inserter key: items} of the inserters that have a ``filter`` attribute."""
    out = {}
    for e in layout.entities.values():
        flt = e.attr("filter")
        if flt and "inserter" in e.name:
            out[e.key] = frozenset(x.strip() for x in str(flt).replace(",", "|").split("|")
                                   if x.strip())
    return out


_ = (math, carriersmod)
