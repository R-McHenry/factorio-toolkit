"""The tolerances, held here and nowhere else (A7, C7).

- ``ASK`` (A7): an ask is met when the carried rate is at least this share of it. Every place an
  ask is compared calls :func:`met`.
- ``ORACLE`` (C4, C7; a report mark only, it refuses nothing): the share of an ask under which
  the corpus report warns, through :func:`admits`: the design's own figure in Lua mode against its
  ask (C4's short by design) and an intermittent connection's figure alone against its rate. The
  corpus has no threshold: each consumer end's share of Lua mode is a score (the owner,
  2026-12-13: "maybe we dont need a threshold at all and they are all just scores that we want to
  be good"). The second mark (90%) is gone: a score says its share itself.
- ``SCORE_NOISE`` (C1): the corpus report says a score fell or rose against the entry's stored one
  only when the share moved by more than this. 0.02 is the oracle's own settling figure
  (``fk.oracle.oracle.measure``'s ``settle``): a measurement counts once the ends of its last
  three windows agree within 2%, so two settled measurements of the same layout may differ by
  that much without anything having changed.
- ``JUDGE`` (C5): the judge is accurate when its figure is within this share of the oracle's,
  above or below.

The force's inserter hand sizes are not a setting here: the build script states its force's
research (``fk.force.force``) and the judge, the router and the oracle read that one statement
(F2, C5). There is no default force.
"""
ASK = 0.99
ORACLE = 0.05
SCORE_NOISE = 0.02
JUDGE = 0.05


def met(asked: float, got: float) -> bool:
    """Is an ask met (A7)? The one comparison of a carried rate with an ask."""
    # TEST: A7 the judge, the router's growth test, the oracle and the corpus all call this
    return got >= asked * ASK


def admits(asked: float, got: float, share: float | None = None) -> bool:
    """Does a figure carry an ask for part 12's report mark (C4, C7)? At least ``1 - share`` of
    it: ``ORACLE``, not A7's ask tolerance, which the judge and the router use."""
    # TEST: C4 97.8% of an ask passes the mark at ORACLE 0.05, 94.4% does not
    share = ORACLE if share is None else share
    return got >= asked * (1.0 - share)


def within(figure: float, reference: float, share: float) -> bool:
    """Is ``figure`` within ``share`` of ``reference``, above or below (C2, C5)?"""
    return abs(figure - reference) <= share * abs(reference)
