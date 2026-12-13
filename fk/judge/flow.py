"""What a net's laid carriers can carry (A1, A4, A6, H1).

Two figures for each connection, both capacities and neither a prediction (A1):

- **alone**: the most the route can carry at this connection with the net's other consumers
  not drawing;
- **together**: what it carries when all the net's connections carry at once, none above its
  figure, the net carrying its total.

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

from collections import deque
from dataclasses import dataclass, field

from ..design.model import CONSUMER, DRIVER
from . import lanes as lanesmod

__all__ = ["CutEl", "Flow", "NetFlow", "solve", "alone", "together", "net_flow", "cut",
           "reserved_for"]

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
    total: float                    # what all the connections together carry
    cuts: dict = field(default_factory=dict)       # {port: (CutEl, ...)} for the short ones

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


def solve(lg, ok, sources, sinks, reserved=None) -> Flow:
    """The max-flow from ``sources`` to ``sinks`` over the nodes ``ok``: each a list of
    ``(nodes, rate)``; a connection's nodes (its belt end's lanes or its machine) taken as
    one end of that rate."""
    reserved = reserved or {}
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
            cap = max(0.0, min(n.cap, _BIG) - reserved.get(nid, 0.0))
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
        return Flow(0.0)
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
    return Flow(min(flow, _BIG) if flow < _BIG / 2 else INF, tuple(cut), through)


def _ends(lg, flat_net):
    """[(conn, nodes)] of the net's solid connections."""
    out = []
    for c in flat_net.connections:
        if c.fluid:
            continue
        out.append((c, lanesmod.nodes_of(lg, c)))
    return out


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


def together(lg, flat_net, shared=()) -> dict:
    """{port: rate} with every connection capped at its figure (A4)."""
    return net_flow(lg, flat_net, shared).together


def net_flow(lg, flat_net, shared=()) -> NetFlow:
    """(alone by port, together by port, total)."""
    # TEST: A4 both conditions are tested and both must hold
    # TEST: A6 an intermittent connection is tested alone and left out of the others' test
    # TEST: H1 a rider changes neither what the host nor what the rider is owed
    ends = _ends(lg, flat_net)
    ok = lanesmod.usable(lg, flat_net.net)
    reserved = dict(shared) if shared else {}
    all_ = _together(lg, ok, ends, reserved)
    alone_, together_, cuts = {}, {}, {}
    wants = sum(c.figure for c, _n in ends if c.role == CONSUMER and not c.intermittent)
    full = wants > 0 and all_.value >= min(wants, flat_net.total or wants) * (1 - 1e-6)
    for c, nodes in ends:
        if c.figure <= 0:
            alone_[c.port] = None
            together_[c.port] = None
            continue
        fl = alone(lg, flat_net, c, shared)
        alone_[c.port] = fl.value
        if fl.value < c.figure:
            cuts[c.port] = fl.cut
        if c.intermittent:
            together_[c.port] = None
        elif full:
            together_[c.port] = min(c.figure, fl.value)
        else:
            rest = _together(lg, ok, ends, reserved, drop=c)
            together_[c.port] = max(0.0, min(c.figure, all_.value - rest.value))
    if not full:
        for c, _n in ends:
            if c.port not in cuts and together_.get(c.port) is not None \
                    and together_[c.port] < c.figure:
                cuts[c.port] = all_.cut
    return NetFlow(alone_, together_, all_.value, cuts)


def cut(lg, flat_net, conn):
    """The min cut that binds a short connection: the carriers on it, for the shortfall's class
    and its "where" (J3)."""
    return alone(lg, flat_net, conn, reserved_for(lg, lg.flat, flat_net.net)).cut
