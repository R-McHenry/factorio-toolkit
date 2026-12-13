"""What a net's laid carriers can carry (A1, A4, A6, H1).

Two figures for each connection, both capacities and neither a prediction (A1):

- **alone**: the most the route can carry at this connection with the net's other consumers
  not drawing;
- **together**: what it can carry when all the net's connections draw at once, none above its
  figure, the net carrying its total.

Each net is graded alone, its machines at their asks (A2), so a figure inside a factory is what
the route could carry there, not what flows there once a machine upstream runs short.

The solver is a max-flow over the net's own lane graph (``fk.judge.lanes``): every lane, splitter
half and inserter a node with its capacity, every edge as the lane physics makes it; a machine is
an end, never a way through. A net rides only the pieces that name it for the lane in question
(``lanes.usable``), so a net on ``a|b`` has one lane of the belt and a net on ``a+b`` has the
belt's lane with its mate.

A net riding on another net's belt is graded with its host's flow on the shared lanes: the
lanes' capacity less what the other nets of the lane are asked to carry (``shared``), so host and
rider each still meet their own asks (H1).

An **intermittent** connection (A6) is tested alone at its rate, and left out of every other
connection's test and of the net's total.
"""
from __future__ import annotations

import dataclasses
from collections import deque
from dataclasses import dataclass, field

from ..design.model import CONSUMER, DRIVER
from ..facts import rates
from . import lanes as lanesmod

__all__ = ["CutEl", "Flow", "NetFlow", "solve", "alone", "together", "net_flow", "cut",
           "reserved_for", "by_item"]

INF = float("inf")
_BIG = 1e9
_EPS = 1e-9


@dataclass(frozen=True)
class CutEl:
    """One carrier at capacity on a min cut."""
    key: str
    lane: str
    kind: str                       # hand | lane | splitter | edge
    cell: tuple
    rate: float


@dataclass
class Flow:
    value: float
    cut: tuple = ()                 # (CutEl, ...)
    through: dict = field(default_factory=dict)    # node id -> items/s through it


@dataclass
class NetFlow:
    alone: dict                     # {port: items/s or None}
    together: dict                  # {port: items/s or None}
    total: float                    # what all the connections together can carry
    cuts: dict = field(default_factory=dict)       # {port: (CutEl, ...)} for the short ones
    #: what the net asks of all its connections together where that is not the net's own total:
    #: a net of several items split item by item (``by_item``) asks each item the lesser of what
    #: its drivers supply and its consumers need, and no more than their sum (A4, P1); None: the
    #: net's total
    asked: float | None = None
    #: ((item, asked, carried, (port, ...)), ...): each item's own together test (``by_item``)
    items: tuple = ()
    #: a quick reading (``net_flow(quick=True)``) that stopped at the net's together test: the
    #: route carries less than the net asks, so the net is not met whatever its rows say, and
    #: no row was graded (``alone``, ``together`` and ``cuts`` are empty)
    short: bool = False

    def __iter__(self):
        return iter((self.alone, self.together, self.total))


def reserved_for(lg, flat, net) -> dict:
    """{lane node: items/s} the other nets of each shared lane are asked to carry (H1): a lane
    two nets share (``a+b``) holds the total of each of them."""
    canon = lg.canon
    totals = {n.net: n.total for n in flat.nets}
    out = {}
    for nid, n in lg.nodes.items():
        if n.nets is None or n.kind not in ("lane", "splitter"):
            continue
        names = {canon.get(x, x) for x in n.nets}
        if net in names and len(names) > 1:
            out[nid] = sum(totals.get(x, 0.0) for x in names if x != net)
    return out


def _wanted(rate):
    return _BIG if not rate else float(rate)


def _drops(lg, live):
    """{inserter node: [lane node, ...]} of the inserters among ``live`` that drop onto a belt
    lane among ``live``."""
    out = {}
    for nid in live:
        if lg.nodes[nid].kind != "inserter":
            continue
        to = [e.dst for e in lg.out.get(nid, ()) if e.via == "drop" and e.dst in live
              and lg.nodes[e.dst].kind == "lane"]
        if to:
            out[nid] = to
    return out


