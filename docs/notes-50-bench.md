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


## Step 2.3b to 2.3e: inserter options in the search (12-06, `claude/router50-step2c`)

Branch `claude/router50-step2c`, cut from main `5d9bf03`. Router `5.0-step2.3`, kernel 0.5.4.
Not merged, not pushed.

### What is in

- **(b) The option list per machine end.** `route._end_options` gives every machine end of a
  plain belt net its `handopts.options` (flow from `_NEED`, the rate and price of every
  inserter type the force has, the room of the machine's two rings). `lanesearch.Tap` takes the list, `Put`
  the same for a source machine's drops. An end is met when one option's hands are laid.
  - Hands are laid a leg at a time (`_fill` goes on from the tree's leaves, then by splits).
    Which option, tile, near or far row, side and type are the search's.
  - A tap hit is priced: the option's remaining price less the cheapest still-open option's.
    0 ends the leg as before; more goes on the heap as a terminal entry. Python `_leg_py` and
    the kernel's `lane_astar` (0.5.4) both do it. `FK_NATIVE=check` over nine modules (135
    tests) agrees.
  - **Types.** Every short rung the force has (plain, fast, bulk; the pinned one alone) goes
    into the options stage with its own rate and price (`_short_rungs`, `_hand_rates`), and
    the long-handed one. The options stage drops a type another beats (same reach, as fast,
    no dearer). At one price for all short types that leaves the fastest rung, and its hands
    are laid under the route's hand name for the `hands` step to set, as before. Where the
    settings price the types apart (`SETTINGS.types`) or the design pins a hand, the hands
    are laid under the names the options chose: a bulk inserter at twice the price gives one
    bulk and one fast hand on a 12.5/s end.
  - `route.SETTINGS` far-row mode is "last": a leg tries the short hands first and a long one
    only where no short one routes. "auto" prices both in one search, "off" lays none.
  - **Searched again where short.** A machine left short under "last" whose options hold
    long hands is searched once more with both rows priced, then with its three cheapest
    options one at a time (`FAR_TRIES`). Each run is kept where the ends lack less. This
    costs up to four more searches of that net and happens only where an end is short.
  - `_link_k` and `_tap_counts` count by handopts. The lane search has no cap; `TAPS_MAX`
    and `_sizing_hand` are the old engines' (and the carry move's) only. A link between two
    machines lays what fits between them (`hand_link`).
  - **Compile-store key.** A new part, "hand options", names each end's option list where it
    is more than one hand of any type, and its flow only where the search reads the flow
    itself (no set meets it, or a machine puts out more than one lane carries). Before this,
    20/s and 30/s into one assembler shared a key (both six in `_TAPS`) and a stored unit
    with 8 hands was reused where a fresh route lays 11. `SETTINGS` is in the key when it is
    not the default.
- **(c) The perimeter.** `route._leave` keeps ring tiles for the nets on the same machine
  that are not laid yet, by arithmetic: the near and far counts of the set that net will lay
  (under "last" its cheapest set of short hands; one near tile where no set meets its flow).
  It holds for hands off the belt (`Tap.pick`) and for a machine's drops (`Put.leave`). The
  net's own belt is not held off those tiles; a belt on a ring tile counts as taken. A net
  that cannot route or meet an end otherwise takes the tiles and its line says so; an end
  that stays short either way leaves them. This stands in until step 4's negotiation prices
  those tiles. No order guard between nets.
  - What it changes: with the stone net laid first at 50/s, it took all twelve near tiles,
    the landfill net was refused ("nowhere to start from"), and the router laid both again
    in the other order. With the tiles kept, each net is searched once. The final layout was
    the same hand counts either way, so the gain is the search not done twice.
- **(d) Partial sets.** Where no option fits, every hand that fits is laid and the net's
  line says what they carry, the cheapest option that would have met the flow, and what
  stands on the rings. Example: `short: a/m0 gets 9.43/s of 10.00/s by 11 inserter; 2 inserter
  + 7 long-handed-inserter would meet it; blocked: of its 12 near tiles 11 by this net's own
  belt and hands, 1 by the ground or other nets; ...`.
- **(e) Both lanes.** A source's drops spread over both lanes where one lane cannot take its
  flow (`LaneTree.src_loads`, `_full_lanes`). `CircuitRowTest`'s cables now ride both lanes.
- **`_lane_later`, narrowed.** One reason is left: a 1x1 end (a chest, source or sink) asked
  more than one hand. The hub can tunnel under a source chest and the lane search cannot
  (bench `green_cell` `cu` boxed in `gc` without it); into a sink chest the other hands want
  branches with a flow each. Both engines are asked and the plan with more hands, then the
  cheaper, is kept. A chest that puts out more than one lane carries is the lane search's
  alone.

### Rory's two extremes

A 3x3 landfill assembler, flow set by its box (`tests/test_hand_options.py`):

