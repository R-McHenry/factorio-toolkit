# Router 5.0, the finish: handover notes

One section per work item of `assessment-20261206\finish_design.json` (W0..W18), written by the
builder of that item when it is done: what was built, what was deleted, what is left undone and
why, Python-only moves, tests rewritten or deleted, the bench before and after, and what the test
stage should show. The build runs first and the test stage runs once at the end, so every figure
here that names the suite or the tally is an expectation, not a measurement, unless it says
"ran".

The design was written before any of it was built: where it and the code differ, the code and
these notes say what exists, and the design says where it ends up.

## W3

RouteCtx: the globals become one object. Two commits, `beecd68` and `d5ea492` (an earlier
builder of this item, cut off before the notes); this section was written after reading both
and checking them (the import check, the changed tests, the bench).

### What was built

- **`fkcore/ladder.py` (new).**
  - `Choice` and `Settings` are `handopts`' own, re-exported.
  - `Ladder`: `hands` (a `handopts.Settings`, default `far=Choice("last")`, as step 2.3 left
    it), and a `Choice` each for `lanes`, `branch`, `ground`, `width` (off), `tier` (off),
    `share`, plus `effort` (3). Only `hands` is read by the search; nothing climbs.
  - `RouteCtx` fields: `hands`, `pinned`, `hand_size`, `arms`, `taps`, `need`, `hand_rate`,
    `costs` (the tree search's prices), `lane_costs` (the lane search's copy, with `ride` and
    `hand`), `ug_tiers`, `m2m`, `soft`, `pipe`, `standing_pipes`, `ladders`.
  - `ladder_of(net)` resolves build < module (longest path that is a prefix) < net.
  - `key_part(unit)` is the non-default ladders that reach the unit, `()` at the defaults.
  - Derived contexts are copies, the caller's own untouched: `priced(**prices)`,
    `softened(soft)`, `without_taps(net)`, `sized(taps, need, hand_rate, arms)`,
    `with_ladder(ladder, scope)`.
- **`fkcore/route.py`.**
  - `route_ctx(cat, hand, pinned_hand, hand_size, ug, m2m, costs, ladders, pipe, standing)`
    builds the context from `route_layout`'s arguments; `route_layout` gained `ladders=`.
  - Every router function takes `ctx` keyword-only (62 functions across route, pairs, m2m,
    ribbons, steiner, fluid_route). `_Bounded(..., ctx=)` takes its soft ground from
    `ctx.soft`.
  - `price_part(*, ctx)`; `unit_parts` adds a `("ladders", ctx.key_part(u))` part only when it
    is not empty, so a key at the defaults is the key from before.
- **`fkcore/pairs.py`, `m2m.py`, `ribbons.py`, `steiner.py`, `fluid_route.py`** read the
  context they are handed. `m2m.route` takes its own net's inserter counts out with
  `ctx.without_taps(net)` in place of swapping a global.
- **`tools/route_engines.py`, `tools/hourglass.py`** are handed the context
  (`k["ctx"]`, `route.route_ctx(cat)`).

Names that differ from the design's list: the design's `RouteCtx` has `hands, pinned,
hand_size, arms, need, costs, ug_tiers, ladders`. The code also has `taps` and `hand_rate` (the
rest of the sizing), `lane_costs` (the second price dict), `m2m`, `soft`, and `pipe` /
`standing_pipes` (the fluid router's two globals, which the survey lists and the design's
replace-list leaves out). There is no `SETTINGS` field: step 2c's `SETTINGS` is
`ctx.ladder_of(net).hands`.

### What was deleted

- `route._HANDS`, `_PINNED`, `_HAND_SIZE`, `_ARMS`, `_TAPS`, `_NEED`, `_HAND`, `_M2M`,
  `SETTINGS`, `route.COSTS` (the imported name), `route._prices` (the `with` block that swapped
  prices) and `route._restore_sizing`.
- `ribbons._UG`; `steiner._SOFT` and `steiner.soft_ground`; `fluid_route._LAY` and `_STANDING`.
- `route_layout`'s save-and-restore prologue and `finally`.

No name of W1's bridge list goes in this item: the item moves settings, not engines.

### What is left, and why

- `steiner.COSTS` and `lanesearch.COSTS` still exist as the default price tables. Nothing
  writes them (a test holds that); a `RouteCtx` starts from a copy.
- `pairs._cost` prices a layout at `steiner.COSTS`, the defaults. Before this item a build under
  `route --cost` had written its prices into that dict, so `_cost` saw them. Its one caller is
  `tools/lane_measure.py`, which runs at the defaults, so nothing was changed.
- `avail._snapshot` (the availability the sizing hand and `arms.of()` are chosen from) is still
  a global of `avail`, read through `route._sizing_hand`. The survey's section 5 names it for
  the settings object; the design's replace-list does not. `flow.run` puts the caller's
  snapshot back (5.0 twinleak), which is what the tests hold.
- The environment switches (`FK_NEGOTIATE`, `FK_LANE_HUB`, `FK_LANE_LATER`, `FK_GROW`,
  `FK_NATIVE`) and `route.GROUP_BUDGET` / `GROUP_MAX` are untouched: they belong to the items
  that delete what they switch (W5, W8, W9, W10), and `FK_NATIVE` to W2.
