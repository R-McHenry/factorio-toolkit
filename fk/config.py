"""The tolerances, held here and nowhere else (A7, C7).

- ``ASK`` (A7): an ask is met when the carried rate is at least this share of it. Every place an
  ask is compared calls :func:`met`.
- ``ORACLE`` (C2): a design is admitted when every consumer measures within this share of the
  design's own figure.
- ``JUDGE`` (C5): the judge is accurate when its figure is within this share of the oracle's,
  above or below.

The force's inserter hand sizes are not a setting here: the build script states its force's
research (``fk.force.force``) and the judge, the router and the oracle read that one statement
(F2, C5). There is no default force.
"""
ASK = 0.99
ORACLE = 0.05
JUDGE = 0.05


def met(asked: float, got: float) -> bool:
    """Is an ask met (A7)? The one comparison of a carried rate with an ask."""
    # TEST: A7 the judge, the router's growth test, the oracle and the corpus all call this
    return got >= asked * ASK


def within(figure: float, reference: float, share: float) -> bool:
    """Is ``figure`` within ``share`` of ``reference``, above or below (C2, C5)?"""
    return abs(figure - reference) <= share * abs(reference)
