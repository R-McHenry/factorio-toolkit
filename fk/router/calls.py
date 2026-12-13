"""The router as calls: for a whole build, for one unit, for one net (B9, N1-N6, R1, R2, J2).

A whole build's routes are the calls for each unit in turn, innermost first, each on the layout
the call before returned and given the unit records the calls before returned: the same routes,
failures, unit keys and hulls (B9). Which modules are units is the script's choice (M15).

Every net is routed by the same code path whatever carries it (N4): belts, undergrounds,
splitters and inserters for items, pipes for fluid (N2, N5). A net whose flow is more than one
lane carries takes as many lanes and belts as its flow needs, when width is asked (N2, P2).
A fluid run too long to join without a pump is reported as design-bound, "needs a pump" (N5);
the player places pumps.
"""
from __future__ import annotations

from .options import Options
from .result import Routed

__all__ = ["route", "route_unit", "route_net", "unit_order"]


def unit_order(design, units) -> tuple:
    """The units of a build in routing order: innermost first, then by path; the top level
    ("") last."""
    paths = sorted(set(units) - {""}, key=lambda p: (-p.count("/"), p))
    return tuple(paths) + ("",)


def route(design, layout, table, *, units=(), options: Options = Options(), store=None,
          stop=None, progress=None) -> Routed:
    """Route a whole design.

    ``layout`` is the standing layout: the design's entities and whatever routes stand (the
    committed layout, S2, U1). ``table`` is the ask table (A3). ``units`` are the instance paths
    the script chose to route and store as one (M15). ``store`` is a ``fk.build.store.Store``
    for unit results, or None (U1, U3). ``stop`` is a callable asked between nets (B6);
    ``progress`` is called with a line for each net (B6).
    """
    out = None
    recs = ()
    for path in unit_order(design, units):
        out = route_unit(design, layout if out is None else out.layout, table, path,
                         units=units, records=recs, options=options, store=store, stop=stop,
                         progress=progress, _before=out)
        recs = out.units
        if not out.finished:
            break
    return out
    # TEST: B9 the whole build's Routed equals the chain of route_unit calls: routes, failures,
    #       unit keys, hulls
    # TEST: N4 parts 5-8 hold for a net whatever laid it
    # TEST: R2 J2 a net that cannot be routed is in Routed.routes as failed with a reason


def route_unit(design, layout, table, unit: str, *, units=(), records=(),
               options: Options = Options(), store=None, stop=None, progress=None,
               _before=None) -> Routed:
    """Route the nets of one unit ("" is the top level) on ``layout``.

    ``records`` are the ``UnitRec`` values earlier calls returned: a unit inside this one is
    worked around by its hull. The result's routes and units hold the earlier calls' rows and
    this unit's.
    """
    # STUB: standing.plan for the unit's nets; store lookup by the unit's content key (U2);
    # crossing.route_unit for what is to be searched; merge the records
    # TEST: U1 a unit taken from the store is identical to routing it fresh
    # TEST: U3 a change re-routes only the units whose inputs changed
    raise NotImplementedError


def route_net(design, layout, table, net: str, *, units=(), records=(),
              options: Options = Options(), stop=None) -> Routed:
    """Route one net on ``layout``, leaving every other route as it stands."""
    # STUB: standing.plan for the one net; crossing.route_net
    # TEST: N5 a fluid run too long is design-bound "needs a pump"
    # TEST: N6 a connection added to a standing net grows its route
    raise NotImplementedError
