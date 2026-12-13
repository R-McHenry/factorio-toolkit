"""A shortfall's class (J3, J4).

- **Design-bound**, only when a stated bound proves it: supply below the ask, a port narrower
  than the ask, a seed in the way, a missing pump, or placements the player wrote that shut a
  connection in.
- **Limited by setting**, when the player capped the toolkit's effort (P2, U5).
- **Unresolved**, in every other case. It blames neither side.

A setting never turns a shortfall into design-bound (J4): the bounds are tested on the design
alone, before any setting is looked at.
"""
from __future__ import annotations

from ..report import DESIGN_BOUND, LIMITED, UNRESOLVED

__all__ = ["classify", "BOUNDS"]

#: the stated bounds that prove design-bound
BOUNDS = ("supply below the ask", "port narrower than the ask", "seed in the way",
          "needs a pump", "shut in by placements")


def classify(flat_net, row, lane_graph, layout, options=None, route_rec=None) -> tuple:
    """(class, bound or setting, where) for one short connection or one unrouted net."""
    # STUB: the prototype's flowcut.classify / bounds: test each of BOUNDS on the design; else
    # LIMITED when an Effort field that is off, or a work limit reached, would have applied;
    # else UNRESOLVED
    # TEST: J3 one design for each of the five bounds, one limited, one unresolved
    # TEST: J4 turning a setting off never changes a class to design-bound
    raise NotImplementedError


_ = (DESIGN_BOUND, LIMITED, UNRESOLVED)
