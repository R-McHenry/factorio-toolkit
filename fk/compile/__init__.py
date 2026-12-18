"""fk.compile: what runs a compile (SPEC parts 9 and 10).

- ``content``   the content key of step data (U2, U4, M30)
- ``store``     results saved and found again by the content of their inputs (U1, U3, B17)
- ``context``   the run context ``fk compile`` puts around a script, and the ``step`` wrapper
                (B6, B17, B20, B21, J5, U6)
- ``checks``    each check as a call, and a script's own findings (B10)
- ``patch``     script code placed after a named step, applied on every compile (B14, B15, S7)
- ``write``     ``write_layout``: the layouts a compile writes (B3, B4, I1)
- ``default_compile``  the default compile: an ordinary shipped script (B5)
- ``background``     a compile that runs on its own and stops when asked (B6)

A make script is Python that imports the toolkit (``from fk.api import *``); how it is
structured and run is the player's business (B1). It reads source files only and never reads or
writes a real game (B2). A script holds the data: each step takes the data the steps before it
returned and returns new data (B19).
"""
# TEST: B1 a script run as `python script.py` and under `fk compile` computes the same values (B21)
# TEST: B2 no step imports fk.game.link; a compile with FK game access unset still completes
# TEST: T1 every core promise's test passes under a script that replaces every default policy
