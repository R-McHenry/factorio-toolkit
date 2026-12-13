"""fk.corpus: the measure of the router (SPEC part 12).

The corpus is the set of designs the router must be able to route. The folder ``corpus`` beside the package holds one
folder for each design: its source, its scored layout, and ``entry.txt`` with its rounds, its
Lua-mode figures and the reason for every change (C4).

- ``entry``   an entry and its file (C2, C4)
- ``rounds``  the rounds of increasing effort (C6)
- ``score``   the score: each consumer end measured in the oracle against the design's own
              figure; the two refusals; a score that fell or rose (C1, C2, C4)
- ``run``     the two results for each design, and the judge's accuracy (C1, C5)

The supported game is Factorio 2.1 (``fk.GAME_VERSION``); the corpus is measured again when that
version changes (C3). The settings are ``fk.config.SCORE_NOISE``, ``fk.config.ORACLE`` (a report mark) and
``fk.config.JUDGE`` (C7).
"""
