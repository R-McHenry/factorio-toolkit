"""Lua mode: the design's own figure (O6, O7, C1).

The design's entities stand in the oracle with no route between them. A toolkit script moves
each net's items from its drivers to its consumers; nothing limits a move except the room the
consumer has. Supply and sinks are set as in O2. The measurement is what each consumer takes
and each recipe makes when every route carries all that is asked of it. It has O5's shape and
says nothing about any route. A connection the script cannot move items for is listed (O7).
"""
from __future__ import annotations

from .oracle import Measurement

__all__ = ["lua_mode", "groups"]


def groups(design, table) -> tuple:
    """For each net: the inventories or belt cells its drivers give from and its consumers take
    into, resolved from the ports (cells, edges and the machines they stand on)."""
    # STUB: the prototype's oraclelua.groups, from Design ports instead of machine kinds
    raise NotImplementedError


def lua_mode(design, table, *, ticks: int = 3600, warmup: int = 1800, factorio=None) -> Measurement:
    """Run a design in Lua mode."""
    # STUB: the prototype's oraclelua.run
    # TEST: O6 no route piece stands; a move is limited only by the consumer's room
    # TEST: O7 the result has O5's shape and lists the connections it could not move
    raise NotImplementedError
