# 4.4.0: a build is a script of step functions (2026-12-07)

The first release built against SPEC.md. `fk build` lays what it laid in 4.3.0 for every design
the comparison holds, with two exceptions named below. What is new is underneath it: each step of
a build is a function that takes named data and returns named data, and a build can be written
as a short Python script that calls them.

## What a designer gets

- **`fkcore.steps`**: `read_surface`, `read_terrain`, `elaborate`, `size`, `asks`,
  `report_rates`, `place`, `route`, `hands`, `tier`, `cover_robots`, `cover_power`, `floorplan`,
  `checks`, `report_bom`, `write_layout`. A step reads its arguments and returns a result with
  its values, its report (`lines`) and its findings (`checks`). It prints nothing, and only
  `write_layout` writes files. `docs/STEP-DATA.md` lists every input and output.
- **`fkcore.script`**: a build as a Python script. `script.run(build, GAME)` runs a function
  that calls a `Build`'s steps; `script.run_fkb(FILE)` reads a `.fkb` into the same calls;
  `script.to_python(text)` writes a `.fkb` out as a script to copy and change.
- **`fkcore/default_build.py`**: the default build as such a script, under 60 lines.
  `python -m fkcore.default_build GAME` runs it.
- **A `.fkb` still builds, and builds the same.** `fk build` runs `flow.run` as before.
- **Checks a script chooses**: `steps.checks(which=..., extra=...)` over seven named checks
  (`steps.DEFAULT_CHECKS`), and a script's own findings (`b.find(code, where, msg)`) in the same
  report. In a `.fkb`: `report_checks --checks connect,invariants`.
- **The force's hands as an input**: `Build(force=steps.Force(hand, bulk_hand))`; with it no
  file under `out/` and no game is read for them.
- **Saved steps, off by default**: `Build(resume=True)` saves each step's result under
  `out/steps/` as the step returns, keyed by the content of its inputs, and a later build takes
  the steps whose inputs are as they were (`fkcore/stepstore.py` says what is hashed).
- **The ask table** (`steps.asks(flat, cat)`): a row for each end of each net and each item,
  with its rate, whether the designer stated it, its lane and where the figure comes from. The
  figures are the router's own of 4.3.0; no build reads the table yet.
- **Tools**: `tools/spec_status.py` (each promise of SPEC.md, the tests that name it, their
  state), `tools/fresh_vs_normal.py` (is reuse invisible), `tools/steps_golden.py` (what every
  case's build writes, against a committed record).

## What changed in what a build lays or says

- **`cover power` on a second build.** A sealed module whose poles already stand keeps exactly
  those. Before, the poles the last pass had laid inside its frame were offered to it as its
  own, and it could drop one of its own for them: example `compact` had 7 poles on its first
  build and 6 on its second. One layout of the 162 compared moved: that second build.
- **The route report's `level` lines** are ordered by nets searched, then name. They were
  ordered by seconds, so two builds of one design gave two reports.
- **`place`** hands the steps after it a netlist with port tables of its own; the one it was
  given is as it was.

## Measured

Offline, on the laptop, kernel `fkroute` 0.5.5 (and the Python search where said).

- **The same layouts and reports as before.** 54 designs (32 examples, 21 router bench jobs,
  `games/nauvis`), each built three times (first, again on its history, fresh). Against the
  record taken on 4.3.0's main (971f768): every `.fkp`, every step report and the build's echo
  identical, but for example `compact`'s second build (above). Also identical with
  `FK_NATIVE=0`.
- **Both ways to run a build.** `flow.run` on the `.fkb` against `script.run_fkb`: identical in
  every layout, report and echo line, 54 of 54. Against the Python script `to_python` writes:
  identical in every layout, and in the reports but for the line that names a step's place.
- **Reuse is invisible (SPEC U1)**, read as: the same sources and the same committed layouts,
  built with `out/` empty and with it filled by an earlier build. 53 of 54 identical. Example
  `shape` differs: with `out/` empty its net `gears` does not route, and with `out/frames.json`
  from the chapter's first step it does. Open, in the router.
- **The suite**: 225 modules, 2802 tests, 14 red.
  - 7 quote router output that moved during the 5.0 router work on main (first at aa53615):
    `test_examples_docs` 3, `test_hull` 1, `test_design` 1, `test_nauvis_terrain` 2. They are
    re-quoted when the router branch lands; it edits the same files.
  - 7 are red on main and already mended on the router branch: `test_flow` 4,
    `test_drill_cells` 1, `test_lanes_pairs` 1, `test_layout` 1.
  - `test_fluid_standing` failed once under the suite's load and passes alone.
- **`tools/spec_status.py`**: 80 promises, 11 named by a test (A3, B5, B7, B8, B10, B13, B16,
  B17, J2, U1, D2), none red.
- **Saved steps**: a third build with nothing changed takes every step: 0.3 s against 1.7 s
  (busbase), 0.2 s against 0.5 s (`games/nauvis`). Saving costs 0.2 to 0.7 s a build here.

## Not done

- `fk build` does not run a `.py` build, and nothing runs a build in the background with a stop
  request (SPEC B6).
- `diff` and `apply` are still steps of the build (B2, B3). Staged builds still call the build
  twice themselves (B4). Patches (B14, B15) are not built.
- The route step is not behind `fkcore.steps` as data: `steps.route` is `route.route_layout`
  for one factory, and the route step of a build (the net files, what stands, what is stale) is
  still `fkcore.flow`'s, with its writes under `out/` and the router's per-call module state.
  So a `Build`'s values live in the build's context, not in the script's own variables.
- The ask table's figures are not yet SPEC part 5's: rows with no figure exist (fluids, mall
  links, ports), and an unrated chest that shares its net gets an equal share and a finding.
- Four places still raise on a problem in the design instead of returning a finding
  (`docs/STEP-DATA.md`).
- 69 of the 80 promises have no test that names them.
