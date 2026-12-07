# Router 5.0 finish, W1: the gate tool, the carriers baseline, the classifier (12-07)

Branch `claude/router50-side-judge`, cut from `claude/router50-finish` at `971f768` and merged
with it again at `d5ea492` (W3's RouteCtx), so the numbers below are of the tree with W3 in it.
Kernel fkroute 0.5.5. Tools and tests only: nothing in `fkcore` changed, so `compiled.ROUTER`
and the kernel version stand. No Python-only move.

Two builders worked on this item. The first was cut off after the classifier and the carrier
counts (`515a82f`); the second (these notes) wrote the gate tool, made the baseline, added the
bench job and the tests.

## What exists now

| file | what |
|---|---|
| `tools/route_done.py` (new) | The gate. Runs the tally (`route_engines.py --short`) and the bench side by side, prints the four distances and the bridge count, one whole number each. `--bridges` alone reads the source in under a second. `--tally T.json --bench B.json` judges two runs already made. `-v` lists every root, the carriers table and where each bridge is defined. `--json`, `--keep DIR`. |
| `tools/route_engines.py` | `count_carriers` per build into the JSON (`carriers`, JSON version 2): belts, underground ends, splitters, inserters, pipes. `--carriers BASE.json` and `--diff` of two version-2 runs print each example against the baseline (`carriers_report`, `carriers_against`). The `failed` nets of a build are handed to the classifier. |
| `tools/shortfall.py` | The classifier names where a root's items stop (the first builder's work; see below). `named(row)` and the headline's `unnamed` count. |
| `tools/route_bench.py` | A 20th job, `hourglass`, budget 8 s. |
| `tools/baselines/route_engines-4.3.0-carriers.json` and `.txt` | The tally at `cf7bdb6` with carriers and shortfalls, made in the scratch worktree `.claude\worktrees\router50-base430` (detached at `cf7bdb6`, its own kernel 0.5.2 built there) with this branch's `route_engines.py` and `shortfall.py` of `515a82f` copied in. 82 builds. |
| `tools/baselines/route_done-5.0-w1.json` and `.txt`, `route_engines-5.0-w1.json`, `route_bench-5.0-w1.json` | The gate's first run on this tree, with the tally and bench runs it read. |
| `tests/test_route_done.py` (new) | 10 tests on made-up runs: the bridge scan, each distance, the exit status, the carrier count by kind, the hourglass job's shape. No routing; 3 s with imports. |
| `tests/test_shortfall_rows.py` (new) | 4 tests that route bench jobs (`sink_bound`, `corridor_bound`, `hourglass`, `alongside`, `green_cell`) and read the classifier's rows. 2 s. |
| `tools/router_tests.py` | One line: `tools/route_done.py` in `FILE_AREAS` (a tool, no area). `test_route_done` matches the list's `test_route*`; it has no entry in `router_test_times.json` yet. |

## The gate's numbers at this head

    route_done: nets 0, router-bound 98, carriers 5, bench 0; bridges 20: not done

