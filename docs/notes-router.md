# Router track notes (5.0)

Facts and history from the router track on `claude/router50-finish`. Newest section last.

## 2026-12-08: main merged, the branch's red tests

**The merge of main (`bd28eff`).** Textually clean: only `fkcore/flow.py` and
`agent/docs/TOOLKIT.md` changed on both sides. It was not integrated, and `d6c0068` mended it:

- `steps.route` passed `m2m=` and `group_max=`, which this branch's `route_layout` no longer
  takes, and did not pass on the `ladders=` the merged `flow.py` gives it;
- `steps.asks` called `route._mall_makers` (the mall rule is gone here); `test_steps` called
  `route._tap_counts` (gone);
- `stepstore.ENV` named the router's env switches, which this branch removed;
- the elaboration baseline was stale for the three mall examples this branch edited
  (`rate=0.1/s` on the product chests), and the steps golden was main's router's.

With that, the router's sizing reads the ask table: `route._sizing` takes its per-end needs from
`steps.need_of(steps.asks(flat, cat, model))` (SPEC A3).

**The eleven tests red here and not on main**, each with what was wrong:

| test | wrong | what |
|---|---|---|
| `test_through_belt` (3) | code | `c1b2ba5` (long-hand sets priced for drivers) kept plastic-cell's last cell's drops on the lane the through flow needs; a through-belt job offers short hands first again (`lanesearch._offers`) |
| `test_link_legs` (1) | code | the classifier named the long hand of a mixed long+fast set out of one chest as binding (the even split of `required`); hands out of one hold bind as a set (`flowcut._hand_row_binds`) |
| `test_tap_filters` (2) | test | each lane of the pair now has its own belt to its chest, so no filter is needed; the filter pass is tested on a shared belt built for it |
| `test_shortfall_rows` (2) | test | both scenarios were stale: mall_cell's pipe maker is starved of iron since the mall rule went (`2cbbc24`), compact-mall's iron is no longer short by a router hand since tap order (`12b8eb9`) |
| `test_flow` row added (1) | code | a first route that runs along a row's own feed belt and on, meeting other ends by side-joining their feed belts, was not seen by growth's standing tree: 73 belts re-laid, 11 taken up. `Standing.behind` and the lent run (`c371555`): the gear net grows by 9 belts, 53 of 53 carriers kept |
| `test_compact` (1) | test (a quote) | the squeezed build takes 9 carriers here, 12 on main |
| `test_layout` docs quote (1) | test (a quote) | EXAMPLES.md's three chest lines of layout.fk lacked `rate=0.1/s` |

Two more that showed up on the way:

- `test_oracle` O4 (`test_same_layout_twice`): this router's 8to8 is still filling c7's belt at
  60 s of warm-up (95 of 96 plates in the first 120 s window after it, 96 in every later one), so
  the test's "every row 0.8" failed while its determinism held. The test measures from
  `warm="settle"` now, so it holds no router's fill time.
- `test_steps_golden` failed only under the full suite's load: `game:nauvis`'s fresh build ran
  past 30 s of routing and the router's progress line (one every 30 s by the clock) entered the
  build's echo. `tools/steps_golden.py` leaves those lines out of the echo's hash.

