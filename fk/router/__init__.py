"""fk.router: routes for nets (SPEC parts 4, 7, 8; P2; B9; Z5).

- ``options``   what a script may ask of the router, as values: effort, sharing, cells to stay
                off, limits (P2, H3, Z5, U5, B19)
- ``result``    ``Routed``, ``RouteRec``, ``UnitRec`` and the route states
- ``standing``  what stands: owners, seeds, hold, unroute, and which routes are kept, grown or
                laid again (S1-S7, H2, H4)
- ``calls``     ``route``, ``route_unit``, ``route_net``: the router for a build, a unit, a net
                (B9)
- ``unit``      one unit's call: the canonical frame it is searched in (G26), its content key
                (U2), the search, then the settling (``again``), its hull (B9)
- ``problem``   the router's problem form: ends as machines, nets with their lanes, widths and
                figures, ground, bounds, settings; ``pose`` makes one call's (G22)
- ``ends``      each connection as an end: cell and edge ports, stand-ins, chosen edges (G14),
                the player's carriers and pipes, cut groups (S3, J7, N1, M14)
- ``lanes``     lane policy: lane pairs, apart lanes, lane-by-lane driver splits, live lanes,
                lane names (F1, M20, N2, H1)
- ``ground``    cells the routes may not take: leaf areas (M14), scope areas (I1, M13),
                keep-off (Z5); the search's bounds
- ``settings``  ``Options`` -> the search's per-net settings (P2, H3)
- ``answer``    the search's answer read back: pieces keyed ``~net/...``, the player's pieces
                kept (S3), hosts and riders (H2), route records and findings (J2)
- ``again``     the judged second loop: lay again a failed or unmet growth (S2), riders kept
                (H2, H4), busy-lane hands (F1, P2)
- ``readings``  the judge's readings the router makes, once per content (S2, U1)
- ``tiers``     the tier swap after the search (P2, F1)
- ``seeds``     ``fk seeds``: a route printed as ``seed`` lines for the source (S5)
- ``timing``    the router's clock and counters (U6)
- ``carried``   the search, in cells: route, lanesearch, lanejob, steiner (grid and kernel
                feed), connect, the lanes graph, fluid, pairs, ribbons, widebal, unitroute, rates,
                routed, throughput, the hand and setting words, and the Rust kernel
                (``fkroute.pyd``). Only ``problem``, ``ends``, ``settings``, ``unit`` and the
                tests import it.

The toolkit decides how a net is carried: cells, route pieces, and the type and number of
inserters at a connection (R1). An inserter is a route piece like a belt (N2). When it cannot
deliver what was declared it builds what fits and reports the gap (R2, J2).
"""
from .options import Options, Effort
from .result import Routed, RouteRec, UnitRec
from .calls import route, route_unit, route_net

__all__ = ["Options", "Effort", "Routed", "RouteRec", "UnitRec", "route", "route_unit",
           "route_net"]
