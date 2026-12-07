# 5.0 step 2: where it stands, and how to take it on (handover, 2026-12-06)

For the worker who takes step 2.3b onward. Read first:
- `..\assessment-20261206\PLAN-ROUTER.md`: step 2, its block "Added 12-06 (Rory): inserter
  options, searched", and step 5, the effort ladder;
- `docs/DESIGN-LANE-ROUTER.md` section 7;
- the step 1 to step 2 sections of `docs/notes-50-bench.md`.

Every run here is on the worktree's own kernel. Build it with `python tools/native_build.py`
in a new worktree, or the tree silently runs Python on an old pip kernel. Measure every step
with `tools/route_engines.py --diff tools/baselines/route_engines-5.0-step2.json new.json` and
`tools/route_bench.py --diff tools/baselines/route_bench-5.0-step2.json new.json`. Run the
router test modules in one process as well, since order leaks have been seen:
`tests.test_route* test_lane* test_m2m test_pair* test_ribbons test_stacks test_smelter_array
test_net_contract test_native test_compile_once test_direct_share test_burner_row test_routed
test_carry test_handopts`. That is about 3 minutes; run it in the background.

## 1. Done

| sha | branch | what |
|---|---|---|
| `a19dcde` | on main (via 667dee3) | design note, DESIGN-LANE-ROUTER section 7 |
| `e1ec3c2` | on main | machine-to-machine links found by the lane search (`lanesearch.hand_moves`, `hand_link`, `hand_plan`, `_direct_links`; `route._direct_rest`, `_old_with_links`); `_direct_plan`, `_direct_pair`, `_direct_link`, `_direct` gone |
| `ccc91d5`, `87da06a` | on main | step-2 baselines (`tools/baselines/route_*-5.0-step2.*`) and notes |
| `e43731d` | `claude/router50-step2b` | `fkcore/handopts.py` + `tests/test_handopts.py` (18 tests): the inserter options stage, with its settings object; not wired in |
| `22ede99` | `claude/router50-step2b` | `LaneTree.lost_lanes`: one pass replaces `_tree_entries`' trial propagations on a lossy stem (checked against the trials over the whole tally and bench: 0 disagreements; tally and bench unchanged) |

Not on step2b:
- `claude/router50-step2-wip3` (`d2ebce6`): 2.3 as first tried, one count from flow. It is
  not green; section 4 says what to keep from it.
- `claude/router50-step2-balance` (`a692637`): drop-lane balancing for plain nets. It is red
  on its own; see section 3e.

**Machine to machine (`e1ec3c2`).**
- `_direct_links` offers every pair of a driver machine and a consumer machine of a lane job a
  link: the inserter move with no belt, the cheapest leg there is.
- The belt tree is then searched for the ends the links leave apart. A link between two ends
  the tree joins anyway is not laid. `job.shared` pairs (another net's hand) count as linked.
- `_direct_claims` stays: with it off, direct goes 139 -> 125, with 14 mall-test nets losing
  their hands to earlier nets' belts. It is a cross-net order question, steps 3 and 4.

**`fkcore/handopts.py` (`e43731d`).**
- `options(flow, rates, prices, room, settings)` returns `[Option]`, cheapest first.
- `Option.hands` is `((type, count), ...)`; `Option` also has `rate`, `price`, `count`,
  `near()`, `far()` and `as_dict()`.
- Only minimal sets are listed: take one hand out and the set falls below the flow.
- The count per reach is bounded by `room` = `room_of(w, h)`, `{1: near tiles, 2: far tiles}`:
  12 and 12 for a 3x3.
- A type that another type of the same reach beats or ties on rate and price is dropped; on a
  tie the lower rung (`RUNGS`) stays. At hand 1, bulk is dropped for fast.
- An unknown flow gives one hand of each surviving type.
- `rates_of(cat, names, hand, bulk_hand, onto_belt)` wraps `lanes.inserter_rate`.
- `Settings(types={name: Choice}, far=Choice, count=Choice)`, where
  `Choice(mode="auto"|"off"|fixed, weight=1.0, accept=False)`.
  - `allowed(name)`: off removes a type; a fixed type keeps only itself; far off removes
    long-handed inserters.
  - `weight(name)`: multiplies the price; a long hand's weight times the far row's weight.
  - A fixed count keeps only the options of that size.
  - `accept` is carried but unread; step 5's ladder reads it.

## 2. What (b) to (e) are, as I would build them

### (b) The search takes the option list

Data:
- `lanesearch.Tap(name, rect, nets, options, rates, reject=(), need=None)`.
  - `options`: `[handopts.Option]`, cheapest first.
  - `rates`: `{hand name: items/s}`, for the partial report.
  - Drop `k` and `inserters`; the hand names are the options' types.
  - Keep a `TapSink` only for `taps_at` and `h`. Make it with `k = max(o.count for o in
    options)` and `inserters` = every type in the options, ordered short first.
- `Tap.pick(path, tree, option)`: walk the path's tail, newest first (tail length
  `6 + 4 * (count - 1)`, as `TapSink.pick`). At each tile take one hand from `taps_at` whose
  type the option still lacks: near first, a long hand only for the option's far quota. Stop
  when the quota is met. The result is a list of `(q, name, direction, goal name, arm)`.
