# Notes: the spec-steps track (A0, A1), 2026-12-07

Facts and measurements from the work on `claude/spec-steps`, branched from main 971f768. Every
build here is offline (no game). The kernel was `fkroute.pyd` 0.5.5 (main's, copied into the
worktree) unless a line says `FK_NATIVE=0`.

## The instruments (A0)

- `tools/spec_status.py`: SPEC.md's promise ids, the tests that name each, and their state from a
  `fullsuite.py` results file. A test names a promise by the word `SPEC` followed by ids in a
  docstring or a comment (`SPEC B7, B8` or `SPEC B1 to B4`). Bare ids are not counted: older plans
  used R1, A2, P4, B8 for other things, and string constants are not read (the tool's own test
  holds `SPEC` in strings).
- `tools/build_cases.py`: 54 cases (32 examples, 21 `route_bench` jobs, `games/nauvis`), each built
  three times in a process of its own: first on its history, second on what the first wrote, and
  fresh. It returns every entity of every `.fkp` and the step reports with seconds masked.
- `tools/fresh_vs_normal.py`: U1 over those cases. About 25 s for all 54 on this laptop.
- `tools/steps_golden.py`: `snapshot`, `compare`, `check` against `tests/golden/steps.json`.

## Fresh against normal (SPEC U1), on main 971f768

54 cases: 51 identical between the second build and a fresh one; 3 differ.

- `example:compact`: the second build has 6 of the 7 poles; `power/p0` at 8.5,0.5 is gone. First
  and fresh agree. `cover power` by unit with the committed poles pinned prunes one. The cause is in
  `fkcore/cover.py`, not the router. `tests/test_fresh_vs_normal.py` holds it as an expected
  failure.
- `example:shape`: 8 entities differ between a build on its history and a fresh one. The chapter's
  history is its step-1 build from a cut source: 4 `~feed` belts stand only in the fresh build, and
  three poles and the roboport stand elsewhere.
- `game:nauvis`: 269 entities differ. The committed `.fkp` routes are pinned and a fresh build
  routes anew: 184 route entities differ, 67 stand on one side only, 18 poles. By design today
  (`route --only stale`), and against U1 as written.

## The golden comparison (A1)

The golden was taken on main 971f768 before `fkcore/steps.py` existed: for each of the 54 cases and
each of the three builds, the sha of every `.fkp`, the step reports and the echo.

- After A1: 54 of 54 identical, with the kernel and with `FK_NATIVE=0`.
- After the ask table's rework (2c340f8) the sample of 10 is identical (`asks` is not in a build).
- Two masks were needed for a stable golden on main itself: seconds in the step reports, and the
  route report's `level` lines, which are printed slowest first, so their order follows the clock
  (and past twelve the slowest are the ones shown). `tools/build_cases.py` sorts them.
- `tests/test_steps_golden.py` runs a sample of 10 cases (about 8 s); `FK_GOLDEN=all` runs all 54.

## flow.py and the router branch

`fkcore/flow.py` went from 3901 to 2953 lines. The regions `claude/router50-finish` (e71bf7c)
changes were left as they are: `_held_nets`/`_write_nets` (about 1098-1230 on main),
`_factory_regions` (1485-1550), `s_route` (1504-1890), `_route_compile`, and the import line.
In `s_route` and `_route_compile` only the call `route.route_layout(` became `stepsmod.route(`.
`git merge-tree --write-tree claude/spec-steps claude/router50-finish` is clean at each commit
from 71dc127 on.

## The suite

`assessment-20261206\compare\fullsuite.py`, 8 processes.

| Tree | Modules | Tests | Red tests | Red modules |
|---|---|---|---|---|
| main 971f768 (the worktree before any change) | 220 | 2763 | 24 | 15 |
| after A1 (c50c2d1) | 221 | 2767 | 24 (the same) | 15 |
| after the triage and the ask table (9e2b81e) | 224 | 2786 | 14 | 8 |

`tools/spec_status.py` on that run: 79 promises, 8 tested (A3, B7, B8, B13, B16, J2, U1, D2), 0 red,
71 untested.

The 24 red, by what they are:

**Stale tests, rewritten (10).**

- `test_cut_wires` 1: a lined-up Literal's origin is `@(10, 10)` since 3.0.1.
- `test_learn` 4: the base catalog has the foundry's four fluid boxes since ea40044, so the tests'
  "the base catalog cannot cast" no longer held; the overlay is now told apart by a category.
- `test_ports` 1: the elaboration baseline. Since 4.1.0 a lab's `takes` lists every pack at every
  quality; with those entries filtered the 11 designs' netlists are the ones the baseline had.
- `test_link` 1: the `FK_LINK is not on` message names the gateway (`link.py:118`).
- `test_plan` 1: TOOLKIT.md's "How many machines and drills for a rate" section became a row of
  its commands table; the worked `--machines 15` line is the brief's.
- `test_port_unpinned` 1: `lab.prepare` is `alone.prepare`.
- `test_turned` 1: a free apply destroys the 17 turned belts that hold old items as `replace`
  moves while the paste goes (the paste plan, 3.9), and the turned pass takes the other 26. The
  test expected all 43 in one batch. All 43 are still destroyed and laid fresh.