#: Rounds of the busy-lane pass (``solve``): each re-solves with every dropping inserter's
#: capacity set from the load the last solve put on its lane upstream of it.
_BUSY_ROUNDS = 8


def solve(lg, ok, sources, sinks, reserved=None) -> Flow:
    """The max-flow from ``sources`` to ``sinks`` over the nodes ``ok``: each a list of
    ``(nodes, rate)``; a connection's nodes (its belt end's lanes or its machine) taken as
    one end of that rate.

    An inserter dropping onto a lane that already carries items waits for gaps: the items coming
    along the lane go first, so it delivers at most the room left past its drop (F1, the bound
    ``rates.onto_busy_lane``, the lesser of its rate and that room). Its capacity is set from what
    reaches its drop on that lane from elsewhere (and what other nets are asked to carry there,
    H1), and the flow solved again, until the capacities settle."""
    # TEST: F1 C5 an inserter onto a lane loaded upstream carries less than onto an empty lane
    reserved = reserved or {}
    caps = {}
    fl = None
    for _round in range(_BUSY_ROUNDS):
        fl, edge_flow, live = _solve(lg, ok, sources, sinks, reserved, caps)
        drops = _drops(lg, live)
        if not drops:
            break
        new = {}
        for i, lanes_to in drops.items():
            base = lg.nodes[i].cap
            got = base
            for d in lanes_to:
                load = reserved.get(d, 0.0) + sum(
                    v for (u, w), v in edge_flow.get(d, {}).items() if u != i)
                got = min(got, rates.onto_busy_lane(base, lg.nodes[d].cap, load))
            if got < base - _EPS:
                new[i] = got
        # settled: no capacity moved by more than a hundredth of an item a second
        if all(abs(new.get(i, lg.nodes[i].cap) - caps.get(i, lg.nodes[i].cap)) < 1e-2
               for i in drops):
            break
        # halfway to the new figure from the second round on, so two inserters that load each
        # other's lanes settle instead of swinging
        if caps:
            new = {i: (caps.get(i, lg.nodes[i].cap) + new.get(i, lg.nodes[i].cap)) / 2
                   for i in set(caps) | set(new)}
        caps = new
    return fl


