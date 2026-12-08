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

**The ask table as SPEC part 5 has it (12-08).** `steps.asks` no longer copies the router's
sizing. `docs/STEP-DATA.md` (asks) has the rules; what was on the A5 work list:

- A machine at utilisation 0 is asked at nominal speed: no rate model enters the table.
- A port with no rate takes its figure from the net; with nets on both sides it is a conduit and
  the figure goes through it. `rate=` can be written on a port.
- A fluid end has a figure like any other end.
- A `rate=` chest keeps its figure whatever the supply; `rate < own` says the supply is the
  smaller.
- A mall's link: no rule finds malls (the 5.0 router dropped its mall rule on Rory's word of
  12-07); the designer writes `intermittent` on the ends. An unmarked mall chest of several
  consumers is an `unrated-end`.
- `rate=` and `intermittent` are written on an end in the net's line; `rate=` on a port.

Measured over the 35 examples: 3,173 rows, 2,393 owed a rate, 780 owed connection only;
`unrated-end` 144, `unrated-net` 221; the whole of it in 0.6 s. Against the router's sizing on
main (`route._tap_counts`), end by end: 442 equal, 303 differ, 1,164 have a figure only in the
table (ports, fluids, ends the model starved) and 104 only in the router's (unrated ends that
share a net, which the router gives an equal share).

Not done, and what it needs:

- The router does not read the table on main. On `claude/router50-finish` (1aa4a3e) it does:
  `route._sizing` calls `steps.asks(flat, cat, model)` and `steps.need_of`. Both names are here
  with the same signatures, so that router gets this table when the branches meet. The two
  branches both rewrite the body of `steps.asks` and one test of `tests/test_steps.py`:
  `git merge-tree` reports conflicts in those two files. The table here is the one to keep; the
  router's own edits outside `asks` (`need_of`, `route(asks=, only=)`) do not conflict.
- The judge does not read it (A4, A8 and J1 wait on that).
- The template scripts have no `asks` line, so no build reports `unrated-end` or `unrated-net`
  unless its script asks. With the line added the 35 examples would report 365 findings; none
  writes the new words yet.
- The words are not in the player's documents.

**The judge and the verdict (12-08).** `steps.judge` and the `judge` step
(`docs/STEP-DATA.md`); `tests/test_judge.py`. Two changes to the table came with it: a stated
figure is not capped by P1, and a nested instance's port with nothing outside it is `idle`
rather than unbounded (examples: 2,650 of 3,173 rows owed a rate, `unrated-end` 103,
`unrated-net` 109).

The corpus's 32 stored layouts through it (`python tools/judge_corpus.py`, 17 s, no game):

- 17 complete, 15 short. Of 6,095 nets: 6,007 complete, 81 unresolved, 7 design-bound, none not
  routed, none leaking.
- The 7 design-bound are ports asked more than their lanes carry as laid (bay-pubay 4,
  chain-puchain 3).
- Of the 88 short nets, 46 name a driver that puts on less than its figure and 42 a consumer
  that gets less. The unresolved ones are nominal-speed asks on layouts routed by utilisation: the
  router that laid them sized a hand by what the rate model said flows.
- Hourglasses and the smelter stack: the table worked from `design.fk` equals `asks.json` on
  every consumer end. The four admitted ones the test holds (8to8, 16to4, uneven, the stack)
  are complete and within 5% of the oracle on every end. 32to16 is short (c15 3.75 of 4/s).
  On the four that are not admitted the judge reads 1 or 2 ends higher than the oracle's last
  measurement (16to16 2 of 16, 24to24 1 of 24, 32to16 2 of 16, 32to32 2 of 32): the corpus's
  fault 1, an inserter's pick over two lanes, is in `throughput` and is not mended.
- Bays, chains and modules: their `asks.json` rates ports that `design.fk` does not (the
  language could not when they were written), so the table has no stated figure there and the
  two differ on every such end. `rate=` on the ports would make them one.
