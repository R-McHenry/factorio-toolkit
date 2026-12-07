# 5.0: the router tests in tiers (`tools/router_tests.py`)

Router workers spent 80 to 90% of their wall time waiting on shell runs (one builder: 198
minutes, 162 of them shell, 28 the model), almost all of it the router test modules in one
process (2 to 3 minutes on a quiet laptop, several times that with four agents running it at
once) and the tally. `tools/router_tests.py` lets a worker pick its seconds first.

## The tiers

    python tools/router_tests.py --smoke                      # ~10 s
    python tools/router_tests.py --changed                    # what the branch touches, ~15-45 s
    python tools/router_tests.py --full                       # every module, ~40 s
    python tools/router_tests.py --one-process                # ~3 min, once before a report
    python tools/router_tests.py --full --plan                # the estimate; runs nothing
    python tools/router_tests.py --changed --budget 30        # refuse if over, kill if it runs over

- **The modules.** The router set is the notes-50-step2 one-process set (`test_route*`,
  `test_lane*`, `test_m2m`, `test_pair*`, `test_ribbons`, `test_stacks`, `test_smelter_array`,
  `test_net_contract`, `test_native`, `test_compile_once`, `test_direct_share`,
  `test_burner_row`, `test_routed`, `test_carry`, `test_handopts`) plus `test_router_keep`,
  `test_route_review50` and `test_steiner_split_tap`. That is 35 modules and 365 tests.
- **`--smoke`.** A fixed set of 37 tests in one process. Together they touch every one of the 39
  engine paths the suite touches: each engine's routed, failed and not-applicable outcome, as
  `route_engines.py`'s hooks see them (lane search, fit, direct hands, the three tree modes, the
  hub, pairs, m2m, ribbons, seeds, patches, every "laid by" label, and a failed net). They are
  picked greedily by seconds per new path. Then the cheapest test of each module not yet in the
  set is added, where it costs at most 1 s. 33 of the 35 modules are in it: test_m2m's and
  test_net_contract's cheapest tests stand behind a slow class set-up. `test_native` and
  `test_lane_state` call the engines directly, without `route_layout`, so the hooks see no paths
  for them; smoke holds one quick test of each.
- **`--changed`.** Takes the files changed against main (`git diff --name-only main...HEAD`,
  plus uncommitted and untracked files; `--files` names them instead) and maps them to modules:
  - a changed router test module runs itself;
  - a source file maps to areas (`FILE_AREAS`); `route.py` maps by the section its changed lines
    are in (`ROUTE_SECTIONS`: the ground, promotion, trees, the hub, both lanes, the judge,
    patching, and the rest is all of routing);
  - an area maps to the modules whose tests touched its engine in the timing table, plus its own
    unit tests (`AREA_MODULES`);
  - a source file the table does not name maps to the router modules that import it.

  The other modules' smoke tests run too. A lanesearch.py change runs 33 of the 35 modules: every
  routing test lays nets with the lane search, so for that file `--changed` is nearly `--full`.
  Smaller files give smaller sets (estimates):

  | changed file | what runs | estimate |
  |---|---|---|
  | `handopts.py` | 1 module + 36 smoke tests | 10 s |
  | `m2m.py` | 1 module + 36 smoke tests | 15 s |
  | `pairs.py` | 10 modules + 27 smoke tests | 15 s |
  | `route.py`, from `--files` (no lines, so all of routing) | 28 modules + 6 smoke tests | 22 s |
- **`--full`.** One process per module, slowest first, `--jobs` at once (cores minus 2: 18
  here). Each job's timeout is 3x its timed seconds beside the others, plus start-up.
  - A module over 20 s runs as chunks of about 15 s: `test_native` in 4,
    `test_net_contract` in 3, `test_lane_state` in 2. A chunk is a class, or a class's tests where the class is
    long. The last chunk runs the module less the other chunks' tests, so a test added since the
    table still runs.
  - `test_route_cost` (see "The flaky one") starts beside at most two other jobs, and the pool
    fills when it is done.
  - It prints a line per job, a total, and any test whose pass/fail differs from the timed
    one-process run.