def _solve(lg, ok, sources, sinks, reserved, caps):
    """One max-flow (``solve``) with the inserter capacities ``caps`` in place of their own.
    -> (Flow, {node: {(source node, node): items/s}} into each node, the live nodes)."""
    src_nodes = {n for nodes, _r in sources for n in nodes}
    snk_nodes = {n for nodes, _r in sinks for n in nodes}
    res, adj = {}, {}

    def link(u, v, c):
        if (u, v) not in res:
            adj.setdefault(u, []).append(v)
            adj.setdefault(v, []).append(u)
            res[(u, v)] = 0.0
            res.setdefault((v, u), 0.0)
        res[(u, v)] += c
    live = set()
    for nid in lg.nodes:
        n = lg.nodes[nid]
        if nid not in ok and nid not in src_nodes and nid not in snk_nodes:
            continue
        live.add(nid)
        if n.kind in ("machine", "hold"):
            cap = _BIG
        else:
            cap = max(0.0, min(caps.get(nid, n.cap), _BIG) - reserved.get(nid, 0.0))
        link((nid, 0), (nid, 1), cap)
    for e in lg.edges():
        if e.src not in live or e.dst not in live:
            continue
        if lg.nodes[e.src].kind == "machine" and e.src not in src_nodes:
            continue
        if lg.nodes[e.dst].kind == "machine" and e.dst not in snk_nodes:
            continue
        link((e.src, 1), (e.dst, 0), min(e.cap, _BIG))
    S, T = ("<source>", 1), ("<sink>", 0)
    for i, (nodes, rate) in enumerate(sources):
        if rate <= 0:
            continue
        aux = (("<in>", i), 1)
        link(S, aux, min(rate, _BIG))
        for n in nodes:
            if n in live:
                link(aux, (n, 0), _BIG)
    for i, (nodes, rate) in enumerate(sinks):
        if rate <= 0:
            continue
        aux = (("<out>", i), 0)
        link(aux, T, min(rate, _BIG))
        for n in nodes:
            if n in live:
                link((n, 1), aux, _BIG)
    if S not in adj or T not in adj:
        return Flow(0.0), {}, live
    flow = 0.0
    orig = dict(res)
    while True:                                    # Edmonds-Karp
        par = {S: None}
        todo = deque([S])
        while todo and T not in par:
            u = todo.popleft()
            for v in adj.get(u, ()):
                if v not in par and res[(u, v)] > _EPS:
                    par[v] = u
                    todo.append(v)
        if T not in par:
            break
        push, v = INF, T
        while par[v] is not None:
            push = min(push, res[(par[v], v)])
            v = par[v]
        v = T
        while par[v] is not None:
            res[(par[v], v)] -= push
            res[(v, par[v])] += push
            v = par[v]
        flow += push
        if flow >= _BIG / 2:
            break
    reached = set(par) - {S}
    cut = []
    g = lg.graph
    for nid in sorted(lg.nodes):
        n = lg.nodes[nid]
        if (nid, 0) in reached and (nid, 1) not in reached and n.kind in (
                "lane", "splitter", "inserter") and ((nid, 0), (nid, 1)) in orig:
            kind = "hand" if n.kind == "inserter" else n.kind
            gn = g.nodes.get(n.key)
            cut.append(CutEl(n.key, n.lane, kind, gn.cell if gn else (0, 0),
                             orig[((nid, 0), (nid, 1))]))
    through = {nid: orig[((nid, 0), (nid, 1))] - res[((nid, 0), (nid, 1))]
               for nid in live if ((nid, 0), (nid, 1)) in orig}
    edge_flow = {}
    for (u, v), c in orig.items():
        if c > 0 and u[1] == 1 and v[1] == 0 and u[0] != v[0] and u[0] in lg.nodes \
                and v[0] in lg.nodes:
            f = c - res[(u, v)]
            if f > _EPS:
                edge_flow.setdefault(v[0], {})[(u[0], v[0])] = f
    return (Flow(min(flow, _BIG) if flow < _BIG / 2 else INF, tuple(cut), through),
            edge_flow, live)


def _ends(lg, flat_net):
    """[(conn, nodes)] of the net's solid connections; an open head (``open_head``) stands only on
    the lanes of its belt the net's own hands fill downstream of it (``_head_lanes``)."""
    out = []
    drivers = [c for c in flat_net.connections if c.role == DRIVER and not c.fluid]
    heads = [c for c in drivers if open_head(c)]
    for c in flat_net.connections:
        if c.fluid:
            continue
        nodes = lanesmod.nodes_of(lg, c)
        if c in heads and len(heads) < len(drivers):
            nodes = _head_lanes(lg, nodes, [d for d in drivers if d not in heads])
            if not nodes:
                continue
        out.append((c, nodes))
    return out


_KEEP = ("straight", "turn", "tunnel")


def _head_lanes(lg, nodes, drivers):
    """The lanes among ``nodes`` (an open head's belt end) that the net's ``drivers`` fill: a lane
    from which, along the belt (each item keeping its lane), a lane is reached that a driver's
    hand drops onto, or a drill mines onto. () when none is."""
    starts = set()
    for d in drivers:
        for m in lanesmod.nodes_of(lg, d):
            if lg.nodes[m].kind in ("lane", "splitter"):
                starts.add(m)
                continue
            for e in lg.out.get(m, ()):
                if e.via == "mine":
                    starts.add(e.dst)
                elif e.via == "pickup":
                    starts.update(x.dst for x in lg.out.get(e.dst, ()) if x.via == "drop")
    out = []
    for n in nodes:
        if lg.nodes.get(n) is None or lg.nodes[n].kind not in ("lane", "splitter"):
            continue
        seen, todo = {n}, [n]
        while todo:
            v = todo.pop()
            if v in starts:
                out.append(n)
                break
            for e in lg.out.get(v, ()):
                if e.via in _KEEP and e.dst not in seen:
                    seen.add(e.dst)
                    todo.append(e.dst)
    return tuple(out)


