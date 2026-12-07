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
