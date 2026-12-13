"""The connection test for each reach mode (N3, J1, C2).

- default: every driver reaches every consumer;
- ``reach belt``: every driver reaches every consumer's belt;
- ``reach lane``: every driver reaches both lanes of every consumer's belt;
- ``balance belt``: each driver's items come to every consumer's belt in one share;
- ``balance lane``: one share on every lane;
- ``any``: every consumer is reached by some driver, every driver reaches some consumer.

Balance is checked here, by the split matrix of the lane graph, and is not measured in the
oracle (C2).
"""
from __future__ import annotations

__all__ = ["connected", "split_matrix", "MODES"]

MODES = (None, "reach belt", "reach lane", "balance belt", "balance lane", "any")


def split_matrix(lane_graph, flat_net) -> dict:
    """{(driver port, consumer lane): share}: how each driver's items spread."""
    # STUB: the prototype's balance.split_matrix / spread
    raise NotImplementedError


def connected(lane_graph, flat_net) -> tuple:
    """(ok, [(driver port, consumer port, what is missing), ...]) for the net's reach mode."""
    # STUB: balance.judge / connect.connect's per-net connected test
    # TEST: N3 each mode on a layout that meets it and one that does not
    raise NotImplementedError
