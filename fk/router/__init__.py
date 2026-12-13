"""fk.router: routes for nets (SPEC parts 4, 7, 8; P2; B9; Z5).

- ``options``   what a script may ask of the router, as values: effort, sharing, cells to stay
                off, limits (P2, H3, Z5, U5, B19)
- ``result``    ``Routed``: the layout with its routes, a record for each route and each unit
- ``standing``  what stands: owners, seeds, hold, unroute, and which routes are kept, grown or
                laid again (S1-S7, H2, H4)
- ``calls``     ``route``, ``route_unit``, ``route_net``: the router for a build, a unit, a net
                (B9)
- ``crossing``  the one crossing to the carried router: the project's forms in, the project's
                forms out
- ``carried``   the router itself, carried whole from the earlier implementation, in its own
                private form. Nothing outside ``crossing`` imports it.
- ``seeds``     ``fk seeds``: a route printed as ``seed`` lines for the source (S5)

The toolkit decides how a net is carried: cells, route pieces, and the type and number of
inserters at a connection (R1). An inserter is a route piece like a belt (N2). When it cannot
deliver what was declared it builds what fits and reports the gap (R2, J2).
"""
from .options import Options, Effort
from .result import Routed, RouteRec, UnitRec
from .calls import route, route_unit, route_net

__all__ = ["Options", "Effort", "Routed", "RouteRec", "UnitRec", "route", "route_unit",
           "route_net"]