def open_head(c) -> bool:
    """Is driver ``c`` the open head of a module's belt: an edge port of a module (not the
    design's own boundary) on the module's own net, owed nothing (A5, A6, P1), that no net outside
    the module joins? (The first cell of a Stack of furnace cells whose plate belt starts at its
    north edge.) Owed nothing, it is an unlimited driver (A5), as the ask table reads it, but
    only on the lanes the net's own hands fill along that belt (``_head_lanes``): before, it
    stood on both lanes, and a route that side-loads two one-lane lines onto one lane was graded
    at the whole belt (bay-ldsbay cu12: 27.8/s, the game 15.0). A driver of the design's own
    boundary is left as it is."""
    # TEST: F1 A4 tests/test_judge_pass18_lane_merge.py
    return (c.role == DRIVER and getattr(c, "inner", False)
            and getattr(c, "edge", None) is not None and not getattr(c, "fluid", False)
            and c.figure <= 0 and not getattr(c, "intermittent", False)
            and not str(c.port).startswith("."))


def _supply(ends, skip=None, only=None):
    return [(nodes, _wanted(c.figure)) for c, nodes in ends
            if c.role == DRIVER and c is not skip and (only is None or c is only)]


def alone(lg, flat_net, conn, shared=()) -> Flow:
    """The max flow to (or from) one connection alone: its net's drivers at their figures into
    this consumer at no limit; or this driver at its figure into every consumer at no limit."""
    ends = _ends(lg, flat_net)
    ok = lanesmod.usable(lg, flat_net.net)
    reserved = dict(shared) if shared else {}
    nodes = dict((id(c), n) for c, n in ends)
    mine = next((c for c, _n in ends if c == conn), conn)
    if mine.role == CONSUMER:
        src = [(n, _wanted(c.figure)) for c, n in ends if c.role == DRIVER]
        snk = [(nodes.get(id(mine)) or lanesmod.nodes_of(lg, mine), _BIG)]
    else:
        src = [(lanesmod.nodes_of(lg, mine), _wanted(mine.figure))]
        snk = [(n, _BIG) for c, n in ends if c.role == CONSUMER]
    return solve(lg, ok, src, snk, reserved)


def _together(lg, ok, ends, reserved, drop=None):
    src = [(n, _wanted(c.figure)) for c, n in ends
           if c.role == DRIVER and not c.intermittent and c is not drop]
    snk = [(n, c.figure) for c, n in ends
           if c.role == CONSUMER and not c.intermittent and c is not drop and c.figure > 0]
    return solve(lg, ok, src, snk, reserved)


def _hops(lg, ok, start, forward):
    """{node: fewest edges from any of ``start``} over the nodes ``ok``, along the flow
    (``forward``) or against it."""
    dist, todo = {}, deque()
    for n in start:
        if n in lg.nodes:
            dist[n] = 0
            todo.append(n)
    while todo:
        v = todo.popleft()
        edges = lg.out.get(v, ()) if forward else lg.inn.get(v, ())
        for e in edges:
            w = e.dst if forward else e.src
            if w in dist or (w not in ok and w not in lg.nodes):
                continue
            if w not in ok:
                continue
            dist[w] = dist[v] + 1
            todo.append(w)
    return dist


