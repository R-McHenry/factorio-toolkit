"""The judge as calls: a whole build, one unit, one net; and the ends (J1-J7, A7, A8, B9, E1).

One judge grades every route, on three things (J1): every driver reaches every consumer as the
net's reach mode asks; nothing leaks; and the net's asks are met (A4, with the one tolerance of
``fk.config.met``, A7). A net with no route is reported with a reason, never raised (J2). The
judge never stops a build (J6).
"""
from __future__ import annotations

from .table import Judged
from .ends import Ends

__all__ = ["judge", "judge_unit", "judge_net", "ends"]


def judge(design, layout, table, *, routed=None, options=None, catalog=None) -> Judged:
    """Judge every net of a design on a layout against the ask table.

    ``routed`` (the router's result) and ``options`` let a shortfall be classed *limited by
    setting* (J3); without them the judge classes on the design's bounds alone.
    """
    # STUB: flat.flatten -> carriers.graph -> lanes.build -> for each net: reach.connected,
    # leaks.leaks, flow.net_flow, config.met, shortfall.classify -> table.verdict_of
    # TEST: J1 the three things, each failing alone
    # TEST: J2 J6 an unroutable net is a row and a finding; nothing raises
    # TEST: A7 the same tolerance in every comparison
    # TEST: C5 the judge's figure is within the judge tolerance of the oracle's (corpus)
    raise NotImplementedError


def judge_unit(design, layout, table, unit: str, **kw) -> Judged:
    """Judge one unit alone, on the same basis as in place (A8, B9)."""
    # STUB: flat.flatten(unit=unit), then as judge
    raise NotImplementedError


def judge_net(design, layout, table, net: str, **kw) -> Judged:
    """Judge one net (B9). The router's own test of a standing route (S2)."""
    # STUB
    raise NotImplementedError


def ends(design, layout, table=None, *, catalog=None) -> Ends:
    """Find every end and report it (E1)."""
    # STUB: flat.flatten -> carriers.graph -> ends.find_ends
    raise NotImplementedError
