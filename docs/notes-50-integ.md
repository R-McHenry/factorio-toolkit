# Router 5.0: the five branches in one tree (branch `claude/router50-integ`, 12-07)

Cut from main `2feae90`. Five merges with `git merge --no-ff`, in this order, then one commit of
fixes for what the merges broke outside the router test list. Not merged into main, not pushed.
Kernel: fkroute 0.5.3 for the first four merges, 0.5.4 from the step 2.3 merge, 0.5.5 from
`6cf48ba` (built in the worktree each time, `python tools/native_build.py`). `compiled.ROUTER`
is `5.0-integ`.

| commit | what |
|---|---|
| `52c5c69` | merge `claude/router50-overlap` |
| `7be834b` | merge `claude/router50-step6` |
| `d2bd7f6` | merge `claude/router50-twinleak` |
| `fec22d0` | merge `claude/router50-step3` |
| `623f442` | merge `claude/router50-step2c` |
| `82d0e34` | two breaks of the merges, found by the whole suite (below) |
| `3d433f6`, `2dec807`, `6cf48ba` | two defects an independent check found at `7462ddc` ("After the check", below) |

The sections from "The merges" to "The four targets" were written at `82d0e34`. "After the
check" says what changed since; the baselines in `tools/baselines` are of `6cf48ba`.

"The router list" below is the router test modules in one process on the kernel
(`tests/test_route*.py`, `test_lane*`, `test_m2m`, `test_pair*`, `test_port_pairs`,
`test_ribbons`, `test_stack*`, `test_smelter_array`, `test_net_contract`, `test_split_lanes`,
`test_steiner*`, `test_router_keep`, `test_native`, `test_compile_once`, `test_hand*`,
`test_bob_inserters`, `test_circuit_stack`, `test_template_frames`, `test_state_leaks`,
`test_routed`). Budget chosen for it: 840 s; it takes 150 to 235 s.

## The merges

**Main `2feae90` before any merge:** 42 modules, 491 tests, green, 4 expected failures, 208 s.

### 1. `claude/router50-overlap`

- **Conflicts:** none (the branch is cut from `2feae90`).
- **Router list:** 45 modules, 501 tests, 1 failure, 4 expected failures.
- **The failure** is the branch's own and is in its notes (`notes-50-overlap.md`, item 5):
  `test_lanes_pairs.PatchPairTest.test_a_driver_of_one_net_joins_its_own_lane`. It stays red
  through every later merge.

### 2. `claude/router50-step6`

- **`docs/notes-50-bench.md`:** main's two sections (review fixes, bench fixes) and the
  branch's step 6 section were added at the same place. Both kept, main's first.
- **`route._judge`:** the overlap branch judges two carriers on one tile, step 6 judges a turn
  in a straight net, both added before the same loop. Both kept, overlaps first, so a net the
  overlap judge fails keeps that reason.
- **Merged without conflict, read:** `_standing` takes step 6's `planted`; `tests/test_net_contract.py`
  is step 6's file whole (the overlap branch did not change it: its notes say the
  PlantedKeptTest needed no re-plant, and both tests pass).
- **Router list:** 521 tests, 1 failure (item 5 above), 1 expected failure (4 before).

### 3. `claude/router50-twinleak`

- **`docs/notes-50-bench.md`:** both kept.
- **`route.seal_checks`:** main (`07b3167`) and the branch fixed the same flake. Main reads the
  claim for every sealed module and judges its own entities (`FRAME`) and its own nets by it;
  the branch read the claim only when a carrier stood past the hull and fell back to the hull
  when the claim could not be read. Kept: main's version, with the branch's fallback (a module
  whose claim cannot be read is judged by its hull; main skipped the module).
- **Broken by the merge, fixed in it:** main's regression test
  `test_compile_once.test_a_stale_hull_does_not_fail_the_seal` parses its design under a path
  with no file there, and the branch's `hull._design_of` gives such a design no `out` folder,
  so the seeded `frames.json` was never read. The test now writes its design file.
- **Both regression tests bite:** with the claim line turned back to the hull, main's test and
  the branch's `test_a_unit_laid_anew_is_judged_by_its_claim_not_the_last_builds_hull` both fail.
