# 5.9.1: a unit with an idle port is no twin of one whose port is owed (2026-12-12)

SPEC U1: a result taken from the compile store, or from a twin laid earlier in the build, is the
result its own search lays. A sealed unit that differed from its twins only in a port the ask
table owes nothing broke that.

**Fixed**

- **The compile key names a unit's idle ports** (`route._asks_part`): a port of the unit itself
  whose row in the ask table is owed nothing (`idle`: nothing outside takes from it or feeds
  it). The figures at a unit's ports stay out of the key, as before, so twins fed unevenly by
  one outer net stay twins; whether a port is owed anything at all is in it. A unit with no idle
  port keys as before, and the router version (`compiled.ROUTER`) is not raised: only units
  with an idle port miss the store once and are laid again.
- Found by ribbon-bus: its four SmeltColumns keyed alike, so cols/1 to cols/3 were laid as twins
  of cols/0. cols/3's `ore_out` is idle (it is the last column), and its own search lays its ore
  net `o` with one belt and a fast inserter where the twin had a splitter's branch and three
  belts. `ribbon-bus.fkp` goes from 431 entities to 430; it is the one layout of the 55 golden
  cases that moves (`tests\golden\steps.json` taken again), and every verdict is unchanged.

**What it costs:** idle ports are common. A stack's head cell has them (plastic-cell's line/3:
`c_out`, `gas_out`, `p_in`; each ribbon-bus FurnaceCell's `s/2`), and its own search laid what
its twin laid there, so those cells are now searched on their own where they used to be copied
(plastic-cell's stack: 1 twin of 4 cells where there were 2). An idle port is needed for the
search to differ but is not enough on its own; a narrower rule would need the search input that
decides it, which is not known yet.

**Also:** the tag `v5.9.0` holds an earlier copy of this change without the test and golden
updates (taken in by mistake, then taken back out of main by 68e683c7). Build from `v5.9.1`.

Tests: `test_route_calls` (`TwinsAreTheirOwnSearch`: ribbon-bus routed whole equals ribbon-bus
routed unit by unit, each unit searched on its own; power-shed, sealed units inside sealed units,
added to the unit-by-unit chain), `test_compile_fluids` (the plastic stack's head cell keys
apart). `tools\steps_golden.py check`: identical after the snapshot.
