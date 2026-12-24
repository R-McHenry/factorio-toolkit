"""What the judge returns: asked against what the route can carry, for each connection, a row
for each net, and the verdict (J1, J3, J5, O5).

An oracle measurement has the same shape (O5): ``JudgeRow`` with ``got`` measured; there ``got``
is a flow, in the judge's table a capacity (A1).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["JudgeRow", "JudgeNet", "Verdict", "Judged"]


@dataclass(frozen=True)
class JudgeRow:
    """One connection: what was asked and what the route can carry there (A1, A4, A6).

    Both figures are capacities of the route at the connection, never the flow a running game
    settles to there (A1). ``alone`` is what the connection can carry with the net's other
    consumers not drawing; ``together`` what it can carry when all the net's connections draw at
    once, none above its figure. An intermittent connection is graded on ``alone`` only.

    Every net is graded alone at its asks (A2: machines at full speed), so a row for a
    connection inside a factory (a machine's feed or take, a module's port) says what the route
    could carry there, not what flows there once a machine upstream runs short of its own
    inputs: the game can meter less there than the row (C5 compares the design's ends).
    """
    net: str
    port: str
    role: str
    asked: float
    alone: float | None
    together: float | None
    met: bool
    joined: bool = True
    intermittent: bool = False

    @property
    def got(self):
        """What the route can carry at the connection: ``together``, or ``alone`` where it is
        intermittent or has no together figure. A capacity (A1), not a flow."""
        return self.alone if self.intermittent or self.together is None else self.together


@dataclass(frozen=True)
class JudgeNet:
    """One net's grade on the three things (J1)."""
    net: str
    routed: bool                    # it has a route at all
    connected: bool                 # every driver reaches every consumer as the reach mode asks
    leaks: tuple = ()               # (text, ...): what leaks and where
    asked: float = 0.0              # the net's total
    got: float = 0.0                # what its route can carry, all connections together (A1)
    met: bool = True
    cls: str = ""                   # a shortfall's class (J3); "" when nothing is short
    bound: str = ""                 # the stated bound that proves design-bound, or the setting
    reason: str = ""
    where: str = ""                 # the cell or piece where it binds
    sushi: bool = False             # N10: owes joining only; its rates are not judged
    limit: str | None = None        # N8: its `limited` text
    shared: tuple = ()              # (text, ...): who shares a together short no connection shows
    #: joined at the loosest reach (N3 ``any``): every driver reaches some consumer and every
    #: consumer is reached by some driver, on the layout as it stands (the router's first test of
    #: a net already carried, S2)
    loose: bool = False


@dataclass(frozen=True)
class Verdict:
    """The compile's one verdict (J5)."""
    complete: bool
    unrouted: int = 0
    leaking: int = 0
    design_bound: int = 0
    limited: int = 0
    unresolved: int = 0
    unchecked: int = 0              # the design's own belts that are on no net (J9)
    source: int = 0                 # errors in the design's source: part of what it says is not in the layout (J5)

    def line(self) -> str:
        """The verdict line every compile ends with."""
        if self.complete:
            return "verdict: complete"
        wrong = f"{self.source} error{'s' if self.source != 1 else ''} in the design's source"
        if self.source and not (self.unrouted or self.leaking or self.design_bound or self.limited
                                or self.unresolved or self.unchecked):
            return f"verdict: in error ({wrong})"
        off = f"{self.unchecked} belt{'s' if self.unchecked != 1 else ''} on no net"
        if self.unchecked and not (self.unrouted or self.leaking or self.design_bound
                                   or self.limited or self.unresolved or self.source):
            return f"verdict: unchecked ({off})"
        return (f"verdict: short ({self.unrouted} not routed, {self.leaking} leaking, "
                f"{self.design_bound} design-bound, {self.limited} limited by setting, "
                f"{self.unresolved} unresolved" + (f"; {off}" if self.unchecked else "")
                + (f"; {wrong}" if self.source else "") + ")")


@dataclass(frozen=True)
class Judged(Result):
    rows: tuple = ()                # (JudgeRow, ...)
    nets: tuple = ()                # (JudgeNet, ...)
    verdict: Verdict = Verdict(True)

    def of(self, net: str) -> JudgeNet | None:
        for n in self.nets:
            if n.net == net:
                return n
        return None


#: findings of a design that say how it would run, not that part of its source is missing from the layout. What a
#: circuit's wires and signals say changes no verdict either (J8)
_ADVICE = frozenset({"unlimited", "limited-text", "sushi-end", "buffer-wire", "signal"})


def source_errors(design) -> tuple:
    """The findings of a design's elaboration that leave part of what its source says out of the layout, or in a wrong
    place (J5): an instance with no place, a port off its edge, a net's end that is not there."""
    return tuple(f for f in getattr(design, "findings", ()) or () if not f.warning
                 and f.code not in _ADVICE and not f.code.startswith("wire-"))


def verdict_of(nets, extra_findings=(), unchecked=0, source=0) -> Verdict:
    """The verdict of a set of judged nets: complete when every net is connected, nothing leaks,
    every ask is met and every belt of the design's own is on a net (``unchecked``: how many are
    not, J9). ``extra_findings``: findings of the layout no net is named on (a
    ``ug-turned`` pair of the player's pieces, F1), each counted unresolved. ``source``: how many errors the
    design's source has (``source_errors``)."""
    from ..report import DESIGN_BOUND, LIMITED, UNRESOLVED
    un = sum(1 for n in nets if not n.routed)
    lk = sum(1 for n in nets if n.leaks)
    db = sum(1 for n in nets if n.cls == DESIGN_BOUND)
    li = sum(1 for n in nets if n.cls == LIMITED)
    ur = sum(1 for n in nets if n.cls == UNRESOLVED) + len(tuple(extra_findings))
    ok = not (un or lk or db or li or ur or unchecked or source) \
        and all(n.connected and n.met for n in nets)
    return Verdict(ok, un, lk, db, li, ur, unchecked, source)
    # TEST: J5 tests/test_judge_source_errors.py an instance with no place, a port off its edge, a net's end that is not there

# TEST: J5 the line says complete or short with the five counts
# TEST: O5 an oracle measurement and a judge table have the same row shape
