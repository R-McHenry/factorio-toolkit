"""The tolerances, held here and nowhere else (A7, C7).

- ``ASK`` (A7): an ask is met when the carried rate is at least this share of it. Every place an
  ask is compared calls :func:`met`.
- ``ORACLE`` (C2): a design is admitted when every consumer measures within this share of the
  design's own figure.
- ``JUDGE`` (C5): the judge is accurate when its figure is within this share of the oracle's,
  above or below.
- ``HANDS`` (F2, C5): the force's inserter hand sizes, (hand, bulk hand), that the judge, the
  router and the oracle all assume: 1 + the force's ``inserter_stack_size_bonus`` and 1 + its
  ``bulk_inserter_capacity_bonus``. (1, 1) is a force with none of the stack-size research, the
  oracle's default force (``research="none"``). A design cannot state its force yet (NOTES,
  spec proposals).
"""
ASK = 0.99
ORACLE = 0.05
JUDGE = 0.05
#: (hand, bulk hand) of the force every judge, route and oracle run assumes
HANDS = (1, 1)
#: the hands of the oracle's two named forces (``research=none|all``), measured in 2.1.27
FORCE_HANDS = {"none": (1, 1), "all": (4, 12)}


def hands_of(research="none"):
    """(hand, bulk hand) of the oracle's force ``research`` ("none" or "all"): what a build sets
    ``HANDS`` to so the judge and the router assume the force the oracle runs (F2, C5)."""
    return FORCE_HANDS[research]


def met(asked: float, got: float) -> bool:
    """Is an ask met (A7)? The one comparison of a carried rate with an ask."""
    # TEST: A7 the judge, the router's growth test, the oracle and the corpus all call this
    return got >= asked * ASK


def within(figure: float, reference: float, share: float) -> bool:
    """Is ``figure`` within ``share`` of ``reference``, above or below (C2, C5)?"""
    return abs(figure - reference) <= share * abs(reference)
