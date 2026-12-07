# 5.0 step 0: the engine tally and the router bench

Two tools for PLAN-ROUTER (`assessment-20261206\PLAN-ROUTER.md`) step 0. Run them before and after
each step, and diff the results against the baselines checked in under `tools/baselines/`. Both
run from a clean checkout with no setup, use the stdlib only, and leave `fkcore` unedited.

## The engine tally: `tools/route_engines.py`

    python tools/route_engines.py                      # the default set, about 45 s
    python tools/route_engines.py --json after.json
    python tools/route_engines.py --diff tools/baselines/route_engines-4.3.0.json after.json
    python tools/route_engines.py example:shared-belt tests.test_stacks some.fk --nets

The tool wraps the router's engine entry points from outside: `_tree_job`, `_hub_search`,
`_lane_hub`, `_direct_plan`, `_straight`, `pairs.route_lanes`, `m2m.route`, `ribbons.route`,
`_route_seeded` and `_patch_net`. It then builds the sources. A source is `examples`,
`example:NAME`, a test module, or a `.fk` file. With no source given it builds every example, the
four test modules section 1 counted, and `tests/data/line11.fk`.

**What it prints:**
- Per engine, three counts of nets, each failure and not-applicable count with its reasons:
  - nets routed;
  - nets the engine searched and failed on;
  - nets that were not the engine's shape.
- Then the nets by the engine that finally laid them. A net counts once per build.
- `direct+X` means direct hands laid part of the net and engine X laid the rest.
- A net laid with no search is labelled by its source: a twin unit, a pass-through, the compile
  store, or a held net file.

`--nets` adds one line per net. `--diff` lists the nets whose engine or outcome changed, and how
the counts moved. Two runs on the same tree diff to 0 nets changed.

How it relates to the counts in section 1: `tally2.py` counted calls. This tool counts nets, once
per build, and only inside `route_layout`. So its numbers are lower where one net was tried more
than once.

**Baseline, main 4.3.0 (`cf7bdb6`):** 987 nets in 82 builds, 984 routed. The 3 failed nets are made
to fail on purpose by their tests.

| laid by (final) | nets |
|---|---|
| no search: a twin unit | 228 |
| pass-through | 227 |
| steiner forward | 187 |
| direct | 139 |
| straight | 62 |
| steiner reverse | 42 |
| steiner hub | 28 |
| pairs lanes | 25 |
| direct + steiner hub | 18 |
| lane hub | 9 (+1 as direct + lane hub) |
| other | 22 |

The lane hub routed 10 nets, failed 8 ("cannot reach the net", "has no way out") and did not apply
to 47 ("fewer than 2 drivers"). Step 1 should move the steiner rows and the lane hub's 47
not-applicable nets onto the lane search.

## The bench: `tools/route_bench.py`

    python tools/route_bench.py                         # 12 jobs, about 3 s, budget 62 s
    python tools/route_bench.py --list
    python tools/route_bench.py --json after.json
    python tools/route_bench.py --diff tools/baselines/route_bench-4.3.0.json after.json
    python tools/route_bench.py green_cell pair_lanes

The bench is twelve checked-in jobs in `JOBS`, each a small `.fk` the size a sealed unit should be,
each with its budget in seconds. Most get 3 s; the sealed module and the two cells get 5 s. The
budget is enforced as the job's timeout. The jobs run in one worker process, whose start (imports
and the catalog, 20 s allowed) is outside every job's budget. A job still running at its budget
is killed and reported `TIMEOUT`, and the next job gets a fresh worker. The whole bench's budget
is 62 s, and the tool exits with 3 when the bench goes over it.

The shapes covered:
- one-to-one;
- fan-out 1->3;
- many-to-one 3->1;
- a lane pair;
- a machine fed by inserter from a belt;
- a chest source and sink with a machine between;
- drills into furnaces;
- direct hands;
- a sealed module with ports;
- two nets side by side;
- a smelter cell (drills, a pair, 8 furnaces);
- a green-circuit cell.

**What it prints per job:**
- routed or not, and the seconds;
- the route carriers (belts, underground ends, splitters, inserters);
- the engine of each net;
- the two verdicts:
  - `connect` (fkcore.connect: every net connected, no leak);
  - `throughput` (fkcore.routed's flow solver: every consumer gets what the design asks, within
    1%, and there is no `too-thin` or `WRONG-LANE` check).

**Baseline, main 4.3.0 (`cf7bdb6`):** 12 of 12 routed and connected, 9 of 12 at full rate, 2.2 s.
The three short of full rate:
- `alongside`: too-thin. Each chest puts 5/s on and the router lays one inserter at each end.
- `smelter_cell`: ore 2.0 of 2.5/s, as EXAMPLES.md says for shared-belt ("2 of 8 starved").
- `green_cell`: cable 2.4 of 6.0/s, and too-thin.

Every belt job is laid by the tile-state engines today (steiner hub, forward, reverse) or by pairs
lanes. None is laid by the lane hub.

The jobs run 10 to 300 times under budget today, so a `TIMEOUT` means something regressed. Once
step 1 puts every net on the lane search, set the budgets from what it takes.

Not in the bench yet, from the step-0 list in the plan:
- the grove copy;
- `tools/hourglass.py`'s cases;
- the T6 flower;
- a retired run's base.

`tests/data/mall-shared.fk` stops at elaborate ("no netlist") when built as a file on its own, so
the tally leaves it out. `route_engines.py` takes any of these as a `.fk` source once they build
on paper.

**Mid-sized jobs (after 81023e0).** Five jobs follow the first twelve. Each is still one sealed
unit's worth, with 172 to 285 route carriers:
- `row12`: 12 assemblers, two inputs and an output; 5 s budget.
- `furnace_column`: a stack of 14 furnace cells fed by drills; 5 s.
- `mall_cell`: early-mall's 30 nets; 6 s.
- `module_8ports`: a sealed module with eight ports; 3 s.
- `crossing`: three nets crossing; 8 s.