The same line on three runs (62 to 69 s each; 83 to 86 s when other builders' runs loaded the
laptop; the tool's budget is 120 s and a run of the tally or bench is killed at 112 s).

| distance | number | what is behind it |
|---|---|---|
| 1 nets | 0 | 987 of 990 tally nets routed. The 3 are made to fail by their tests (`ASKED_TO_FAIL` in the tool). A source that does not build and a build the rate judge cannot read also count here. |
| 2 router-bound | 98 | 96 roots in the tally and 2 in the bench (`alongside`, and the new `hourglass`), at 38 places: one hand at capacity is often the root of several nets' rows (`~feed/i3` in belt-switch is 9 rows, `~take/i0` 13). 0 name no element. |
| 3 carriers | 5 | Examples above 4.3.0 in belts + underground ends + splitters: compact-mall +26, red-chain +9, shape +2, library-lines +1, steam +1 (39 carriers). 9 examples are below. Inserters are up in one, plastic-cell 14 to 18, where the example's rates went from 14.70/20.00 to 15.75/17.00. |
| 4 bench | 0 | 20 jobs, 4.4 to 9 s of 105. |
| bridges | 20 | All 20 names are defined: 17 in `route.py`, `TapSink` and `DropSink` in `steiner.py`, `LeftTap` and `route` in `m2m.py`. `--bridges` prints file and line. |

How each is counted, where a choice was made:

- **Distance 2 is every router-bound root nobody has put a reason to.** The plan's words are
  "at zero or each one named". Nothing in the router gives a reason yet (W13 does), so today
  the number is all of them. A reason put by hand goes in
  `tools/baselines/route_done-named.json` as `{"SOURCE#BUILD NET:ITEM": "why it stays"}`; the
  file does not exist, and the tool says when an entry no longer matches a root. When W7 and
  W13 give rows a verdict of their own (accepted, gave up at rung N), `roots_distance` is the
  one function to change.
- **Distance 3 follows the lead's reading:** belts, underground ends and splitters are the
  number; inserters are printed apart with the rate before and after. An example in the
  baseline that the tally no longer builds counts as one above.
- **The made-to-fail net** (`test_a_world_net_never_lifts...` `top`) is left out of distance 2
  as it is out of distance 1. The tally's own headline still counts it (97 there).
- **Bridges are found by reading the source** (`ast`), any depth, so a nested `def _leave`
  counts and a name in a comment or a string does not. `m2m.route` counts only at the top of
  `fkcore/m2m.py`.

## The classifier (first builder, `515a82f`)

`tools/shortfall.py` no longer ends a router-bound root at "nothing at capacity", "used up
upstream" or "output backs up: no machine takes X". It walks the judge's lane graph to where
the items stop and names that connector with its tile:

- up from a short consumer along the edge the design asks most more of than it carries
  (`_lost`), else by topology (`_flow_up`): a connector at capacity, the hand that takes the
  items ahead (`taken upstream`), a carrier nothing feeds, or a driver that puts out less
  (`driver short`);
- down from a consumer whose output has nowhere to go (`_blocked`, `_backs_up`): the nearest
  connector at capacity (`output stops`), or a lane full of another net's items (`full of
  other items`);
- a row whose ends the layout does not hold is `not placed` (design); a net the router failed
  is `not routed` with the router's reason.

At this head the tally's router-bound roots are: hand 32, output stops 23, taken upstream 20,
full of other items 16, driver short 3, lane 1, splitter 1, not routed 1. The 5.0-integ
baseline text had 82 lines with one of the three old texts; this run has none.

With the same classifier 4.3.0 has 109 router-bound roots in 82 builds
(`route_engines-4.3.0-carriers.txt`); this head 97 in 88 builds.

Not checked by me: the `taken upstream` rows that read "takes 0.50/s where 0.50 is asked".
The hand named takes exactly its ask, so the row names where the items go, not a fault of that
hand. W7's cut should say which element to widen for these.

## The hourglass job

Budget chosen first: 8 s, the bench's dearest. Then the size: 10 producers at 2/s to 10
consumers 20 tiles away, one net, 20/s, which is more than one belt carries. Measured on this
tree before it went in:

| routed | route | got | carriers |
|---|---|---|---|
| as the bench routes every job (no word on the call) | 0.12 s | 13.50 of 20.00 | 86 |
| `m2m=True` | 0.57 s | 20.00 of 20.00 | 101 |

So the job is short today and its root reads "lane ~plates/b9.L @(0.5,-0.5) carries 7.50/s of
14.00 required". It is the job W14's done-when names. Larger cases cost the old m2m search
4.8 s (12 to 6 at 24/s, 16 to 8 at 32/s), too near the budget for a search not yet written.
The bench routes with no ladder, so if W14 leaves `width` off by default this job stays short
with a design reason until the job itself asks for width (`Job` has no field for that yet).

## Kept aside, not part of this branch

The worktree held uncommitted work when I took it over: the classifier moved into a new
`fkcore/flowcut.py` (1,527 lines, with `judge_unit`, `cut`, `bounds`, `Short`),
`routed.solve(unit=, ents=)` with a port boundary, `maxflow.Flow.elements`, and
`tools/shortfall.py` cut down to a caller. That is W7's item and W7's files, written in the
last minutes before the first builder was cut off, and never run. I committed it unchanged to
its own branch, **`claude/router50-side-judge-w7wip` (`c7a61fc`)**, and took it out of this
tree. It is based on `515a82f`, before the merge of W3. W7's builder can read it or cherry-pick
it; nothing here depends on it.

## Left undone

- **`route_done.py` has not been run with a tree where a distance is 0 that is above 0 today**,
  other than in `tests/test_route_done.py` on made-up runs (exit 0 with all five at 0, exit 1
  with one bridge or one root left, exit 2 without carrier counts).
- **No reason is put to any root**, and the five examples above 4.3.0 are not explained here.
  compact-mall is the large one (+18 belts, +6 underground ends, +2 splitters at the same 53
  inserters and 2.50/7.96 against 2.55/7.01).
- **`docs/notes-50-finish.md` does not exist** on the spine branch or here; the notes I read
  were `notes-50-integ.md`, `notes-50-bench.md` and `notes-50-globals.md`.

## What the test stage should show

- `tests.test_route_done`: 10 tests pass. `tests.test_shortfall_rows`: 4 pass. The hourglass
  test in it asks for a router-bound lane, so it goes red when W14 lays the job at full rate
  with no word on the call: rewrite it then to ask for full rate.
- `python tools/route_bench.py --short`: 20 jobs, 20 routed and connected, 14 at full rate, 2
  router-bound roots, 0 without an element (19 jobs and 1 root before this item; the added
  root is the hourglass).
- `python tools/route_engines.py --short --carriers tools/baselines/route_engines-4.3.0-carriers.json`:
  987 of 990 nets, "router-bound roots that name no element: 0", 5 of 32 examples above the
  baseline, on this tree. Later items move these.
- `python tools/route_done.py`: exit 1 and the line at the top of "The gate's numbers", on
  this tree.


# Router 5.0 finish, W7: the unit judge, cuts, bounds and Short rows (12-07)

Same branch and worktree as W1 above, after it. Kernel fkroute 0.5.5, untouched;
`compiled.ROUTER` unchanged: the router lays nothing new and nothing in `route.py` or
`lanesearch.py` changed. No Python-only move. No bridge deleted (the item has none).

The start was the first builder's work kept on `claude/router50-side-judge-w7wip` (`c7a61fc`,
never run): cherry-picked whole, then run, corrected and finished. That branch is now a
leftover and can go.

## What exists now

| file | what |
|---|---|
| `fkcore/flowcut.py` (new) | The classifier that was `tools/shortfall.py`, moved whole, plus `judge_unit`, `UnitJudge`, `cut`, `CutEl`, `bounds`, `Bounds`, `Short`, `unit_of`. |
| `fkcore/routed.py` | `solve(..., unit=, ents=, inner=)`; `Part`, `in_unit`, `children`, `unit_entities`, `port_flows`, `port_asks`, `_boundary`; `Routed.unit`, `.ports`, `.skip`; `required(..., boundary=, lean=)`; `_ends(..., nominal=)`. |
| `fkcore/maxflow.py` | `Flow.elements`: the cut as `(key, lane, kind, tile, items/s)`, kind `hand`, `lane`, `splitter` or `belt` (both lanes of one belt on the cut are one belt). |
| `fkcore/throughput.py` | Two changes that only save time (below): `solve(required_only=)`, and an unfed sink's ask left out of an item's inputs. |
| `tools/shortfall.py` | A caller: `analyse` is the whole layout's `judge_unit`, each row a `Short.row`; the names the bench and the tally import are flowcut's. Run as a script it checks the unit judge against the whole-layout judge on the bench jobs and times both. |
| `tests/test_flowcut.py` (new) | 25 tests, 3 s. |
| `tools/router_tests.py` | `test_flowcut` in the globs and in the `judge` area; `fkcore/flowcut.py` maps to `judge`. No entry in `router_test_times.json` yet. |

### The calls

- `flowcut.judge_unit(flat, lay, cat, ents=None, unit="", ctx=None, *, inner=False, bounds=,
  margin=, failed=, name=, rr=, checks=, model=, hand=, bulk_hand=) -> UnitJudge`.
  - `unit`: a sealed module's path, `""` the top level, `None` the whole layout exactly as
    `routed.solve(flat, lay, cat)`.
  - `ents`: entities laid over the layout's by key (a route not written to `lay` yet), a list
    or `{key: entity}`.
  - `ctx`: the `RouteCtx`, kept as `judge.route_ctx` for the ladder. The judge reads no
    setting from it.
  - `model`: the design's rate model if the caller has it (`rates.solve(flat)` costs 20 ms on
    mall_cell; the ladder should solve it once per build).
  - `UnitJudge`: `asks` and `got` per `(net, item)`, `ports {port: {item: (way, asked,
    got)}}`, `short_nets()`, `met` (cheap, no classification); `rows`, `port_rows`, `shorts`,
    `short(net)`, `roots()` (classified on first use); `rr` the solve, `nets`, `secs`.
- `flowcut.cut(judge, net, item=None, flow=True) -> [CutEl(node, kind, tile, asked, carries,
  why, own)]`: connectors at capacity on the way into the net's short consumers, worst ratio
  first; then where the classifier found the items stop; then the max-flow cut of the net's
  own carriers when they could not pass the ask even alone. `own` is `router` or `design`.
- `flowcut.bounds(judge, net, item=None) -> Bounds` (a dict `source`, `sink`, `corridor` in
  items/s, with `.asked`, `.binding`, `.raw`, `.why`).
- `flowcut.Short(net, item, asked, got, reason, by, element, at, rung, would, follows, via,
  unit, port, row)`. `reason` is `design` or `router` today; `accepted`, `rung` and `would`
  are W13's to fill. `text` is the report's line.

## Where this differs from the design, and why

1. **A unit is judged over its own entities; what is sealed inside it is boundary.** The
   design says "the unit's entities with ports as boundary". For a sealed leaf that is plain.
   For a unit with sealed units inside it (furnace_column's top level holds 14 cells) the
   first version judged all 225 entities, which is the whole-layout judge and cost 470 ms. Now
   the nested units' entities are left out and their ports join the boundary the other way
   round (a nested in-port takes what the design asks through it, a nested out-port brings
   it). furnace_column's top level is 99 entities and 17 ms. `inner=True` gives the old
   reading (unit `""` is then the whole layout, row for row).
2. **What a port carries comes from the netlist: `routed.port_flows(flat, model)`.** The
   first version read the rate model's per-net figures, and the model pools nets across ports,
   so a stacked cell's `pl_in` was given the whole column's 4.32/s, filled its own `pl_out`
   and made the cell's furnace look blocked (the one row that differed on the bench). Now each
   net's item is conserved with machines at nominal utilization, a port is the unknown two
   nets share, and ports are solved from the nets with one unknown left. A port no net pins
   (an unbounded source one side, a sink without a rate the other) is INF; a port with a net
   on one side only is 0. The result is kept on the model object.
3. **Behind a boundary the machines run at nominal utilization at most; with no boundary, at
   their duty.** The whole-layout judge runs machines flat out, so a machine ahead on a belt
   takes more than its nominal share (the classifier calls those rows "upstream share",
   design-bound). With ports that bring and take exactly the nominal flows, flat-out machines
   made the solver's machine coupling take 21 to 47 rounds (module_8ports' unit: 310 ms for
   105 entities) to find that nothing is short. At nominal it is 1 or 2 rounds (18 ms). So a
   unit with a boundary answers "do the carriers as laid carry the design's nominal flows",
   and `got` never exceeds `asks` there. A top level with nothing sealed in it has no boundary
   and is the whole-layout judge unchanged, which is what keeps the bench rows identical.
   **This is a real difference between the two judges, not only a speed-up:** on a layout
   where a machine over-takes inside a sealed unit, the whole-layout judge has an "upstream
   share" row and the unit judge has none. No bench job has such a row inside a sealed unit;
   the tally has not been checked for one (see "Left undone").
4. **Two ports with nothing laid between them are joined node to node** (`_boundary`): two
   cells of a stack that meet on an edge, or a nested unit flush with its parent's edge.
   Without that the parent's judge saw col/1's ore stop at col/0's edge.
5. **Boundary rows.** An out-port of the unit, or an in-port of a nested unit, that gets less
   than its ask is a row of its own (`basis="boundary"`, `Short.port`), in `port_rows` and
   `shorts`, not in `rows`. The whole-layout judge has no such row (there the net past the
   port shows it), so `analyse` leaves them out.

## The two changes in `throughput.py`

Not in the item's file list; both leave every flow as it was and are held by tests.

- `solve(required_only=True)` (used by `routed.solve` through `required(lean=True)`): the
  required flows need no solve with capacities, and `Routed` reads only `required` and
  `required_edge` of that second solve. About a quarter of the judge's time on a job that
  settles in one round. `hands.py` and `tiers.py` call `required` as before.
- In `_solve_all`, a sink that nothing of an item can reach is left out of that item's
  demand. It got nothing either way, but its ask is an input of the memo: crossing's
  assembler has no net, lowers its ask every outer round, and each of 21 rounds solved every
  item again. crossing: 100 ms to 36 ms.

## Measured (ran)

`python tools\shortfall.py` (best of 3, laptop loaded by other builders):

    0 rows differ; every unit judge inside its time (50 ms; mall_cell 500 ms)

| job | whole layout | unit judges |
|---|---|---|
| furnace_column | 416 to 484 ms | top 17 to 25 ms; 14 cells, worst 3 to 12 ms |
| module_8ports | 36 ms | top 19 ms; unit `m` 18 ms |
| mall_cell | 384 to 428 ms | top 364 to 495 ms (no boundary: the same solve) |
| crossing | 36 to 44 ms | top 37 to 41 ms |
| corridor_bound | 32 to 39 ms | top 29 to 35 ms |
| row12 | 29 to 31 ms | top 25 to 32 ms |
| the other 14 | under 30 ms | under 25 ms |

mall_cell is under its 0.5 s but not by much, and it is the plain whole-layout solve (33
rounds of the machine coupling over 18 items, 195 entities). Nothing here makes that solve
faster except the quarter saved on the required flows. If the ladder judges mall_cell several
times per climb, that is where its time goes.

Bench, `python tools\route_bench.py --short`:

- before (at `3e49c1f`): 20/20 routed and connected, 14/20 at full rate; root shortfalls 4
  design-bound, 2 router-bound; following 15 design, 0 router; 0 without an element; 4.9 s.
- after: the same line; every job's `short` rows, rates and carriers equal field for field in
  the two `--json` files (only `wall` differs); 3.9 s.

Tests, each under 60 s, all OK: `test_flowcut` (25), `test_shortfall_rows` (4),
`test_route_done` (10), `test_routed` (14), `test_carry` + `test_lanes_check` +
`test_lane_trace` (27), `test_throughput` (22), `test_hands` (14), `test_tiers` (17). None
rewritten or deleted; no golden number moved.

## Left undone

- **The tally's rows were not compared** (the tally is the test stage's). `analyse` on the
  whole layout goes through the same classifier code, moved, and the two `throughput.py`
  changes are argued and tested to leave flows as they were, so the expectation is 0 rows
  changed; it is an expectation.
- **The unit judge was compared with the whole-layout judge on the bench's three jobs with
  sealed modules only** (sealed_module, furnace_column, module_8ports: 16 sealed units, all at
  full rate, so both judges say "nothing short"). The cases where a unit is short were made by
  taking entities out of sealed_module in `test_flowcut` (a fault inside shows in the unit and
  not the parent; a fault outside the other way round). The tally's examples with sealed
  modules that are short have not been put through both judges; `tools\shortfall.py` only
  knows the bench's jobs.
- **`port_flows` where it has to guess.** A net with two unknown ports on one side shares its
  balance evenly; a net with unknown ports on both sides, or with an unbounded end, gets INF.
  A bus port and a buffer count as unbounded ends. None of the bench's three jobs reaches
  those branches, and there is no test of them.
- **A unit's bounds are cut in its own frame** (`route.frame_shape_of(...).box`), so a sealed
  unit's corridor bound can differ in number from the whole layout's for the same net. The
  check compares net, item, basis, asked, got, verdict and `by`, not the bounds' numbers.
- **`cut`'s third part (the max-flow cut) returned nothing on every bench job**: where a net
  is short on the bench its own carriers could pass the ask if the lanes were used evenly
  (hourglass) or a hand binds first. `Flow.elements` is tested on a six-entity line; the path
  through `_flow_cut` has no test that reaches a non-empty answer.
- **`cut` lists every lane tile of a full run** (hourglass: 27 lanes of one belt, same ratio),
  the row's own tile first. The ladder wants the first; a caller that walks the list should
  know it is long.
- **W1's note on "taken upstream" rows** (a hand that takes exactly its ask is named) is as it
  was: `cut` passes the classifier's element on with `why` set to the row's reason.
- `judge_unit` solves the rate model itself when not handed one. Nothing caches it per flat.

## What the test stage should show

- `tests.test_flowcut`: 25 pass. `tests.test_shortfall_rows` 4, `tests.test_route_done` 10,
  as before this item.
- `python tools\route_bench.py --short`: the line above, `--diff` against
  `tools\baselines\route_bench-5.0-w1.json` 0 jobs changed on this tree (later items move it).
- `python tools\route_engines.py --short` against `tools\baselines\route_engines-5.0-w1.json`
  (`--diff`): 0 shortfalls changed on this tree. If a row moved, look first at whether its
  got/asked moved (then one of the two `throughput.py` changes is not as exact as argued:
  revert `required_only` first, it is the one with a second code path) or only its text (then
  the classifier's move to `flowcut.py` lost something).
- `python tools\shortfall.py`: exit 0, "0 rows differ". The times depend on the load; mall_cell
  can pass 500 ms on a busy laptop.
- `python tools\route_done.py`: its numbers as W1 left them (nets 0, router-bound 98,
  carriers 5, bench 0, bridges 20); this item moves none of them.