**The suite at `a0ab555`** (main `dfb9436` merged, clean): `fullsuite.py`, 8 processes: 251
modules, 3,152 tests, 7 red, 322 s wall (2,159 s over the processes). Beside it, the lead's run
of 12-07 (`assessment-20261206\COMPARE.md`, 10 processes): main 101 s, this branch 247 s. The seven are the quotes of
router output in `agent\docs\EXAMPLES.md` and committed layouts, red on main too
(`test_examples_docs` 3, `test_nauvis_terrain` 2, `test_hull` 1, `test_design` 1); they are left
to be re-quoted once, after the routes stop moving (the solids' one search will move them again).
`tools/router_tests.py --full --jobs 8`: 884 of 884, 131 s (at `c371555`).

**Seen and left:**

- test_tap_filters' route has a splitter (`rs0`) the two-belt route does not need.
- The classifier reads `products:splitter 0.00/0.06` in compact-mall as "design: source 0.03",
  though what arrived is under that bound; the class (design) is right.
- `tools/router_test_times.json` is stale: 31 modules not in the table, `tests.test_route_ground`
  gone.
- `fresh_vs_normal`: 54 of 55 cases the same cold and warm; `example:shape` differs
  (`out\frames.json`, the hull store).

## 2026-12-08: the router called for a unit and for a net (SPEC B9), the ask table an argument

**The calls.** `route.route_unit(flat, lay, cat, unit, **settings)` and
`route.route_net(flat, lay, cat, net, **settings)`, and the same two in `fkcore.steps`. Both are
`route_layout` with `only=("unit", path)` or `only=("net", names)`: the nets asked for that have
no carriers in the layout are routed, every route that stands is ground (and judged, as a kept
route is), and every other net with nothing laid is left: `Routed.left`, a `left` line, no
failure. `route.unit_order(flat, lay)` is the order a whole build takes the units in. The closure
inside `_route_layout` is not lifted out: the calls go through the same function, so a unit call
pays the whole call's setup (the jobs, the rate model, the fluid world): bay-pubay's 146 units
take 24.6 s whole and 86.6 s unit by unit.

**The ask table is an argument** of the route step (`asks=`, `steps.asks`' result); without it
the router makes the table with the same function. `Routed.sizing["need"]` is
`steps.need_of(table)`.

**A whole route is its units routed in turn.** 34 examples, 10 game factories and 6 corpus
entries (mod-redmod 28 units, bay-redbay 48, chain-redchain 24, mod-engmod 35, bay-pubay 146,
smelter-stack): the same entities and the same failures both ways, on every one, after one
fault was mended:

- **A twin took pipes its own search does not lay (U1).** plastic-cell's `line/2` has the key of
  `line/1` and was laid as its twin: 12 pipes and a pipe-to-ground pair. Searched on its own it
  lays 9 pipes. The pipes of a unit are searched in its frame, but what stands past the frame's
  edge decides where they may go (no pipe beside another net's pipe; a pipe-to-ground pairs with
  the first one facing it on its line), and that was no part of the key. The fluid carriers
  that touch the frame from outside, and the pipe-to-ground ends within reach on a line through
  it, are in the key now (`fluid ring`), for units with a fluid net; the carriers of units routed
  later are left out, so a unit that stands keys as a fresh one. A carrier of an outer net that
  stood before the unit was routed (a held pipe beside a sealed frame) is left out with them:
  that case is still open.

**Within a unit the nets are routed together.** A unit's belt nets negotiate for their ground
(`unitroute`), so a net routed by `route_net` on what the others left is not the net the unit
routed whole lays. The same holds for a build stopped mid-unit and resumed (the spine's finding
on games/nauvis `main`, one unit of 26 nets): the nets that landed before the stop are ground
for the rest. The unit is the smallest piece whose result does not depend on where a build was
cut; a resume that drops the landed nets of the unit it was stopped in and routes that unit
again would lay what the unbroken build lays (untested).

**No clock decides a route (U4).** The fluid pass's retries in other orders were stopped by
seconds (`--group-budget S`, 3 s a failed net). They are counted in net searches now,
`fluid_route.SEARCHES_A_SECOND` (20) for each unit of the budget, a pass costing one search a
net of its order. What still reads a clock: the progress line (every 30 s), the `level` lines'
seconds and the `flat` finding past `route.LEVEL_SECONDS` (60 s a level), which is a finding and
no route.

**The judge's asks are not the table's.** `flowcut.design_asks` asks each consumer its need at
the design model's utilisation; the table (`steps.asks`) at the sizing model's (every net's
supply unbounded). Over 34 examples and 4 other designs, 311 of 925 consumer rows differ, all
in designs bound by their supply (early-mall `few` gy/m0: judge 0.479/s, table 0.75/s;
furnace-column col/6: 0 against 0.5625). The router sizes to the higher figure and the judge
calls a row short against the lower. Which figure is the ask (SPEC A1, A2) is the ask table's
own question; `design_asks` and `route._over_asks` still compute theirs.

**`example:shape` cold against warm.** `out\frames.json` holds each sealed unit's achieved hull,
and the next build's parent keeps out of the hull instead of the declared frame (chapter 6 of
EXAMPLES.md, by design). It is state of the design kept under `out\`, so a build with `out\`
removed lays the parent differently. It is no store of results: the hull follows from the unit's
committed routes.

**The suite at `1aa4a3e` + the fluid count:** 252 modules, 3,157 tests, 7 red (the quotes), 255 s
wall at 8 processes (1,674 s summed); `test_gateway`'s rate-limit test failed once under the
load and passes alone. `router_tests.py --full`: 889 of 889, 115 s.
