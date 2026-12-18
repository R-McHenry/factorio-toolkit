"""The one authority that owns every signal of a design (Y1, Y2).

``signal x`` declares a signal the compile assigns; ``signal x = signal-T`` pins it to a game
signal. The authority refuses a second claim on the same game signal, and every compile reports
the map of names to game signals.
"""
from __future__ import annotations

from ..report import Finding

__all__ = ["Authority", "default_pool"]


def default_pool(catalog=None) -> tuple:
    """The game signals a compile may assign, in order: the virtual letters, then the digits.
    Colours and the special signals (everything, anything, each) are never assigned."""
    return tuple(f"signal-{c}" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")


class Authority:
    """Claims are made in the order of the source; assignment is a function of the claims alone
    (U4), so the same source gives the same map."""

    def __init__(self, pool):
        self.pool = tuple(pool)         # the game signals a compile may assign, in order
        self.claims = {}                # game signal -> name
        self.names = {}                 # name -> game signal or None
        self.pinned = set()
        self.findings = []

    def _find(self, name, msg, line, advice=""):
        self.findings.append(Finding("signal", name, msg, line=line or None, step="elaborate",
                                     advice=advice))

    def pin(self, name: str, game: str, line: int = 0):
        """Claim a game signal for a name; a second claim on it is refused (a finding)."""
        game = str(game)
        if self.names.get(name) not in (None, game):
            self._find(name, f"signal {name} is pinned twice: {self.names[name]} and {game}", line)
            return
        holder = self.claims.get(game)
        if holder is not None and holder != name:
            self._find(name, f"{game} is already claimed by signal {holder}", line,
                       advice=f"pin {name} to another game signal, or leave it for the compile")
            self.names.setdefault(name, None)
            return
        self.claims[game] = name
        self.names[name] = game
        self.pinned.add(name)

    def declare(self, name: str, line: int = 0):
        self.names.setdefault(name, None)

    def assign(self) -> dict:
        """Give every unpinned name the first free signal of the pool, names in order. Returns
        the map (Y2)."""
        # TEST: Y2 a second claim on one game signal is refused; the map is reported
        free = (g for g in self.pool if g not in self.claims)
        for name in sorted(n for n, g in self.names.items() if g is None):
            game = next(free, None)
            if game is None:
                self._find(name, "no game signal is free for it", 0,
                           advice=f"signal {name} = <a game signal>")
                continue
            self.claims[game] = name
            self.names[name] = game
        return {n: g for n, g in self.names.items() if g is not None}