The bench's budget is now 89 s. The first twelve are unchanged, so `route_bench-4.3.0.json` still
diffs; the new jobs show as `+`. Baseline `tools/baselines/route_bench-81023e0.json`: 17 of 17
routed and connected, 10 of 17 at full rate, 8.1 s in all. The new jobs take 0.2 to 2.5 s, which is
3 to 15 times under their budgets. `crossing` is the slowest at 2.5 s, laid by the steiner hub.
Every throughput gap is a real finding:
- `furnace_column`: its far cells starve, as EXAMPLES.md says.
- `mall_cell`: `cro` gets nothing.
- `module_8ports`: cable 2 of 3/s.
- `crossing`: too-thin.

At this size today's router takes seconds, not a minute. A step that makes the search a few times
slower shows in the seconds column; one that makes it 5 to 15 times slower on the mid jobs hits
`TIMEOUT`.

## 5.0 step 1: every plain belt net is one lane job (branch `claude/router50-step1`)

PLAN-ROUTER step 1, measured with the two tools above. New files beside the baselines:
`tools/baselines/route_engines-5.0-step1.{json,txt}` and `route_bench-5.0-step1.{json,txt}`.

**What changed in the router:**
- `route._lane_job` (was `_lane_hub`) takes every plain belt net: one driver or many, one
  consumer or many. `_lanes_first` puts it in front of the tile-state tree (`_tree_job`, the
  forward and reverse modes) and the hub (`_hub_search`). The old engine runs only where the lane
  search finds no route, and after it the lane job again with fewer hands (`fit`, lay what fits).