def _first_come(lg, ok, ends, reserved) -> dict:
    """{port: rate} of a net its route cannot carry whole: the consumers taken in the order
    items reach them (fewest steps from a driver first), each given what the route still carries
    to it once the ones before it have theirs; the drivers likewise from the one farthest
    upstream, into every consumer at its figure."""
    # TEST: C5 one lane asked more than it carries: the consumers nearest the drivers get their
    #       figures, the last ones what is left, as the game measures
    live = [(c, n) for c, n in ends if not c.intermittent and c.figure > 0]
    drv = [(c, n) for c, n in live if c.role == DRIVER]
    con = [(c, n) for c, n in live if c.role == CONSUMER]
    out = {}
    ok2 = set(ok) | {x for _c, n in live for x in n}
    down = _hops(lg, ok2, [x for _c, n in drv for x in n], True)
    up = _hops(lg, ok2, [x for _c, n in con for x in n], False)
    src_all = [(n, _wanted(c.figure)) for c, n in ends
               if c.role == DRIVER and not c.intermittent]
    snk_all = [(n, c.figure) for c, n in con]

    def pos(dist, nodes):
        return min((dist[x] for x in nodes if x in dist), default=10 ** 9)
    order = sorted(con, key=lambda cn: (pos(down, cn[1]), cn[0].port))
    took = []
    for k in range(len(order)):
        c, n = order[k]
        # what the route still carries to it once the ones before it have what they took
        # (first come first served along the belt: what follows from the belt alone, no estimate
        # of how much a hand misses of a moving lane)
        v = solve(lg, ok, src_all, [(m, g) for (_c, m), g in zip(order, took) if g > 0]
                  + [(n, _BIG)], reserved).value
        got = min(c.figure, max(0.0, v - sum(took)))
        took.append(max(0.0, got))
        out[c.port] = took[-1]
    order = sorted(drv, key=lambda cn: (-pos(up, cn[1]), cn[0].port))
    before = 0.0
    for k in range(len(order)):
        v = solve(lg, ok, [(n, _wanted(c.figure)) for c, n in order[:k + 1]], snk_all,
                  reserved).value
        c = order[k][0]
        out[c.port] = max(0.0, min(c.figure, v - before))
        before = max(before, v)
    return out


def together(lg, flat_net, shared=()) -> dict:
    """{port: rate} with every connection capped at its figure (A4)."""
    return net_flow(lg, flat_net, shared).together


def _alone_of(lg, ok, ends, mine, reserved) -> Flow:
    """``alone`` over given ends and nodes."""
    if mine.role == CONSUMER:
        src = [(n, _wanted(c.figure)) for c, n in ends if c.role == DRIVER]
        snk = [(next((n for c, n in ends if c is mine), None)
                or lanesmod.nodes_of(lg, mine), _BIG)]
    else:
        src = [(next((n for c, n in ends if c is mine), None)
                or lanesmod.nodes_of(lg, mine), _wanted(mine.figure))]
        snk = [(n, _BIG) for c, n in ends if c.role == CONSUMER]
    return solve(lg, ok, src, snk, reserved)


def _core(lg, ok, ends, reserved, total) -> NetFlow:
    """``net_flow`` over given ends and nodes: one commodity."""
    all_ = _together(lg, ok, ends, reserved)
    alone_, together_, cuts = {}, {}, {}
    wants = sum(c.figure for c, _n in ends if c.role == CONSUMER and not c.intermittent)
    full = wants > 0 and all_.value >= min(wants, total or wants) * (1 - 1e-6)
    for c, nodes in ends:
        if c.figure <= 0:
            alone_[c.port] = None
            together_[c.port] = None
            continue
        fl = _alone_of(lg, ok, ends, c, reserved)
        alone_[c.port] = fl.value
        if fl.value < c.figure:
            cuts[c.port] = fl.cut
        if c.intermittent:
            together_[c.port] = None
        elif full:
            together_[c.port] = min(c.figure, fl.value)
    if not full:
        # a route that cannot carry the whole net delivers what it carries first come first
        # served along the belt (C5, measured: the consumers nearest the drivers are filled,
        # the last ones get what is left; the drivers nearest the consumers wait)
        together_.update(_first_come(lg, ok, ends, reserved))
    if not full:
        for c, _n in ends:
            if c.port not in cuts and together_.get(c.port) is not None \
                    and together_[c.port] < c.figure:
                cuts[c.port] = all_.cut
    return NetFlow(alone_, together_, all_.value, cuts)


