# State

## The spec

- `SPEC.md` is the one spec (12-10).
- `WORK-PLAN.md` is the plan: the rework's boundary, keep or throw, and the order. Steps 1 and 2
  are done; step 3 (the entity record) is on branch `cells-record`, not on `main`.
- **Step 3, the entity record (12-10), on `cells-record`.** An entity is an origin cell and a
  direction in its layout's node (`fkp.Entity.piece`); `.fkp` text is `fkp 2` and `fkp 1` is
  refused, as are own, placements, terrain and net files in the old form. The router side
  holds game centres and open-sided boxes behind `fkcore\centres.py`; the cell side reaches it
  through the door functions in `steps.py`. Commit `74042e15` holds the core, `d092eb2f` the sweep.
  - Placement runs on `fkcore\transform.py`; `frames.py` is gone. An `inst` or `plot` line
    names its origin cell (`origin x,y rot r`), a line placed `at` a corner is refused, and
    `tools\fkp_origins.py` rewrote the 77 tracked `.fkp` files. `frames.json` and
    `territories.json` carry `"form": 2` with closed boxes and runs, footprint files
    `"fk_footprint": 2`; files without the mark are refused.
  - Frame boxes are closed on the cell side (`Frame.box`, `expand.frame_of`, `placed_box`).
    The router reads open-sided boxes and corner-placed instances through `centres.py`
    (`frame_of`, `frame_shape_of`, `claim_shape_of`, `box_in`, `box_out`, `enter`).
  - Tests: 11 of 289 modules fail, all failing before the change (`test_circuit_poles_order`,
    `test_compact`, `test_compiled`, `test_contract`, `test_design`, `test_examples_docs`,
    `test_flow`, `test_fluid_route`, `test_route_orders`, `test_steps_golden`, `test_width2`).
  - Steps golden, before against after: 36,385 entity rows in 55 cases identical; the 3,183
    `inst` and `plot` lines changed keyword, 90 of them (turned) their numbers.
  - The stock estimate reads a turned module's ports through its placement now: the territory
    example's estimate went from 23 to 22 belt tiles.
  - Still on corners or half-open: the layout tools' `Spec.box` and `hints["at"]` (layout,
    placer, compact, territory), the surface `place` line, and the router side.
  - Stored layouts hold instance signatures from before cells, except the ones a test
    compares; a build rewrites them (step 7).
  - `tools\cell_scan.py` lists no line in `flow.py` or `steps.py` (22 marked `# scan:`);
    `tools\cells_converted.txt` names 73 files. 34 other `fkcore` files have listed lines.
- Notes on the run and play code (zone 3), its duplicates and what is removable:
  `C:\Users\Admin\zybo\factorio-design\assessment-20261210\RUN-PLAY-NOTES.md`.
- **Step 2, the basis tightened (12-10).** `fkcore\transform.py` values are always in a node,
  refuse a cell plus a cell and any fraction, and give their numbers only to a reader that
  names the node (SPEC G20 to G24). `cells.area()` returns a closed box; the callers that still
  hold half-open boxes go through `cells.half_open` and `cells.from_half_open`, 37 call sites
  that mark what is left to convert. `tests\test_cell_coords.py` has 34 tests.
- **Cost of the typed values:** binding, placing and reading an entity record is about 4.5
  microseconds against 0.4 for plain tuples, and 129 bytes held. A 6,000-entity layout is
  about 30 ms a pass. Inner loops can use a `Transform` on plain tuples.