- **Router list:** 46 modules, 527 tests; 2 failures on the first run (item 5 and the stale
  hull test), 1 after the test fix.

### 4. `claude/router50-step3`

- **`docs/notes-50-bench.md`:** both kept.
- **`lanesearch._route_net`:** step 3 seeds the tree with what stands (`seeded`, `banned`,
  `no_end`, `_tap_standing`); the overlap branch keeps the order the goals were met in and
  reaches stuck goals before an earlier leg (`_unstick`). Both kept. `_unstick` is not run off
  a tree that stands, like the reroute rounds beside it: its legs would start anywhere on the
  standing tree, and step 3 starts a leg only where every driver's items pass.
- **`route._lane_job`:** main's `_fit_ladder` and `direct` word and step 3's `standing` word
  both kept.
- **Merged without conflict, read:** `_standing` calls `_grow_net` first (step 3), passes
  `planted` (step 6), and the judge it feeds has the overlap test.
- **Router list:** 532 tests, 1 failure (item 5), 1 expected failure.
- **Broken by the merge, found later by the whole suite, fixed in `82d0e34`:** three tests of
  `tests/test_patch_ends.py`, which is not in the router list. The overlap branch's
  `LaneTree.overlaps` counted step 3's `split_end` start (the splitter half that feeds a
  consumer's belt itself, kept in `under`) as a belt and a splitter on one tile, `_attach`
  refused it, and growth cut its splitter one belt earlier ("a splitter in place of ~iron/b3,
  1 belt" where the tests ask "b4, 0 belts"). `overlaps` now leaves out the states in `under`.

### 5. `claude/router50-step2c`

Kernel rebuilt after this merge: 0.5.4.

- **`docs/notes-50-bench.md`:** both kept. The file's sections are now in merge order: the
  tally, the bench, step 1, 1b, 1c, 2, shortfalls, review fixes, bench fixes, step 6, the twin
  leak, step 3, step 2.3b to 2.3e.
- **`compiled.ROUTER`:** `5.0-integ`, one value, its comment naming 5.0-review, 5.0-overlap,
  5.0-step2.3 and what step 3, step 6 and the overlap judge add.
- **`lanesearch.LaneJob`:** takes `standing` (step 3) and `puts`, `far_last` (step 2.3), in
  that order, in `with_goals` too.
- **`lanesearch._leg_clear`:** the overlap branch's test for a leg over its own splitter's
  half, with step 2.3's `Tap.pick` (the options' hands) in place of the old sink's.
