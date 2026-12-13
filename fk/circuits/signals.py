"""The one authority that owns every signal of a design (Y1, Y2).

``signal x`` declares a signal the build assigns; ``signal x = signal-T`` pins it to a game
signal. The authority refuses a second claim on the same game signal, and every build reports
the map of names to game signals.
"""
from __future__ import annotations

__all__ = ["Authority"]


class Authority:
    """Claims are made in the order of the source; assignment is a function of the claims alone
    (U4), so the same source gives the same map."""

    def __init__(self, pool):
        self.pool = tuple(pool)         # the game signals a build may assign, in order
        self.claims = {}                # game signal -> name
        self.names = {}                 # name -> game signal or None
        self.findings = []

    def pin(self, name: str, game: str, line: int = 0):
        """Claim a game signal for a name; a second claim on it is refused (a finding)."""
        # STUB
        raise NotImplementedError

    def declare(self, name: str, line: int = 0):
        # STUB
        raise NotImplementedError

    def assign(self) -> dict:
        """Give every unpinned name the first free signal of the pool. Returns the map (Y2)."""
        # STUB: the prototype's circuits.auto_pool
        # TEST: Y2 a second claim on one game signal is refused; the map is reported
        raise NotImplementedError
