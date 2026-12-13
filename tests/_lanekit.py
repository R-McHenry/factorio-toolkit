"""Helpers for the lane tests: a layout from rows of text, its lane graph, and a flow call.

Rows are layout lines (``e KEY NAME x,y DIR attrs``) with each entity at its origin cell (G11);
directions N E S W; an inserter faces the side it picks from; both ends of an underground face
the flow and carry ``ug=in`` / ``ug=out``.
"""
from fk.facts.catalog import Catalog
from fk.judge import carriers, flow, lanes
from fk.layout import text

CAT = Catalog.load()
INF = float("inf")
IRON, COPPER, COAL, ORE = "iron-plate", "copper-plate", "coal", "iron-ore"


def layout(rows):
    return text.loads("fkp 3 t\n" + "\n".join(rows))


def graph(rows):
    """The lane graph of the layout of ``rows`` (the carrier graph under it as ``.graph``)."""
    return lanes.build(carriers.graph(layout(rows), CAT), CAT)


def belt_row(prefix, y, x0, x1, d="E", name="transport-belt", net="a"):
    return [f"e {prefix}{x} {name} {x},{y} {d} net={net}" for x in range(x0, x1)]


def edges(lg, via):
    return {(e.src, e.dst) for e in lg.edges() if e.via == via}


def maxflow(lg, sources, sinks):
    """The flow of ``flow.solve`` over every node of ``lg``; ``sources``, ``sinks``: lists of
    ``(nodes, rate)``."""
    return flow.solve(lg, set(lg.nodes), sources, sinks)


class Conn:
    """A connection as ``flow.net_flow`` reads one: a port, a role, a figure, its lane nodes."""

    def __init__(self, port, role, figure, nodes, intermittent=False):
        self.port, self.role, self.figure = port, role, figure
        self.intermittent, self.fluid, self.lane = intermittent, False, None
        self.nodes = tuple(nodes)


class FlatNet:
    def __init__(self, lg, net, conns, total=None):
        self.net, self.connections = net, tuple(conns)
        self.total = total
        for c in conns:
            lg._ends[c] = c.nodes


def netflow(lg, net, conns, total=None):
    return flow.net_flow(lg, FlatNet(lg, net, conns, total))