def _item_trace(lg) -> dict:
    """{node: items} where each item of the layout's drivers can come to by physics
    (``leaks.trace_items``), once for a lane graph."""
    got = getattr(lg, "_item_trace", None)
    if got is None:
        from .leaks import trace_items
        got = trace_items(lg, lg.flat) if lg.flat is not None else {}
        lg._item_trace = got
    return got


def by_item(lg, flat_net, ends, ok) -> list:
    """A net whose connections carry two or more items, each connection its own (a lane pair
    ``in a | b`` joined with the nets that feed each lane), split into one commodity for each
    item (F1, J1): [(item, ends, nodes)]. An item rides only the nodes the physics lets it reach
    (``_item_trace``): on a lane pair, its own lane; a side-load that puts both lanes of a belt
    onto one lane puts the item on that one lane alone. A connection of one item keeps its
    figure; one of several items is given the item's share of it, in proportion to what the
    single-item connections of the other role ask of each item (evenly where they ask
    nothing). [] when there is nothing to split."""
    # TEST: F1 J1 an item side-loaded onto one lane of a pair is graded at that lane's rate
    live = [(c, n) for c, n in ends if c.figure > 0]
    if not all(getattr(c, "items", None) for c, _n in live):
        return []                   # a connection that names no item: nothing to split on
    items = sorted({i for c, _n in live for i in c.items})
    if len(items) < 2 or not any(len(c.items) == 1 for c, _n in live):
        return []
    trace = _item_trace(lg)
    if not trace:
        return []
    asked = {DRIVER: {}, CONSUMER: {}}
    for c, _n in live:
        if len(c.items) == 1 and not c.intermittent:
            asked[c.role][c.items[0]] = asked[c.role].get(c.items[0], 0.0) + c.figure
    out = []
    for item in items:
        sub = []
        for c, n in ends:
            if item not in c.items:
                continue
            if len(c.items) > 1 and c.figure > 0:
                other = asked[CONSUMER if c.role == DRIVER else DRIVER]
                mine = [other.get(i, 0.0) for i in c.items]
                share = (other.get(item, 0.0) / sum(mine)) if sum(mine) > 0 else 1 / len(c.items)
                c = dataclasses.replace(c, figure=c.figure * share)
            sub.append((c, n))
        nodes = {x for _c, n in sub for x in n}
        ok_i = {v for v in ok if item in trace.get(v, ())} | nodes
        out.append((item, sub, ok_i))
    return out


def _short_total(lg, flat_net, ends, ok, reserved) -> NetFlow | None:
    """The quick reading (``net_flow(quick=True)``): the net's together test alone, the same
    figures the full reading takes for it (the joined solve's value, each item's own where the
    net splits by item, ``asked`` as there). A NetFlow marked ``short`` when the route carries
    less than the net asks (A4, A7): the net is then not met whatever its rows say, and the
    solves for each connection alone and for the first come along the belt are not made. None
    when the test passes, or when the full reading's net test would not read the total (no
    driver or no consumer)."""
    # TEST: A4 tests/test_judge_pass24_quick.py the quick reading's verdict is the full one's
    from .. import config
    if not any(c.role == DRIVER for c, _n in ends) or not any(
            c.role == CONSUMER for c, _n in ends):
        return None
    total = _together(lg, ok, ends, reserved).value
    asked = None
    split = by_item(lg, flat_net, ends, ok)
    if split:
        items_total, asked = 0.0, 0.0
        for _item, sub, ok_i in split:
            supply = sum(c.figure for c, _n in sub if c.role == DRIVER and not c.intermittent)
            need = sum(c.figure for c, _n in sub if c.role == CONSUMER and not c.intermittent)
            want = min(supply, need) if supply > 0 else need
            items_total += _together(lg, ok_i, sub, reserved).value
            asked += want
        total = min(total, items_total)
    want = flat_net.total
    if asked is not None and flat_net.total > 0:
        want = min(flat_net.total, asked)
    if want <= 0 or config.met(want, total):
        return None
    return NetFlow({}, {}, total, {}, asked=asked, short=True)