**Quotes of router output, left red (7).** `test_examples_docs` 3 (15 of the examples' summary
lines in EXAMPLES.md, the `compiled` line of the red-chain chapter, the layout loop's 40
carriers), `test_hull` 1, `test_design` 1, `test_nauvis_terrain` 2. Bisected with `test_hull`:
green at aa9b79b, first red at aa53615 ("route: every plain belt net is one lane job", 5.0 step
1). At aa53615's parent only gleba-iron, library-lines and the two `test_nauvis_terrain` tests
were red; at aa53615 eleven examples, `test_design` and the layout loop joined them; four more
examples (belt-switch, bus4ribs, plastic-cell, ribbon-bus) went red in later 5.0 steps. The router
branch edits EXAMPLES.md, five of the examples and `test_design` again, so a re-quote here would be
out of date at its merge and conflict with it. The older four (gleba-iron, library-lines,
`test_nauvis_terrain`) were not bisected further.

**Red on main, mended on the router branch (7).** `test_drill_cells` 1, `test_flow` 4,
`test_lanes_pairs` 1, `test_layout` 1: the branch changed those test files.

## Things measured on the way

- An unfed assembler row has utilisation 0 in the sizing model, so every end of its output net
  has no figure in the ask table (basis `none`), chests with `rate=` included.
- A provider chest alone at the end of a net gets basis `sole`; three chests on one net, two of
  them unrated, give two `share` rows and two `unrated-end` findings.
- Over the examples the ask table has more than 200 rows and its sums equal
  `route._tap_counts`' figures to nine places.

## After A1: the pole, the level lines, A2 (12-07)

**The compact pole.** The last `cover power` pass lays poles inside a sealed unit's frame too,
for what stands there and is not the unit's (the route's inserters are keyed outside the unit).
On the next build every committed pole in the frame was offered to the unit as its own; it kept
two of the last pass's, found one of its own redundant beside them, and the last pass had no use
for that one: 7 poles, then 6. Now a unit whose fresh cover already stands among the committed
poles keeps exactly that (`cover.cover_power_units`), and the rest stay the passes' above it.
One more unit pass runs where a unit has committed poles. In the golden only example compact's
second build moved.

**The `level` lines** were ordered in `flow._level_lines`, not in `route.py`: now by nets
searched, then name. The `flat` finding still follows `route.LEVEL_SECONDS`.

**SPEC U1, both readings**, 54 cases, kernel 0.5.5:

| Mode | Identical | Differ |
|---|---|---|
| stores empty against stores warm, same sources and committed layouts (the default) | 53 | example:shape |
| a build on its history against `--fresh` (`--no-history`) | 52 | example:shape, game:nauvis |

- `example:shape`, stores mode: 26 entities. With `out/` empty its net `gears` fails (`UNREACHED
  consumer0`); with `out/` from the chapter's first step it routes with 24 belts. The route
  report says `hull ... out/frames.json: 2 new or changed` cold and `1 new or changed` warm: with
  module `m`'s hull on file (103 of its frame's 408 tiles) the net may pass through the rest of
  the frame; without it the whole declared frame is in the way. A store changes the result. It
  is the router's (`fkcore.hull`, the route step); held as an expected failure in
  `tests/test_fresh_vs_normal.py`.
- `game:nauvis` and `example:shape` under `--no-history` differ as before: other committed
  layouts are other inputs. That mode is not U1: fresh means empty stores with the same inputs,
  and by that reading nauvis is identical (the stores mode above).
- `example:compact` is identical in both since the pole was mended.

**The script paths** (`python tools/steps_golden.py paths`, 146 s for four runs of the 54 cases):
`flow.run` against `script.run_fkb` identical in every layout, report and echo line; against the
`script.to_python` script identical in every layout, and in the reports but for the step's place.

**Things found while building A2.**

- A netlist is written to after elaboration: `expand.port_tile` keeps each port's chosen tile on
  the Flat the first time a step asks. `place` now copies the port tables; two routes of one
  placement leave them as they were (a test).
- A `.fkb` build applies every `stop_on` line from its first step, wherever the line stands.
- A `.fkb` build says its stock after the last layout step of the script, which needs the whole
  script ahead of time.
- The state of a build after any step pickles: 0.1 to 0.6 MB for the largest cases here, 0.01 s.

**The suite after A2** (83452af, `fullsuite.py`, 8 processes): 225 modules, 2802 tests, 15 red in
9 modules: the 14 listed above (7 quotes of router output, 7 the router branch mends) and
`test_fluid_standing.test_a_literal_s_pipes_group_as_the_game_joins_them`, which was green in
the run before and is green run alone four times (red once, under the suite's load).
`tools/spec_status.py`: 80 promises, 11 tested (A3, B5, B7, B8, B10, B13, B16, B17, J2, U1, D2),
0 red, 69 untested. With `FK_NATIVE=0`: the golden check 54 of 54 identical; the script paths
identical on 36 cases (the examples, `bench:sealed_module`, `games/nauvis`).

**The A5 work list** (2026-12-08; `steps.asks` is unchanged, these are the rows it gives
`basis="none"` today and what SPEC says each should be):

- A mall's link: `intermittent`.
- A port with no rate: its figure comes from the net (P1).
- A machine at utilisation 0: asked at nominal speed (A2).
- A fluid end: a figure like any other end.
- A `rate=` chest whose figure is lost because a machine upstream is unfed: a bug against A5
  (the stated figure stands whatever the supply is).