- **`--one-process`.** Today's run: every module in one process, in name order. It is the only
  run that catches state leaking between modules (the compile_once/twin leak was one), so run it
  once before a report, not on every edit.
- **`--budget SECONDS`.** Works with every mode. A mode whose estimate is over the budget is
  refused (exit 2) with the modes that fit, e.g. `Fits: --smoke (7s), --changed (10s)`. A run
  that goes over is killed, with its process tree (exit 3), and every job that did not finish is
  named.
- **Busy.** `--full`, `--one-process` and `--time` register in
  `%LOCALAPPDATA%\fk-router-tests` (one file per process, dropped when the process is gone).
  Another of them started meanwhile prints what is running, where, and for how long, then:
  - waits (`--if-busy wait`, the default);
  - exits with status 4 (`--if-busy exit`);
  - or runs anyway (`--if-busy go`).

  `--smoke` and `--changed` only print the note ("times will be longer"). Child processes start
  with `CREATE_NO_WINDOW`. A plain `python -m unittest` run by hand is not seen.
- **The table.** `tools/router_test_times.json`, rewritten by `--time` (about 5 minutes): every
  test's seconds, status and engine paths from one one-process run with the hooks on. It also
  holds:
  - class set-up and module import seconds;
  - the smoke set, and its seconds measured cold;
  - one `--full` run's seconds (`--calibrate` alone), which sets the timeouts and the estimate.

  Refresh it after adding slow tests or a module; a module it does not know is estimated at 30 s
  and says so.

Exit status: 0 all passed (expected failures count as passed), 1 a failure or a job that did not
finish, 2 refused by the budget, 3 killed over the budget, 4 busy.

## How a worker might use them

What tends to work, from tonight's numbers:
- **While editing:** `--smoke` (10 s) after each edit that should not change routing, or
  `--changed --budget 60` after one that should.
- **Before handing back a branch:** `--full` (about 40 s), which gives the same pass/fail as one
  process. Use `--if-busy wait` (the default) rather than `go`: two full runs side by side each
  take about twice as long.
- **Once, before a report that quotes test results:** `--one-process` (about 3 min). Run it in the
  background and do something else.
- **Set the budget first.** `--plan` prints the estimate, and `--budget` refuses what does not
  fit. A worker that wants 30 s runs `--changed --budget 30` and learns at once whether it fits.

## Numbers (laptop, 2026-12-07)

All with outside load: a `pip install` and a camera server held about half the CPU through the
evening, so a quiet laptop is faster. One-process timings of the same tree moved between 185 s
and 329 s with that load.

| | before | after |
|---|---|---|
| smoke | (none) | 7.2 s cold in `--time`; 9.9 s and 13.6 s from the command line; 37 tests |
| changed, lanesearch.py only | the one-process run (222 s) | 44 s: 33 modules in 39 jobs, plus 2 smoke tests (356 tests) |
| full, 18 jobs | (none) | 38.5 s, 365 tests, same pass/fail as one process; 35.2 s and 36.4 s in other runs |
| full, whole modules, 18 jobs | | 87 s (the first version, without chunks) |
| full, 8 jobs | | 50 s |
| one process | 222 s (`python -m unittest`, 365 tests) | 196 s (the same through the tool) |

- **The ceiling.** `--full` is bounded by `test_lane_state.NativeParityTest.test_random_fields`
  (30 to 43 s alone), a single test the chunks cannot split. With 18 jobs a module runs 1.9x
  its one-process time beside the others; with 8 jobs, `--full` was slower (50 s).
