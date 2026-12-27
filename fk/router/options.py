"""What a make script may ask of the router, as values (B19, P2, H3, Z5, U5).

Options are never words to be parsed. Each may be given for a compile, a module or a net: a
``Scoped`` value holds a default and overrides by instance path or net path, the most specific
wins.
"""
from __future__ import annotations

from dataclasses import dataclass, field

__all__ = ["Effort", "Scoped", "Obstacles", "Options"]


@dataclass(frozen=True)
class Effort:
    """The kinds of effort the router may spend at a connection or along a net (P2).

    Unasked, the toolkit tries only the inserters at a connection. The other kinds are tried
    only when the player asks. Each field that is off, when it would have helped, makes the
    shortfall *limited by setting* (J3) and never design-bound (J4). ``tier`` is not a kind the
    router tries: it is the belt the net is placed at, named by the script.
    """
    inserters: tuple = ()           # the inserter kinds allowed; () means every kind in the catalog
    lanes: bool = False             # put a net on a chosen lane, use both lanes
    ground: bool = False            # go underground where the surface is taken
    width: bool = False             # more than one belt for a net (N2)
    #: the one belt tier a net's new pieces are placed at, by its belt's name
    #: ("fast-transport-belt"); "" is the lowest (P2, card 0026). The router picks no tier: the
    #: width follows from this tier and the ask (N2), undergrounds and splitters are of it
    tier: str = ""

    def __post_init__(self):
        # P2 (card 0026): a net is placed at one tier. A list is refused, never read as its lowest
        # or its fastest
        # TEST: P2 tests/test_router_p44_named_tier.py a list of tiers is Misuse naming the setting
        t = self.tier
        if t is None:
            object.__setattr__(self, "tier", "")
        elif not isinstance(t, str):
            from ..report import Misuse
            raise Misuse(
                f"Effort.tier is {t!r}: a net is placed at one belt tier, so the setting names one "
                "belt, not a list (P2)",
                advice="Effort(tier=\"fast-transport-belt\"); a module or a net placed at another "
                       "tier is named in Scoped(modules=..., nets=...)")


@dataclass(frozen=True)
class Scoped:
    """A value for a compile, with overrides for modules (by instance path) and nets (by path)."""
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
class Obstacles:
    """Obstacle tiles handed to the router.

    - ``blocked``: tiles that cannot be built on (surface obstacles; undergrounds may still
      tunnel beneath them).
    - ``no_underground``: tiles that underground tunnels cannot pass through on either axis.
    - ``ug_ends``: places where a single underground cannot be placed without combining with
      another underground, as ``((x, y), name, heading, kind)`` tuples where ``heading`` is
      0..3 (N/E/S/W) and ``kind`` is ``"in"``, ``"out"``, or ``None``.
    """
    blocked: frozenset = frozenset()
    no_underground: frozenset = frozenset()
    ug_ends: tuple = ()


@dataclass(frozen=True)
class Options:
    """The router's options.

    - ``effort``: P2, a ``Scoped`` of ``Effort``.
    - ``share``: H3, a ``Scoped`` of bool: may this net ride another net's belt or host a rider.
    - ``keep_off``: Z5, a frozenset of cells ``(x, y)`` in the layout's system the router places
      nothing on. Turning terrain into this set is the script's own code (Z4).
    - ``work``: U5, the most work units one net's search may spend; None is the router's own
      bound. Reaching it reports the net unfinished, *limited by setting*.
    - ``only``: the nets to route (globs); None routes every net the script did not skip (S6).
    - ``skip``: nets left entirely alone (S6).
    - ``cross``: M14 (card 0032, the names a proposal), a ``Scoped`` of the module paths a net
      written outside them may place through (their boxes are shut to it by default, and it meets
      them only at their edge ports): ``()`` none (the default), ``("*",)`` every module, or
      paths (a module's own box and the boxes inside it). Given for a compile, a module (the nets
      written in it) or a net.
    - ``leave``: M14 (card 0032, a proposal), a ``Scoped`` of bool: may a net written inside a
      module that states an area place pieces outside that area (by default it is held to it).
    """
    effort: Scoped = Scoped(Effort())
    share: Scoped = Scoped(True)
    keep_off: frozenset = frozenset()
    obstacles: Obstacles = Obstacles()
    work: int | None = None
    only: tuple | None = None
    skip: tuple = ()
    cross: Scoped = Scoped(())
    leave: Scoped = Scoped(False)

    def may_cross(self, net: str, scope: str, module: str) -> bool:
        """M14 (card 0032): may net ``net`` (written in ``scope``) place through the box of
        ``module``, which it is not written in (the ``cross`` exception)?"""
        got = self.cross.of(net.split(":", 1)[0], scope) or ()
        if isinstance(got, str):
            got = (got,)
        if got is True:
            return True
        return any(m == "*" or module == m or module.startswith(m + "/") for m in got)

    def may_leave(self, net: str, scope: str) -> bool:
        """M14 (card 0032): may net ``net``, written inside module ``scope``, place pieces outside
        that module's area (the ``leave`` exception)?"""
        return bool(self.leave.of(net.split(":", 1)[0], scope))

# TEST: P2 with default options only inserters are tried
# TEST: H3 sharing can be turned off for a net, a module and a compile
# TEST: Z5 no route piece stands on a keep_off cell (tests/test_router_keep_off_ends.py)
# TEST: B19 no option is a string of words
