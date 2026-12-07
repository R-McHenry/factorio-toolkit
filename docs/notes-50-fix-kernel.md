# Router 5.0 finish: review fixes on the kernel (branch claude/router50-fix-kernel)

## Review job: kernel parity and version

Findings kernel[0] and kernel[1] of assessment-20261206\review_findings.json (found at 617c0c7).
Both still reproduced at this branch's base, 4a23ccf (kernel 0.5.9). No kernel change: the
crate and `lanesearch.KERNEL` stay 0.5.9, no rebuild.

### kernel[0]: a stub's two soft prices summed in another order (c7edba4)

- Cause: `_leg_py` priced a stub as `base + (soft[n] + soft[b])`, while lane.rs adds one price
  at a time, `(base + soft[n]) + soft[b]`. At prices that are not binary fractions (a ring's
  `NEG_PRES * asked / len(tiles)`: thirds, sevenths) the two floats differ in the last bit, so
  FK_NATIVE=check raised and a tie could go the other way.
- Fix: one line in `_leg_py` split in two, in the kernel's order. Python moved to the kernel, so
  there is no rebuild and no special case.
- Numbers, from the review's scratch `stub_soft_order.py` (75 jobs on fractional soft ground):

  | | before | after |
  |---|---|---|
  | jobs raising under FK_NATIVE=check | 12 of 75 | 0 of 75 |
  | jobs laying another tree with and without the kernel | 1 (ends/23, net 2) | 0 |

- Test: the parity corpus has a new family, `soft` (16 seeds of `fam_way`/`fam_ends` on soft
  ground over 80% of tiles, at 0.1, 0.2, 0.3, 1/3, 1/7 and 0.7). Without the fix,
  `ParityTest.test_the_corpus` fails on 4 of these jobs. There is also a new plant, "a stub's two
  soft prices summed first", and `PlantedTest` catches it. The old plant "a stub's soft price
  halved" now drops `soft[b]`.
- Time: tests.test_lane_parity as a whole takes 55 s, up from about 50 s, because the corpus has
  16 more jobs.

### kernel[1]: a wrong fkroute ran every leg in Python and nothing said so (db456c8)

- Before: `native_on()` returned False for any fkroute whose version was not exactly `KERNEL`.
  Every leg then ran in `_leg_py`, and only route_bench's header said so. The review measured
  this on redgreen's top level: 511 legs took 0.34 s in the kernel and 4.6 s in Python, and the
  route took 2.2 s with the kernel against 6.5-7.1 s without it.
- After: an fkroute that is found but is not `KERNEL` (or has no `lane_astar`) makes
  `native_on()` raise `lanesearch.KernelMismatch`. A route stops at its first leg, check mode
  included. The message names the version found, its file, the rebuild command and the way out:
  `fkroute 0.5.5 found (...\fkroute.pyd), the lane search is written for 0.5.9: rebuild it with
  'python tools/native_build.py' in this tree (or set FK_NATIVE=0 to run every leg in Python)`.
  I checked this with main's 0.5.5 pyd placed first on the path.
