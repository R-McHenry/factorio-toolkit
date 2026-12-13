"""The directed carrier graph of a layout: which piece feeds which (N2, J1).

Nodes are the layout's carriers (belts, underground ends, splitter halves, inserters, pipes,
pumps) and the machines and chests they serve; an edge is "items can move from here to there"
by the game's rules of facing, underground pairing, inserter pick-up and drop, and fluid box
connection. An inserter is a route piece like a belt (N2).
"""
from __future__ import annotations

__all__ = ["Node", "Graph", "graph", "pipe_runs", "long_pipes"]


class Node:
    # STUB: key, name, cells, kind, nets, ins, outs
    pass


class Graph:
    # STUB: nodes by key, by cell; feeds(key); fed_by(key)
    pass


def graph(layout, catalog) -> Graph:
    """The carrier graph of a layout."""
    # STUB: the prototype's connect.graph, over fk.layout rows in cells
    raise NotImplementedError


def pipe_runs(graph_) -> tuple:
    """The connected runs of pipe of each fluid net."""
    # STUB: connect.pipe_runs
    raise NotImplementedError


def long_pipes(graph_, catalog) -> tuple:
    """The fluid runs too long to join without a pump (N5): reported as design-bound,
    "needs a pump"."""
    # STUB: connect.long_pipes
    # TEST: N5 a run past the game's limit is reported design-bound with the words "needs a pump"
    raise NotImplementedError