- Fault 6 (a Buffer as an unlimited sink and source on one node) does not arise here: the judge
  does not use `routed._ends`, and a Buffer's two rows have the table's finite figures.
  Fault 2 (a splitter's priority while it fills) is a transient the capacity test does not see.

What the judge does not do yet: fluids; a seed in the way and a missing pump as stated bounds;
J6 is held for the judge's own findings only (`docs/STEP-DATA.md` lists where other steps still
stop a build); no template script calls `asks` or `judge`, so no build prints a verdict unless
its script asks. On main the router sizes by utilisation, so a design whose chest asks less
than its machines make reads `unresolved` upstream (test_judge's SLOW case: 0.5 of 2/s).

**Input for A6, the judge** (2026-12-08, from the corpus track; nothing changed here yet). Six
judge-against-oracle faults are written up with element, both figures and code site in
`docs/notes-corpus.md` on `claude/corpus` (93a31e6), "Judge against oracle (C5)". The three with
a known code site:

- `throughput._solve_item` splits an inserter's pick evenly over both lanes; in the game it takes
  from the full lane (16to16). Goes with A5/A6: `intermittent` and per-end figures touch the
  same edges.
- A splitter's `output_priority`: the half without priority carries 0 for 10 to 15 game minutes;
  the judge assumes the steady state from the start (the true steady state agrees).
- `routed._ends` models a Buffer as an unlimited sink and source on one node, so PU reads 0.00
  offline against 2.25 in the oracle. Small and self-contained.

On main's own layouts the judge and the oracle agree on all 7 that pass.

## B6, B2, B3, B4 (12-08)

**What was built.** `fkcore/background.py` (the build's watch, the background start, wait, stop,
status), `fkcore/togame.py` (`fk diff LAYOUT`, `fk apply LAYOUT`), `stage.staged` and
`fk stage build`. `fk build` runs a `.py` script or a `.fkb` through `script.run_fkb` (with
`--from`/`--to`, through `flow.run`), always with `game=False`; a `.fkb`'s game lines then run
on the written layout when a link is on. `docs/STEP-DATA.md` has the data.

**Measured.**

- `games/nauvis` built fresh: 17 step lines and 26 net lines for 15 nets (a net is said once
  for each pass or group that reaches it). The whole build with the watch: 0.6 s; started as a
  process of its own and waited for: 3.0 s.
- A stop asked for while the route step ran was taken at the next net line; the
  three nets of `boot` and the nets of `main` routed until then kept their files under
  `out/design`, and no `.fkp` was written.
- The build after a stop keeps those nets and routes the rest, with no net unrouted, but
  `main`'s layout is not the one an unbroken build lays (the same source, no layout committed).
  Why was not looked into (the second build keeps three of `main`'s nets and routes nine); no
  test holds it either way.
- A build after a stop against a committed layout laid from another placement left `cable`
  unrouted (51 of its 62 standing carriers fitted): the stopped build was `--fresh`, the next
  one was not, and it read both the committed `.fkp` and the fresh nets' files. A stopped
  `--fresh` build is followed by `--fresh` again, or its net files mix with the older layout.
- The route step's throttle (`route.PROGRESS_EVERY`, 30 s) is set to 0 while a watch is on and
  put back; a build with no watch says its nets every 30 s as before.

**What changed in behaviour.**

- `fk build` (the toolkit's command) never opens the game link inside the build. A `.fkb`'s
  `diff`, `report_bom --stock live` and `apply` say `not part of the build` at their place and
  run after the last step, in the script's order, on the layout written. Before, `diff` ran
  before `write_layout`, so a hand edit under `stop_on by-hand` stopped the build with the
  layout unwritten; now the layout is written and the paste alone is held.
- The force's hands are no longer read live inside a build (`out/force.json`, which `fk diff`
  writes, or 1).
- `fk build --to diff` where the script writes its layout after the diff compares the floorplan
  step's checkpoint (`out/floorplan`); nothing is written or pasted, as before.
- A run's `fk build` (`agent/fk.py`): one build here (`fkcore build --no-game`, `later:` lines
  included, which used to run after the paste), then `fkcore apply . --script NAME` on the
  host. `fk build --stop` is new.
- `flow.run`, `script.run_fkb` and `script.run` are unchanged by default (`game=True`): the
  golden check and the paths comparison run them that way, and `fk alone`, `fk lab` lend their
  link as before.

**Against a live game (12-08).** `tools/togame_live.py` (as a test:
`FK_LIVE_GAME=1 python -m unittest tests.test_togame_live`, skipped without the variable) starts
the laptop's test server twice (2.1.26, scenario fk-play, the lab surface; about 8 s in all, no
window) and builds `agent/docs/examples/sized.fk` on a 42x32 plot at 200,600. 9 of 9 hold:

- the build with no game: 228 rows, and `togame.read`'s net items equal the build's (`n=auto`);
- `fk apply LAYOUT --script` pastes 228 ghosts; revived, `fk diff LAYOUT` finds 228 `ok`;
- the own-record (228 rows) and the placement (`sized`, 200,600..242,632, label
  `fk build lab.build.fkb`) equal what `flow.run` with the link inline wrote on a second server;
