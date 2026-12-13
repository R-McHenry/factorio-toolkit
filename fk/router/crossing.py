"""The one crossing between the project's forms and the carried router's (G7 note, G22).

The carried router (``fk.router.carried``) keeps a private form: its own netlist records, a
layout in game centres, its own settings words. This module is the only code that imports it.
Going in, every number is read by naming the layout's system (G22) and converted; coming out,
the carriers the router laid become ``fk.layout.Entity`` rows keyed ``~net/...`` in the layout's
system, and its failures become findings (J2).

What crosses, in:

- the design's nets of the unit, with each connection's port resolved to cells or an edge (J7)
  and its figure from the ask table (A3);
- the standing layout: the player's entities, the standing routes with their owners (S1), the
  hulls of units already routed (B9);
- options: effort (P2), sharing (H3), cells to stay off (Z5), work limit (U5), the stop request
  and progress callbacks (B6).

Out: the route pieces, each net's state, cost and work, the unit's key parts and hull.
"""
from __future__ import annotations

__all__ = ["route_unit", "route_net", "to_carried", "from_carried", "settings_of"]


def to_carried(design, layout, table, unit: str, records, options):
    """The carried router's inputs for one unit: (its flat netlist, its layout, its context)."""
    # STUB: see fk/router/carried/__init__.py for the exact fields the router reads
    raise NotImplementedError


def from_carried(routed, layout, unit: str):
    """The carried router's result -> (new layout, RouteRec rows, UnitRec, findings)."""
    # STUB
    raise NotImplementedError


def settings_of(options, net: str, scope: str):
    """An ``Options`` value as the carried router's settings for one net (P2, H3)."""
    # STUB
    raise NotImplementedError


def route_unit(design, layout, table, unit: str, nets, records, options, stop=None,
               progress=None):
    """Search routes for ``nets`` of one unit. Returns (layout, routes, unit record, findings,
    finished)."""
    # STUB: to_carried -> carried.route.route_unit -> from_carried
    # TEST: G22 every number handed to the router is read by naming the layout's system
    # TEST: G26 the crossing gives rotated routes of equal cost for a design at turns 0-3
    raise NotImplementedError


def route_net(design, layout, table, net: str, records, options, stop=None):
    """Search a route for one net."""
    # STUB: to_carried -> carried.route.route_net -> from_carried
    raise NotImplementedError