def net_flow(lg, flat_net, shared=(), quick=False) -> NetFlow:
    """(alone by port, together by port, total). A net of several items each on connections of
    its own (``by_item``) is also solved item by item, each item over the nodes it can reach,
    and every figure is the lesser of the two: one max-flow lets one item's room carry another's
    (a lane pair's belt is two lanes, but each item has one)."""
    # TEST: A4 both conditions are tested and both must hold
    # TEST: A6 an intermittent connection is tested alone and left out of the others' test
    # TEST: H1 a rider changes neither what the host nor what the rider is owed
    ends = _ends(lg, flat_net)
    ok = lanesmod.usable(lg, flat_net.net)
    reserved = dict(shared) if shared else {}
    if quick and not getattr(flat_net, "sushi", False):
        got = _short_total(lg, flat_net, ends, ok, reserved)
        if got is not None:
            return got
    nf = _core(lg, ok, ends, reserved, flat_net.total)
    split = by_item(lg, flat_net, ends, ok)
    if not split:
        return nf
    # the joined solve is one commodity: what it says a connection can carry alone is a bound
    # (the items' own solves can only carry less), but how it shares a route the net cannot
    # carry whole (``_first_come``) moves one item's shortfall onto another item's connections
    # (bay-redbay: the gear makers' iron feeds, short at their hands, left the copper furnaces'
    # takes 0/s in the joined first come). So of the joined solve only the bound is kept; the
    # sharing is each item's own
    fig = {c.port: c.figure for c, _n in ends}
    alone_ = dict(nf.alone)
    together_ = {p: (None if t is None else min(fig.get(p, t), nf.alone.get(p) or 0.0))
                 for p, t in nf.together.items()}
    cuts = {p: x for p, x in nf.cuts.items()
            if nf.alone.get(p) is not None and nf.alone[p] < fig.get(p, 0.0)}
    sums_a, sums_t, total, asked, rows = {}, {}, 0.0, 0.0, []
    multi = {c.port for c, _n in ends if len(c.items) > 1}
    for item, sub, ok_i in split:
        # the item's own total, as the net's (A4): the lesser of what its drivers supply and
        # what its consumers ask
        supply = sum(c.figure for c, _n in sub if c.role == DRIVER and not c.intermittent)
        need = sum(c.figure for c, _n in sub if c.role == CONSUMER and not c.intermittent)
        want = min(supply, need) if supply > 0 else need
        f = _core(lg, ok_i, sub, reserved, want)
        total += f.total
        asked += want
        rows.append((item, want, f.total, tuple(c.port for c, _n in sub
                                                if c.figure > 0 and not c.intermittent)))
        for c, _n in sub:
            a, t = f.alone.get(c.port), f.together.get(c.port)
            if c.port in multi:
                if a is not None:
                    sums_a[c.port] = sums_a.get(c.port, 0.0) + a
                if t is not None:
                    sums_t[c.port] = sums_t.get(c.port, 0.0) + t
                continue
            if a is not None and alone_.get(c.port) is not None and a < alone_[c.port]:
                alone_[c.port] = a
                if c.port in f.cuts:
                    cuts[c.port] = f.cuts[c.port]
            if t is not None and together_.get(c.port) is not None and t < together_[c.port]:
                together_[c.port] = t
                if c.port in f.cuts:
                    cuts.setdefault(c.port, f.cuts[c.port])
    for port, a in sums_a.items():
        if alone_.get(port) is not None:
            alone_[port] = min(alone_[port], a)
    for port, t in sums_t.items():
        if together_.get(port) is not None:
            together_[port] = min(together_[port], t)
    return NetFlow(alone_, together_, min(nf.total, total), cuts, asked=asked, items=tuple(rows))


def cut(lg, flat_net, conn):
    """The min cut that binds a short connection: the carriers on it, for the shortfall's class
    and its "where" (J3)."""
    return alone(lg, flat_net, conn, reserved_for(lg, lg.flat, flat_net.net)).cut