- a recipe set by hand is a `by-hand` finding: exit 1, only the diff ran, the hand's recipe
  stands. With `diff --yes` the paste runs and the design's recipe is back; the exit is still 1,
  since the apply reports what it replaced under the same stop code, as a build's apply step did;
- the dry run, `fk diff out/floorplan` after a changed source built to report_checks: 228 `ok`,
  1 `not-placed`, no `.fkp` and nothing in the game changed.

Not held against a game: a run with its game on another host (`agent/fk.py`'s host call is held
as an argument list only).

**A stage's folder.** `fk diff` / `fk apply` of `<run>/stages/N` (or its `out/floorplan`)
is refused with exit 2 and the line "is a stage's folder: its layout is for reading": its
own-record and placements would be written in the stage folder, beside none of the game's, and
the paste would then treat the game's standing entities as foreign. A stage reaches the game by
`fk stage next --apply`, which copies its source into `game` where `fk build` runs
(`tests/test_stage.py`).

**After a stopped `--fresh` build.** The finding above (`cable` unrouted) is a matter of the
stores, not of the search: the route step of a `--fresh` build writes its nets' files under
`out/design` as it goes and the layout only at `write_layout`, so a stop leaves the fresh nets'
files beside the older committed `.fkp`, and a build that reads history reads both. Since
12-08 `fk build` looks at `out/build.json`: when the last build there was `--fresh` and did not
reach its end (exit 3, or gone), this one runs `--fresh` too and says so
(`background.stopped_fresh`, `tests/test_background.py`). The nets the stopped build laid are
laid again. The other finding (a build resumed after a stop in a build that reads history lays
another `main`) is the router's.

**`test_fluid_standing` under load.** `test_a_literal_s_pipes_group_as_the_game_joins_them`
was red in the suite with eight workers and green alone: `water` fails the first fluid pass and
routes in the second order, and the time allowed for other orders is wall clock
(`route.GROUP_BUDGET`, 3 s a failed net); one pass took 3 s under the suite's load (about 1 s
alone), so the second was not tried. The test now passes `group_budget=60`. The same clock
decides in any build on a busy machine: a fluid net can fail there that routes when the machine
is idle.

**B4.** `stage.staged(plan)` returns `[StageLayout]` in the plan's order; each is the build
`fk stage check N` runs, now through `script.run_fkb(game=False, to=...)`. On the two-stage
example of `tests/test_stage.py` (more smelting, gears) the layouts and the step reports equal
`flow.run`'s for the same folders. A stage's build does not start from the stage before it: each
routes on what its own folder holds, as `check` always did.

**Checked after B6, B2, B3, B4** (12-08, on main 0373725 merged in). The golden check: 54 of 54
identical (kernel 0.5.5, and `FK_NATIVE=0`). The script paths: identical as before (210 s). The
suite (`fullsuite.py`, 8 processes, kernel): 229 modules, 2851 tests; red are the 14 known ones
(7 quotes of router output, 7 the router branch mends), and
`test_fluid_standing.test_a_literal_s_pipes_group_as_the_game_joins_them` once more under the
suite's load (green alone). `test_fixes_213.DryRunTest.test_the_players_fk_writes_no_fkp` went
red in that run and was mended before the commit: with `--script`, a game line with no link says
it was skipped and exits 0, as the build did. `tools/spec_status.py`: 80 promises, 20 tested
(the oracle's five, and B2, B3, B4, B6 new here), 0 red.

## Patches (12-08)

B14 and B15 are in `fkcore/script.py` (`Build.after`, `Target`, `Patch`, `Piece`) with
`tests/test_patches.py` (13 tests, about a second a build on `games/nauvis`). The patched row
is marked `patch=<name>` in the `.fkp`. S7 is half there: the mark is written, the router does
not read it; one expected failure holds the other half and names `flow.s_route`, which is the
router branch's region. See `docs/STEP-DATA.md`, "Patches".

## asks and judge in the shipped scripts (12-08)

`fkcore/default_build.py`, `kickoff/template/game/nauvis.build.fkb` and the paper-build recipe
(`tools/build_cases.SCRIPT`, `tests/test_examples_docs.SCRIPT`) call `asks` after `report_rates`
and `judge` after `tier`. The golden file was taken again: of 54 cases, 51 moved (all but
`game:nauvis` and the two patch examples, which run their own scripts), each in all three
builds. What moved: `out/asks.txt` and `out/judge.txt` are new; every later step's report
header (`line N of`) and the echo (`[k/16]`, two more lines); `out/report_checks.txt` where the
judge has findings. No `.fkp` moved. The games' own `.fkb` files were left as they are.

`route --hand any` is not a cap (corrected the same day): `any` is where the route starts
and the `hands` step raises it; only a named hand (`route --hand inserter`) is never raised and
reads as a setting. The gears example's `gears/m1 gets 0.857/s of 1.25/s iron-plate run alone`
is therefore `unresolved`: `hands minimize` sized the hand for the two consumers sharing the
1.25/s, and the table asks each end alone (A4); a higher hand would carry it and was not taken.
The judge does not yet test whether any hand of the ladder could (that would make it
design-bound). The suite took no
longer (937 s of module time against 993 s before, within noise).

## Two ask-table faults from the router's merge (12-08)

- `rate=` and `intermittent` on the ends of a `split` net were dropped when the net became its
  per-item nets (`elaborate`): each derived net now carries the words of its item.
- Figures are rounded to `steps.ASK_DIGITS` (9) decimals at the table's edge (rows, `own`, net
  totals, `need_of`): a conduit's figure is a sum of float shares (10.00000000003638). In the
  golden only `example:red-chain`'s `out/asks.txt` moved.