- **What the record sweep meets** (an inventory, 12-10):
  - `Catalog.tiles`, `drop_tile`, `water_tiles` and `fluid_boxes_at` take centres, and
    `tiles` guesses a turn from the centre when no direction is passed. About 240 lines call
    them; most pass `e.x, e.y` through and turn over with the record.
  - 835 lines outside the router read a position (a crude count), 158 in tools, 188 in the
    router. 63 test files hold half-cell literals. 131 `.fkp` files are on disk.
  - Ten more records carry entity centres: `sense.Verdict`, `paste.Move`, `own.Row`,
    `settings.Drift`, `cover._Node`, `robots._Port`, `connect.Node`, `platform.Row`,
    `power.Root`, and `fragments.FEnt`.
  - The router calls back into `connect`, `lanes`, `routed`, `expand`, `hull` and `arms` with
    centre entities, so one conversion layer at `steps.route` does not hold on its own.
    Fourteen other callers reach router functions past that door, nine of them tools.

## The toolkit

- **v5 main is 5.2.1** (tag `v5.2.1`, `d3bdb45`, 12-10): inserters are moves of the lane search,
  on by default (kernel 0.5.14), on 5.2.0's integer cells. What each release changed is in
  `docs\RELEASE-*.md`.
- **Against the spec:** layouts and the entity record hold half-cell game centres (the spec:
  cells only).
- **Branches with work not on main:**
  - `claude/no-silent-defaults-2` (hands `--allow`, `route --ug any`, `fuel=` as the build's
    choice), written on 5.1.2, before cells;
  - `claude/iso-s5` (isotropy step 5), written on 5.1.2, before cells.
- **Red on 5.2.1** (one full run, 12-10: 274 of 288 test modules pass). Nine modules fail that
  5.2.0's release note did not list: `test_compact`, `test_compiled`, `test_contract` (the route
  step gained `hands_allow`), `test_examples_docs` (six examples' quoted lines), `test_fluid_route`,
  `test_route_orders`, `test_stats_graphs`, `test_steps_golden`, `test_width2`. All nine are
  traced (12-10); 5.2.0 passes all but the gap-table one. They come from carry inserters being
  on by default:
  - **Three router faults.**
    - `test_fluid_route`: `route.py:4837` routes the whole build again with carry off whenever
      any net fails, fluid nets included, and the rerun's memo key differs, so a remembered
      failure is searched again.
    - `test_width2`: a wide net whose carry hop leaves a lane unfilled falls back to one lane;
      the carry-off retry at `lanesearch.py:5953` does not cover "do not fill the lanes".
    - `test_route_orders`: early-mall's spread across net orders is 10.8% against 1.3% on
      5.2.0 (bars 2% and 6%). The mechanism is not traced.
  - **Stale stored expectations**, the builds still whole: `test_compact` (93 belts for 95),
    `test_steps_golden`, `test_examples_docs` (six examples' quoted counts), `test_contract`'s
    surface file (`steps.route` gained `hands_allow`), and `test_compiled`'s expected line.
    Behind the last: the store key now names the long-handed inserter when it is buildable,
    so a pinned hand's key moves with research.
  - `test_contract` also reads the spec's removed gap table.
  - `test_stats_graphs` passes from the repo root; it uses a relative path
    (`tests\test_stats_graphs.py:163`).
  - `test_compact` and `test_script` race over `agent\docs\examples\_compact_Spread.fk` when
    run at the same time.

  The five known before:
  - `test_flow`: default redgreen has an extra `research-unknown`;
  - `test_design`: routing library pieces (mg/p lane mix);
  - `test_build_speed_2126`: `_ladder`;
  - `test_circuit_poles_order` and `test_wire_ports` do not import;
  - `tools\router_test_times.json` lists the deleted `test_route_ground`.
- **Two reported faults with no fix on main:** the hands step raises a hand past its net's
  `inserter only`; a lane pair that routes fresh fails when rebuilt over its kept layout.
- **Open questions for Rory:**
  - the lane-search rule `_ahead`, which bends a trunk round an unbounded provider chest;
  - the prose questions in the 12-09 audit (the "router issue is a hierarchy issue" box, the
    `# ladder:` line name, the non-default briefs).

## History

Earlier states are in the design repo, one folder up (`git log -p STATE.md` there).
