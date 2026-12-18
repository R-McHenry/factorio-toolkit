"""What the router returns (B8: the routes; B9; S1; H2; U5, U6)."""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["RouteRec", "UnitRec", "Routed", "ROUTED", "KEPT", "GROWN", "HELD", "FAILED", "SKIPPED",
           "UNFINISHED"]

#: what became of a net in one call
ROUTED = "routed"            # placed fresh
KEPT = "kept"                # the standing route still satisfies the net (S2)
GROWN = "grown"              # the standing route was completed (S2, S4, N6)
HELD = "held"                # the player's whole route, checked and left (S5)
FAILED = "failed"            # no route; reported with a reason (J2)
SKIPPED = "skipped"          # the script left it alone (S6)
UNFINISHED = "unfinished"    # a limit stopped the search (U5)


@dataclass(frozen=True)
class RouteRec:
    """One net's route in a routed layout."""
    net: str
    state: str
    unit: str = ""                  # the unit it was routed in ("" is the top level)
    keys: tuple = ()                # the keys of its pieces in the layout
    host: str | None = None         # the net whose belt it rides (H2)
    riders: tuple = ()              # the nets that ride its belt
    cost: float | None = None       # the route's cost, the same under every turn (G26)
    work: int = 0                   # work units spent (U5)
    reason: str = ""                # why it failed or was placed again
    edges: tuple = ()               # ((port path, Edge), ...): the edges chosen for unpinned ports (G14)
    posed: bool = True              # False: the net never reached the search (its ends could not
                                    # be made), so no setting would change it (J3)
    tier: str = ""                  # the belt tier its net stands at in the routed layout, its
                                    # fastest belt's ("" where none): for the script to read and
                                    # name (P2, card 0033)


@dataclass(frozen=True)
class UnitRec:
    """One unit as routed and stored (M15, B9, U2): its content key and its hull, the cells its
    entities and routes cover, in the unit's own system."""
    path: str
    key: str
    hull: tuple = ()                # sorted cells
    nets: tuple = ()
    reused: bool = False            # taken from the store (U1: identical to routing it fresh)


@dataclass(frozen=True)
class Routed(Result):
    """The layout with its routes, and what was done for each net and unit."""
    layout: object = None           # fk.layout.Layout: the input layout with the routes placed
    routes: tuple = ()              # (RouteRec, ...), by net
    units: tuple = ()               # (UnitRec, ...), innermost first
    finished: bool = True           # False when a stop request or a limit ended it early (U5, B6)

    def of(self, net: str) -> RouteRec | None:
        for r in self.routes:
            if r.net == net:
                return r
        return None

    def failures(self) -> tuple:
        return tuple(r for r in self.routes if r.state in (FAILED, UNFINISHED))