## Words and ownership, the step side (12-08)

Built without touching the route step's wrapper or `route.py`: `seed` and `unroute` as source
statements and as script steps with one meaning (both write the net file the way `fk seed` and
`fk unroute` do), `hold` as a script step, `design.owners` and `design.owner_state`. Tests:
`tests/test_words.py` (11, about 7 s on `games/redgreen`), naming S1, S3, S4, S6.

Measured on the way:

- A seed of one splitter on `gear` (`splitter 9,30.5 S`) routes `1 -> 3, through your seed`;
  the source word and the script call leave the same 77 carriers.
- A net file seeded with its whole route (69 carriers of `gear`) does not route: `through your
  seed: no way out of the seed at 16,34 to its consumers: its start tile 16,34 is taken`. That
  is what S5 needs of the router; `hold` stays `status: held` meanwhile.

Left for the router side: S2 (a kept route whose ask rose is grown or laid again), S5 as
above, S7 (`patch=` rows as seeds), H3 and H4 (sharing off; a seeded piece on a shared belt).
The agent docs (`agent/docs/LANGUAGE.md`) do not have the two source words yet.

## The promises that need no router (12-08)

`tests/test_contract.py` (11 tests, about 2 s) and one docstring in `tests/test_script.py`.

Kept already, now with a test that names them: B1 (a script of its own shape, run by `python
my_build.py GAME`), U3 (step level: `StepsAreSaved`), U6 (`out/timings.txt`), P2 (the default
build asks for the `hands` step and no other rung; tier may lay yellow only), T2 and D4 (read
from SPEC.md's text), U2 (for the steps up to `place`, `asks` and `judge`: the same game in two
folders gives the same results and the same store keys).

Built: `steps.search` and `Build.search` (B11: a layout's entities by net, role, kind and area;
a table's rows by net, role and kind), `steps.judge(only=)` (the judge's half of B9), and
`tests/data/contract-surface.json` (B18: the names of `steps.__all__`, each function's
arguments, each data shape's fields and `Build`'s methods; a change shows in the test, and
`python tests/test_contract.py --write-surface` writes it again).

Not kept, or not testable:

- U2, U4, U5 for the route step: it reads its net files under `out/design`, and a failed net's
  group retry stops on `time.monotonic()` (`group_budget` seconds), so a slow machine can store
  another result. Router side.
- B9: the router for one unit and one net is the router branch's (`route_unit`, `route_net`).
- B12: a script reads and changes layouts between steps (`b.layouts`, `b.take`, patches) and
  may put netlists back (`b.take(flats=)`, after which nothing is saved); nothing marks what it
  changed as the designer's except a patch's `patch=` row, and creating an instance or a net
  from a script is untested.
- T1, T3, D1, D3 are about how the document is written and kept; no test here names them.

## B12: a script's changes are the designer's (12-08)

The mark is the row field a patch writes (`patch=<name>`); `b.take` marks changed and new rows,
`b.add` adds source for the build and records it in `Flat.by_script`. Measured on the smelting
example: a hand the script laid as a bulk inserter after `route` was laid as the lowest hand
again by `hands minimize`; it is put back now (`b.kept`). A fast belt the script laid was left
alone by `tier minimize --allow yellow`. Tests: `tests.test_contract.TheScriptsChanges` (4).
Not built: a mark for a row the script removed; the route step keeping marked rows (S7).

## hands and tier size to the ask table (12-08, e8e6c80)

