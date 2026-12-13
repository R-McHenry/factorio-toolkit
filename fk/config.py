"""The tolerances, held here and nowhere else (A7, C7).

- ``ASK`` (A7): an ask is met when the carried rate is at least this share of it. Every place an
  ask is compared calls :func:`met`.
- ``ORACLE`` (C2): a design is admitted when every consumer measures within this share of the
  design's own figure.
  The same share is the one setting wherever part 12 compares a figure with an ask: the design's
  own figure in Lua mode with its ask (C4's short by design) and an intermittent connection's
  figure alone with its rate (C2), through :func:`admits`. (The owner's word, relayed
  2026-12-13: "We can loosen the corpus threshold to 90 or 95%"; working choice 95%.)
- ``ORACLE_MARK`` (report only): the corpus report marks an entry that would pass part 12 at
  this share but not at ``ORACLE``, so the owner can choose between the two. Nothing is admitted
  on it.
- ``JUDGE`` (C5): the judge is accurate when its figure is within this share of the oracle's,
  above or below.

The force's inserter hand sizes are not a setting here: the build script states its force's
research (``fk.force.force``) and the judge, the router and the oracle read that one statement
(F2, C5). There is no default force.
"""
ASK = 0.99
ORACLE = 0.05
ORACLE_MARK = 0.10
JUDGE = 0.05


def met(asked: float, got: float) -> bool:
    """Is an ask met (A7)? The one comparison of a carried rate with an ask."""
    # TEST: A7 the judge, the router's growth test, the oracle and the corpus all call this
    return got >= asked * ASK


def admits(asked: float, got: float, share: float | None = None) -> bool:
    """Does a figure carry an ask for part 12 (C2, C4)? At least ``1 - share`` of it: the corpus's
    one setting (``ORACLE``), not A7's ask tolerance, which the judge and the router use."""
    # TEST: C2 C4 97.8% of an ask admits at ORACLE 0.05, 94.4% does not, 94.4% does at the mark
    share = ORACLE if share is None else share
    return got >= asked * (1.0 - share)


def within(figure: float, reference: float, share: float) -> bool:
    """Is ``figure`` within ``share`` of ``reference``, above or below (C2, C5)?"""
    return abs(figure - reference) <= share * abs(reference)