- `route._NEG_LAST` (written, read by nobody) and `route._ENDS` (a cache keyed by the jobs
  dict) stand. W8 moves the negotiation to its own file and is the place for the first.
- `Ladder`'s choices other than `hands` are carried and keyed, and read by nothing (W13, W14).
  W15 gives them their words and files.

### Python-only moves

None. The kernel was not touched (`native\fkroute` unchanged, `lanesearch`'s expected version
unchanged). `compiled.ROUTER` is unchanged at `5.0-integ`: nothing the router lays changed.

### Tests

Changed to hand a context where they patched a global or called a function that now takes one:
`test_bob_inserters`, `test_build_speed_2126`, `test_carry`, `test_fluid_standing`,
`test_hand_options`, `test_hand_sizing`, `test_limits`, `test_m2m`, `test_native`,
`test_route_cost`, `test_route_ground`, `test_route_review50`, `test_route_taps`. None was
deleted and no golden number moved.

`tests/test_state_leaks.py` gained `RouteSettingsTest` (5 tests): the globals of the survey do
not exist; a build with every setting leaves both default price tables as they were and the
next bare build gets the same key and carriers; a build that raises in its prologue (the
survey's gap: settings were set before the `try`) leaves nothing; two contexts share nothing
and a derived one is a copy; `ladder_of` and `key_part`.

Ran, each under 60 s, all OK: `test_state_leaks` (11), `test_bob_inserters` (25),
`test_build_speed_2126` (5), `test_carry` (11), `test_fluid_standing` (6), `test_hand_options`
(22, 1 expected failure, as before), `test_hand_sizing` (14), `test_limits` (25), `test_m2m`
(23, 17 s), `test_native` (20, 41 s), `test_route_cost` (15), `test_route_ground` (2),
`test_route_review50` (8), `test_route_taps` (7).

### Bench

`python tools\route_bench.py --short`, at `d5ea492`: 19/19 routed and connected, 14/19 at full
rate, 4.9 s of a 97 s budget; root shortfalls 3 design-bound, 1 router-bound (alongside, hand
`~fe/i2` 2.50 of 5.00). `--diff` against `tools\baselines\route_bench-5.0-integ.json`
(`6cf48ba`): **0 jobs changed**, total 5.2 -> 4.9 s. The state before the item's two commits is
that baseline; no code changed between the bench run and this note.

### What the test stage should show

- The tally (`tools\route_engines.py --diff` against `route_engines-5.0-integ.json`): 0 nets
  changed. Not run here.
- `tests.test_compile_once` green, its keys unchanged (the default context adds no key part).
  Not run here: it is not a file this item changed.
- A grep for a module-level assignment to `_HANDS`, `_PINNED`, `_HAND_SIZE`, `_ARMS`, `_TAPS`,
  `_NEED`, `_HAND`, `_M2M`, `SETTINGS`, `_SOFT`, `_LAY`, `_STANDING` in `fkcore` finds none
  (ran: none). `_UG` matches only `adopt.py` and `codec.py`, which are unrelated maps of the
  blueprint codec's underground type words; `_HAND` in `buildstock.py` is an entity name.
- A test or tool outside the list above that still calls a router function without `ctx`
  would fail with a TypeError on the missing keyword. An AST pass over `fkcore`, `tools` and
  `tests` found no such call, apart from names it cannot tell apart (`route`, `__init__`).

## W4

One LaneJob builder; the zero-net fallback out (track A). `compiled.ROUTER` is `5.0-w4`.

**Built**

- `fkcore/lanejob.py` (new): `kind(job)` (plain, pair, paired, wide, pin), `flat(job)` (a pair
  that comes in on one belt as one NetJob), `links(cat, job, grid, ctx)` (a pair's
  machine-to-machine hands, moved from `pairs._direct`), `Delta(forced, far_last, leave)`,
  `Variant` and `Variants` (`.why` when none can be built), `build(cat, job, ctx, standing=None,
  hosts=(), delta=None, straight=False, grid=None, relax=True)` and `run(grid, variants, ctx,
  limit, hosts, accept)`. `build` lists the variants in tiers (a pair: both flips, the orders,
  the meets; a wide net or a pin: its lane ask, then one last tier with any lane, noted on the
  line); `run` searches a tier, takes the cheapest whole variant the judge (`accept`) takes, and
  goes to the next candidate or tier otherwise. The signature differs from the design's
  `build(job, ctx, standing, hosts, delta)`: it also takes `cat`, and `straight`, `grid` and
  `relax` as keywords.
- Pair, wide and pin machine ends are `Tap`s and `Put`s with hand options like a plain net's
  (step2c). They also get the `leave` reserve, the far-row retries (`FAR_TRIES`) and soft ground,
  which only plain nets had.
- `route._lane_job` is the one caller for every kind (`lanejob.build`, `lanejob.run`, the Delta
  retries); `route._lanes_asked` replaces `route._paired`; `route._lane_asks` sets
  `NetJob.wide/pin/rates` in place (no parts); `route._route_in` dispatches by `lanejob.kind`.
- `pairs.write(cat, job, v, res, ents)` is the pair judge and writer (`_lanes_hold`), handed to
  `run` as `accept`. `pairs.__all__` is `merge`, `joins`, `write`.
- A plain net the lane search cannot route fails with the lane search's reason: the old engine
  after a failed lane search is gone from `_lanes_first`.
- `tests/test_lanejob.py` (new, 25 tests).

**Deleted**

- route: `_widen`, `_paired`, `_link_job` (its body is in `_direct_rest`, the one caller left),
  `_route_one`'s one-lane retry for a wide net or a pin, the old-engine branch after a failed
  lane search in `_lanes_first`, the parts and lanes lines of `_lane_na`.
- pairs: `route`, `route_lanes`, `lane_job`, `_direct`, `_cost`, `_MEETS`.
- tools: `tools/lane_measure.py` (it wrapped `pairs.route_lanes`); the `pairs lanes` wrapper and
  the `fit` argument in `tools/route_engines.py`; the `pairs lanes` row of
  `tools/router_tests.py`'s ENGINE_AREA.

**Left undone, and why**

- The tally and the suite were not run here (the builder's rule). "0 nets changed outcome
  against 5.0-integ" is checked only on the bench (below) and on a side-by-side of d15d7ba and
  this tree over `tests/data/stacks/*.fk` and the pair sources of test_port_pairs, test_pair_leak
  and test_lanes_pairs: 16 lines each, no difference in failed nets, carrier counts or pair lines.
- `_lane_na` still sends drills and carry nets to the old engine, and a paired job it names to
  `_paired_old`; `_straight_belt` is still the last resort (W6).
- `_lane_later` and the both-engines compare through `_old_with_links` (W5).
- `standing` for pairs, wide nets and pins is accepted by `build` and passed on, but growth of
  those kinds is not wired (W9). `tests.test_lanes_pairs.PatchPairTest.
  test_a_driver_of_one_net_joins_its_own_lane` fails here and at d15d7ba alike (it is in that
  area).
- A machine that drives both nets of a pair is listed once per net with a fixed hand, not as a
  `Put`: `LaneJob.puts` is keyed by machine, so one machine with two ids needs the driver groups
  changed in lanesearch, which this item does not touch (W6's ground).
- Pair links are still a pass before the search (`lanejob.links`), since `_direct_links` in the
  search works per id.
- The any-lane tier of a wide net or a pin is in the builder and offered only in the widest box
  (`relax`); it is what `_route_one`'s retry did, moved, and the ladder item (W13) owns the box
  order.
- `NetJob.lanes` is still a field (W16). `docs/DESIGN-LANE-ROUTER.md` and the older notes name
  the deleted functions as history and are unchanged.

**Python-only moves**

- `lanesearch._offers`: a driver in `job.hands_of` is offered every hand at once even with a
  `Put` (`... and drv[1] not in job.hands_of`). `_asked` keeps a pair's, wide net's or pin's
  driver in `hands_of` where its flow fits the long hand, as the pairs job did; without it the
  bench's `pair_lanes` went from 24 to 30 belts. It is in the Python legs only; the kernel and
  its version are unchanged.
- Everything in `lanejob.py` (variants, tiers, the judge loop) is Python, as `pairs.route_lanes`
  and `_lane_job` were.

**Tests rewritten or deleted**

- `tests/test_route_review50.py`: the two calls of `route._paired` go through `route._route_in`
  (the function is gone; the review's point, promoted and soft ground reaching a pair, is still
  what they check).
- `tests/test_lane_goal.py`, `tests/test_pair_leak.py`: docstrings name `lanejob` instead of the
  deleted functions; no assertion changed.
- No golden number changed.

**Bench** (`python tools\route_bench.py --short`)

- Before (the 5.0-integ baseline, as W3 left it): 19/19 routed and connected, 14/19 at full
  rate, 5.2 s.
- After: 19/19, 14/19 at full rate, 3.0 s. `--diff` against
  `tools/baselines/route_bench-5.0-integ.json`: 2 jobs changed, both only the engine label
  (`ore_|fuel: pairs lanes -> lane search` in `pair_lanes` and `smelter_cell`); carriers the
  same.

**What the test stage should show**

- The tally (`tools\route_engines.py`) without the rows `pairs lanes` and `lane search (fit)`;
  the nets that were on them under `lane search`; 0 nets with a changed outcome against
  5.0-integ.
- `test_lanejob`, `test_pair_ports`, `test_lane_trace`, `test_route_review50`, `test_lane_goal`,
  `test_pair_leak` green; `test_lanes_pairs` 29 of 30, the one failure the PatchPairTest named
  above.
- beacon-cells: `green/0/cu|green/0/fe` is a paired job; `lanejob.build` gives its two `Tap`s 4
  and 3 hand options (read here from the job, not from a full build of the example).
- A failed plain net's line carries the lane search's reason; a test that pinned the old
  engine's text for such a net would need its text changed, and none was found by name here.