`steps.table_required(flat, layout, cat, table)` works the table the way the judge runs it (the
nets of one colour together, and each end alone where a side's figures sum past the net's total)
with no capacities, and keeps the most each connector carries over those runs. The `hands` and
`tier` steps size by it (`tables=`: the asks step's table, else worked there), so `minimize` is
the least hand or belt that carries the figure the judge grades. `judge` and `table_required`
share `_ask_run` and `_ask_plan`. Before, both steps sized by `routed.required` on the rate
model (`routed.sizing_model`), whose flows were often below the table's figure or zero (a chain
of sealed modules: no supply inside the model, so every hand read 0/s).

**chain-pmchain** (offline judge and the oracle, `corpus.py route chain-pmchain --all-rounds
--oracle`):

| Round | Before: hands | Before: pm | After: hands | After: pm |
|---|---|---|---|---|
| 1 (minimize, yellow) | 72 inserter | 0.28 (oracle 0.28) | 48 inserter, 19 fast, 5 bulk | 0.59 (oracle 0.59) |
| 2, 3 (minimize, red / blue allowed) | 72 inserter, 705 yellow | 0.28 (0.28) | as round 1; 66 belts red | 0.59 (0.59) |
| 4 (maximize, every belt) | 72 bulk, 705 blue | 0.76 (0.75) | the same | 0.76 (0.75) |

