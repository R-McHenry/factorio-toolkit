# The swarm's oil join (2026-11-25, toolkit 4.0.32)

Copies of the files heron and birch wrote for the fourth refinery module of the swarm's shared
source (`C:\fk-exp\swarm\commons\heron-oil\merge7\source7a` and
`C:\fk-exp\swarm\players\birch\src\game`), kept as they were. `tests\test_fluid_standing.py` and
`tests\test_rates.py` build them.

- `oil7b.fk` with `oil7a\header.json`, `wrow.json`, `gasrow.json`, `heavy1.json`: the module as
  nets, its four joins each a one-pipe Literal; the rest of the standing block was an obstacle.
  The router laid 8 plain pipes on tiles that touch standing pipes, and the fluids merged.
- `oil7b_std.fk` with `oil7a\std.json`: the same module with the standing block as one Literal of
  189 entities, its joins four ports. `fk build` stopped in report_rates with
  `KeyError: ('std/pipe40', 'out', 'heavy', 'heavy-oil')`.
