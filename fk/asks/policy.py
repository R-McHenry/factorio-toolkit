"""The automatic ask: a default policy (P1, T2).

A connection with no stated rate gets its figure from this policy, until a build script passes
another in its place (``asks(design, policy=...)``).

- A net's total is the lesser of what its drivers supply and what its consumers need.
- A consumer's figure is the lesser of its own need and the net's supply.
- A driver's figure is the lesser of its own output and the net's need.
- There is no fixed split between consumers or between drivers.

So a consumer with no need of its own that is alone on its net, such as an end-of-line chest, is
owed the net's supply, and a source with no rate supplies the net's need.

A written ``rate=`` on a consumer is the connection's figure and is never cut (A5); the consumer
rule above is for consumers with no stated rate. So a consumer written above what its drivers
supply keeps its figure, and the judge finds supply below the ask (J3). A written rate on a
driver is what it supplies, its own output, and the driver rule applies to it as written. An unrated driver also supplies the largest intermittent connection's rate where that is
more than the net's need: the route must carry that rate at the connection alone (A6).
"""
from __future__ import annotations

__all__ = ["automatic"]


def automatic(net, own: dict) -> dict:
    """One net's figures.

    ``own`` maps each connection's port path to its own rate (its written ``rate=``, its port's
    figure, or None where it has none). Returns ``{"total": t, "supply": s, "need": n,
    "figures": {port: (figure, source)}}``. A policy a script writes has this signature.
    """
    # TEST: A5 a written rate on a consumer above the supply, and a driver's written output
    #       is cut to the need with the largest intermittent rate (A6)
    # TEST: P1 each of the four rules, the end-of-line chest and the unrated source
    # TEST: T2 a script's own policy replaces this one and nothing else changes
    from .table import WRITTEN, POLICY, JOINING
    steady = [c for c in net.connections if not c.intermittent]
    drivers = [c for c in steady if c.role == "driver"]
    consumers = [c for c in steady if c.role == "consumer"]

    def side(conns):
        """The sum of a side's own rates; None (unbounded) when one of them has none."""
        vals = [own.get(c.port) for c in conns]
        if not conns:
            return 0.0
        return None if any(v is None for v in vals) else float(sum(vals))

    supply, need = side(drivers), side(consumers)
    # A9: a consumer with no figure that shares its net with other consumers is owed joining
    # only; its need is then 0, so the others' need still bounds the net
    unrated = [c for c in consumers if own.get(c.port) is None]
    joining_only = set()
    if unrated and len(consumers) > 1:
        joining_only = {c.port for c in unrated}
        need = float(sum(own[c.port] for c in consumers if c.port not in joining_only))
    bounds = [v for v in (supply, need) if v is not None]
    total = min(bounds) if bounds else 0.0
    figures = {}
    for c in consumers:
        mine = own.get(c.port)
        if c.port in joining_only:
            figures[c.port] = (0.0, JOINING)
        elif mine is None:                      # alone on its net: owed the net's supply
            figures[c.port] = (supply if supply is not None else 0.0, POLICY)
        elif c.rate is not None:                # A5: a written rate is the figure, never cut
            figures[c.port] = (mine, WRITTEN)
        else:
            figures[c.port] = (mine if supply is None else min(mine, supply), POLICY)
    # A6: an intermittent connection is owed its rate alone, so an unrated driver supplies it
    alone = max((own.get(c.port) or 0.0 for c in net.connections
                 if c.intermittent and c.role == "consumer"), default=0.0)
    for c in drivers:
        mine = own.get(c.port)
        if mine is None:                        # a source with no rate supplies the net's need
            figures[c.port] = (max(need if need is not None else 0.0, alone), POLICY)
        else:
            # A5: a written rate on a driver is what it supplies, its own output; its figure is
            # the lesser of that and the most the net draws from it (P1), an intermittent
            # connection drawing alone included (A6)
            figures[c.port] = (mine if need is None else min(mine, max(need, alone)),
                               WRITTEN if c.rate is not None else POLICY)
    for c in net.connections:
        if c.intermittent:                      # A6: states its rate, owed alone
            r = own.get(c.port) or 0.0
            figures[c.port] = (r, WRITTEN if r else JOINING)
    return {"total": total, "supply": supply, "need": need, "figures": figures,
            "joining_only": tuple(sorted(joining_only))}