With the force's hands, `steps.judge` on the table reads the round 1 hands the same as `hands
maximize` (4 short rows each at red and blue allowed; 16 at yellow). The rest of the gap to
round 4 is belts, and comes from the table, not the steps. A port row with no pinned lane is
offered over both lanes in equal parts (`_ask_run`), so on `pmchain/cu1` and `cua/0/p`,
`cua/1/p` the table puts 4.82 and 5.73 on lane L, while the build (the furnaces drop on one
lane), the corpus judge's port model and the game carry it all on L: 9.65 of copper plate
against a yellow lane's 7.5. The table therefore asks no red there, `tier minimize` lays none,
and both judges read 0.59. Unchanged: 17 belts at capacity in the port model, every one on those
three nets plus one long-handed hand (`pl/p1/p/i1`, 2.88 of 4.66).

**Golden** (`tests/golden/steps.json` taken again): 28 of 54 cases moved, 25 with an `.fkp`
moved (hands, and belts in `bench:corridor_bound`); the other three only in their reports
(`bench:furnace_column`, `example:plastic-cell`, `example:shape`). Of the 18 whose
`out/judge.txt` moved, 17 changed their verdict line, and every one fewer `unresolved`: complete
now in `example:gears`, `red`, `beltless`, `blue6`, `layout`, `mall-loop`, `bench:direct`,
`module_8ports`; fewer unresolved nets in `mall_cell` (10 -> 4), `early-mall` (10 -> 4),
`busbase` (9 -> 6), `compact` (3 -> 1), `compact-mall` (3 -> 2), `mall` (3 -> 1), `belt-switch`
(3 -> 2), `gleba-flux` (4 -> 0), `red-chain` (20 -> 18). Over the 17 cases, 81 unresolved nets
became 38; no design-bound or limited count moved.

**Corpus baseline** (`corpus.py baseline --jobs 4`, this tree against a clean copy of f16afbc
as the second toolkit): 31 of 32 entries identical in passing round, offline judge and oracle.
`bay-ldsbay` passes at round 2 (was round 4); oracle met at both. Oracle met: 17 of 32 before
and after. The table reports the passing round or round 4, so pmchain's rounds 1 to 3 are in the
table above, not there.

**Suite** (`fullsuite.py`, 4 processes, before and after side by side): 234 modules, 2936 tests.
After: the 14 known reds and nothing else, once two expectations were moved:
`test_judge.EveryBuildIsJudged` (the gears paper build is complete now, the test names SPEC A5
P2) and `test_flow.test_the_default_script_builds_redgreen` (a new `too-thin` on `main net
cable`: each circuit machine's figure is 3.00/s of cable and its long-handed hand carries 1.20/s;
the `bootstrap` line for `main/circ` is gone because its two hands are fast inserters now). The
contract surface gained `tables` on `hands` and `tier`. Before-tree extras (`test_workers`,
`test_cells`, two `test_contract.TheDocument`) were red only because the copy lies outside the
repository.

## What the 5.0 doc pass needs (12-08)

The router branch (`claude/router50-finish`) is not on main, so A8 and the stop/resume test with
`route_unit` stay where they are. The agent docs against what the spine built:

- `agent/docs/LANGUAGE.md`: the source words `seed` and `unroute`; `rate=` on any end as the
  end's figure (SPEC A5; the table at line 91 has it on chests, labs and pumps as the model's
  bound only); `intermittent`; `patch=` rows in an `.fkp` (B12, B14).
- `agent/docs/TOOLKIT.md`: the build as a Python script (`python my_build.py GAME`, `Build`,
  `b.take`, `b.add`, `b.kept`, `b.search`, `Build.after` patches); the `asks` and `judge` steps,
  `out/asks.txt`, `out/judge.txt`, the verdict line and its classes (`design-bound`,
  `limited-by-setting`, `unresolved`, `not-routed`, `leak`) and `stop_on`; `fk apply` (absent;
  `fk diff` is in the command table only); that `hands` and `tier` minimize size to the ask
  table.
- `agent/docs/START.md` and `BUILDING.md`: no mention of the judge or the ask table.

## A port's figure on the lanes the belts carry it (12-08, 8a6143f)

The ask table used to offer a port driver row with no pinned lane in equal parts over both lanes
(`_ask_run`, `r.rate / len(at)`). Now `steps._port_lanes` runs the whole table once with no
capacities and without the ports of a crossing (a port key that is one net's consumer row and the
next net's driver row): the items cross those ports on the lanes the belts, side-loads and hands
upstream put them on, and each such driver row on two lanes takes that share. A port the solve
sends nothing over (an outer port, fed from outside the layout, `pmchain/cu_in`) keeps the equal
parts. `judge` and `table_required` (so `hands` and `tier`) both use it.

On chain-pmchain's round 1 route: 73 of 84 port driver rows on two lanes get a share from the
belts; plates and circuits cross on L (1.0), modules on R, ore and coal from the outer ports stay
0.5/0.5, plastic 0.55/0.45.

**chain-pmchain** (`corpus.py route chain-pmchain --all-rounds --oracle`):

| Round | Before (9341a29) | After |
|---|---|---|
| 1 (minimize, yellow) | 0.59 (oracle 0.59) | 0.59 (oracle 0.59); `cua/0/p`, `cua/1/p` now read short at 7.5/s, as the game carries |
| 2 (red allowed) | 0.59 (0.59), 66 red | 0.76 (0.76), 96 red |
| 3 (blue allowed) | 0.59 (0.59) | 0.76 (0.76), 96 red |
| 4 (maximize) | 0.76 (0.75) | 0.76 (0.75) |

`judge_vs_oracle.py --json` on the round 1 layout: every end within 5% (pm 0.587 against the
game's 0.583); it grades with the corpus's port model, which already carried the plates on L, so
it is the game's figures it gives here, not a check of the table. It reports no belt tiles for a
design whose ends are ports.

**Golden** (taken again): 6 of 54 cases moved, one `.fkp` (`example:gleba-flux`: hands and
stock). Verdicts: `plastic-cell` complete -> 2 unresolved (`line/0/p_out` puts 7.5/s of 8/s on
one yellow lane), `bench:furnace_column` 1 -> 4 unresolved, `belt-switch` 2 -> 21, `red-chain`
18 -> 23 (the furnace columns of copper and iron on one yellow lane, as pmchain);
`beacon-cells` and `gleba-flux` the same counts with lower figures in the reasons. Every case is
built with `tier minimize --allow yellow`, so these are the single-lane overloads that setting
leaves; the judge classes them `unresolved`, not `limited by setting` (it is not told the tier
setting).

**The stored corpus layouts** (`judge_corpus.py`, the table judge against the oracle's records):
oracle gaps unchanged on all 32. Unresolved nets 71 -> 88: `bay-ldsbay` 8 -> 22 (furnace column
lanes on express belts asked 22.8/s against a lane's 22.5/s), `chain-puchain` 4 -> 9, `bay-pubay`
6 -> 8; fewer in `bay-blubay` 12 -> 10, `chain-bluchain` 6 -> 5, `mod-engmod` 3 -> 2.

**Corpus baseline** (`corpus.py baseline --jobs 4`, this tree against a clean copy of main
9341a29): 30 of 32 entries identical in passing round, offline judge and oracle; `bay-redbay` and
`chain-redchain` pass at round 2 (were round 4), oracle met at both. Oracle met 17 of 32 before
and after; 19 of 32 pass at some round before and after. pmchain passes at no round, so the table
shows its round 4 (0.76, oracle 0.75) both times; its rounds 1 to 3 are above.

**Suite** (`fullsuite.py`, 8 processes): 234 modules, 2939 tests, red exactly the 14 known ones.
New: `tests.test_judge.PortLanes` (3 tests, SPEC J1 C5, on pmchain's stored layout: the plates'
share is L, the outer ore port keeps halves, the layout with every belt yellow reads `cua/0/p` at
7.5/s and short).

## The circuit step in the corpus rounds; a buffer passes on what it is fed (12-08, 42b4bc3)

`tools/corpus.py` built each round as route, hands, tier and power, and never laid the source's
circuits, so `set pick.in: filter=processing-unit` (chain-puchain, bay-pubay) never reached
`~puchain/done/i0`. `add_circuits` now runs `circuits.lay` on every written round layout after
power, where the default build runs it (`steps.floorplan`). With main's own `corpus.py` (bae73eb,
no circuit step) puchain and pubay measure 0.00 in the oracle at every round; with it, puchain is
met from round 3 and pubay at round 4.

The offline 0.00 on the admitted lab layouts was the judge's, not the layout's: `routed._ends`
made a buffer chest an unlimited sink and an unlimited source of the item it is fed and drives
on, and the flow solver fed the chest from its own supply, so nothing reached the out port. Such
an item now goes through the chest (0 each way: the solver moves an item into a chest only where
it takes it, and out only where it gives it). `corpus.py judge`: puchain/chips 2.21 (oracle 2.25,
was 0.00), bay_pubay/out 4.43 (oracle 4.50, was 0.00); judge gaps over 5% 22 -> 20. Suite and
golden unchanged.

**Baseline** (`corpus.py baseline --jobs 4`, this tree against a clean copy of main bae73eb with
kernel 0.5.10, both through this `corpus.py`, so both sides ran the circuit step): oracle met 21
of 32 both ways; puchain now passes offline at round 3 and pubay at round 4 (the buffer fix). Main
with its own `corpus.py` (no circuit step) reads those two at 0.00 in the oracle: 19 of 32.

## Every entry admitted at what the oracle measures (Rory 12-08)

Rory: the lab tests are too strict; lower the asks, steady-state reading later. Every entry not
admitted was routed at every round with the oracle (`corpus.py route NAME --all-rounds --oracle`,
this tree on main bae73eb). The round the oracle measured best became the entry's layout
(`corpus.py route NAME --round N --write`, power and circuits included; `corpus/_make/bays.py`
`ROUTED` keeps it from the lab copy), and an ask still short there was lowered to the oracle's
figure (`bays.py` `LOWERED[...]["measured"]`, `tools/corpus.py` `HOURGLASS_LOWERED`; the READMEs
and the hourglass asks.json say so). Then `corpus.py admit` on each.

| Entry | Round | Oracle there (best) | Ask before | Ask after | Admitted |
|---|---|---|---|---|---|
| bay-blubay | 3 | met | 3.1985 a port | 3.1985 a port | yes |
| bay-efbay | 4 | 0.73 | 0.95 | 0.73 | yes |
| bay-pmbay | 2 | 1.51 | 2.037 | 1.51 | yes |
| bay-purbay | 4 | met | 1.7855 a port | 1.7855 a port | yes |
| bay-rfbay | 1 (all four 0.87) | 0.87 a port | 0.9595 a port | 0.87 a port | yes |
| chain-bluchain | 3 | 2.99 | 3.199 | 2.99 | yes |
| chain-pmchain | 2 (2 to 4 alike) | 0.75 | 1.019 | 0.75 | yes |
| chain-purchain | 4 | met | 1.785 | 1.785 | yes |
| chain-rfchain | 1 (1 to 3 alike) | 0.85 | 0.96 | 0.85 | yes |
| mod-engmod | 2 | eng_a 1.21, eng_b met | eng_a 1.5744, eng_b 1.2596 | eng_a 1.21, eng_b 1.2596 | yes |
| hourglass-16to16 | 4 | met | 1.4 each | 1.4 each | yes |
| hourglass-24to24 | 3 | c0 1.63 | 2 each | c0 1.63, the rest 2 | yes |
| hourglass-32to16 | 4 | met | 4 each | 4 each | yes |
| hourglass-32to32 | 4 | met | 2 each | 2 each | yes |

32 of 32 admitted on their layouts. hourglass-uneven was already admitted on main's layout; its
round 1 to 3 builds read c7 0.98/1.15 in the game while the offline judge passes them (a C5 gap
the baseline shows), round 4 meets.

## Promises named by the tests that check them (12-08, 9ad7600)

`spec_status` reads the ids after SPEC separated by commas, `and`, `/` or `to`; "SPEC J1 C5"
named J1 alone. Fixed in five files. Named now: R1 (`test_hands` gear row: the toolkit picks the
hand), R2 (`test_judge` J2 and J6 tests), R3 (`test_patches`: a patch aimed at a toolkit piece is
the build script's), R4 (`test_hands` a named hand left alone), N1 (`test_steps.AskTable`), N3
(`test_balance` the mode words), N5 (`test_pump`), U5 (`test_route_policy.FluidBudgetTest`, with
U4), H2 (`test_unit_hosts` rider stale and rider follows host), H3 (`test_unit_hosts` share off).
80 promises: 69 tested, 0 red, 11 untested (T1, T3, D1, D3 not testable in code).

Gaps, one line each:

- R4: `inserter=` on a single machine (its hands are taps the router lays) is untested.
- R5: a design rule for what goes in the core; no code test can check it.
- N2: the router keeps separate paths per carrier kind (belts, ribbons, buses, fluids); no test
  shows a promise independent of the path.
- N4: the judge leaves fluid rows out of the ask table's runs; no promise of parts 5 to 8 is
  tested on fluids, ribbons or buses.
- N5: a run too long without a pump is the `pipe-too-long` check, not the judge's design-bound
  class.
- U5: `throughput.solve`'s machine coupling stops on a wall-clock budget (`BUDGET`,
  `time.monotonic`), so a slow machine can store another result.
- H1: no test judges a host and its rider against their asks; the rider tests check connection,
  leaks and wrong picks.
- H3: sharing off is tested for a build (`Ladder` at ""), not for one net or one module.
- H4: no test seeds a piece on a shared belt.
- S2, S7: as listed before (the router side).

**Baseline at the new asks** (`corpus.py baseline --jobs 4`, this tree alone): 28 of 32 pass
offline at some round, and the oracle meets 28 of 32 on the round the baseline picks (the first
that passes offline, else round 4). The four it does not are rounds the offline judge passes or
picks where the game is short, while each entry's admitted layout is another round: bay-blubay
(round 4 measured, 2.97/3.1985; round 3, its layout, is met), bay-efbay (round 3 passes offline,
the game 0.67/0.73; round 4, its layout, 0.73), hourglass-16to16 (round 3: c14 0.79, c15 0.12 of
1.4; round 4 met), hourglass-uneven (round 1: c7 0.98/1.15; its admitted layout meets). purbay,
purchain and redmod pass no round offline and are met in the game.

## The last five on the branch, merged into main at 7670f1b (12-08)

- `a21483e` U5: the machine coupling's budget is work units (node visits of the item solves),
  45,000,000, not 60 seconds of the clock. At the merge, main's judge speed-ups (router-tune:
  `want=`, `keep=` on the item solves) kept their calls and the counting went round them. Measured
  then on the corpus: the largest solve runs 940k units a second and the others over 20k units
  180k-350k, so the budget is about a minute on the largest graphs and up to four on mid-sized
  ones; the largest corpus solve spends 167k units.
- `ef10b26` R4: `inserter=` on a single machine names the hand at each of its ends.
- `4113765` N5: a fluid net with a pipe segment too long to move fluid without a pump is
  design-bound, "needs a pump".
- `5cd72e9` steps_golden compares exit codes, layout files, entity counts and verdicts, not
  the step reports or what the build said (those move with load).
- `39d8f59` the 7 quote tests and `test_background` green on the 5.0 router.

Of the gaps listed under "Promises named", R4, N5 and U5 are closed by these. N4 for bus
joints was closed after the merge (`edeb189`, notes-router "Bus check"), and so was the ribbon
side of S7 (`bb19317`). The full suite after all of them: 260 modules, 3266 tests, 0 red.

## The 5.0 doc pass (12-08)

Written to main: LANGUAGE.md has the `seed` and `unroute` source lines and the end words
`rate=` and `intermittent`. TOOLKIT.md (title 5.0) has the `asks` and `judge` steps, the verdict
and its classes, the judge's finding codes for `stop_on`, and that `hands` and `tier` size to
the ask table. START.md quotes the 16-step paper build as it prints today, `out\judge.txt` and
the classes. BUILDING.md has a line on reading the verdict on paper.

Left out of the player docs, as the player's `fk` cannot reach them yet:

- A build written in Python (`fkcore.script`, `fkcore/default_build.py`). `fk build` (agent/fk.py)
  always runs `game\<surface>.build.fkb`, and `fkcore build X.py` is not a player command.
- `fk apply`. It is a `fkcore` command but not in agent/fk.py's command sets, so the player's
  `fk apply` says "unknown command". The build's own `apply` line is how a player pastes.
  (Closed after 5.0.0: `fk apply` is the script's game lines alone, `fkcore apply . --script`,
  on the layout the last build wrote, under the build lock. TOOLKIT.md has its row.)
- `patch=` rows. They come from a Python script's `b.after` patches.
- `fkcore.climb` (19b3b5a), the ladder past rung 1 for one unit, is a library function for a
  Python script.
