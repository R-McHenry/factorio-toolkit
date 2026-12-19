"""fk.planner: plans, plays, the planner game and its records (SPEC part 15).

A plan is a file played on the planner, a private copy of the run's game. Its actions are also
commands on the live game (K17).

- ``plan``        the plan file: statements, blocks, triggers, waits (K1-K5, K14-K16, K21)
- ``conditions``  a condition's tests against a reading or the force's counts (K3, K16)
- ``play``        a play: looks, starting, done, ending, what never was done (K6, K7, K9)
- ``checkpoints`` saving and resuming a play (K8)
- ``game``        the planner game: private, time only when told, save states (K10-K13)
- ``record``      what a play records, and comparing two plays (K18-K23); its file as the
                  play goes (K37)
- ``background``  a play in a process of its own: its state, its lines, its stop (K36)
- ``capital``     capital reads in the record: raw counts of what the force owns (K19)

The ratio calculator is ``fk.ratio`` (K24).
"""
