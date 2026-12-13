"""The corpus run: two results for each design (C1, C5, C6).

1. Whether it routes complete, as the judge grades it, and at which round (C6).
2. For each consumer, what the routed layout carries in the oracle as a share of the design's
   own figure in Lua mode: the route's result with the design's capacity taken out.

The judge is accurate when its figure is within the judge tolerance of the oracle's, above or
below; a larger gap is a fault in the judge or the lane physics, not in the design (C5).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..report import Result

__all__ = ["DesignResult", "CorpusResult", "run", "route_rounds", "judge_accuracy"]


@dataclass(frozen=True)
class DesignResult:
    name: str
    complete: bool
    round: int | None               # the first round that met its asks (C6)
    shares: tuple = ()              # ((consumer port, carried / own figure), ...) (C1)
    judge_gaps: tuple = ()          # ((port, judge figure, oracle figure, within), ...) (C5)


@dataclass(frozen=True)
class CorpusResult(Result):
    designs: tuple = ()
    game_version: str = ""          # C3


def route_rounds(design, table, standing):
    """Route a design round by round (``fk.corpus.rounds.ROUNDS``) until the judge says
    complete. Returns (round or None, Routed, Judged)."""
    # STUB
    raise NotImplementedError


def judge_accuracy(judged, measurement) -> tuple:
    """Each connection's judge figure against the oracle's (C5, ``fk.config.JUDGE``)."""
    # STUB
    raise NotImplementedError


def run(names=None, *, oracle: bool = True, root=None) -> CorpusResult:
    """Run the corpus, or the named entries."""
    # STUB
    # TEST: C1 both results are given for every design
    # TEST: C3 a result names the game version it was measured on
    # TEST: C5 a gap above the judge tolerance is reported as a fault of the judge
    # TEST: C6 the round recorded is the first that met the asks
    raise NotImplementedError
