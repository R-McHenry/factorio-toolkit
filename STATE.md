# State

## The spec

- `SPEC.md` is the one spec (12-10).
- `WORK-PLAN.md` is the plan: the rework's boundary, keep or throw, and the order. Steps 1 to 7
  (the geometry change) are on `main`.
- **The geometry on cells (12-10 to 12-11).** An entity is an origin cell and
  a direction in its layout's node (`fkp.Entity.piece`); `.fkp` text is `fkp 2` and `fkp 1` is
  refused, as are own, placements, terrain and net files in the old form. The router side
  holds game centres and open-sided boxes behind `fkcore\centres.py`; the cell side reaches it
  through the door functions in `steps.py`.
  - Placement runs on `fkcore\transform.py`; `frames.py` is gone. An `inst` or `plot` line and a
    surface `place` line name an origin cell (`origin x,y rot r`); a line placed at a corner is
    refused. `tools\fkp_origins.py` and `tools\surface_origins.py` rewrote the tracked files.
    `frames.json` and `territories.json` carry `"form": 2`, footprint files
    `"fk_footprint": 2`; a file without the mark is a build finding.
  - Boxes are closed on the cell side: frames, plots, places, and the layout, compaction and
    territory tools at every function boundary.
  - Tests (12-11): 10 of 289 modules fail, all failing before the change: `test_compact`,
    `test_compiled`, `test_contract`, `test_design`, `test_examples_docs`, `test_flow`,
    `test_fluid_route`, `test_route_orders`, `test_width2`, `test_circuit_poles_order`. Nine are
    router output against stored expectations or a seeded net that fails; `test_contract` is
    the spec having no "Known gaps" section.
  - `tests\golden\steps.json` is taken from this tree (12-11). Each conversion was compared
    before against after over 55 build cases: no entity row moved.
  - Isotropy suite (12-11): entities, boxes, frames and ports are the same at every rotation
    in each design built. The cover, one design's routes and three designs' hulls differ under
    a turn; the summary is line for line the one the tree before cells gives. The four
    `iron-*` designs do not build (their source imports a missing `cells.fk`).
  - `tools\cell_scan.py`: 92 files on `tools\cells_converted.txt`, no line listed, 173 marked.
  - Still open-sided or on a corner: the router side; the native placer kernels and their
    Python references (`fkroute.place`, `place_seeds`, `voronoi`), converted in
    `layout.kernel_spec` and `territory._kernel_tspec`; the elaborator's `hints["at"]` and
    `territories.json` `"at"`, corner hints turned into origins in `expand.corner_transform`,
    `layout.hint_placement` and `root.plot_origin`; rails, held at whole game positions.
  - The catalog's cell forms for fluid connections, drop cells and water cells go through the
    entity's centre (`# scan: game boundary`).
  - Stored layouts outside the tests' comparisons hold instance signatures from before cells;
    untracked layouts under `games\*\out\` are in the old form and are refused until built.
  - The stock estimate reads a turned module's ports through its placement: the territory
    example's estimate went from 23 to 22 belt tiles.
- **Steps 8 to 10 (12-11 and 12-12).** What the code holds against the spec and the decisions
  taken: `C:\Users\Admin\zybo\factorio-design\assessment-20261210\JUDGE-COMMANDS-WORDS.md`.
  - `fkcore\flow.py` is gone: the `.fkb` reader is `fkb.py`, the runner and steps are `Build`
    methods in `script.py`, the route step is `routestep.route_factory` (data in, data out;
    `read_design` and `write_design` beside it), the game steps are in `togame.py`, command
    functions in `commands.py` and `design.py`.
  - `fk build` resumes from saved steps, pastes nothing, opens no link, stays in the foreground,
    stops only on `malformed`, and ends with a verdict line. `fk step`, `fk compile`, `--from`
    and `--to` are removed. `fk seeds GAME NET` prints a net's route as seed lines.
  - The judge: a failed reach mode is short; a mixed lane is a leak; boxed-in and a seed in the
    way are design-bound only on proof; a two-lane consumer draws its figure across both lanes;
    the rate report and hand sizing raise no findings. `steps.ends` finds every end.
    `fkcore\tolerances.py` holds the three tolerances.
  - Tests: 292 modules, 9 fail, all as before the stretch (`test_circuit_poles_order`,
    `test_compact`, `test_compiled`, `test_contract`, `test_design`, `test_examples_docs`,
    `test_fluid_route`, `test_route_orders`, `test_width2`). The golden is retaken; no layout
    differs. `spec_status`: 105 promises, 80 tested, 25 untested (G 20, D 2, R 1, T 1, N 1).
  - The code's "end" (a connection) is `connection` in the script surface, check codes
    (`unrated-connection`, `crowded-connections`) and corpus files
    (`tools\corpus_connections.py` converts). The route step reads no file times; the compile
    store and `out\avail.json` are its inputs (`routestep.read_inputs`).
  - `SPEC.md` carries the decisions' wording: N3, J3, J5, J6, S5, B6, B18, C1, C4.
  - The run wrapper (`agent\fk.py`): `fk place` and `fk report KIND` are gone (`fk build`
    resumes and writes every report). `fk apply` is the diff, the live stock, then the paste
    of what is stale, held by a hand edit (`fkcore apply . --diff-first`, `togame.checked`).
- **Corpus (12-11, in the oracle).** Factorio 2.1.27. Stored layouts: 32 of 32 admitted by
  the oracle, 32 of 32 judged complete, no judge figure more than 5% from the oracle's.
  Seven stored layouts are fresh ones: `bay-ldsbay` (round 5, turbo), `bay-pmbay`,
  `bay-pubay`, `chain-pmchain`, `chain-puchain`, `mod-engmod`, `mod-redmod`. Routed fresh in
  rounds 1 to 5: 29 of 32 complete at some round. `bay-purbay` and the two 64/s hourglasses
  (`hourglass-32to16`, `hourglass-32to32`) are not, though their stored layouts are admitted;
  the router lays one trunk where 64/s needs two. The table is in `corpus\BASELINE.md`.
- **The lane trace at the design's inputs (12-11).** `lanes.traced` starts items at an in-port
  with a stated rate, so the judge's leak check and the router's lane check see what the
  design's own supplies put on each lane. Fresh routes: `bay-purbay` complete at round 3 and
  met in the oracle at rounds 4 and 5 (its south half measured 0/s before); `bay-yelbay` complete at
  round 1 and met in the oracle with one item on each lane of its `lds | pu` belt (the route
  laid before mixed two items on one lane). Fresh routes: 30 of 32 complete at some round;
  the two 64/s hourglasses are the rest. `corpus\BASELINE.md` has the figures. The router's
  port-lane check blames a feed that arrives on both lanes of a pair's port only where its
  item goes on to a connection it is foreign at.
- **An inserter onto a belt (12-11).** `lanes.inserter_rate(onto_belt=BELT)`: a hand of n
  takes (n - 2) item spacings of the belt longer a swing. Measured in the oracle for five
  inserters, hands 1 to 16 and four belt tiers (`tools\measure_onto_belt.py`,
  `out\onto-belt-oracle.json`): 124 of 125 figures within 5%, the worst 5.1%. A fixed table
  stood there before: 2.88/s for a long-handed hand of 4 (measured 3.73 to 4.67/s) and 18/s
  for a bulk hand of 12 (measured 6.92 to 16.37/s). The judge and the hands step name the
  belt; the router's options assume the slowest. The hands step gives a long-handed or pinned
  hand no more than it carries and the hands beside it the rest. Not measured: stack
  inserters with belt stacking researched. Chest to chest, the model is 4% under for a
  long-handed inserter (1.2 against 1.25/s).
- A maker's own figure is its capacity: a net whose maker cannot put its whole output on the
  belt reads short though every consumer downstream is met (the stored `chain-pmchain` did,
  6.92 of 7.44/s, with its 0.75/s output measured whole).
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

- **The last release is 5.2.1** (tag `v5.2.1`, `d3bdb45`, 12-10): inserters are moves of the
  lane search, on by default (kernel 0.5.14). What each release changed is in
  `docs\RELEASE-*.md`. `main` is past the tag with the geometry change and has no version or
  tag of its own: a run folder made from it reads no layout, own record, placements, terrain,
  surface or frames file written by 5.2.1.
- **Pictures (on main 12-11, `299a2ac0`, in no release yet).** SPEC section 14 (V1 to V9) and
  the term viewer. `fk picture LAYOUT` (`steps.picture`) draws a `.fkp` or a game folder's
  written layout as the game draws it, in the viewer (`fkview\`: a hidden private client driven
  through `factorio.pdb` and Frida, no Steam, time paused); the viewer is started on the first
  picture and stops after 600 s idle. `docs\PICTURES.md` is the note for the release that takes
  it in. `tests\test_picture.py`: 7 tests, 50 s from a cold viewer, 3 s warm. Needs the `frida`
  package in the Python that runs fk (installed on the laptop) and Pillow for pictures past
  8192 px a side. Since `6ce9932c`: a terrain's trees, rocks and nests round the build
  (`read-terrain` records `enemies_at`; older terrain files show no nests), and every net's belts
  drawn full of its items lane by lane, pipes full of its fluid (`--items none`). Live games are
  planned, not specced: `C:\Users\Admin\zybo\factorio-design\assessment-20261211\LIVE-PICTURES.md`
  (an autosave copy drawn by the viewer works; a one-command sweep rebuilt in the viewer works).
- **A branch with work not on main:** `claude/iso-s5` (isotropy step 5: cover and poles under
  a turn), written on 5.1.2, before cells.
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
- **No silent defaults (12-11, `2e6eaf83`).** Four choices are the build's: `hands` needs
  `--allow`; `any` with no stock read needs an `unread` line (`unread hand=fast-inserter
  pole=medium-electric-pole`) or a named kind; `route --ug any` follows the build's `tier
  --allow` list or stops; a burner with more than one fuel needs `fuel=`. Each error lists the
  options. `docs\RELEASE-NOTE-no-silent-defaults.md` says what to write and which callers
  changed. The golden is retaken: over 55 cases no exit code, entity count or verdict moved,
  and the `.fkp` differences are `fuel=coal` on `inst` lines.
- **Lua mode (12-12).** SPEC O6, O7 and the term; C1 gives each consumer's routed figure as a
  share of the design's Lua-mode figure; C2 admits against that figure; C4 corrects a design
  that does not make its ask there. `fkcore\oraclelua.py` and `tools\corpus.py lua` run it.
  Over the corpus (`C:\Users\Admin\zybo\factorio-design\assessment-20261212\corpus-lua-all.txt`):
  all 32 designs run and settle.
  - 28 designs make every ask within 1%. `bay-blubay`, `bay-grnbay` and `chain-grnchain` make
    97.8% of their asks with every machine running: the shortfall is the design's or the
    ask's, and their stored routes carry 99.8 to 100.9% of what the design makes.
  - Stored routed layouts against the Lua figure, the 19 bay, chain and mod designs: 98.0 to
    100.9%; the lowest is `bay-rfbay` at 98.0%.
  - `balancer-4x4` reads 0/s at its four outputs: the script carries nothing through the
    Balancer piece. `balancer-4x4-rory` reads 15/s at each.
  - A Lua-mode row names a chest sink by its entity (`c0/c0`, `box1/c0`) where the routed
    oracle's row names the connection (`c0`, `box1`).
  - Not in the code yet: `corpus.py admit` and `route --oracle` compare against the ask, and
    no corpus entry holds a Lua-mode figure.
- **A lane pair built over its kept layout (12-11).** The lane search's stub (the empty belt
  behind a join that makes it a side-load) is keyed `~NET/z<k>`, so a growth keeps it. Keyed
  as a plain belt it was taken up on the second build as serving no end: `bay-yelbay` laid 28
  nets again and failed two. `tests\test_rebuild_stubs.py` builds it twice.
- **The hands step and a net's hand setting (12-11).** `settings NET: inserter only` caps the
  rungs the hands step gives that net's hands, as it caps the router (`hands.assign`'s
  `net_allows`; the build passes the route step's settings).
- **Open questions for Rory:**
  - the lane-search rule `_ahead`, which bends a trunk round an unbounded provider chest;
  - the prose questions in the 12-09 audit (the "router issue is a hierarchy issue" box, the
    `# ladder:` line name, the non-default briefs).

## History

Earlier states are in the design repo, one folder up (`git log -p STATE.md` there).
