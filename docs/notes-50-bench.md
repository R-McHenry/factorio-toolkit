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
