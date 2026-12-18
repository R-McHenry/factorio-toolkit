"""The one ask table (A3, A4, A6).

It holds a figure for each connection and a total for each net. It is computed once, before
routing, and stored. The router routes to it and the judge grades against it; no other figure is
used for either purpose.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["AskRow", "AskNet", "AskTable", "WRITTEN", "POLICY", "PORT", "JOINING"]

#: where a figure came from
WRITTEN, POLICY, PORT, JOINING = "written", "policy", "port", "joining"


@dataclass(frozen=True)
class AskRow:
    """One connection's figure (A1): the route must be able to carry this much here, in items
    per second. ``figure`` 0 means only joining is owed (A6, A9). An intermittent connection is
    owed its rate alone and is left out of the net's total (A6)."""
    net: str
    port: str
    role: str
    items: tuple
    figure: float
    source: str                     # WRITTEN | POLICY | PORT | JOINING
    intermittent: bool = False
    own: float | None = None        # the connection's own need or output at nominal speed (A2)


@dataclass(frozen=True)
class AskNet:
    """One net's total (A4): what all its connections together must carry at the same time, with
    no connection above its figure."""
    net: str
    total: float
    supply: float | None            # what its drivers supply; None: unbounded
    need: float | None              # what its consumers need; None: unbounded


@dataclass(frozen=True)
class AskTable(Result):
    rows: tuple = ()                # (AskRow, ...), by net then port
    nets: tuple = ()                # (AskNet, ...)

    def of(self, net: str, port: str) -> AskRow | None:
        for r in self.rows:
            if r.net == net and r.port == port:
                return r
        return None

    def net(self, net: str) -> AskNet | None:
        for n in self.nets:
            if n.net == net:
                return n
        return None

    def rows_of(self, net: str) -> tuple:
        return tuple(r for r in self.rows if r.net == net)

# TEST: A3 the router and the judge read figures from an AskTable and from nowhere else
# TEST: A4 a net's asks are met when each connection alone carries its figure and all together
#       carry the total
