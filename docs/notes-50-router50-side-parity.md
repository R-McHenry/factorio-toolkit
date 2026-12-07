# 5.0 finish, W2: the parity harness and the exact kernel version

Branch `claude/router50-side-parity`, cut from `claude/router50-finish` at 971f768. Kernel that
ran: fkroute 0.5.5, built in this worktree (`python tools/native_build.py`). No Rust changed, no
search function changed, `compiled.ROUTER` unchanged (nothing the router lays moved).

There was no `docs/notes-50-finish.md` in the worktree at 971f768; `docs/notes-50-integ.md` was
the handover read.

## What exists now

**`fkcore/lanesearch.py`** (the kernel block only)
- `KERNEL = "0.5.5"`: the one fkroute version whose `lane_astar` mirrors `_leg_py`. It replaces
  `_LEG_NEEDS = (0, 5, 5)` (a floor), which is gone; nothing else read it.
- `native_on()`: true only when `steiner._native` has `lane_astar`, its `__version__` is `KERNEL`
  as a string, the physics is taken and FK_NATIVE is not 0. An older kernel and a newer one both
  give Python legs. steiner's own floor (`_NATIVE_NEEDS`, 0.4) and `layout.native_on` /
  `territory.native_on` are as they were: this gate is the lane leg's alone.