- `Tap.best(path, tree)`: the first option, in price order, whose `pick` meets its quota, as
  `(option, hands)`, or None.

The leg has to price the option it meets. This is the one kernel change.
- Today `_tap_goal` returns a bool, and the leg returns at the first goal state it pops, with
  no tap price in its cost (step 1b's open item).
- Change it to: on a hit, push a terminal pseudo-state `("tap", i)` at `gs + option.price`,
  and return when that state is popped.
- Python: `_leg_py` gets a second heap entry kind. Native: `lane_astar`'s `tap_goal` callback
  returns the price (float) or None, and the kernel pushes the terminal the same way.
  `FK_NATIVE=check` must agree.
- Until the kernel has it, run legs that have tap goals in Python (`_leg` can force that), so
  parity never breaks.
- Without this, a goal that accepts any option takes the shortest path with whatever hands it
  ends with: often long hands where today's two passes (`for hands in _HANDS`) lay fast ones.

Callers:
- `_attach`: `got = goal.pick(path, t, opt)` for the option that `best` found. If it is None,
  return None, as today's "its hands no longer fit".
- `_leg_clear`: the same `best` replaces `goal._sink.pick`.

Route side (`route._lane_job`):
- For each tap: `options = handopts.options(_NEED.get((net, key, "in")), take,
  {fast: COSTS["tap"], long: COSTS["long_tap"]}, handopts.room_of(w, h), SETTINGS)`.
  `take = handopts.rates_of(cat, _HANDS[-1], *_HAND_SIZE)`, the hands the router lays now, at
  the force's hand sizes. Widen to every type the force has (from `avail`) only as a separate,
  measured commit: it renames hands in every bench job and in many tests.
- Mall machines have no `_NEED` entry, so they get one-hand options and lay one hand of any
  type. Keep it that way: wip3 found that a mall flow of "one fast hand" made a long hand a
  third of a link.
- The `for hands in _HANDS` loop and the `fit` ladder go; the options carry both.
- `_tap_counts` stays only as the producer of `_NEED`, and of `_TAPS` for the old engines.
  `_sizing_hand` stays for `_HAND`, which `_link_k` and the old engines read.
- `SETTINGS`: one module-level `handopts.Settings()` in route, defaults only.

Tests for (b):
- In `tests/test_route_taps.py`, or a new `tests/test_hand_options.py`: a 3x3 assembler asked
  for 10/s.
  - With `route --hand inserter`: 12 plain hands round it. Pin the hand with
    `route_layout(pinned_hand=)`.
  - With fast available: 4 fast hands.
  - With the far row forced by blocking the near ring: long-handed rows.
- Mall cases keep one hand a link: `test_route.SeveralDriversTest`'s compact and early malls
  are green today and must stay so.
- The 11-23 landfill case: 20 stone drills at 10/s into one assembler, written as `Assembler`
  plus nets, and as one drill net against a belt port. The tap gets the same option however
  it is written.
  - The `Stack<cell=AsmCell1>` form is bounded by its 7x3 frame (3 tiles). It should report
    the cheapest meeting option and its frame as the blocker, per (d).
  - The `AsmRow` form lays its own feeder (a template, outside the router).

### (c) The perimeter: reserve by arithmetic, for nets on the same machine only

This is a stand-in until step 4's negotiation prices those tiles.
- Nets on one machine are routed as separate lane jobs, one after another, so the reserve
  lives in route.
- Before net A routes, for each machine M that A taps, take the cheapest option of every net
  on M not yet laid (`added`) and sum their `near()` and `far()`. That gives
  `Tap.leave = {1: n_near, 2: n_far}`.
- `Tap.pick` refuses a hand that would leave fewer free tiles in its ring than `leave` asks.
  Free means `tree.free`, counted over `room_of`'s ring tiles of M.
- Where A then has no option, run A again with `leave` empty, and report "took the tiles
  <later net> needs on M".
- Test: one 3x3 assembler on two nets at 6/s each with plain inserters only (7 near hands
  each, 14 > 12). Without the reserve the first net takes 7 near tiles; with it, the second
  net still gets an option (near plus far).

### (d) No option fits: the best partial set, and a report line

- When `best` is None at every reachable end, `_route_net`'s leg fails today.
- Instead: a last leg whose goal test accepts any non-empty pick (count mode, one hand).
  Lay the partial set that carries the most rate. Record on the tree
  `tree.short[goal] = (cheapest meeting option, carried, why)`.
- For "why", name the first blocker counted over M's rings: tiles of the frame,
  `grid.blocked`, another net's carriers (by owner key), this net's own belt.
- `route._lane_job` appends "short: <name> gets <carried>/s of <flow>/s; <option> would meet
  it; blocked by <why>" to the net's report line. The judge's `too-thin` stays the rate check.
- Test: a 1x1 chest asked for 6/s from one straight belt (the bench's `many_to_one` shape).
  Expect the partial set and the report line naming `{fast: 3}`.

### (e) Settings

- `route.SETTINGS = handopts.Settings()`, read by (b). There is no build-script word yet;
  step 5 adds those and the ladder.
- Pass the settings into the compile-store key: `unit_parts`' settings tuple at
  `route.py` ~5186, `settings = (tuple(_HANDS), ...)`. Otherwise a changed setting would reuse
  stored units.

## 3. What to keep from wip3 (`d2ebce6`), and what not

- **a. `Tap.flow`, `rates`, `carried`, `enough`, `pick` (count until the flow is carried).**
  Superseded by options; the structure of `pick` is reusable for the per-option quota.
- **b. `LaneJob.flows` and `put`, `_drivers`, `_drops_of`.** Reusable for the drivers' side:
  expand a source into the drops its put-side option asks
  (`handopts.options(flow_out, put rates)`). An extra drop that does not fit is a shortfall,
  not a failure (`_route_net`'s `extra` and `seen_src`).
- **c. `Tap.want`, the per-goal ladder.** Superseded by (d).
- **d. `_more_hands`, a second branch to a short machine.** Not reusable as it is: it reached
  `many_to_one`'s chest again through a splitter, which is too thin (5.2 of 6/s). It belongs
  to step 5's rung 3, a parallel hand or a splitter sharing load, with flow per branch.
- **e. Drop-lane balancing** (`src_loads`, plain `_full_lanes`, `_add_load` at joins; kept on
  `claude/router50-step2-balance` `a692637`). It is sound, but it only acts once a machine
  with k > 1 drops is a lane job. That needs `_lane_later` narrowed to consumers, which moves
  bench `green_cell`'s `cu` onto the lane search, and then `gc` is boxed in.
  - With it: CircuitRowTest at hand 2 gives 3.0 circuits/s (`test_more_hand_lifts_it` still
    asserts 2.5); tally 6 nets steiner reverse -> lane search; bench `green_cell` fails.
  - Land it together with whatever un-boxes `gc` (steps 3 to 5).
- **f. `_lanes_first` without `_lane_later`.** Only once (b) to (d) and the 1x1 wall allow it.
- **g. `lost_lanes`.** Landed (`22ede99`).

## 4. Open cases, with reproductions

1. **Bench `green_cell`, `gc` boxed in.**
   - Reproduce: `git switch claude/router50-step2-balance` (or remove `job.sources` from
     `_lane_later`), then `python tools/route_bench.py green_cell`.
   - Once `cu` is a lane job (a chest putting 3/s, k = 2 drops), its route takes the ground
     `gc` (circuits to the box) needs, and `gc` fails in both engines. The group retry
     (`in_way`) does not lift `cu`.
   - Steps 3 to 5 (hosts, negotiation, the ladder). Do not build an order guard.
2. **The 1x1 sink wall (bench `many_to_one`).**
   - Three hands into a 1x1 chest need a belt that wraps it. The leg's goal test only sees
     the path's end, and the lane state has no hand count. The old hub found the wrap.
   - Options do not change this: near and far rows give one hand per aligned belt tile.
   - `_lane_later`'s reason is narrowed to that ("k hands into a machine"). Keep it for taps
     until step 5's rung 3.
   - Reproduce on wip3: `python tools/route_bench.py many_to_one` gives too-thin.
3. **Example `shape`, m/fe fails on wip3.** Not diagnosed.
   - Reproduce: `git switch claude/router50-step2-wip3`, then
     `python tools/route_engines.py example:shape --nets`.
   - Probably the same order effect as case 1; unconfirmed.
4. **The perf trap.** On wip3's routes, spm10's `mall_out` (20 drivers into one chest, built
   as `tests.test_route.Spm10Test.setUpClass` builds it) took 38 s in `_tree_entries` trials.
   - `22ede99` removes the trials except at curves: 5 s.
   - The curves still run trials. If a curve-heavy stem shows up slow, the next piece is the
     curve's case in `lost_lanes`: a second feed turns the curve into a side-load and moves
     the feed's own lanes.
5. **The mall's long hands.** A mall flow of "one fast hand" priced a long hand as a third of
   a link, so 3 long hands went in. Mall machines must keep no `_NEED` entry, or the options
   stage gets that flow.
