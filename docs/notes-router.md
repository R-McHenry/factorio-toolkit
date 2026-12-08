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