| Hands the force has | Flow | Laid on the assembler | Carries |
|---|---|---|---|
| fast | 10/s | 4 fast, near | 10.0 |
| plain and long-handed | 9.4/s | 11 plain near, the 12th near tile the landfill's own hand: the ring | 9.43 |
| plain and long-handed | 10/s | 5 plain near + 4 long-handed near + 1 long-handed far | 10.29 |
| plain and long-handed | 12/s | 9 long-handed near + 1 far | 12.0 |
| plain and long-handed | 15/s | 10 long-handed near + 2 far + 1 plain near | 15.26 |
| plain, far row off | 10/s | 11 plain near; short, and the line says 12 would meet it | 9.43 |
| fast | 30/s | 11 fast near; short, the line says 12 would meet it | 27.5 |

Every row but the last two meets its flow at the assembler. The plain rows come out the same
whether the design pins the plain inserter or the force's stock has no fast one
(`ForceTest`: a stock read with plain and long-handed inserters gives the ring, one with
fast inserters gives four hands). A long-handed inserter (1.2/s) moves more than a plain one
(0.86/s), so past the ring the sets that fit are mostly long hands. The source chest is 1x1
and holds four hands, so in these builds the chest is what limits the net, and its line says
so.

### Measures

**Suite** (38 router modules, one process, kernel): 467 tests green, 5 expected failures
(the four from main and the `AsmRow` form of the landfill case), 110 to 180 s by machine
load. `FK_NATIVE=0` over `test_hand_options`: 20 green. `FK_NATIVE=check` over seven modules
(98 tests): agrees.

**Bench** (`--short`, against `route_bench-bea9cf7.json`): 17 of 17 routed, 11 of 17 at full
rate (10 before). Router-bound shortfalls 3 -> 1. Total 2.7 -> 3.0 to 3.8 s by machine
load. 7 jobs changed:

| Job | Change |
|---|---|
| `crossing` | too-thin -> ok; `cu` shortfall gone; 160b 10u 11i -> 162b 10u 12i; `cu`, `fe` hub -> lane search |
| `alongside` | `cu` shortfall gone, `fe` stays (1 of 2 fast hands: "the next hand has no way out"); 33b 2u 6i -> 34b 2u 7i |
| `fan_out` | 32b 2u 0s 6i -> 32b 0u 1s 6i; hub -> lane search |
| `many_to_one` | 29b 2u 6i -> 31b 0u 6i; hub -> lane search |
| `green_cell` | `cu` steiner reverse -> lane search |
| `furnace_column` | `plates` steiner forward -> lane search |
| `module_8ports` | `a1` steiner reverse -> lane search; `m/k` hub -> lane search |

**Tally** (`--short`, against `route_engines-bea9cf7.json`): 17 nets changed. 13 changed
engine, all to the lane search; 4 in `red-chain` are searched where they were a twin's copy,
because their unit's option lists differ from its twin's. Lane search 307 -> 324, twin unit
228 -> 224, steiner forward 6 -> 1, steiner reverse 10 -> 5, "lane search (fit)" 3 -> 0.
47 of 82 builds at full rate, as before. Design-bound 115 -> 113, router-bound 21 -> 20:
`red-chain` `chain/cua/2/o` (a lane asked 12 of 7.5) is at full rate now, and `cua/3` and
`cua/4` behind it. 46 to 55 s in all on a loaded machine (the judge 21 to 27 s of it),
against 53.9 s (judge 28.4 s) for the baseline; routing is about 25 to 29 s.

**The 9 shortfalls that wanted a second or faster hand: 2 gone, 1 better, 6 left.**

| Shortfall | Now |
|---|---|
| bench `crossing` `cu` | gone |
| bench `alongside` `cu` | gone |
| bench `alongside` `fe` | left: 2.5 of 5/s, the second hand has no way out |
| `plastic-cell` `plastic` | better: 4.8 -> 7.5 of 8/s. Four hands are laid; 7.5 is one lane of the belt |
| `beacon-cells` `g` | left: 5.12 of 5.65. The box's option (3 fast) is laid; not looked into further |
| `belt-switch` `take` | left: no flow is known at that end, so one hand |
| `gleba-iron` `sk/s` | left: no flow is known at that end, so one hand |
| `bus4ribs` `rib3/fe` | left: a 1x1 chest; 3 of 4 fast hands fit, and the line says so |
| `shape` `m/fe` | left: the tally judges `feed`'s hand at the plain inserter's 0.86/s; a direct route lays two fast hands. Not looked into further |

### Tests changed, and why

- `test_hand_sizing.BulkTest.test_a_link_takes_more_than_three_hands`: `_link_k("x",
  need=40.0)` is 16, was 6. The count is the cheapest option's and has no cap of its own.
- `test_hand_sizing.ResearchedHandsTest`: 7 fast hands at hand 1, was 6. The provider chest
  now gets a hand on each of its four sides (the belt goes round it); the requester still
  fits three at the plot's edge, so the too-thin check stands.