- **`lanesearch._reroute`, `_leg_on`, `_unstick`:** the overlap branch moved the reroute leg
  into `_leg_on`; step 2.3 changed that leg in place (short hands first, then `_fill` for the
  machine's other hands, kept only where the machine gets no fewer). `_leg_on` now searches
  the short hands first, `_reroute` fills and compares as step 2.3 does, and `_unstick` fills
  each machine it reaches.
- **`lanesearch._join`:** main's `how_in` and step 2.3's `fill`, both kept, with step 2.3's
  condition.
- **`lanesearch._route_net`:** the first driver's rows take the put's prices and kept tiles
  (step 2.3); the seeded rows, `banned`, `no_end` (step 3) and `far=` on `_attach` all kept;
  `_fill` runs after each machine goal, then `_unstick`, then the reroute rounds.
- **`lanesearch._tap_standing` (step 3), changed to fit step 2.3:** `_tap_goal` answers a
  price now, and 0.0 where the cheapest hand fits, which the old `if not` read as "no". It
  tests for None. A machine with hand options takes a hand off what stands only where that
  one hand makes an option whole; otherwise the belt legs and `_fill` lay its hands.
- **`route._lanes_first`:** step 2.3's one pass (no `fit` rung), with step 6's refusal kept: a
  net the source declares straight tries no other shape.
- **`route._lane_job` and the fit ladder:** the options body, with main's `direct` word
  (review 9: a pair's member nets lay no link) and step 3's `standing` word and `job.grown`.
  `_fit_ladder` (review 4) is removed: step 2.3 gives every machine end its own option list
  and no count is stepped down, so the two say the same thing and the options win. The
  review's test is kept and asks the same of the options: a driver with room for one hand is
  laid short and says so, and the consumer still gets the three hands its flow asks
  (`test_route_review50.FitLadder`, flow set through `_NEED` in place of `_TAPS`).
- **Review fixes checked:** `tests/test_route_review50.py` and `tests/test_lane_reroute.py`
  pass (12 tests).
- **`tools/shortfall.py`:** one line for a row with no number of its own (step 2.3's test
  for "upstream", main's ", via").
- **Router list:** 47 modules, 553 tests; 2 failures on the first run (item 5 and the
  FitLadder test as written for `_TAPS`), 1 after.
- **Broken by the merge, found by the whole suite, fixed in `82d0e34`:**
  `test_bus.RoutedTest.test_capacity_beyond_the_bus` and
  `test_fragments.ExpandTest.test_committed_fkp_is_current`, in a whole-suite run only.
  `test_avail.SnapshotTest` left its availability snapshot installed. A build puts its
  caller's snapshot back now (twinleak), so no later build cleared it, and step 2.3's hand
  options read the force's hands from it. The test puts the snapshot back.

## Tests at the head (`82d0e34`)

**Router list:** 47 modules, 553 tests, 197 s: 1 failure, 2 expected failures.

| test | state | cause |
|---|---|---|
| `test_lanes_pairs.PatchPairTest.test_a_driver_of_one_net_joins_its_own_lane` | red | The overlap branch's, traced there and left: the patcher's `_settle_leaves` compares net names, takes the pair's belt (`ore_\|fuel`) for another net's and rejects the new branch. The patcher is kept only for lane pairs. |
| `test_hand_options...test_an_asm_row_gets_the_same_set` | expected failure | Step 2.3's: `AsmRow` lays its own feeder before the router runs, so no option list is asked. |
| `test_net_contract...test_the_router_searches_for_what_the_mode_asks` | expected failure | Step 6's: the search does not lay a balanced route for a `balance` net; only the judge reads the mode. |

**The other 175 test modules** (one process, 600 s budget, 430 to 615 s): 2229 tests, 48
failures and 1 error. Main `2feae90`, run the same way in a throwaway worktree: 44 failures
and 1 error.

- **43 are main's**, red there too: `test_examples_docs` 13 (11 examples whose quoted summary
  lines are 4.3.0's, and two layout rounds tests), `test_ports` 11 (elaboration baselines),
  `test_flow` 4, `test_learn` 4, `test_nauvis_terrain` 2, and one each in `test_cut_wires`,
  `test_design`, `test_drill_cells`, `test_hull`, `test_layout`, `test_link`, `test_plan`,
  `test_port_unpinned` (the error), `test_turned`. Not looked into here.
- **2 of main's are green here:** `test_balance.PieceTest.test_a_chain_through_a_balancer_balances`
  and `test_lanes_need_the_mixer`. They run right after `test_avail`; the snapshot it left is
  the likely cause on main (not traced further).
- **6 come with the branches**, each red on its branch alone:

| test | branch | what it shows |
|---|---|---|
| `test_flow.FlowTest.test_a_row_added_is_patched_into_the_routes_that_stand` | overlap | The test asks "54 of 55 carriers kept"; with template frames as ground the standing `iron` route has 69 carriers ("68 of 69 carriers kept"). The patch itself is laid. |
| `test_footprint.SourceRegionTest.test_net_line_avoid` | overlap | `gear` routed again off its avoid box fails: "TILE_SHARED (16, 30): 2 pieces", and its last route stands. Cause not traced. |
| `test_examples_docs` quoted summary, `bus4ribs` | overlap and step 2.3 | The docs quote the old entity counts. |
| `test_examples_docs` quoted summary, `belt-switch`, `plastic-cell`, `ribbon-bus` | step 2.3 | The same: the hands laid changed, the docs quote the old counts. |

## After the check (`6cf48ba`)

An independent check of `7462ddc` found no change of the five branches lost, and two defects.
Both are fixed, each with a test.

### 1. A grown net's report (step 3 with step 2.3)

- **What was wrong:** `_grow_net` built its "patched" line from `_grow_words` alone. The lane
  job's "short:" lines and "took the tiles kept for" were dropped, and each leg's inserters
  were counted before `lanesearch._fill` laid the machine's other hands.
- **Seen on:** `tests/test_hand_options.py` ONE with a second landfill assembler added to both
  nets, rate 0.4, `hand="inserter"`. The line said "3 belts, 2 inserters" where 11 hands were
  laid on the new assembler, and no "short: q/c0 puts on 3.77/s of 20.00/s". Routed whole, the
  same net prints the short line.
- **Fix (`3d433f6`, `2dec807`):** `_lane_job` keeps what it says past the counts in
  `job.notes`, and `_grow_net` appends them. A leg's inserter count is the new hands standing
  at its machine end (`tree.taps` / `tree.drops` on new tiles) where that is more than the
  leg's own. The leg's own hand at the other end is still counted ("16 belts, 2 inserters":
  a drop and a tap).
- **Test:** `test_hand_options.GrownTest`, two tests.

### 2. A net kept off a box on its own net line (overlap)

`test_footprint.SourceRegionTest.test_net_line_avoid`. Red on the overlap tip alone, green on
main `2feae90`, step 6 and step 2.3 (each run from `git archive`, Python legs).

- **Cause:** a leg is refused at its end when its path runs over itself (`_tiles_apart`). By
  then the states that path went through are closed, so no other start can use them. The
  search from every start at once then finds no leg although one start alone has one.
- **Here:** `gear` is routed again with `cable` standing (the surface keep-out lifts `cable`
  too, which is why that test passed). Its first leg is a straight belt down x=15. The legs
  to the two far ports start at a splitter cut into that belt. With template frames as
  ground, the cheapest way out of the pocket is through the row of assemblers at y=27. The
  two cheapest legs ran back over their own splitter's half and were dropped (`_leg_clear`).
  Of the five starts left, the west halves' legs looped over themselves and were refused,
  and the one clean leg, from the east half at (16, 33), went through states they had closed.
  The start at (16, 33) alone finds it (cost 92).
- **After "cannot reach":** the old tile-state engine answered "TILE_SHARED (16, 30)" and laid
  nothing, and the promoting pass found a route that was not kept.
- **Fix (`2dec807`, `6cf48ba`):** `_leg_py` and the kernel's `lane_astar` (0.5.5) say when
  they found no leg after refusing one (`sp.refused`; the kernel answers an empty path with
  goal -2). `_leg_clear` then asks each start alone and keeps the cheapest leg.
  `FK_NATIVE=check` compares the word too. A kernel older than 0.5.5 runs the legs in Python
  (`_LEG_NEEDS`).
- **Why the kernel says it:** asking each start alone whenever the search found none cost a
  whole search a start where there was none to find. Bench `sink_bound` went 0.3 -> 1.8 s
  of its 3 s, `corridor_bound` 0.9 -> 2.0 s. With the word, both are as before.
- **Tests:** `test_lane_overlap.EveryStartAlone` (5 tests; seed 395 for the kernel's word),
  and `test_net_line_avoid` is green: `gear` is routed at once, off the box.

### Also changed

- `test_flow.FlowTest.test_a_row_added_is_patched_into_the_routes_that_stand` asked "54 of 55
  carriers kept" of the iron route. With template frames as ground that route has 69 carriers.
  The test asks "68 of 69" now and is green.

### Tests at `6cf48ba`

- **Router list:** 45 modules, 534 tests, 170 s of an 840 s budget: 1 failure, 2 expected
  failures. The failure is `test_lanes_pairs...test_a_driver_of_one_net_joins_its_own_lane`,
  as before. The check counted 45 modules and 527 tests on this list at `7462ddc`; the 7
  more are the new tests. (The 47 modules and 553 tests written above for `82d0e34` were not
  counted again.)
- **`FK_NATIVE=check`** (200 s budget): `test_lane_overlap`, `test_lane_growth`,
  `test_hand_options`, `test_patch_ends`, `test_route_overlap`, `test_template_frames`,
  `test_net_contract`, `test_route.PatchTest` and `test_footprint.SourceRegionTest`, 96 tests
  in 86 s, green, 2 expected failures.
- **`FK_NATIVE=0`:** `test_lane_overlap` and `test_footprint.SourceRegionTest`, 15 tests, green.
- **Outside the list** (200 s budget): `test_footprint`, `test_avail`, `test_patch_ends` and
  the `test_flow` test above, 56 tests, green.
- **Not run again:** the other 175 modules. Of the 6 reds that came with the branches, the two
  above are green now; the four `test_examples_docs` quoted summaries stand.
- **Tally and bench against the `82d0e34` baselines:** 0 nets changed, 0 shortfalls changed,
  0 bench jobs changed. Tally 64.7 s, bench 5.2 s of 97 s.

## The tally: `route_engines --short` (`tools/baselines/route_engines-5.0-integ.*`)

**990 nets in 88 builds: 987 routed, 3 failed**, 60.6 s (the judge 28.2 s of it).

- **The 3 failed are tests that ask for a failure:** `test_route` PatchTest
  `test_a_patch_that_cannot_be_laid_routes_the_net_again` (`plates`), SmallTest
  `test_an_unreachable_net_fails_with_a_reason` (`plate`), and `test_route_units`
  `test_a_world_net_never_lifts_a_module_it_only_runs_beside` (`top`, made to fail). 4.3.0 and
  5d9bf03 have 984 of 987 with 3 failed; the six more builds come with step 3's new tests in
  `tests/test_route.py`.
- **Engines (routed):** lane search 347, direct 158, pairs lanes 27, steiner reverse 5,
  ribbon 4, steiner forward 1, seeded 1. 16 nets are offered to the lane search after the old
  engine ("k hands on a 1x1 chest", step 5).
- **Against the newest baseline in lineage, `5d9bf03`** (`--diff`): 34 nets changed, 27
  shortfalls changed.
  - 17 nets moved to the lane search: 10 from the tile-state tree (steiner reverse 10 -> 5,
    forward 6 -> 1), 3 from the fit rung (gone), and 4 of `red-chain` that were a twin's copy
    and are searched now.
  - The other 17 are step 3's PatchTest builds, added or renumbered.
  - Lane search 307 -> 328 as the first engine.
- **Against `5.0-step6`** (the newest file in `tools/baselines`, cut before the bench fixes):
  the same 34 nets; 302 shortfalls changed, which is the bench fix's judging of sinks without
  a rate and says nothing about this merge.

### Shortfalls

**66 of 88 builds at full rate. Root shortfalls: 40 design-bound, 93 router-bound; following
from them: 36 design, 145 router.** `5d9bf03`: 60 of 82; 40 and 92; 36 and 148.

- **Router-bound rows by what binds** (roots and what follows, 238; `5d9bf03` in brackets):
  upstream 75 (75), hand 32 (24), output backs up 41 (44), held by another input 29 (29),
  used up upstream 25 (26), nothing at capacity 21 (21), full of other items 13 (13), lane 1
  (7), splitter 1 (1).
- **What changed against `5d9bf03`:** all 27 are in two examples.
  - `plastic-cell`: `line/1..3/c` reach full rate, `plastic` 4.8 -> 7.5 of 8.
  - `red-chain`: six ore nets bound by a lane are bound by a hand now, most carrying more;
    `chain/cua/3/o` reaches full rate; `chain/cua/0/o` and `cua/1/o` go from full rate to 0 of
    1.63 and 0 of 1.88 (hand). The nets downstream carry more (for example `red_a` 1.42 ->
    1.59 of 2.83).
- **Target "router-bound at zero or each one named": not met.** 93 roots stand. They are named
  one by one in `route_engines-5.0-integ.txt`. Router-bound rows by source, roots and what
  follows together (238): the test builds 94, red-chain 31, compact-mall 24, belt-switch 22,
  gleba-iron 22, power-shed 21, beacon-cells 9, mall-loop 5, and 2 each in bus4ribs,
  gleba-flux, library-lines, plastic-cell and shape.

### Carriers per example against 4.3.0

The tally has no carrier count of its own. These are read from each net's report line
("N belts, N underground ends, N splitters, N inserters", "N hands", "N carriers") and
summed over the nets that have a count in both files. Passthroughs and twins have none
(211 and 200 nets), so most of a stacked example is outside the sum.

| example | nets compared | 4.3.0 | integ | |
|---|---|---|---|---|
| beacon-cells | 14 of 36 | 145 | 147 | more |
| belt-switch | 11 of 115 | 251 | 249 | fewer |
| beltless | 4 of 4 | 4 | 4 | same |
| blue6 | 15 of 29 | 124 | 122 | fewer |
| bus4 | 6 of 6 | 50 | 50 | same |
| bus4ribs | 11 of 17 | 112 | 109 | fewer |
| busbase | 34 of 34 | 550 | 539 | fewer |
| compact | 3 of 3 | 101 | 101 | same |
| compact-mall | 20 of 20 | 203 | 230 | more |
| early-mall | 30 of 30 | 165 | 151 | fewer |
| furnace-column | 4 of 32 | 66 | 66 | same |
| gears | 2 of 2 | 10 | 10 | same |
| gleba-flux | 24 of 43 | 141 | 141 | same |
| gleba-iron | 14 of 39 | 89 | 87 | fewer |
| layout | 8 of 8 | 53 | 50 | fewer |
| library-lines | 8 of 40 | 92 | 94 | more |
| mall | 8 of 8 | 137 | 115 | fewer |
| mall-loop | 13 of 20 | 61 | 61 | same |
| mate | 2 of 2 | 10 | 10 | same |
| plastic-cell | 10 of 24 | 89 | 88 | fewer |
| power-shed | 4 of 28 | 37 | 37 | same |
| red | 4 of 4 | 21 | 21 | same |
| red-chain | 36 of 118 | 460 | 471 | more |
| ribbon-bus | 12 of 60 | 71 | 69 | fewer |
| robot-feed | 1 of 1 | 1 | 1 | same |
| shape | 5 of 5 | 58 | 60 | more |
| shared-belt | 2 of 2 | 33 | 33 | same |
| sized | 4 of 4 | 21 | 21 | same |
| smelter-array | 3 of 3 | 112 | 112 | same |
| smelting | 3 of 3 | 36 | 36 | same |
| steam | 1 of 3 | 15 | 16 | more |
| territory | 4 of 4 | 15 | 15 | same |

**Total 3316 against 3333 over 320 nets.** Six examples have more: compact-mall (+27),
red-chain (+11), beacon-cells (+2), library-lines (+2), shape (+2), steam (+1). The other 26
are at or below 4.3.0. So the target "carriers per example at or below 4.3.0" is not met for
those six. Hands are counted, and step 2.3 lays the hands a flow asks, so part of "more" is
inserters 4.3.0 left out (not split out here).

## The bench: `route_bench --short` (`tools/baselines/route_bench-5.0-integ.*`)

**19 of 19 routed and connected, 14 of 19 at full rate, 5.2 s of a 97 s budget** (4.2 s on the
run before; `5d9bf03` 3.7 s). Every job is inside its own budget; the slowest is
`corridor_bound`, about 0.8 s of 5.

- **Shortfalls:** root 3 design-bound, 1 router-bound; following 16 design, 0 router
  (`5d9bf03`: 3 and 3).
- **The one router-bound root:** `alongside` `fe` 2.50 of 5.00, hand `~fe/i2`.
- **Against `5d9bf03`:** 9 jobs changed.
  - `crossing` reaches full rate (`cu` 2.5 -> 5 of 5), `alongside` `cu` reaches full rate.
  - Eight jobs' nets moved from the steiner hub or tree to the lane search (`fan_out`,
    `many_to_one`, `alongside`, `furnace_column`, `module_8ports`, `crossing`, `sink_bound`,
    `corridor_bound`).
  - Carriers: `green_cell` 59 -> 42 belts (template ground), `corridor_bound` 71b 4s 16i ->
    95b 2s 23i, `sink_bound` 3 -> 4 inserters, `fan_out` 2 underground ends -> 1 splitter,
    `many_to_one` 29b 2u -> 31b.
- **Against `5.0-step6`:** all 19 lines differ (two jobs are new since, and the rate columns
  changed with the bench fix); total 2.8 -> 5.2 s.

## The four targets, at this head

| target | state |
|---|---|
| every tally net routes and passes the judge | 987 of 990; the 3 are tests that ask for a failure |
| router-bound shortfalls at zero or each named | 93 roots in the tally, 1 in the bench; listed in the baseline, not each explained |
| carriers per example at or below 4.3.0 | 26 of 32 examples; six above |
| the bench inside its budgets | yes, 5.2 s of 97 s |