- **Checked:**
  - a refused budget (exit 2, with what fits);
  - a run killed over its budget (`--smoke --budget 8`: killed at 8.6 s, exit 3, 16 of 37 tests
    done and the job named);
  - a busy exit (status 4, naming the pid, the folder and the minutes);
  - a busy wait (it waited 50 s for the other `--full`, then ran).

## The flaky one

`test_route_cost.RouteLayout.test_redgreen_dear_belts` gives `[367, 299]` against `< 293.6` now
and then, wherever it runs. It failed:
- in the plain `python -m unittest` baseline;
- in 1 of 1 `--full` runs with 17 modules beside it;
- in 1 of 4 runs with 2 beside it;
- in 1 of 2 runs where it ran alone.

It routes redgreen twice and depends on the router's `GROUP_BUDGET` (3 s) retry finishing, so
load decides it (notes-50-bench says so for `FK_NATIVE=check`). The tool marks it as known flaky
where it fails, and still counts it.

## The 15 slowest tests (one process, 01:25 table)

| s | test | slow for a reason worth fixing? |
|---|---|---|
| 29.9 | `test_lane_state.NativeParityTest.test_random_fields` | yes: 120 random fields, each searched twice (kernel and Python); the Python search is nearly all of it. Seeds 0 to 79 are the fields `RandomFieldsTest` below searches in Python again. |
| 14.1 | `test_lane_state.RandomFieldsTest.test_the_search_and_the_judge_agree` | yes: 80 fields searched in Python, the same 80 the test above already searched. One shared Python result per seed would save about 14 s; asserting `routed > 30` and `met > 60` needs far fewer than 80 fields. |
| 12.0 | `test_native.NativeParity.test_entities_out` | yes: 120 seeds x 4 case kinds (480 Python grows) to prove the kernel hands back entities. The same cases are grown again by `test_random_fields` (200 `_case`), `test_reversed_and_ordered` (150), `test_taps_30` (200) and `test_m2m_left_taps` (150). |
| 10.0 | `test_native.NativeParity.test_fed_tiles` | yes: 150 seeds with 40 fed tiles each, Python and kernel. |
| 8.1 | `test_m2m.BigTest.test_twenty_four_to_twenty_four` | no: one 48/s hourglass is its point (22.7 s in the first timing). |
| 6.8 | `test_native.NativeParity.test_taps_30` | as `test_entities_out` (200 seeds) |
| 6.6 | `test_native.NativeParity.test_reversed_and_ordered` | as `test_entities_out` (150) |
| 6.2 | `test_native.NativeParity.test_soft_ground` | as `test_entities_out` (150) |
| 5.6 | `test_native.NativeParity.test_m2m_left_taps` | as `test_entities_out` (150) |
| 5.5 | `test_native.NativeParity.test_random_fields` | as `test_entities_out` (200) |
| 5.1 | `test_net_contract.HandEditTest.test_a_hand_edited_net_file_is_read_after_a_committed_build` | no: two whole redgreen builds through `flow.run`, which is the contract under test. |
| 4.1 | `test_net_contract.HandEditTest.test_an_untouched_design_keeps_the_committed_routes` | no, as above. |
| 4.0 | `test_lane_reroute.RerouteKeepsHands.test_fuzz` | no: capped at 4 s of random jobs by design. That also means it checks fewer jobs under load. |
| 3.4 | `test_route_cost.RouteLayout.test_redgreen_dear_belts` | no: two routes of redgreen (the flaky one above). |
| 2.5 | `test_native.NativeParity.test_walk_and_hubs` | no |

**Summary.** The parity fuzz tests are where the seconds are: 9 of the 15, 97 of the 185
seconds. They prove kernel and Python agree by running the Python search on hundreds of random
fields, test by test, regrowing the same fields. A seed count sized to what each asserts (they
count kinds like `k>1 > 5` and `routed > 30`), or one cached Python result per field shared
between the tests, would take most of it away. None of them routes a whole design. The rest of
the slow list is whole builds that are the point of their tests. Not rewritten here.
