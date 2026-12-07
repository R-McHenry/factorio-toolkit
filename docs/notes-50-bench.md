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

## Review fixes (claude/router50-reviewfix, from 5d9bf03)

An independent review of the merged 5.0 work found nine defects. Each has a test that fails on
5d9bf03 and passes here: `tests/test_lane_reroute.py` and `tests/test_route_review50.py`.

1. **A driver's hand was left over nothing.** `_detach_driver` took up a driver's belt that a
   later driver's hand dropped onto (`drop_attach` adds a drop and no states), and `propagate()`
   skipped a drop onto a tile with no state. Now the detach refuses when another driver's drop
   lands on its tiles, and `propagate()` fails a drop onto no belt, splitter or host tile, so
   no path can return such a tree. Tests: the four fuzz seeds that did it (228, 501, 679, 1039),
   about 4 s of fresh random jobs, and a direct `propagate` check.
2. **Paired pairs refused under carry prices or drills** (`_lane_na`). The lane job cannot take
   a drill's fixed drop tile yet (step 2.4), so the 4.3.0 path is kept for these: `_paired_old`
   lays `_straight_belt` (4.3.0's `_straight`, its hands now by `lanesearch.hand_link`), else,
   with no machine on the way, routes one plain net through `_route_in`. Test: test_pair_ports'
   PAIR with `costs={"carry": 3.0}` fails nothing (on 5d9bf03 it failed `ta|tb` and
   `arm/na|arm/nb`).
3. **Drills got machine-to-machine links.** `_link_job` now gives a drill whose `_Drop.hand` is
   False (a mining drill) as a `drop` driver: never a link's, and it keeps every consumer on the
   belt. A recycler, whose drop a hand may empty, still links. This covers the one-drill and
   several-drills-one-consumer shapes too, which linked from a drill before 5.0 as well. Test:
   two drills and two consumers get belts on both drop tiles, and no inserter picks from a drill.
4. **The fit ladder.** `_fit_ladder` caps each machine on its own. One machine at a time steps
   down to one, the tightest first (least free side tiles for what it asks). Test: a driver with
   room for one hand leaves the consumer its 3 hands; on 5d9bf03 it got 1.
5. **Straight nets off the lane path.** When `_lane_na` or FK_LANE_HUB=0 keeps a straight net
   from the lane job, `_route_in` tries `_straight_belt` first, as 4.3.0 did. The last-resort
   straight belt for a one-start one-goal net, after every search fails, is back. Tests: LINE's
   cells with the lane hub off lay "a straight belt", and the last resort with the old engine
   stubbed out.
6. **compiled.ROUTER** is now `5.0-review`. Step 2.2's links (e1ec3c2) and these fixes change
   what is laid.
7. **`stem(skip)`** takes the states of `also` (a second machine's tap met on a state) as ends
   too. Test: a hand-built tree, with both meeting orders.
8. **`_paired` ground.** It takes `promoted` and `soft`: blocked less promoted, and the lane job
   runs under `soft_ground` like `_route_in`'s search. Test: a spy on `_lane_job`.
9. **Links across a pair's nets.** `_paired` runs the lane job with `direct=False`, a new
   `_lane_job` argument, so no link joins a left driver to a right-only consumer. 4.3.0 laid no
   links for a paired pair either. Test: the pair from the finding gets no S-to-T2 hand.

**Checks:** 561 router-module tests pass in one process (4 expected failures), and the new
tests pass with FK_NATIVE=check. The tally shows 0 nets changed against both 5d9bf03 and the
bea9cf7 baseline. The bench shows 0 jobs changed, total 2.7 s (bea9cf7 2.7 s, 5d9bf03 3.0 s
measured back to back), and no job slowed past 1.1x. None of the default sets has one of these
shapes, so no new baseline is written.

## Bench fixes after review (5d9bf03)

A review found five blind spots in `route_bench.py`. All five are fixed, and `route_engines.py` and
`shortfall.py` share the fixes where the same gap applied.

1. **Sinks without a rate were never judged.** Provider chests, labs and other unrated sinks asked
   "unbounded", so the row was skipped. They are now judged together against what V1's model
   sends to sinks, shared as `routed.required` shares it. Where that is unbounded too, getting
   nothing counts as short.
2. **A starved machine asked nothing.** The ask came from the solved flows, which drop to 0 when a
   machine is starved of something else. Asks now come from V1's nominal model
   (`shortfall.design_asks`):
   - a machine asks its need at its nominal utilization;
   - a sink with a rate asks that rate.

   Machines and rated sinks are judged as a net total, plus any one that gets nothing while the
   others stay at or under nominal. One running above nominal can take another's share, and no
   route stops that. Fluids are left out: the judge does not model pipes.
3. **`--diff` missed rate changes.** It now lists every net whose asked or delivered rate moved,
   and the throughput text counts the short nets (`+N nets`). The tally's diff lists shortfall
   rows whose rates or verdict changed.
4. **Exit status ignored failures.**
   - Bench: 1 for a failed route, an open net or leak, a judge or worker error, or a TIMEOUT; 3
     for the time budget alone.
   - Tally: 1 for a source that raised, a build that did not exit 0, a failing test, or a judge
     error. Failed nets are not counted, since tests fail some on purpose.
   - `--report-only` always exits 0 on both. A short rate is a finding, not a failure.
5. **A failed worker restart lost the run.** A worker start or restart that fails now marks the
   job and the bench carries on. Checked by forcing a TIMEOUT, then every start to fail: every
   result was kept and each job marked.

**Classifier:** a shortfall can follow from another row: a machine held by another input, a chain
whose output backs up, or a driver starved upstream. Such a row takes the verdict of the row it
follows, and the headline counts it apart. "Upstream share" means the upstream net delivers its
total, but machines ahead run above nominal and take this one's share; that is design-bound.

**Sink and corridor cases.** Earlier these bounds had never decided a row, so the bench has two
new jobs, each in a fixed box:
- `sink_bound`: an 8/s chest walled in to one hand tile. Design-bound, sink 3.70/s
  (2.5 + 1.2). Routed 2.5.
- `corridor_bound`: 32/s through a one-tile gap in a wall 8 thick. Design-bound, corridor 15.0/s
  (one belt path). Routed 15.0.

### Baselines and what changed

The old tools and the fixed ones were both run at 5d9bf03:

| | old tools | fixed tools |
|---|---|---|
| bench, the 17 jobs at full rate | 10/17 | 13/17 (19 jobs with the two new, both short) |
| bench root shortfalls | 20 design, 3 router | 3 design, 3 router (+16 design follow-on) |
| tally builds at full rate | 47/82 | 60/82 |
| tally root shortfalls | 115 design, 21 router | 40 design, 92 router (+36 design, 148 router follow-on) |

- **Bench: no "ok" verdict was wrong.** `alongside` and `crossing` read "too-thin" before; they now
  name the short nets too (2.5 of 5). Three jobs turned ok: `smelter_cell`, `furnace_column` and
  `module_8ports`. They had been short only against full-speed asks above the design's nominal.
  `mall_cell` now lists a chain of 13 standing machines. All 13 are design-bound: the 2/s iron
  chest is eaten by the machines ahead.
- **Tally: 2 builds read full rate and were not.**
  - `example:power-shed`: its labs. 21 rows, mostly `field/0/labs/N` with packs used up before
    them; the first lab gets 0.5 of 1.0.
  - `test_a_world_net_never_lifts_a_module_it_only_runs_beside` (build 2): `top` copper 0 of 1,
    nothing at capacity.

  15 builds went the other way, short to full: their only rows had been asks above nominal.
- **Tally rows: 315 now against 135.** 222 are new: 61 roots, all router-bound, and the rest follow
  on. 42 rows dropped out, all of them old "design/source" verdicts against full-speed asks.
- **The new router-bound roots, beyond the earlier list:**
  - belt-switch: 10 bay cells fed by one hand, `~feed/i1` @(1.5,10.5). One hand per cell, or a
    belt.
  - red-chain: 6 cells behind lane `~cu_/b9.L`. The other lane, or a second belt.
  - beacon-cells: 2 more one-hand feeds. A second hand.
  - compact-mall `fe`, `~fe/i20`, also in its test: 2.5 of 4. A second hand.
  - line11 `fe_`, `~fe_/i8`: 2.5 of 4. A second hand.
  - gleba-flux and gleba-iron: spoilage and ore sinks behind hands full of other items.
- `test_route` `test_several_drivers_and_consumers_merge_then_split` has 19 roots; a contrived
  layout, not looked into.
- **Baseline files:** `tools/baselines/route_bench-5d9bf03.{json,txt}` and
  `route_engines-5d9bf03.{json,txt}`.
- **Times:** bench 3.7 s of a 97 s budget; tally 58 s, of which the judge took 29 s.

## 5.0 step 6: one contract for held, seeded, manual and kept routes (branch `claude/router50-step6`)

Cut from main `5d9bf03`; the work is commit `60a9095`, and the commit after it adds these notes and
the baselines. Not merged, not pushed. All runs on the tree's own kernel (fkroute 0.5.3). New
baselines: `tools/baselines/route_engines-5.0-step6.*` and `route_bench-5.0-step6.*`.

**The contract.** The carriers in a net file are the player's to pin and the build's to judge.

| status | what the build lays | judged in the route step by | file after the build |
|---|---|---|---|
| `routed`, `kept`, `patched` | what still serves; patched or routed again otherwise | `_standing` (as before) | rewritten |
| `seeded` | the seed, and the router completes the route | `_route_seeded`, then `_repair`'s `_judge` (as before) | rewritten, the seed kept |
| `held` | all of them, nothing added | `_judge`, new | status and carriers as written; `why` when at fault |
| `manual` with carriers | all of them, nothing added | `_judge`, new | the same; never deleted |

**Done:**
- **Every status is judged in the route step** (`route._route_layout`). A net whose carriers
  are on the layout before the step (a held or manual file's, a route outside `route --area`,
  a caller's own) gets `_judge`, the judge a route laid this run gets: it joins its placed
  ends, leaks into no other net, and its underground ends pair. It runs after `_repair`, on
  the layout as the step leaves it. One at fault is in `Routed.failed` with the judge's
  reason, leaves `Routed.kept`, gets a `FAILED` line and a `no-route` check, and its carriers
  stand. redgreen with one belt out of held `gear`: `0 routed, 11 kept ..., 1 failed`, where
  4.3.0 said `12 kept, 0 failed`.
- **A manual net's carriers are laid and kept** (`flow._held_nets`, `_write_nets`). `route
  --skip gear` with carriers in `gear.net` (`status: manual`): they go on the layout as they
  are, the line is `manual gear: ...; your carriers stand and join its ends`, or `...; FAILED:
  its route does not connect ...` and the net counts failed. A manual net with no carriers is
  as before (reported, never a failure; `route --compile` skips every outside net that way).
  A manual file with carriers also stands without `--skip` (the line then says `its net file
  leaves it to you`).
- **A held or manual file is the player's.** `_write_nets` writes back the carriers the file
  has, not the ones that fitted: a held carrier left out for a taken tile was dropped from the
  file before. Neither kind of file is deleted by a build.
- **The hash gate** (`design.carriers_sum`, `# sum:` in each net file, `read_net`'s `edited`).
  The route step stamps every file it writes with a hash of its carrier lines (sorted, so
  order, comments and blank lines are no part of it). `flow._with_last_routes` reads the net
  files in place of the committed `.fkp` when a routed, kept or patched file's carriers do not
  hash to its `sum`. A file edited with its time set back a minute before the committed `.fkp`
  is read; twelve files touched and given a comment line are not. `fk hold` and `fk unhold`
  carry the `sum` line over unchanged.
- **`hold` on the net line** (D3; `lang.Net.hold`, `elaborate.FlatNet.hold`,
  `flow._source_holds`). `net gear hold: gears -> red, belts, ins`: the first build routes it
  and writes `status: held`, `pin: source`; from then on the file's carriers stand as `fk
  hold` holds them. Taking the word off makes the file a kept route again (only where the hold
  came from the source: a `fk hold` stays).
- **`straight` on the net line** (D4; `route.STRAIGHT_NET`). `NetJob.straight` is set from the
  word, and `_lanes_first` returns the straight lane job's failure where it finds no route
  (`no straight route (net top straight): ...`), in place of trying a bent one. A stack cell's
  nets keep straight-first-then-any. `lang` refuses `straight` with `width` above 1 or
  `split`.
- Docs: `agent/docs/LANGUAGE.md` (two rows in the net table), `agent/docs/TOOLKIT.md` (the
  net files paragraph and `--skip`), the grammar and a Pins paragraph in `lang.py`, the
  contract in `design.py`'s header.

**Not done, and why:**
- **The route step's judge is `_judge` (connect: joined, no leak, underground pairing).**
  `lanes.reach` and the throughput model run in `report_checks` and `report_rates` for every
  net alike, held ones included; no status has them in the route step, so none were added for
  held nets alone.
- **A held fluid net is not judged in the route step.** `_judge` is the belt judge (`_repair`
  gives it belt nets only); the fluid judge is the plug-in's and takes a unit's nets.
- **A seed for pairs, wide nets and m2m nets** (the plan: "a seed is just a set of hosts").
  `_route_seeded` still refuses them. Hosts are step 3's, and the seed route is a search.
- **Ribbons take hold and seed.** A held net of a ribbon stands and is judged like any held
  net, by its name; the rest of its ribbon is then not routed as a ribbon. No test, no change.
- **`straight` is searched for by `_lanes_first` only.** A lane pair, a ribbon or a seeded net
  is laid by a search that does not read the word; since the checker round the judge reads it
  for every belt net, so such a route with a turn is refused (`its route has a turn`), not laid
  bent. Not probed on a pair or a ribbon; redgreen's drill net `iron_ore` goes through
  `_lanes_first` and fails with `no straight route`.
- **`on_reach` still uses a file time** (`mtime < began`) to skip reading a net file that was
  not written since the step began. It is a shortcut before a read of the status, not a
  judgement of an edit; a touch costs one read.
- **The outer test in `_with_last_routes` is still two file times**: whether `base.fkp` is
  newer than the committed `.fkp` (a build that stopped before `write_layout`). Only the edit
  test inside it became a content check.
- **Finding 4** (the router reading `reach | balance`) stays an expected failure: step 5.

**Tally** (`route_engines.py`, 82 builds, 987 nets), against `route_engines-bea9cf7.json`:
0 nets changed, 0 shortfalls changed; 984 routed and the same 3 failed; 47/82 builds at full
rate, 115 design-bound and 21 router-bound rows; 57.1 s (54 s).

**Bench** (`route_bench.py --short`, 17 jobs), against `route_bench-bea9cf7.json`: 0 jobs
changed; 17/17 routed and connected, 10/17 at full rate, 20 design-bound and 3 router-bound
rows; carriers equal in every job; 2.7 -> 2.8 s, no job slower by more than 0.07 s. The new
judge runs only where carriers stand before the step, which no bench job has.

**Tests:**
- Router modules in one process on the kernel (the list in the step's brief): 468 tests, OK,
  1 expected failure (finding 4), 167 s.
- `tests/test_net_contract.py`: 27 tests (17 before). The three step-6 expected failures are
  plain tests now, with nothing about what they assert relaxed:
  `test_the_route_step_judges_a_held_route`,
  `test_a_manual_net_file_and_its_carriers_survive_the_build`,
  `test_report_checks_judges_the_planted_manual_route`. Added: the edit found by content with
  the file time set back; a touch that is not an edit; a planted manual route judged in the
  route step; a whole manual route that stands and counts; the `hold` word (first route, a
  hole judged with the file kept, the word taken off); `fk hold` not undone by the source;
  the two words parsed, in the netlist, and `straight` laid without a turn or failed.
- No other test's expectation changed.
- Red on main and here alike, none of them in this step's area: `test_design`'s
  `test_the_routing_library_pieces` (asks for `1 merges`, a side-load since step 1), and 38
  more in `test_examples_docs`, `test_flow`, `test_ports`, `test_learn`, `test_hull`,
  `test_layout`, `test_nauvis_terrain`, `test_cut_wires`, `test_turned` and
  `test_port_unpinned`. `test_balance`'s two `PieceTest` failures come when `tests.test_avail`
  runs before it in one process, on main too.

**Where the plan is off:**
- Step 6 lists "`_repair` re-routes a sealed unit's net inside that unit's frames" and "a hand
  edit is always read" as open. Both were fixed on main before this step
  (`RepairFrameTest` and `HandEditTest` passed at `5d9bf03`); the hand edit was found by file
  time, which is what changed here.
- "`held` means all of them and nothing added" was not what the code did where a carrier's
  tile was taken: the carrier was left out and then dropped from the file. The file keeps it
  now; the layout still leaves it out and says so, and the judge decides whether the route
  still serves.
- "A plain `routed` file means keep what still serves" depends on the patcher (step 3 retires
  it). Seen here: held `gear` with a belt out, then released, came back `FAILED: its standing
  route is kept as it is (7 of 68 carriers), the new end is not joined`, where the same hole
  in a routed file after `write_layout` is patched. The test mends the file before releasing
  it; the patcher's case is left for step 3.
- D3 says the `hold` word "points at the net file". The word alone cannot say which build's
  route is the pinned one, so the first route after the word appears is it. A net with the
  word and no route yet is searched like any other.

**Checker round (`5356f76`).** An independent check of `d3106b5` found two defects and four
claims that read wider than the code. Each was reproduced on games/redgreen before it was
changed.

- **A leak from a held or manual route failed the wrong net** (confirmed: the route step said
  `FAILED belt: its route would SPILL: ~gear/zz9 side-loads onto ~belt/b0`, belt's file went
  unrouted, gear stayed held with no why). Cause: `_standing` judges the committed routes with
  the planted carriers already on the layout, found the committed route faulty for the leak,
  and it was routed again and refused before the judge of planted nets ran. Now `_standing`
  takes `planted` (the nets on the layout before it) and leaves a leak with one of them to
  that judge. Same probe after: `kept belt`, `FAILED gear: its route would SPILL ...`,
  `0 routed, 11 kept, 1 failed`, gear's file held with all 70 carriers and the reason;
  as manual the line reads `manual gear: ... FAILED: its route would SPILL`. What changes
  with it: a committed route that runs into a held one is no longer searched again around it;
  the held net fails and says which belt.
- **`straight` was not judged on a route that already stood** (confirmed: `kept gear`, four
  headings). `_judge` now faults a `straight` net whose belts, tunnels and splitters run more
  than one way, and `_standing` lays a committed route with a turn again whole (never
  patched). On redgreen: `stale gear: routed again: its committed route: has a turn (net gear
  straight)`, then `FAILED gear: no straight route` (its ends are not on one line); held with
  a turn: `FAILED gear: its route has a turn (net gear straight): its belts run 4 ways`, the
  file held with every carrier. LANGUAGE.md's row says so.
- **A `status: manual` file with no carriers was ignored** (confirmed: routed, file rewritten
  routed). It leaves its net to the player now, with no `--skip`: `manual gear: its net file
  leaves it to you`, nothing searched, the committed route not kept, the file as it was.
- **TOOLKIT.md said a held or manual file is never rewritten.** It is written again each
  route step (its `# sum:` and `# why:`); status, carriers, seed and pin stay, a comment line
  of the player's does not. The doc says that now; the code is unchanged.
- **Measures:** the judge of standing routes runs over every net with carriers on the layout
  before the step (held, manual, outside `route --area`), one connect pass per route step;
  the committed routes are judged in `_standing` as before.

Tests after the round: `tests/test_net_contract.py` 37 tests (27), 1 expected failure
(finding 4, step 5's). Added: a held and a manual route with one belt side-loading another
net (the planted net fails, the other is kept, report_checks names the same net); a manual
file with no carriers; `straight` put on a kept route and on a held route; a `straight` net
whose carriers stand bent. Router modules in one process (37 modules, 600 s chosen): 466
tests, OK, 1 expected failure, 162 s. Bench against `route_bench-5.0-step6.json`: 0 jobs
changed, 2.8 -> 3.0 s. The 82-build tally was not run again.

Still open: `lanes.reach` and the throughput model are not in the route step for any status;
a held fluid net is not judged there; a leak between two committed routes blames by
`_standing`'s order as before.

## The twin tests' order leak (branch `claude/router50-twinleak`)

Cut from main `5d9bf03`. Code and tests in `bb976e5` and, after a review, `b7b6289`; this
section and `docs/notes-50-globals.md` in the commits after each. Not merged, not pushed.

### What it was

`python -m unittest tests.test_circuit_stack tests.test_compile_once` does not fail by itself:
40 runs of the pair and 40 of `test_compile_once` alone on `5d9bf03` were all green.
`test_circuit_stack` builds with no store and leaves nothing. The two twin tests
(`test_a_twin_takes_the_first_ones_routes`, `test_a_twin_turned_180_...`) fail in the **first
process after** a one-process run of the router modules, alone or with any module before them,
and that run then heals the fault, so the next one passes. Reproduced every time as: the router
list in one process, then `test_compile_once` in a new one. Two leaks met:

1. **`fkcore.avail._snapshot`**, a module global (what the game can build now).
   - `flow.run` reads its root's `out/avail.json` into it and left it standing.
   - `tests/test_hands.py`'s `Codebase` installs its kit (`avail.save`), and four of its test
     classes never put the old one back. `test_bob_inserters` left one through `flow.run`.
   - A bare `route_layout` afterwards asks `route._sizing_hand` for the best hand the force can
     build and gets a plain inserter (0.86/s) where the default is a fast one (2.5/s). The
     `Gears` module then keys `fa51e5c5407dc1e1ca79` in place of `1c2813e03ea296c5f27f` (the
     key's `sizing` part) and is laid with 30 carriers for 15.
2. **`out/frames.json` under the working directory.** `hull.record` writes each sealed unit's
   hull beside the design. A Flat parsed from text as `t.fk` has no folder, so the path
   resolved against the process's cwd: the worktree root.
   - In the router list `test_compile_once` runs right after `test_bob_inserters`, so with the
     leaked snapshot. Its twin tests pass there (routes and hulls agree), and its own store
     tests write the hulls of the 30-carrier routes for `ga`, `gb`, `gc` and `gz`.
   - The next process's `test_compile_once` lays the default routes, reads those hulls for `ga`
     and `gb` (a hull is stamped with the unit's inside, which has not changed), and
     `seal_checks` said `crosses-frame ~gb/g/b0 ... stands outside its frame` for every carrier
     the old hull does not hold: 14 lines in one test, 7 in the other.
   - The same file made the twin tests fail once after any checkout that changes what the
     router lays for that module (seen between `00d29f8` and `f20e8d7`, step 1's merge), so each
     5.0 step's first test run in a worktree could show it.

### What is fixed

- `fkcore/flow.py`, `run`: the caller's `avail._snapshot` is put back on return. `bb976e5` put
  `_notes` back too, which was a fault: the build drains the notes into its report, so the list
  put back said the same lines again in every later build's report. `b7b6289` puts back the
  snapshot only.
- `fkcore/route.py`, `seal_checks` (`b7b6289`): a sealed unit's own carriers are judged by its
  claim, the frame its nets are searched in, not by the hull the last build recorded. This is
  the stale hull in a real design folder (below). Other nets are judged by the hull as before.
- `tests/test_hands.py`, `Codebase.__init__`: a cleanup puts back the snapshot it replaces.
- `fkcore/hull.py`, `_design_of`: None for a design that is not a file on disk, so such a Flat
  reads and writes no `frames.json`. Real builds are unchanged (`test_hull`'s builds in a
  folder record as before).
- `tests/test_state_leaks.py` (6 tests; 4 fail on main `5d9bf03` by the count of each
  commit's check: three of the first four, and the stale-hull one; the notes test fails on
  `bb976e5`, whose fault it guards):
  - a build puts the caller's snapshot back, and a bare route after it keys alike;
  - `test_circuit_stack`, `test_hands` and `test_bob_inserters`, then the twins, in one
    process: same key, same carriers, no seal check;
  - a build leaves `avail._notes` empty, and a note from before it is in its report once;
  - three twins in a real folder, built with plain inserters only and then with the default
    hands: other keys, other carriers, no `crosses-frame` line in either build, and a carrier
    moved out of the unit's claim is still a line;
  - a stale `out/frames.json` in the working directory is neither read nor written by a Flat
    whose design is no file;
  - a design that is a file still gets its three hulls.

### Can a real `fk` session hit it

- **The snapshot: not through `flow.run`.** Every build starts with `avail.use(root)`, so two
  factories built in one process each read their own `out/avail.json` (none: an empty
  snapshot). `fk stage` and `fkcore.alone` build that way. Code that calls `route_layout` or
  `expand_factory` directly after a build in the same process did read the last build's game:
  the tests, `tools/route_bench.py`, `tools/hourglass.py`, `tools/make_balancers.py`, and
  `tools/route_engines.py`, which runs `flow.run` builds and test modules in one process. The
  tally's numbers did not move with the fix (below), so no baseline was skewed by it.
- **The hull file: yes, in another form; fixed in `b7b6289`.** In a real design folder a
  build that lays a sealed unit on other routes without its inside changing still reads the old
  hull for that build. Measured with `THREE` as a real `t.fk`: build 1 with plain inserters
  only, build 2 after fast inserters are buildable gives 15 `crosses-frame` lines, build 3 gives
  none (build 2 wrote the new hulls, but its own Resolver had read the old ones first). The
  same happens after a router upgrade, `route --hand` or `route --cost`: anything in the compile
  key that is not in `hull.inside_sha`. It is one build of false check lines, and a `stop_on
  crosses-frame` script would stop on them. The fix is in the check, not the Resolver: the
  router searches a unit's own nets in its claim (`claim_shape_of`; `route.py` 4654), so a
  carrier of the unit's inside its claim is where the router may put it, whatever the last hull
  was. The same three builds now give 0, 0 and 0 lines. The Resolver still reads the old hull
  for that one build, so the keep-out of other nets and the placer's taken tiles are the old
  hull's until the next build. Not seen to give a wrong line; one case is open by reading: a
  parent's net laid in that build beside the unit's new carriers stands in the hull the build
  records, and the next build with `--only stale` would say `stands inside sealed module` for
  it. Not reproduced.

### Measures

- Router modules in one process, on the kernel (fkroute 0.5.3), at `b7b6289`: the 37 modules
  of the 5.0 list (`test_bob_inserters` to `test_steiner_split_tap`) are 446 tests, OK, 4
  expected failures, 135 s. The 458 this section gave before was from a longer module list of
  mine and is withdrawn. The pair: 17 OK. `test_compile_once`, `test_state_leaks` and
  `test_hands` together: 31 OK. No `out` folder is left in the worktree.
- The modules that name `crosses-frame` or `seal_checks`, with `test_hull`, `test_frame` and
  `test_territory` (14 modules, 143 tests, 52 s): 1 failure,
  `test_hull.ShapeExampleTest.test_two_steps_and_the_docs_quotes`, a docs quote that fails on
  main alike. `test_own` was left out: the checker's run hung at its `ApplyTest` with and
  without this branch's fixes.
- Whole suite (`unittest discover`, 2681 tests): 44 failures and 1 error on this branch, the
  same 45 by name on main `5d9bf03` (docs quotes, `test_ports`' elaboration shas, `test_learn`,
  `test_link` and others). None is a router module; they fail on main alike and are not this
  track's.
- `tools/route_engines.py --short`, against `route_engines-bea9cf7.json`: 0 nets changed, 0
  shortfalls changed. 47 of 82 builds at full rate, 115 design-bound and 21 router-bound rows,
  70.6 s. Against a run of unchanged main the same day: 0 and 0. Again at `b7b6289`: 0 and 0,
  50.0 s.
- `tools/route_bench.py --short`, against `route_bench-bea9cf7.json`: 0 jobs changed, carriers
  and verdicts alike, 2.7 s then, 2.4 s now. 10 of 17 jobs at full rate, 20 design-bound and 3
  router-bound rows. Again at `b7b6289`: 0 jobs changed, 2.6 s. 60 more runs while the whole suite ran in another worktree: 0 jobs changed
  in each, so the bench does not move with load or with a neighbour's tests.

### Tests changed

- `tests/test_hands.py`: one cleanup added in the `Codebase` helper. No expectation changed.
- `tests/test_state_leaks.py`: new; two tests added and `test_circuit_stack` put in the
  one-process test in `b7b6289`. No test was weakened.

### Where the task and the plan were off

- The task named `test_circuit_stack` as the module that leaves the state. It leaves none. The
  snapshot is left by `test_bob_inserters` and `test_hands`, the file is written by
  `test_compile_once` itself while that snapshot stands, and the victim is the next process.
- `0ff61c3` (the sizing put back) closed a real leak but not this one, as its message says.
- Step 7 says "the per-call module globals in `route.py` become one settings object". The
  global that caused this is in `fkcore/avail.py`, and `ribbons._UG`, `fluid_route._LAY` and
  `_STANDING`, `lanesearch.COSTS` and `steiner._SOFT` are per-call state outside `route.py`
  too. `docs/notes-50-globals.md` has the table.
- `route_layout` sets eight of those before its `try:` (4243-4272), so an exception there
  leaves them set. Read from the code, not seen in a run.
- The session scratchpad is shared by the parallel tracks: a `bench1.json` of mine was
  overwritten by another track's run, and its diff read as 12 jobs changed until the file's
  date gave it away. Results belong in a folder named for the track.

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
