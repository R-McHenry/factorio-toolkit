"""What a net's laid carriers can carry (A1, A4, A6, H1).

Two figures for each connection, both capacities and neither a prediction (A1):

- **alone**: the most the route can carry at this connection with the net's other consumers
  not drawing;
- **together**: what it carries when all the net's connections carry at once, none above its
  figure, the net carrying its total.

A net riding on another net's belt is graded with its host's flow on the shared lanes: host and
rider each still meet their own asks (H1).
"""
from __future__ import annotations

__all__ = ["alone", "together", "net_flow", "cut"]


def alone(lane_graph, flat_net, conn, shared=()) -> float:
    """The max flow to (or from) one connection alone."""
    # STUB: the prototype's maxflow.solve for one sink
    raise NotImplementedError


def together(lane_graph, flat_net, shared=()) -> dict:
    """{port: rate} with every connection capped at its figure (A4)."""
    # STUB: the prototype's maxflow.of_net / throughput.solve
    raise NotImplementedError


def net_flow(lane_graph, flat_net, shared=()):
    """(alone by port, together by port, total)."""
    # STUB
    # TEST: A4 both conditions are tested and both must hold
    # TEST: A6 an intermittent connection is tested alone and left out of the others' test
    # TEST: H1 a rider changes neither what the host nor what the rider is owed
    raise NotImplementedError


def cut(lane_graph, flat_net, conn):
    """The min cut that binds a short connection: the carriers on it, for the shortfall's class
    and its "where" (J3)."""
    # STUB: the prototype's flowcut.cut
    raise NotImplementedError
