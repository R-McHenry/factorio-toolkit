"""What a build script may ask of the router, as values (B19, P2, H3, Z5, U5).

Options are never words to be parsed. Each may be given for a build, a module or a net: a
``Scoped`` value holds a default and overrides by instance path or net path, the most specific
wins.
"""
from __future__ import annotations

from dataclasses import dataclass, field

__all__ = ["Effort", "Scoped", "Options"]


@dataclass(frozen=True)
class Effort:
    """The kinds of effort the router may spend at a connection or along a net (P2).

    Unasked, the toolkit tries only the inserters at a connection. The other kinds are tried
    only when the player asks. Each field that is off, when it would have helped, makes the
    shortfall *limited by setting* (J3) and never design-bound (J4).
    """
    inserters: tuple = ()           # the inserter kinds allowed; () means every kind in the catalog
    lanes: bool = False             # put a net on a chosen lane, use both lanes
    ground: bool = False            # go underground where the surface is taken
    width: bool = False             # more than one belt for a net (N2)
    tier: tuple = ()                # belt tiers allowed beyond the lowest; () means the lowest only


@dataclass(frozen=True)
class Scoped:
    """A value for a build, with overrides for modules (by instance path) and nets (by path)."""
    default: object
    modules: tuple = ()             # ((instance path, value), ...)
    nets: tuple = ()                # ((net path, value), ...)

    def of(self, net: str, scope: str = ""):
        for n, v in self.nets:
            if n == net:
                return v
        best, val = -1, self.default
        for p, v in self.modules:
            if (scope == p or scope.startswith(p + "/")) and len(p) > best:
                best, val = len(p), v
        return val


@dataclass(frozen=True)
class Options:
    """The router's options.

    - ``effort``: P2, a ``Scoped`` of ``Effort``.
    - ``share``: H3, a ``Scoped`` of bool: may this net ride another net's belt or host a rider.
    - ``keep_off``: Z5, a frozenset of cells ``(x, y)`` in the layout's system the router lays
      nothing on. Turning terrain into this set is the script's own code (Z4).
    - ``work``: U5, the most work units one net's search may spend; None is the router's own
      bound. Reaching it reports the net unfinished, *limited by setting*.
    - ``only``: the nets to route (globs); None routes every net the script did not skip (S6).
    - ``skip``: nets left entirely alone (S6).
    """
    effort: Scoped = Scoped(Effort())
    share: Scoped = Scoped(True)
    keep_off: frozenset = frozenset()
    work: int | None = None
    only: tuple | None = None
    skip: tuple = ()

# TEST: P2 with default options only inserters are tried
# TEST: H3 sharing can be turned off for a net, a module and a build
# TEST: Z5 no route piece stands on a keep_off cell
# TEST: B19 no option is a string of words