- Whoever raises the crate's version raises `KERNEL` with it; `GateTest.test_the_kernel_is_named_
  exactly` reads `native/fkroute/Cargo.toml` and fails when the two differ.

**`tests/test_lane_parity.py`** (new; `test_lane*` is already in `router_tests.py`'s globs)
- `corpus()`: 162 jobs, the same in every process (`random.Random("<family>/<seed>")`), in
  eight families: `ends` (belt ends stated in lanes, pairs, chests, host rows with a tunnel and
  a foreign passenger), `prices` (the same under soft tiles, belt=2, a cheap long tunnel, and
  `ug_open`), `taps` (chests and belt ends into machines, `k`, a lane need, hands lists, reroute
  rounds), `options` (`Tap` options, `Put`, rates and cap, `far_last` both ways), `straight`,
  `links` (`direct=True` with arms and `link_k`), `standing` (a `Standing` row grown by taps and
  a driver), `way` (a `Way` on a pair's stem). 143 route, 19 are short (a search with no leg is
  compared too).
- `ParityTest.test_the_corpus`: each job under FK_NATIVE=check (raises at the first leg that
  differs) and under FK_NATIVE=0; `Result.key()`, each `LaneTree.key()`, order, cost, problems
  and log must be one. It also holds the corpus under 30 s of this process's own time
  (`process_time`: wall time on a machine other builders load made a false red once here).
- `CoverageTest`: over the corpus with FK_NATIVE=1 and `_leg_py` forbidden, every leg ran in the
  kernel, more than 300 found a path, every path move code (STEP, JUMP, STUB, ENTER, RIDE,
  LEAVE, ATTACH) and an exit state is on some path, every family found legs, and the trees hold
  start, drop and stub roots, taps, links, rides, side-loads and splits.
- `PlantedTest`: `planted(old, new)` recompiles `_leg_py` from its own source with one piece
  changed; 15 such changes (`PLANTS`) are each caught by the corpus. `test_the_source_unchanged_
  passes` holds that the recompiling itself changes nothing.
- `GateTest`: versions one patch below and above `KERNEL`, a short version, garbage and no
  kernel all give `native_on() == False`; with a stale kernel no native leg runs in any mode.
- Skips: `ParityTest`, `CoverageTest` and `PlantedTest` skip in `setUp` unless `ls.native_on()`,
  with the reason naming the fkroute found and its path.
- `python tests/test_lane_parity.py --list` prints the corpus, a line a job.

**`tools/route_bench.py`**
- `engine()` and the header: `route_bench: 19 jobs, budget 97 s, legs by fkroute 0.5.5`, or
  `legs by python (fkroute 0.2.0 found, lanesearch wants 0.5.5)`, `python (no fkroute; ...)`,
  `python (FK_NATIVE=0)`. `--json` keeps it as `engine`; `--diff` prints a line when the two
  files' engines differ.

## Done-when, as measured here

- The corpus alone (check + Python): 10 to 16 s wall depending on the machine's load; the whole
  test file 22 to 23 s, 9 tests.
- A planted one-line change in the real `_leg_py` (`+ 0.001` on a step's price, file edited and
  restored): `test_the_corpus` fails from `ends/0` on. The 15 plants in `PlantedTest` cover the
  same from inside the suite.
- A stale pip fkroute is real on this laptop: site-packages holds fkroute 0.2.0. With the tree's
  `fkroute.pyd` moved aside the bench header read `legs by python (fkroute 0.2.0 found,
  lanesearch wants 0.5.5)` and the parity file reported `OK (skipped=7)` (the three comparing
  classes and the two gate tests that need a kernel). Moved back: `legs by fkroute 0.5.5`.
- `route_bench --short` before and after: 19/19 routed and connected, 14/19 at full rate, root
  shortfalls 3 design-bound and 1 router-bound (alongside's hand), 16 following; 5.0 s of 97 s.
  Unchanged, as expected: nothing here touches a search.

## What the test stage should show

- `tests.test_lane_parity`: 9 tests OK with the kernel built; with none, 2 OK and 7 skipped.
- Tally, suite and bench figures: no movement from this item.
- Any builder who changes `_leg_py` without the kernel (a Python-only move) makes
  `test_the_corpus` red wherever a corpus job takes that move, and `FK_NATIVE=check` raises in
  the router modules. That is the harness working. Until W17 ports the move, the honest state of
  that branch is `_leg` not handing such a leg to the kernel (returning `_UNSUPPORTED` from
  `_leg_native` for the jobs that use it), not a lower `KERNEL`.
- `PLANTS` matches text in `_leg_py`. `planted()` raises LookupError when a line it names is no
  longer there exactly once, so an item that rewrites one of those lines sees
  `test_every_plant_is_caught` error on that plant: update the plant's text to the new line.

## Found on the way

- **`ug_open` reaches the two legs by different roads.** `_leg_py` reads it from the tree's
  costs (`route(costs=...)`), the kernel from `steiner.COSTS` when the native grid is built
  (`steiner._native_grid`). Set in one and not the other, the legs differ. The corpus sets both,
  as `route.py` does through the global; a `LaneJob` routed with its own costs dict would not be
  mirrored. W3 (RouteCtx) or W17 is where that becomes one source.
- **Changes the corpus cannot catch because they change nothing** (tried, each ran all 162 jobs
  with no difference, and each has a reason): the order `for nd in range(4)` runs in (the heap
  orders equal entries by state, and one state pushes each neighbour state once); a belt end met
  from behind (its front tile is in `sp.extra`, closed to the leg); `gs > g.get(st)` on a popped
  entry (a stale entry is always popped after the better one closed the state).
- **Two changes it does not catch and I have no proof they change nothing**: `if nt in
  sp.taken` dropped (riding into a tile the net rides already; such a state seems always dearer
  than the start standing there, but the lanes are part of the state), and the tree's own tunnel
  spans dropped from the jump test (`span & tspans[d % 2]`; needs a leg that tunnels along a
  tunnel of its own tree). No corpus job puts either on a cheapest path. W17's wire corpus is
  the place for a hand-made job each.
- Slower plants left out of `PLANTS` to keep the file short, all caught: `st in no_turn` dropped
  (ends/21), a Fixed tile passed through (prices/16).

## Left undone

- `tests/test_lane_state.NativeParityTest` still skips on `steiner._native` having `lane_astar`,
  not on `ls.native_on()`: with a kernel between 0.4 and 0.5.4 on the path its
  `test_random_fields` compares Python with Python and passes (its `test_the_leg_runs_native`
  does fail there). Not my file; one line (`@unittest.skipUnless(ls.native_on(), ...)`) fixes
  it, or the class goes once this corpus is trusted, since the corpus covers its fields.
- `tools/router_tests.py`'s module map (`"lanesearch": [...]`) does not name `test_lane_parity`;
  the `test_lane*` glob runs it in the router tier all the same.
- The corpus is Python-built jobs, not wire jobs: `LaneJob.to_wire` and `tests/data/lanejobs` are
  W17's, which is to move this corpus onto them (at least 60, every start and attach kind).
- Python-only moves: none added by this item.

## Second sitting (the first was cut off by a usage limit)

The first sitting had committed the three files (3f9cfe5) and left two things uncommitted: these
notes, and the corpus's 30 s bound moved from wall time to `process_time`. Both are committed
now; nothing else changed. The spine (`claude/router50-finish`) was still at 971f768.

Measured again on the committed tree: import check ok (`KERNEL` 0.5.5, `native_on()` true,
Cargo.toml 0.5.5); `tests.test_lane_parity` 9 tests OK in 18 s; with the tree's `fkroute.pyd`
moved aside the bench header read `legs by python (fkroute 0.2.0 found, lanesearch wants 0.5.5)`
and the parity file `OK (skipped=7)`; moved back, `legs by fkroute 0.5.5`. `route_bench --short`
before and after: 19/19 routed, 14/19 at full rate, root shortfalls 3 design-bound and 1
router-bound, 16 following.

## Third sitting

The tree was clean at 5f964fd and the spine still at 971f768; nothing was left to build. Checked
again: import ok (`KERNEL` 0.5.5, `native_on()` true), `tests.test_lane_parity` 9 tests OK in
22 s, bench header `legs by fkroute 0.5.5`, `route_bench --short` 19 jobs, 14/19 at full rate,
root shortfalls 3 design-bound and 1 router-bound, 16 following.
