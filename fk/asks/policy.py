"""The automatic ask: a default policy (P1, T2).

A connection with no stated rate gets its figure from this policy, until a build script passes
another in its place (``asks(design, policy=...)``).

- A net's total is the lesser of what its drivers supply and what its consumers need.
- A consumer's figure is the lesser of its own need and the net's supply.
- A driver's figure is the lesser of its own output and the net's need.
- There is no fixed split between consumers or between drivers.

So a consumer with no need of its own that is alone on its net, such as an end-of-line chest, is
owed the net's supply, and a source with no rate supplies the net's need.
"""
from __future__ import annotations

__all__ = ["automatic"]


def automatic(net, own: dict) -> dict:
    """One net's figures.

    ``own`` maps each connection's port path to its own rate (its written ``rate=``, its port's
    figure, or None where it has none). Returns ``{"total": t, "supply": s, "need": n,
    "figures": {port: (figure, source)}}``. A policy a script writes has this signature.
    """
    # STUB: the four rules above; None means unbounded on that side; an intermittent connection
    # is left out of supply, need and total (A6); a consumer with no figure sharing its net with
    # other consumers is owed joining only (A9)
    # TEST: P1 each of the four rules, the end-of-line chest and the unrated source
    # TEST: T2 a script's own policy replaces this one and nothing else changes
    raise NotImplementedError
