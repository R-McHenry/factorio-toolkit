"""tolerances: the three tolerances of the spec, held here and nowhere else (SPEC A7, C7).

- ``ASK`` (A7): an ask is met when the carried rate is at least this share of it. Every place
  an ask is compared reads it: the judge (``steps``), ``flowcut``'s unit judge
  (``tools/shortfall.py``; the router does not call it), the corpus tools.
- ``ORACLE`` (C2): a design is admitted when every consumer measures its ask within this
  share, in the oracle.
- ``JUDGE`` (C5): the judge is accurate when its figure is within this share of the oracle's,
  above or below.
"""
ASK = 0.99
ORACLE = 0.05
JUDGE = 0.05