- `steiner._found` keeps the module the import found. `steiner._native` drops an fkroute too
  old to drive (site-packages' 0.2.0), so without `_found` that one would still have fallen back
  quietly. Now it is named as well.
- These still run Python, with no error: FK_NATIVE=0, and no fkroute importable at all, since
  the kernel is a speed-up and never a dependency (steiner's rule). In the second case nothing
  reports it, as before. The review's fix hint also offered a one-time note for that case; I
  did not add one.
- route_bench.engine() lost its own "fkroute X found, wants Y" text. A wrong kernel now raises
  there before any job runs.
- Tests: `GateTest.test_any_other_version_is_an_error` (every other version, including one held
  only in `_found`, raises and names tools/native_build.py) and
  `GateTest.test_a_stale_kernel_routes_nothing` (a route raises under check and 1, and runs
  under 0). Both error without the fix. tests.test_native passes unchanged.

### route_bench --short

| | before (4a23ccf) | after |
|---|---|---|
| routed and connected | 20/20 | 20/20 |
| at full rate | 14/20 | 14/20 |
| router-bound roots | 0 | 0 |
| total time | 17.2 s | 12.8 s (machine noise) |

Every job's entity counts are identical before and after.

### Left

- Merging router50 to main still needs `python tools/native_build.py` there, because main's
  fkroute.pyd is 0.5.5. After this branch, forgetting that is a loud error rather than a silent
  slowdown. The same goes for the host's deployed .so.
- kickoff/join.py still copies whatever kernel the clone has into a run. A stale one now fails
  the run's first route with the rebuild message, but join.py does not check the version
  itself, because that file is outside this job.
- docs/notes-50-finish.md:2177-2179 says redgreen's 5.1 s comes from Python legs (W17's port).
  The review found the cause was a missing 0.5.8 kernel. That note belongs to the spine and is
  not edited here.

## Review job: every leg on the kernel

This is item W17 of assessment-20261206\finish_design.json, as the finishing round words it:
in an ordinary build, no leg of the lane search runs in Python. Before this change, `_leg` sent
any leg with an aliased target (`sp.alias`: `Hosts.alias`, the net's own belts standing behind
a belt end of it) to `_leg_py`. The review measured 41% of spm10's legs on that path. The
branch's head was 5dd69b8 (kernel 0.5.9), and the fallback still happened there: 481 of
spm10's 1081 legs ran in Python.

### What changed (3c37b2f)

- **Kernel 0.5.10.** I raised the crate and `lanesearch.KERNEL` together and rebuilt with
  tools/native_build.py.
  - `lane_astar` takes a keyword `alias` [(goal index, host tiles)].
  - At a Fixed goal, a state whose move in was ENTER or RIDE, sitting on one of that goal's
    alias tiles, meets the end when `lanes_ok(need, L, R)` holds. This is `_leg_py`'s line,
    step for step.
- **Python side.** `_leg_native` passes `sp.alias`, and `_leg` drops its alias condition. That
  removes a condition and adds no special case.
  - `_leg_py` stays as the reference for FK_NATIVE=check and for FK_NATIVE=0.
  - The other ways back to Python are unchanged and did not occur on any job measured here: a
    grid the kernel cannot take (`_UNSUPPORTED`) and a TypeError or OverflowError.
- **Parity corpus** (tests/test_lane_parity.py):
  - A new family, `alias`, with 24 seeds. Each is a Fixed end with a row of the net's own belts
    standing ahead of it, given as `Hosts(..., alias=...)`. On 3 seeds in 4 the end's other
    sides are walled in, so the row is the only way in.
  - `Case` now keeps a `Hosts` as given. Before, `list(hosts)` dropped its alias.
  - `CoverageTest` counts the legs that end on an alias tile and requires more than 0. Without
    the fix it fails with "a Python leg ran".
  - A new plant, "an end's alias not met", which `PlantedTest` catches.
  - tests.test_lane_parity takes 12.8 s in all, and tests.test_native passes.

### Numbers (before 5dd69b8 with kernel 0.5.9; after 3c37b2f with kernel 0.5.10)

Legs were counted with the review's legcount.py, which wraps `_leg_native` and `_leg_py`.

| | before | after |
|---|---|---|
| route_bench --short: legs on the kernel | 1005 of 1039 (96.7%; 34 alias legs in Python: drills 4, green_cell 30) | 1039 of 1039 (100%) |
| spm10 (Spm10Test's set-up): legs on the kernel | 600 of 1081 (55.5%) | 1081 of 1081 (100%) |
| spm10: time in legs | 0.53 s kernel + 28.04 s Python | 1.50 s |
| spm10: route_layout | 36.96 s | 9.60 s |
| redgreen top level (games/redgreen/main.fk): legs | 511 of 511 on the kernel (it has no alias leg) | 511 of 511 |
| redgreen top level: route_layout | 2.03 s | 1.92 s (noise) |
| route_bench --short | 20/20 routed and connected, 14/20 at full rate, 0 router-bound roots | the same |

- In route_bench --short, every job's entity counts and throughput line are the same before
  and after. The total is 4.2 s against a 105 s budget.
- I ran spm10 under FK_NATIVE=check after the change. All 1081 legs, the 481 aliased ones
  included, gave the same path, goal and cost from the kernel as from `_leg_py`. The trees
  laid are therefore the ones Python alone lays.

### Review findings

kernel[0] (stub soft-price order) and kernel[1] (a wrong fkroute falling back to Python in
silence) were closed earlier on this branch (c7edba4, db456c8). No finding in
review_findings.json is about the alias fallback itself. The 41% figure comes from the
finishing round's W17 wording, and it reproduced at 5dd69b8 (44% of spm10's legs).

### Left

- Merging this branch needs `python tools/native_build.py` wherever it lands (main, the
  host's .so). Without that, an older kernel raises `KernelMismatch` instead of routing.
- The other parts of W17 are not done here: the tap goal as data (no callback into Python),
  and the tree bookkeeping in Rust. This job was only the alias legs.
- spm10's remaining 8 s are outside the legs (1.5 s of 9.6 s is leg time). That is not kernel
  time.
