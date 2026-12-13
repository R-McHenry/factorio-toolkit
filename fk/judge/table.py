"""What the judge returns: asked against got for each connection, a row for each net, and the
verdict (J1, J3, J5, O5).

An oracle measurement has the same shape (O5): ``JudgeRow`` with ``got`` measured.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["JudgeRow", "JudgeNet", "Verdict", "Judged"]


@dataclass(frozen=True)
class JudgeRow:
    """One connection: what was asked and what the route can carry there (A4, A6).

    ``alone`` is what the connection can carry with the net's other consumers not drawing;
    ``together`` what it carries when all the net's connections draw at once, none above its
    figure. An intermittent connection is graded on ``alone`` only.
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
        return self.alone if self.intermittent or self.together is None else self.together


@dataclass(frozen=True)
class JudgeNet:
    """One net's grade on the three things (J1)."""
    net: str
    routed: bool                    # it has a route at all
    connected: bool                 # every driver reaches every consumer as the reach mode asks
    leaks: tuple = ()               # (text, ...): what leaks and where
    asked: float = 0.0              # the net's total
    got: float = 0.0
    met: bool = True
    cls: str = ""                   # a shortfall's class (J3); "" when nothing is short
    bound: str = ""                 # the stated bound that proves design-bound, or the setting
    reason: str = ""
    where: str = ""                 # the cell or piece where it binds
    sushi: bool = False             # N10: owes joining only; its rates are not judged
    limit: str | None = None        # N8: its `limited` text


@dataclass(frozen=True)
class Verdict:
    """The build's one verdict (J5)."""
    complete: bool
    unrouted: int = 0
    leaking: int = 0
    design_bound: int = 0
    limited: int = 0
    unresolved: int = 0

    def line(self) -> str:
        """The verdict line every build ends with."""
        if self.complete:
            return "verdict: complete"
        return (f"verdict: short ({self.unrouted} not routed, {self.leaking} leaking, "
                f"{self.design_bound} design-bound, {self.limited} limited by setting, "
                f"{self.unresolved} unresolved)")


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


def verdict_of(nets, extra_findings=()) -> Verdict:
    """The verdict of a set of judged nets: complete when every net is connected, nothing leaks
    and every ask is met."""
    from ..report import DESIGN_BOUND, LIMITED, UNRESOLVED
    un = sum(1 for n in nets if not n.routed)
    lk = sum(1 for n in nets if n.leaks)
    db = sum(1 for n in nets if n.cls == DESIGN_BOUND)
    li = sum(1 for n in nets if n.cls == LIMITED)
    ur = sum(1 for n in nets if n.cls == UNRESOLVED)
    ok = not (un or lk or db or li or ur) and all(n.connected and n.met for n in nets)
    return Verdict(ok, un, lk, db, li, ur)

# TEST: J5 the line says complete or short with the five counts
# TEST: O5 an oracle measurement and a judge table have the same row shape