- `test_hand_sizing.SizingTest.test_a_unit_stored_at_one_hand_a_link_is_laid_again`: the
  test's "one hand a link" build patched `TAPS_MAX` to 1, which no longer limits the lane
  search. It now also asks every end's options as if no flow were known (`_end_options`
  patched). The settings are the same in both builds, and the test checks that the key's
  "sizing" and "hand options" parts are what moved, not "hand settings".
- `test_hand_sizing.SizingTest.test_a_unit_with_one_hand_a_link_keys_as_before`: routed at a
  hand of 2, where every type alone carries the cable's 2/s. At hand 1 the chest's options
  are one fast hand or two long ones, which is a hand set the key has to name.
- `test_hand_sizing.ThinCheckTest.test_a_hand_short_at_the_top_rung_is_a_too_thin_check`:
  routed with the far row off. With it on, long-handed hands now join the plain ones on the
  chest and the check names those (1.20/s) instead of the plain ones the test asserts.
- `test_hand_sizing.BulkTest`: new `test_a_link_asked_more_than_fits_lays_what_fits` (three
  hands between two machines a tile apart, whatever the count).
- `test_routed.CircuitRowTest.test_more_hand_lifts_it`: 3.0 circuits/s and no check, was 2.5
  and one "yellow lanes carry 7.50/s" check. That is (e): the chest's cables on both lanes.
- New `tests/test_hand_options.py`, 20 tests: the table above with the flow met asserted;
  the force's stock choosing the extreme; types (every rung an input, a type off, a priced
  mix); the partial set's line; (c) by the searches done and refused, the tiles kept, and a
  drop keeping off a kept ring; the store at two flows; the same hands off a net and off a
  belt port; the `Stack<cell=AsmCell1>` form; the `AsmRow` form as an expected failure.
- Mall links: `test_route.SeveralDriversTest` and `test_hand_sizing.MallTest` are green
  unchanged.

### Not done, and limits

- **The far row is not searched jointly by default.** With "auto" the long hand at 2.5
  against the fast one at 2.0 was chosen where a fast one would route a little further on
  (sushi, coupling and split-lane tests). "last" keeps Rory's "fast ones" rule per leg, and
  the joint search runs only where "last" left an end short.
- **The fill is still greedy within one search.** A set is laid a leg at a time. The runs
  with one option each stand in for a search over whole sets: they try the three cheapest
  options, so a set that fits further down the list is not found.
- **`handopts.room_of` is optimistic.** It counts 12 near and 12 far tiles, but a near
  hand's belt stands where the far hand would, so the options name sets no layout holds
  (30/s in fast hands: "12 fast-inserter would meet it" with eleven near tiles free).
- **The hand type under one price.** With every short type at one price the options keep
  the fastest rung and the `hands` step still sets each hand's rung after routing. Types are
  mixed by the search only where the settings price them apart; nothing sets those weights
  yet (step 5's ladder).
- **(c) does not hold the net's own belt off kept tiles**, and it is arithmetic on counts,
  not on which tiles: a kept tile the later net's belt cannot reach is no use to it.
- **A consumer's flow is what the machine can take**, not what the net delivers (the 3.0
  sizing rule: a shortage upstream never shrinks a hand). The landfill assembler on a 10/s
  supply with nothing bounding it downstream is asked 50/s and gets every hand that fits
  (11 fast). It is the same however the assembler is written, which was the measure; whether
  the supply should cap it is a call for the plan.
- **The landfill case, four forms.** `Assembler` and nets, and the assembler in a module off
  a belt port: the same hands at 10, 12 and 50/s. `Stack<cell=AsmCell1>`: the same option
  list is asked (four fast hands at 10/s); the cell's 7x3 frame has three near tiles between
  the assembler and its belt, so three are laid and the line says `4 fast-inserter would meet
  it` and `6 outside the unit's frame` (on 11-23 only a too-thin check said so). `AsmRow`:
  not the same set. The row is a fragment (`fragments.asm_row`) that lays its belts and one
  feeder a machine before the router runs; no router net has that machine end, so no option
  list is asked. It is an expected failure in the tests and outside this track's area.
- **`lane.rs` mirrors only the priced tap hit.** The fill, the options and the lane spread
  are Python.
- **Routing time.** The first measure of this step had routing in the tally at 25 -> 37 s;
  that run shared the machine. Runs since give 25 to 29 s. More legs a net, both engines
  asked for 1x1 ends of several hands, and up to four more searches where an end is short.

### Seen on the way

- `tests.test_compile_once`'s two twin tests fail when `out/frames.json` beside the working
  directory was left by a run of `tests.test_compile_once` alone and `test_bob_inserters`
  runs first. The same happens at `5d9bf03` without this branch; main `2feae90` does not
  show it. With the file removed, or left by a full run, the suite is green.
- Under `FK_NATIVE=check`, `test_route_cost.RouteLayout.test_redgreen_dear_belts` fails
  (299 placements against a bound of 293.6) on main too.
- `tools/shortfall.py` crashed on a verdict resolved upstream with no number; fixed.
  `tools/route_engines.py` names the lane search where both engines were asked and its plan
  was kept.