- A net with k > 1 hands on one machine goes to the old engine first (`_lane_later`). The lane
  search has no hand count in its state (a belt wrapping a 1x1 chest for three taps) and no
  tunnel into its own tree (bench `green_cell`'s cu: the second hand drops onto an underground
  whose exit takes the first hand's drop). Both belong to step 2, the inserter as a move.
- `straight` is a property of the lane job (`LaneJob.straight`), honoured by the Python leg and
  the kernel (`lane_astar(..., straight=True)`, fkroute 0.5.3):
  - no state turns, and no stub or splitter;
  - a belt end is met only heading the way it leaves;
  - a tunnel spans exactly the tiles it passes under;
  - a machine hands onto the one belt wherever it passes.
  `_straight` is gone. A stack cell's net is searched straight first, then as any other net.
- `_prejoined` is gone. A pair that comes in paired is one lane job from a start holding both
  lanes, with every belt end wanting both (`_paired`).
- Plain-net lane jobs lay no stub (`LaneJob.no_stub`). The search had taken a stub as a cheap
  double turn: two belts against two turns. The rebuild's `_serving_only` then took the stub up
  as serving no end, so the net counted as patched. Seen in test_net_contract's game: 4 nets.

**The lane search's own failures, and their causes:**
- The 8 searched-and-failed nets in the 4.3.0 tally were the 7 Gleba loop-cell nets and the
  early mall's `mall_out`.
- Gleba `nm/s`, `ns/s` and `c1/s`: a machine that both drives and taps the net could only attach
  upstream of its own tap. In a 3-tile cell the tap stood on the first tile, so nothing was
  upstream. The stem now leaves out the attaching driver's own taps (`_own_taps`).
- Gleba `bf/s`, `pj/s` and `py/s` (and `nb/s`, also tried by pairs lanes): the same, and on top
  of it 2 hands in and 2 out in a 3-tile column. `_lane_hub` had no ladder for the count. It
  now steps the consumers' hands down first, then the drivers' (`fit`).
- `mall_out`, cause 1: `_tree_entries` cached its per-lane trial by state and lane, not by the
  side the feed comes from. A safe entry from the west vouched for a lossy one from the east,
  whose items a side-load onto an underground entrance downstream then dropped.
- `mall_out`, cause 2: with the caches fixed, the "simple tree" shortcut still skipped the trial
  upstream of a lossy side-load. Those states are now tried (`lossy`).
- `mall_out`, cause 3 (seen once the net routed): a drop leg could loop back over its own hand's
  tile, laying a belt and an inserter on one tile (`~mall_out/i5` on `~mall_out/b87`). Such a
  start is now refused (`_leg_clear`).
- Found once straight and paired nets moved onto the search: `sink_at` held one goal per
  state, so a second tap on the same belt tile overwrote the first. Two furnaces tapping one
  tile (library-lines' smelter pairs) and a chest tapped from a belt end's own tile (Gleba
  `sk/s`) each lost a goal. Goals met on a state that already meets one now go in
  `LaneTree.also`, and a leg tries taps before belt ends.

**Tally** (default set, 987 nets in 82 builds; 984 routed, 3 failed in both, the same 3 that
fail on purpose):

| laid by (final) | 4.3.0 (cf7bdb6) | step 1 |
|---|---|---|
| lane search (+ direct hands before it, + fit) | 10 | 330 (307 + 20 + 3) |
| steiner forward | 187 | 6 |
| steiner reverse | 42 (+1 after direct) | 10 |
| steiner hub | 28 (+18 after direct) | 0 |
| straight | 62 | 0 |
| pairs lanes | 25 | 27 |
| direct | 139 | 139 |
| no search: twin unit, pass-through, store, held | 467 | 467 |

- The 16 nets still laid by the tile-state tree are all `later: k hands on a machine (step 2)`.
- So are the 3 laid by the lane search's fit ladder.
- The lane search was not applicable (`_lane_na`: drills, `job.lanes`, carry prices) to no net
  of the default set.

**Bench:**
- 12/12 routed and connected and 9/12 at full rate, as in 4.3.0. Every job's carriers are equal
  to the baseline.
- 8 jobs now laid by the lane search: one_to_one, pair_lanes' plates, machine_from_belt,
  machine_to_chest, drills, sealed_module, smelter_cell's plates, green_cell's fe, gc and w.
- 2.3 s in Python against 2.2 s.

**The examples (paper builds):**
- All 34 exit 0, every net connected, 0 SPILL, in both.
- Entities per example (main to step 1): blue6 228 -> 226, busbase 1737 -> 1733, compact-mall
  247 -> 287, early-mall 234 -> 211, gleba-iron 188 -> 186, layout 91 -> 85, library-lines
  220 -> 221, mall 178 -> 162, red-chain 1038 -> 1048, shape 72 -> 73, steam 43 -> 45. In all,
  +1 entity.
- compact-mall is the one to look at:
  - `cu` 51 -> 41 carriers;
  - `fe` 85 -> 92;
  - `products` 49 -> 90. It was the lane search's already. It grows because the nets laid
    before it take other ways now: an order effect. Step 4's negotiation is where that belongs.

**Seconds:**
- Tally 41-49 s against 42 s.
- Bench as above. No job got slower by more than 0.1 s, so there is nothing to split.

**Native kernel:**
- Each tree runs its own kernel, `<tree>\fkroute.pyd`, built by `python tools/native_build.py`.
  Python finds it before any installed fkroute. The main checkout had 0.5.2 and runs native.
- A new worktree has no `fkroute.pyd` until that script runs. It then finds the pip install,
  which is 0.2.0, older than the 0.4 that `steiner._NATIVE_NEEDS` asks for, and runs in Python
  with `FK_NATIVE=check` checking nothing. (Correction: this note first said every run here,
  main's included, was Python. That held only for this branch's new worktree.)
- With 0.5.3 every router test module runs with `FK_NATIVE=check` and no difference.
  Exceptions: `test_route_cost`'s two tests that are red on main.
- The bench runs in 1.1 s with it.
- A Python with an older kernel still runs straight legs: `lane_astar` raises `TypeError` on the
  `straight` argument, and `_leg` falls back to Python.

**Tests changed to the new model:**
- `test_route.SmallTest.test_a_split_and_a_merge`: 2 -> 1 is a side-load now, not a merge
  splitter.
- `test_route_guard.FeedGuardTest.test_a_merge_spare_output_beside_a_foreign_belt`: the same
  change. The soundness checks stay.

## 5.0 step 1b: prices, tap hands, and three findings (branch `claude/router50-step1b`)

All runs are on the tree's own kernel (fkroute 0.5.3, `tools/native_build.py`). New baselines:
`tools/baselines/route_engines-5.0-step1b.*` and `route_bench-5.0-step1b.*`.

**`route --cost`: the keys and where each is read.**

| key | tile-state search (steiner) | lane search (Python leg / `lane.rs`) |
|---|---|---|
| belt | step; tree cost | step, stub, leave, drop onto a new belt; tree cost; kernel `costs[0]` |
| turn | step | step; kernel `costs[1]` |
| ug, max_ug | jump; tree cost | jump; tree cost; kernel `costs[2]`, `costs[4]` |
| ug_open | jumps over open ground | `_leg_py`; the kernel reads it from the `NativeGrid` |
| split | the split start's price | `_tree_starts`' split start (Python, before the leg) |
| tap, long_tap | the tap goal's price in the A*; tree cost | tree cost; a drop start's price (`hand` = tap, `long_tap`) |
| carry, chest, carry_* | carry moves | none: a net with carry prices on is not a lane job (step 2) |

- **The bug.** The heuristic's price of a tile (`_Spec.hscale`) was the belt's. Steiner's
  heuristic is plain distance. At `belt=2` a yellow tunnel costs 1.2 a tile (6 over 5), so the
  lane search's heuristic overestimated and the A* went greedy. On redgreen it laid iron as 24
  belts and 34 underground ends, where the tile tree laid 53 and 2.
- **The fix.** `hscale` is now `min(belt, ug / max_ug)`, or the ride price where a host can be
  ridden. At the default prices that is 1.0, as before, so no default route changes; the
  tally shows 0 nets changed.
- **Also fixed.** `route --cost tap=X` now prices the lane search's driver hand (`hand`), which
  had kept the default 2.0.
- **Left.** The lane leg does not add the tap price at a tap goal; the job's tree cost counts it.
  Steiner adds it in the A*, where it matters for long against short hands.

**`test_redgreen_dear_belts` is still red: [403, 323], against a bar of 322.4.**
- At `belt=2` every net now lays what the tile tree laid, net by net, except `gear`: 98
  carriers against 78.
- On gear's identical job (prices, ground, earlier nets) the lane tree costs 212 and the tile
  tree 156. The lane tree reaches the first of the two top ports by one branch, then branches
  again from near the root for the second, a parallel belt along row 29. The tile tree's
  reroute rounds serve both from one branch.
- The bar is relative to the default run, which the lane search now lays at 403 against 445 on
  4.3, so it also rose by 10%.
- Rip-up and reroute is listed in DESIGN-LANE-ROUTER section 7 as not yet in the search.
- Tried and dropped: trying each of the first 4 goals as the first leg's target and keeping the
  cheapest tree. It took redgreen to [377, 289], but it broke three tests:
  - `test_the_compact_mall_packs_its_rows` (223 carriers against a cap of 200);
  - the m2m hourglass waist (a splitter);
  - LabKxm's golden file.
  Each net's cheapest tree made the nets after it dearer.

**A bug found on the way.** A leg could meet a tap by picking from its own drop start's hand
tile, which is not laid until the leg is. The tap then counted as met with no inserter laid:
bench `mall_cell`'s `cue` failed the judge ("does not connect 1 driver->consumer pairs"). Such a
start is now refused (`_leg_clear`), and `_attach` refuses a tap whose hands no longer fit.

**compact-mall: products 49 -> 103 carriers, fe 85 -> 108 (cu 51 -> 44).** The cause, net by net
(the tiles each net stands on, 4.3 against now):
1. `cu` (routed first) now runs along row y=7 from x=16 to 42. That is 25 tiles of `fe`'s old hub
   trunk. On identical ground, the lane route for `cu` is cheaper than the hub's (41 against 53).
2. `fe`, pushed off row 7, takes row 6 (x=3..23, and 3 more tiles): 28 tiles `products` used.
   On that same ground the lane route for `fe` is dearer than the hub's (120 against 106): a
   21-tap tree, where the hub's trunk-and-taps shape does better.
3. `products`, pushed off row 6, goes round by row 14 (`fe`'s old tiles) and more. On that ground
   the old hub cannot route `products` at all.

Order alone does not undo it. With `route --first fe,products`, cu + fe + products come to 228
entities; with `products,fe` first, 229. Now it is 259, and 185 before step 1. What would fix
it: `fe`'s own search quality (the reroute rounds above), and then negotiation (step 4) or
shared corridors.

**Bench `mall_cell`: short `cro 0.00/2.50` before, `gio 0.47/7.25` now.** The label is the worst
row.
- `cro` (circuits out of `cr`) had a consumer asking 2.5/s and got nothing. Now nothing asks for
  `cro`: the machines downstream run on what the new routes bring.
- `gio` (gears out of `gi`) was short in both: 0.50 then 0.47 of 7.25.
- By the judge the new route is better:
  - 6 short rows against 9;
  - the mall's products into chests 1.99/s against 1.25/s (8 products flowing against 7);
  - 151 carriers against 172.
- What it lost: underground belts, splitters and fast undergrounds now get nothing (they had
  0.02-0.05/s).

**Runs:**
- Every router test module passes on the kernel except `test_redgreen_dear_belts`:
  `test_route*`, `test_lane*`, `test_m2m`, `test_pair*`, `test_ribbons`, `test_stacks`,
  `test_smelter_array`, `test_net_contract`, `test_native` and `test_compile_once`.
- An `FK_NATIVE=check` sample (`test_route`, `test_lane_state`, `test_lanes_pairs`,
  `test_stacks`, `test_route_cost`, `test_route_taps`, `test_m2m`: 126 tests) found no
  difference.
- Tally: 984/987 routed, 0 nets changed against step 1.
- Bench: 17/17 routed and connected, 10/17 at full rate, 3.4 s (8.1 s at 81023e0).

## 5.0 step 1c: reroute rounds in the lane search (branch `claude/router50-step1c`)

All runs on the tree's own kernel (fkroute 0.5.3). New baselines:
`tools/baselines/route_engines-5.0-step1c.*` and `route_bench-5.0-step1c.*`.

**What was built.** Steiner's rip-up and re-route (`_grow_py`'s improve loop with `_detach`),
done in the lane search itself.
- **Consumer branches** (`_detach`, `_reroute`): after a net's consumer legs, each goal's own
  branch is taken up. It goes back to its split point, the nearest other goal or a root, and a
  splitter left with one output becomes the belts it stood in place of. It is then searched
  again by the same leg from what is left, and the new tree is kept where `LaneTree.cost` falls.
  Rounds run until one changes nothing, at most `LaneJob.rounds` (`route` sets
  `steiner.IMPROVE`, 8). This runs before other drivers attach: a branch moved after a driver
  joined could leave that driver upstream of fewer goals.
- **Driver joins** (`_join`, the driver step factored out; `_detach_driver`, `_reroute_drivers`):
  each later driver's join (its belts and its hand, recorded in `LaneTree.joined`) is taken up
  and attached again the same way.
- Off for pairs, wide nets with rates, and nets riding hosts.
- The leg search is unchanged, so `lane.rs` is too.

**redgreen:**
- `gear` at `belt=2` lays 74 carriers, against 98 at step 1b and 78 on the tile tree.
- `test_redgreen_dear_belts` passes by the code: [403, 299] against a bar of 322.4.

**compact-mall, cu + fe + products, route carriers:**

| | 4.3 (before step 1) | step 1b (fe8fed4) | step 1c |
|---|---|---|---|
| cu | 51 | 41 | 41 |
| fe | 85 | 93 | 92 |
| products | 49 | 90 | 80 |
| sum | 185 | 224 | 213 |

(Step 1 alone was 259. This note's step-1b section compared against that figure.)

- On identical ground the lane search now beats the old engine on all three nets: cu 44 against
  53, fe 100 against 109, products 83 against 136.
- What is left is the three nets' interaction. `cu`, routed first, takes row 7, which was `fe`'s
  trunk. With `cu` forced onto the old hub route, the three come to 206 (cu 52, fe 78,
  products 76).
- **Trunk and taps.** On that ground `fe` comes out of the rounds as a trunk with one splitter
  and its 21 taps: 53 belts and 2 underground ends, 78 carriers against the hub's 85. So the
  shape falls out where its row is free. With row 7 taken it is 3 branches, still cheaper by
  the search's prices than the hub on that ground.
- No move or price is missing for this one. Getting back to 185 needs nets that do not take
  each other's corridors: negotiation (step 4).

**Tests:**
- Every router test module passes on the kernel: `test_route*`, `test_lane*`, `test_m2m`,
  `test_pair*`, `test_ribbons`, `test_stacks`, `test_smelter_array`, `test_net_contract`,
  `test_native`, `test_compile_once`.
- That includes `test_the_compact_mall_packs_its_rows`, the m2m hourglass, LabKxm's golden file
  and `test_redgreen_dear_belts`.
- `FK_NATIVE=check` sample (126 tests): no Python/Rust difference. `test_redgreen_dear_belts`
  fails in that mode only. Checking every leg twice makes `cable`'s group retry take 5.9 s
  against `GROUP_BUDGET` (3 s), so it gives up. With a 30 s budget it routes; in a normal run the
  retry takes 0.3 s.

**Tally:** 984/987 routed, 0 nets changed against step 1b. The rounds change routes, not
engines.

**Bench** against step 1b, run back to back on one quiet machine:
- carriers equal in all 17 jobs; 17/17 routed and connected; 10/17 at full rate;
- 2.7 s -> 3.0 s; no job slowed by double;
- largest row12 0.117 -> 0.185 s (1.6x), then smelter_cell 0.097 -> 0.116 and green_cell
  0.074 -> 0.091;
- the rounds themselves took under 0.1 s in each mid-sized job.
A first run under another session's load read 3.4 -> 8.6 s; it was not repeatable.

**Examples, entities:** all 34 connected with 0 SPILL, as in step 1b. Only compact-mall changed:
287 -> 276. In all 8538 -> 8527.

## 5.0 step 2: holds and the inserter move (branch `claude/router50-step2`, partial)

All runs on the tree's own kernel (fkroute 0.5.3). New baselines:
`tools/baselines/route_engines-5.0-step2.*` and `route_bench-5.0-step2.*`. The design is
DESIGN-LANE-ROUTER section 7.

**Done: 2.1 (the design note) and 2.2 (machine to machine by the search), `e1ec3c2`.**
- `lanesearch.hand_moves` is the one inserter move. Its order: short hands straight, a short
  hand with the force's vectors, then long hands. `hand_link` lays k of them, and `hand_plan`
  turns one into an entity.
- `_direct_links` gives every driver/consumer machine pair of a lane job a link: the cheapest
  leg there is (only its hands). The tree is then searched for the ends the links leave apart.
  A link between two ends the tree joins anyway is not laid. A pair another net's hand already
  joins (`job.shared`) counts as linked.
- `LaneTree.links`, `ridden` and `linked` hold them. `met()` counts a linked consumer.
- A straight net gets links too, since a link lays no belt. Without them, 4 stack-cell nets fell
  to the fit ladder.
- `_direct_plan`, `_direct_pair`, `_direct_link` and `_direct` are gone. The old engines (the
  fallback, and drills until 2.4) get the same links through `_direct_rest`
  (`_old_with_links`). `pairs._direct` and the patcher use `_hand_link`.
- Tally: 0 nets changed against step 1c. The `direct` label now counts the lane search's
  links (the tool reads them from the route text). Bench: 0 jobs changed, 2.5 s.
- Router test modules in one process: 331 tests, OK (4 expected failures), 188 s.
- **`_direct_claims` stays.** Off, 14 nets lose their hands to belts that earlier nets laid
  first (direct 139 -> 125, all in the compact and early mall tests). It is a cross-net order
  question, steps 3 and 4. It now places its hands with `hand_link`.

**Tried, not green: 2.3 (counts from flow), branch `claude/router50-step2-wip3` (`d2ebce6`;
reverted on the step-2 branch by `51fb219`).**
- What it does:
  - `Tap.flow` and `rates` count a machine's hands where they are laid, until they carry its
    flow; a long hand counts at its own rate. There is no cap.
  - `LaneJob.flows` and `put` expand a source into as many drops as its flow takes. An extra
    drop that does not fit is a shortfall, not a failure.
  - `Tap.want` is a ladder per goal, in the search.
  - `_more_hands` reaches a short machine again from the tree.
  - A machine's own drops fill one lane, then the other (`src_loads`, `_full_lanes`).
    CircuitRowTest at hand 2: 3.0 circuits/s, where the yellow lane bound it at 2.5.
  - `_lane_later` and the whole-job fit ladder are gone.
  - The tally moves all 16 old-engine nets and the 3 fit nets onto the lane search.
- Open on that branch:
  - Bench `green_cell`: `gc` is boxed in once `cu` and `w` take their new lane routes. It
    fails in both engines, so it is a ground or order effect.
  - Example `shape` m/fe fails.
  - Bench `many_to_one`: its third hand into the 1x1 chest comes by a splitter branch,
    which is too thin. The old hub wrapped the belt round the chest. The lane state has no
    hand count, which is `_lane_later`'s first reason, and it still holds.
- A mall's links: the flow of one fast hand made a long hand a third of a link. So mall
  machines keep no flow, and the search lays one hand of whatever kind.
- **A trap found there, fixed on that branch.** `_tree_entries` runs one trial propagation per
  stem state, side and lane wherever a side-load onto an underground end makes the stem lossy.
  On spm10's `mall_out` (20 drivers into one chest) that came to 29k trials and 38 s.
  `LaneTree.lost_lanes` gives the same bits in one pass, except at a curve (a second feed
  changes it). It was checked against the trials with no difference: 5 s. Step 1c's route for
  the same net took 0.2 s, since it had no such side-load.

**Not started:** 2.4 (drills as holds, the carry hop), 2.5 (`lane.rs`) and 2.6 (retiring
`TapSink`, `DropSink`, `LeftTap`).

## Shortfalls: design-bound or router-bound (bea9cf7)

`--short` on both tools (`tools/shortfall.py`; also in their JSON, and `--diff` lists the rows whose
verdict changed). It looks at every net the judge reports short (as routed, 1% slack) or too-thin,
and every port a too-thin check names. Each gets three upper bounds:
- **source:** the drivers at nominal, or what V1's rate model delivers with no carriers, whichever
  is lower;
- **sink:** the free tiles a hand could reach the short consumer from (or the drivers from) times
  the fast or long hand, plus the design's own hands into it;
- **corridor:** tile-disjoint belt paths between the drivers' and the short consumers' reach in the
  router's box, times one belt of the net's tier.

The row is **design-bound** when a bound is under the ask, when the connector at capacity is one
the design laid, or when a port is asked past its width. Otherwise it is **router-bound**, named by
the router's connector at capacity on the way in and its position. Where nothing on the way in is
at capacity, it is the nearest connector running full of other items, or else "nothing at
capacity".

| | full rate | design-bound | router-bound | time |
|---|---|---|---|---|
| bench, 17 jobs | 10/17 | 20 (19 source, 1 designed hand) | 3 (all hand) | 2.7 s bench, judge in the worker |
| tally, 82 builds | 47/82 | 115 (77 source, 38 port) | 21 | 54 s (judge 28 s of it) |

- **The sink and corridor bounds never decided a row.** They are optimistic on purpose: a tile
  counts for the one item alone, and each net is cut alone. So nothing in this set is starved of
  hand room or corridor by design; every design bound is a supply rate or a declared port.
- **Bench, design-bound:**
  - `furnace_column`: its 7 far cells. The 8 drills make 4/s against 14 x 0.56; V1's model
    starves the same cells.
  - `mall_cell`: its 10 rows. The iron chest's 2/s.
  - `smelter_cell`: `ore_`, 4 drills at 2/s.
  - `module_8ports`: `m/k`, one cable assembler at 2/s.
  - `green_cell`: `w`, the cell's own long-handed hand, 1.2/s of 3.
- Baselines: `tools/baselines/route_bench-bea9cf7.{json,txt}` and
  `route_engines-bea9cf7.{json,txt}`. Against step 1c: 0 jobs and 0 nets changed.

### Router-bound shortfalls, and what a human would do

**Bench:**
- `alongside` `fe` and `cu` (2.5 of 5/s). One fast hand into each chest (`~fe/i2` @(15.5,0.5),
  `~cu/i2` @(15.5,2.5)). A second hand on the chest: there is room for 6.2 and 9.9/s.
- `crossing` `cu` (2.5 of 5/s). One hand into the sink, `~cu/i2` @(23.5,43.5). A second hand.

**Tally:**
- `example:beacon-cells` `g` (5.12 of 5.65). Hand `~g/i2` @(36.5,35.5). A second hand.
- `example:belt-switch` `take` (1.25 of 4.72). Hand `~take/i0` @(60.5,43.5). Two more hands, or
  a bulk hand.
- `example:plastic-cell` `plastic` (4.8 of 8). Hand `~plastic/i3` @(18.5,25.5). Two more hands.
- `example:gleba-iron` `sk/s` (1.25 of 5). Hand `~sk/s/i0` @(7.5,45.5). A second hand.
- `example:bus4ribs` `rib3/fe` (1.5 of 2). Hand `~in1/i2` @(1.5,20.5), 2.5 of 2.67 asked of it. A
  second hand.
- `example:shape` (build 2) `m/fe` (0.86 of 4). A plain inserter, `~feed/i0` @(0.5,5.5): a hand
  sizing miss. A fast hand plus a second one.
- `example:red-chain` `chain/cua/2/o` (0.74 of 1.88). Lane `~cu_/b9.L` @(4.5,68.5) asked 12 of
  7.5. Use the other lane (sideload half onto R), or a parallel belt.
- `test_smelter_array` `test_a_25th_per_column_starves`. `ore_` 15.0 of 15.31, at lane
  `~ore_/b9.R` @(1.5,12.5) (7.81 of 7.5). `plates`, at splitter `~plates/s0.R` @(9,93.5). A
  second belt or a red one for the last cells. The test asserts the starving, so the fix is the
  router's choice of tier, not the test's.
- `example:gleba-iron` `f1/s` to `f6/s` (iron-ore 0 of 0.62 in each). Lane `~fN/s/b0.L` runs full
  of iron-bacteria 7.5, nutrients 7.4 and spoilage 0.6, so the ore never gets on. Put the ore on
  the other lane (R carries only bioflux), or split the stack's five items over two belts. This
  one leans to the design (the stack declares five items on one belt), but no bound catches it.
- `example:mall-loop` `m3/s` (0.5 of 1) and `m4/s` (0 of 1) iron. Lane `~m2/s/b0.L` @(6.5,13.5)
  runs full of copper 5 and gears 2.5, and its R lane is empty. Iron on the other lane.
- `test_route` `test_several_drivers_and_consumers_merge_then_split` (build 2). `steel_fuel`,
  `copper_plate` and `stone_` have nothing at capacity; `iron_plate` is starved upstream through
  `iron_fuel` and `iron/ore`. A contrived test layout: not looked into further.

**By kind:** 9 want a second (or faster) hand, 2 a parallel belt or a red one, 9 the other lane
(8 of them whose lane runs full of other items), 4 were not looked into (one test). 24 in all: 3 bench, 21 tally.


## 5.0 step 3: what stands is a host (branch `claude/router50-step3`, 12-06)

Cut from main 5d9bf03, kernel fkroute 0.5.3 (no kernel change was needed). Code commits ba55c3a
and, after an independent check, c5757e5 ("After the check" at the end of this section); this
section is the commit after each. Not merged, not pushed.

**Done (part 1 of the step).** A net whose ends changed is routed by its own lane job over what
stands of it, in place of the patcher:

- `lanesearch.Standing` (belts and hands that stand) goes into `LaneJob(standing={net id: ...})`.
  `_seed` reads it into the net's `LaneTree` (step, side-load, jump and split moves, roots, drops,
  taps, direct links, the goals it already meets) and has `lanephys` propagate the lanes; a
  standing route that is no tree by the table is said so ("a loop of belts", "an underground
  entrance with no exit", "its lanes do not hold by the table") and the net is held or routed again.
- The normal consumer legs and driver joins then run over the seeded tree. Three moves exist only
  for a seeded tree: `split_end` (the splitter's other half lands on the goal tile, for an end
  whose tile the trunk holds), `out` (the free output of a standing one-output splitter) and a
  hand-only tap off a trunk belt or underground end within a hand's reach (`_tap_standing`: the
  short hands first, then the job's long one, before any belt leg). A start whose cheapest leg
  does not attach is set aside and the leg searched again (at most 16 starts a goal).
- `route._grow_net` does what `_patch_net` did around the search: the same judge prelude
  (`_serving`, `_trunk`, leak and apart checks), then the lane job, then the plan mapped back onto
  the standing entities by kind and tile so their keys are kept. `_standing` calls it first; only a
  net that is no lane job (`_NO_GROW`) goes on to `_patch_net`. `FK_GROW=0` turns it off.
- Net-file statuses mean what they did. `patched` now also covers a net grown by the lane job; its
  line reads `D -> C, <words>; N of M carriers kept` (or `... taken up`), in the patcher's words
  for each join.

**Not done, and why.**

- *Part 3, retiring the patcher: not done.* `_patch_net` and `_Patch` still have a caller: nets
  that are no lane job. In the tests that is always the lane pair (`ore_|fuel`, 5 of 5 cases); by
  the gate in `_grow_net` it is also any net with more than one member, `job.lanes`, wide or pinned
  ends, many-to-many, drills (`job.drops`) and carry prices. `_standing` is the caller of both and
  stays; `_ridden` is still called by the unit pass (`route.py` about line 5318), so nothing of it
  went either. Retiring needs `_seed` for a pair's two-item tree first.
- *Part 2, other nets' carriers as hosts: not built, and no flag was added.* `Host` rides work in
  the search (tests/test_lane_state.py `HostTest`), but no production caller passes `hosts=`.
  Missing: the unit pass handing each net the carriers of the nets laid before it with their free
  lanes labelled; `_tap_goal`'s rule for a consumer at a host's front; the shared stretch in the
  net report and the rider's dependency in the net file (so a host that is routed again takes its
  riders with it); the shared inserter as a priced move. `_ridden` (same-item exception) stays
  until that lands.
- Limits of part 1 as built: the three seeded-tree moves are not offered to a net routed for the
  first time; reroute rounds are off for a seeded tree; a hole in a standing route is mended by
  laying the downstream again (61 of 68 carriers taken up in the planted test) since detached
  fragments of the net are not hosts yet; a standing end with fewer hands than sizing would give
  now counts as met; a drop hand's arm vector is taken as its drop tile's nearer lane.

**Measures.**

| | before (5d9bf03 / baseline bea9cf7) | after (ba55c3a) |
|---|---|---|
| router modules, one process, kernel | 446 green, 4 expected failures | 446 green, 4 expected failures, 260 s (machine shared with other tracks) |
| changed nets in those modules: patcher / lane job | 23 / 0 | 5 / 11 (7 more stop at the judge prelude or the two mocked failures, as before) |
| wider set with every patch test (12 modules, 145 tests) | 49 / 0 | 5 / 34 (10 stop at the prelude) |
| tally `--diff`: nets changed | | 1 of 987: `test_route.PatchTest...routes_the_net_again#2 p` was routed again by direct+lane search, now grown |
| tally rows | `patch` 0 routed, 3 failed | `grow` 0 routed, 2 failed (the mocked test); 23.5 s against 53.9 s (different load) |
| bench `--short --diff` | 10 of 17 at full rate | 0 jobs changed; 2.7 -> 3.1 s under load, 2.7 s on a quiet run |
| `tests/test_lane_growth.py` | 3 green by the patcher | 3 green, both growth steps by the lane job |
| example shared-belt | 2 nets routed; `plates` 9 belts, 1 inserter | the same |
| example compact-mall | 20 nets routed; 152 belts, 22 underground ends, 3 splitters, 35 inserters | the same, net by net |

The tally's `patch`/`grow` rows count only failures: a net that is patched or grown is reported as
`patched`, not as a routed row. On the tally and the bench every net that routed before routes and
passes the judge; outside that fixed set one fuzz case did not at ba55c3a (fixed in c5757e5, see
"After the check"). The tally at ba55c3a totals 986 nets, 983 routed against the baseline's 987 and
984: the one changed net is patched now, so it is no routed row.

**Tests changed.**

- `tests/test_route.py` `test_a_patch_that_cannot_be_laid_routes_the_net_again`. First half: the
  case the patcher could not lay (so the net was routed again whole) is now grown, so it expects
  `kept == ["ga"]`, `again == {}` and `patched["p"]` matching
  `1 -> 2, b.in1: N belts, 2 inserters; 1 of 1 carriers kept`, with the old hand kept. Second
  half: the failure is forced by mocking `route._lane_job` when it is given `standing`, where it
  mocked `_Patch.add_consumer`; the held text now ends "the lane search does not join the new end
  to what stands (no way); to lay the net again whole: fk build --reroute plates".
- `tests/test_net_contract.py` `PlantedKeptTest`. A kept route with a planted hole used to fail the
  net ("no branch from the standing route reaches ins.in2", 7 of 68 carriers held). Growth mends
  it, so the test expects `patched gear: ... carriers taken up`, status `patched`, and
  "12 nets: 12 connected".
- `tools/route_engines.py` got a `grow` row beside `patch`.

**Found on the way.**

- `tests/test_compile_once.py` reads `out/frames.json` beside its design `t.fk`, which is the
  working directory. A full router-suite run leaves a file there that fails two of its tests
  (`test_a_twin_takes_the_first_ones_routes`, `..._turned_180_...`: "crosses-frame") on the next
  run, with `FK_GROW=0` as well. A worktree with no `out/` is green as it is; the run itself
  leaves `out/frames.json` behind, so it is deleted before the next one. This is on main too.
- `tests/test_flow.py` has 4 failures (a moved row's poles, two resumes, the diff replay) and
  `tests/test_examples_docs.py` 13 (the examples and two `TwoRoundsTest` tests), the same 17 with
  and without growth and at 21720d7 with the later change stashed; not router modules.
- `tests/test_net_contract.py` under `FK_NATIVE=check` or `FK_NATIVE=0` fails 7 (8 on the base
  commit, the checker's run): not from this branch.
- `test_route_cost.test_redgreen_dear_belts` failed once in a loaded run (299 against a bound of
  293.6 placements) and passes alone and in the final run: a time budget under load.

**Where the plan reads differently from the code.** The plan has part 3 follow from part 1 alone.
It does not: the lane pair and the other non-lane jobs are the patcher's only callers left, and
they are outside "the net's own lane job" until those nets are lane jobs. And part 2 is mostly
work in the unit pass and the net file (who rides whom), not in the Host code of the search, which
already rides.

**After the check (c5757e5).** An independent check of ba55c3a found two defects in the growth and
two tests that had lost a case. Both defects were real and are fixed in `lanesearch.py`
(`_route_net`'s seeded loop and `_tap_standing`); nothing native changed.

- *A net the patcher could grow was held as failed.* PLATES (test_route) with
  `a4 @(2, 18)` added: the cheapest leg cut a splitter beside the trunk whose other half took the
  tile a4's hand needed, `_attach` refused it, and the seeded loop stopped at "the lanes break at
  a4/m0" (6 of 8 pairs). The loop now sets that start aside and searches the leg again; the net
  grows with a splitter in place of `~plates/b6`, 5 belts, 2 underground ends and 1 inserter, 18
  of 19 kept (the patcher: `b5`, 4 belts). The goal test still accepts such a leg (`_tap_goal`
  does not see the splitter's half); that is the other track's code and also costs a rung on a
  first route.
- *The hand-only tap was offered too narrowly.* The cause was not quite as reported: the three
  fuzz cases needed a long hand (the goal's first rung has short hands only, and the belt leg
  succeeded on that rung), one of them off an underground exit, and `TapSink.h` is 1, not 0, for
  a long hand's belt, so the old `h > 0` filter skipped it. `_tap_standing` now tries every trunk
  belt and underground end, the short hands first and then the job's long hand, for a goal of one
  hand. The three cases lay one inserter, 34 of 34 kept, 35 carriers, the patcher's answer exactly.
- No fall back to `_patch_net` after a growth failure was added: the search was mended instead,
  and the patcher stays the path of nets that are no lane job only.

| | ba55c3a | c5757e5 |
|---|---|---|
| router modules, one process (37 modules, kernel) | 446 green, 4 expected failures | 451 green, 4 expected failures, 167 s |
| fuzz, 112 builds (a consumer, a driver or both added to PLATES and to a chest net), growth against `FK_GROW=0` | 1 growth fails where the patcher lays; 5 growths keep fewer standing carriers; growth dearer in 14, cheaper in 10 | 0; 0 (more kept in 32); dearer in 10 (1 to 5 carriers), cheaper in 10; 5063 carriers against the patcher's 5074 over the 112 |
| fuzz, judged (connect and `fkp.invariants`) | 109 clean both ways; 1 growth fails, 1 patcher fails, 1 both | growth 111 clean and the patcher 110: `a4 @(10, 2)` is judged bad under the patcher only, `a4 @(2, 2)` both ways (the machine stands on `ore_`'s route) |
| probe, 19 modules with a changed net (233 tests) | 34 grown, 15 failed, 6 no lane job | 26 grown, 12 failed, 6 no lane job, 0 exceptions (fewer rows: the module list differs); the patcher lays none of the 12 but the two mocked ones |
| chains (4 consumers added in turn, then an unchanged rebuild) | every step patched and connected | the same |
| `FK_NATIVE=check`: PatchTest, test_lane_growth, test_router_keep, test_route_keep_2074 | no parity error | no parity error, 23 green |
| tally `--diff` against bea9cf7 | 1 net changed | 17 rows changed, all in `PatchTest` (the split test and the new ones); 990 nets in 88 builds, 987 routed, 3 failed; `grow` 0 routed, 2 failed (the mocked test) |
| bench `--short --diff` against bea9cf7 | 0 jobs changed | 0 jobs changed, 10 of 17 at full rate, 20 design-bound and 3 router-bound; 3.9 s beside other jobs |

Tests, after the check:

- `test_route.PatchTest.test_a_patch_that_cannot_be_laid_routes_the_net_again` is again only what
  its name says (a growth that fails holds the belt net; `retry="always"` routes it again). Its
  first half is `test_a_lone_hand_grows_a_belt_to_a_far_consumer`, with the exact line
  (`1 -> 2, b.in1: 16 belts, 2 inserters; 1 of 1 carriers kept`, 19 carriers) in place of a regex.
- New: `test_a_start_whose_leg_does_not_attach_is_not_the_last_word` (the first defect) and
  `test_a_hand_alone_off_what_stands` (the second, three positions).
- `test_net_contract.PlantedKeptUnmendedTest`: a kept route with a hole that the lane job cannot
  mend (mocked, as in PatchTest) is reported FAILED with a reason, 11 of 12 connected: the case
  `PlantedKeptTest` covered before growth mended its hole. `_Planted` got a `rebuild` hook for it.

Still open from the check: the mend of a one-belt hole takes up 61 of 68 carriers under the status
`patched` (detached fragments are not hosts yet); growth is dearer than the patcher by 1 to 5
carriers in 10 of the 112 fuzz builds (a different splitter or path, not a missing move that was
looked into). Parts 2 and 3 are as above: not built, no flag.
