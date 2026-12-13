# Test map: the prototype's unit tests against SPEC.md promises

Facts only. Read from `C:\fk\prototype` (read-only) and `C:\fk\fk`. Classes: **A** carries over as is (renames to the new interfaces only); **B** carries over with its source rewritten in the new language; **C** the behaviour changed, write fresh against the spec; **D** no longer applies (automatic placement, terrain read inside steps, old language kinds, the old agent loop, the old repo's tooling, Python-vs-Rust parity, or a feature the spec drops).

The per-test classes were read from test names, docstrings, imports and assertions, not every line of every body; splits inside large mixed files are estimates (the Note says where).

## 0. Counts

| Area | Files | Tests | A | B | C | D | Brought in (pass + xfail) |
|---|---|---|---|---|---|---|---|
| lang | 11 | 197 | 3 | 68 | 20 | 106 | 89 (87 + 2) |
| layout+geom | 16 | 246 | 113 | 41 | 70 | 22 | 73 (68 + 5) |
| design | 28 | 317 | 21 | 102 | 73 | 121 | 98 (92 + 6) |
| asks | 1 | 1 | 0 | 0 | 1 | 0 | 33 (33 + 0) |
| judge | 12 | 172 | 53 | 64 | 40 | 15 | - |
| router | 50 | 523 | 130 | 248 | 86 | 59 | - |
| lanes | 21 | 196 | 76 | 76 | 15 | 29 | - |
| covers | 12 | 187 | 37 | 5 | 69 | 76 | 70 (70 + 0) |
| circuits | 7 | 115 | 10 | 4 | 62 | 39 | 33 (31 + 2) |
| planner | 6 | 157 | 33 | 2 | 76 | 46 | 46 (45 + 1) |
| ratio+facts | 15 | 221 | 82 | 13 | 13 | 113 | 42 (42 + 0) |
| game+oracle | 27 | 317 | 16 | 13 | 181 | 107 | - |
| corpus | 2 | 31 | 0 | 0 | 23 | 8 | - |
| picture | 3 | 41 | 10 | 0 | 3 | 28 | - |
| build+reuse | 37 | 338 | 7 | 66 | 212 | 53 | - |
| terrain | 8 | 97 | 3 | 0 | 36 | 58 | - |
| placement | 9 | 118 | 0 | 0 | 0 | 118 | - |
| oldloop | 24 | 263 | 0 | 0 | 0 | 263 | - |
| tooling | 20 | 129 | 0 | 0 | 0 | 129 | - |
| **all** | **309** | **3666** | **594** | **702** | **980** | **1390** | **484 (468 + 16)** |

Areas: `lanes` is the lane physics and the lane search; `oldloop` the old agent, chat, lab, kickoff and sense/watch loop; `tooling` the old repo's own scripts. The `asks` area holds one old file: the old suite tested asks through the judge and the step files (`test_steps.py`, `test_kept_asks.py`, `test_rates.py`), counted under `judge`, `build+reuse` and `design`.

Only 6 old test files need a real Factorio (`test_oracle.py`, `test_oracle_lua.py`, `test_oracle_more.py`, `test_picture.py`, one test of `test_judge.py`, `test_togame_live.py`) and they skip without one; the gateway files (`test_gateway*.py`, class D) open localhost sockets. Everything else runs offline on fakes.

## 1. What the prototype holds

| Kind | Where | How it is run | Count |
|---|---|---|---|
| Unit tests | `prototype\tests\test_*.py` | unittest; `python tools/router_tests.py --all --full` runs every module in parallel (about 4 minutes on 18 jobs, its docstring says; slowest single test about 85 s); `--smoke`, `--changed`, `--time`; timings in `tools/router_test_times.json` | 309 files, 3666 tests |
| Unit-test fixtures | `prototype\tests\data`, `golden`, `library`, `nest`, `params`, `power` (empty) | read by the tests (section 5) | 6 folders |
| Game checks | `tools/laptop_server.py`, functions `check_*` | `python tools/laptop_server.py NAME`; each starts a private headless server, checks, stops it; print-and-eyeball with some asserts | 26 checks |
| Lane, inserter, rate measurements | `tools/measure_lanes.py`, `measure_lanes_oracle.py`, `measure_onto_belt.py` | each case prints want against got | 18 cases |
| Copper-wire measurement | `tools/measure_copper.py` | lines read by a person, no assertion | 3 rounds |
| Corpus | `corpus/` (32 entries), `tools/corpus.py`, `ROUNDS.json`, `BASELINE.md` | `corpus.py list / route / judge / admit / lua / check / baseline / make` | 32 entries x 4 graders + 1 format check |
| Router parity | `FK_NATIVE=check` in `fkcore/lanesearch.py`, `layout.py`; `tests/test_lane_parity.py`, `test_native.py` | environment switch | D |

The old map said the prototype had no unit tests: that was before the suite was copied in. The tests reach for fixtures that are not in the copy: `prototype\games\` (`redgreen`, `spm10`, `nauvis`, `merge`, `plant`, `lab-fluids`, `lab-kxm`, `v2-bench`), `prototype\agent\` (`docs\examples\*.fk`, `fk.py`), `prototype\kickoff\template`, and corpus entries not brought to `C:\fk\corpus` (`bay-yelbay`). About 40 files read one of them; they cannot run as they stand, and their designs would have to be rewritten in the new language anyway.

## 2. The unit tests, file by file

Columns: tests in the file; A/B/C/D per test; what it covers; the old ids it names (SPEC-5); the NEW ids (SPEC.md) it maps to by meaning; whether it needs a game; the fixtures it reads; a note (for D the reason, otherwise the new module it would target). Most ids of parts 1-16 kept their meaning between SPEC-5 and SPEC.md; the ones that changed meaning are A6/M25 (intermittent now states a rate), A9 (an unrated consumer is owed joining only), Q6/M26 (power net ids, not domains), Y5 (the core adds no wire), B4 (no stages), O6 (Lua mode) and X1-X17 (one read of a game, one record). Parts 17-20 have no old counterpart and were mapped by meaning.

### 2.1 lang: 11 files, 197 tests (A 3, B 68, C 20, D 106)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_buffers.py | 41 | 2/0/10/29 | Buffer role, `limited "..."`, clog, hold-all, names inside a Literal | M24 | M24 M27 M28 M18 Y4 | no, slow-ish | - | D dropped: Buffer chests/modules, clog, gated sources, hold-all; C: Literal names as ports/`set` targets (a Literal has no ports, M27); A: bare `limited`, blueprint keeps circuit settings |
| test_bus_map.py | 23 | 0/10/0/13 | Bus connection-list port map, mouths, left/right taps | - | N6 M29 | no, fast | - | D oldkinds: Bus<>(list) syntax and its refusals (13); B: mouth/tap behaviours as library module (10) |
| test_cells_within.py | 27 | 1/9/3/14 | Stack cell refs `s[k].p`, `s[-1]`, `s[*]`, `net each`, `n=auto`, short-line rates | M21 M22 | M21 M22 M14 M2 A3 | no; slow-ish | nest/cells.fk, nest/bus.fk | B: indexed-port tests with Stack<cell=Module,n=>; D oldkinds: `net each`, `split`, `n=auto`, sealed, `assert`; C: short-line rate behaviour |
| test_fluid_ports.py | 15 | 0/15/0/0 | fluid ports on modules, stacks threading one pipe, drill acid box, chemical cells | N5 | M16 M20 M21 N5 | no | - | old module box (..) syntax, port lines, MinerRow/ChemPlant kinds; rewrite as library modules with edge ports |
| test_fluid_templates.py | 2 | 0/0/0/2 | core kinds Boiler, SteamEngine, InfinityPipe: machines, rates, turned by rot hint | - | M6 M29 | no | - | D oldkinds: core machine kinds; they are library source now (M29) |
| test_fragments.py | 16 | 0/0/0/16 | template fragments of core kinds: machines match template, inserter roles, rotation, committed fkp, unfold | V1 | - | no | - | D oldkinds: expansion of core row kinds (AsmRow etc.) into entities |
| test_friction_30.py | 1 | 0/1/0/0 | a module imported by two paths is not defined twice | U9 | M2 | no | - | uses FurnacePair from cells.fk: use a library module |
| test_lang.py | 5 | 0/5/0/0 | parser statements, errors carry the line, `limited`, rate on the net, seed path quoting | P5 | M4, M23, M24, M5, S4 | no | - | Old forms in source (AsmRow, Chest, power/robots cover lines, `items`, assert); fk.lang.parser |
| test_machine_kind.py | 33 | 0/5/0/28 | Machine/Entity/kind/tiers and the prelude | - | M7, M6, M2 | no | - | D oldkinds: Machine, Entity, prelude, tiers (28). B: `kind X = Kind<...>` of a kind or module, cycle and unknown-target refusals (M7) |
| test_module_params.py | 29 | 0/22/3/4 | `module N<p,q=d>`, `$p`, instance args, Stack forwarding, `kind` of a module, identity in .fkp, refusals | - | M5, M7, M8, M9, M10, M11, M12, M4, M21 | no | params/cells.fk, params/smelt.fk | B: smelt/cells fixtures use Stack of machine kinds; 4 D (list parameters `$p[k]` spread/index/past-end: spec M9 has no lists); 3 C (signal/set/string values, a_flag_for_a_value, identity) ; target fk.lang.parser / fk.design.elaborate |
| test_walker_lessons.py | 5 | 0/1/4/0 | Literal centre snapped with a check; named splitter/underground as belt end; seeded inserter | - | M27, S4, G23 | no | - | B: seeded inserter. C: Literal has no ports (M27); fractions are errors (G23) |

### 2.2 layout+geom: 16 files, 246 tests (A 113, B 41, C 70, D 22)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_any_quadrant.py | 7 | 0/3/2/2 | box/shape modules behind the origin, factory box line, plot turn | G8 G25 G3 | G8 G25 G3 M13 G13 G17 | no, fast | - | B: fk.lang.parser/fk.design (sources use Chest<>); C: layout box line gone (fk.layout), plot = G17 paste; D placement (fk layout --write hints) and old .fkp `box` line form |
| test_areas.py | 8 | 4/2/2/0 | box/shape areas about the origin, no width and height, Literal area | G3 G25 G8 | G3 G25 G8 M13 M27 M4 | no, fast | - | A: fk.lang.parser/fk.geom; C: plot area (surface/plots gone), "no corner function left" is a structure check to write fresh; B: TAIL source uses Chest<>/Assembler<> |
| test_cell_coords.py | 34 | 34/0/0/0 | cells, boxes, turns, edges, transform systems, fractions refused | G1-G26 | G1 G3 G7 G9-G12 G16 G20-G23 | no, fast | - | A: fk.geom; some assertions are internal to the old Node cache |
| test_cell_hints.py | 11 | 4/7/0/0 | `@(x,y,rot r)` origin cell for machines and modules, ports at edges, whole numbers | G8 G11 G12 G13 G14 G23 | G8 G9 G10 G11 G12 G13 G14 G23 | no, fast | - | A: box/shape/port parse tests; B: machine origin tests use Chest<>/Pump<>/ASM kinds in source |
| test_cli_coords.py | 2 | 2/0/0/0 | a coordinate list starting with minus is a positional on the CLI | - | G5 B7 | no, fast | - | A: fk.cli |
| test_fkp.py | 81 | 60/0/20/1 | layout record: canonical text, entities, node/coordinate systems, boxes, invariants, blueprint round trip, game fields, rotation | L1 L3 L4 I1 G3 G8 G9 G11 G21 G25 G26 A3 | L1 L2 L3 L4 I1 G3 G8 G9 G11 G12 G21 G25 G26 Y13 | no | power/ keys are strings, not files | fk.layout.*; A: format, entity, node, box, invariant, blueprint, game-field tests; C: sealed-module port records, wire records (copper wires are per power id, Y13), pair-net names, plots/compose; D dropped: rails sharing a tile |
| test_frame.py | 22 | 9/7/0/6 | Frame (box/polygon/tiles) turning about origin, module shape lines, ports on a shape boundary, layout footprint | G3 G4 G8 G9 G25 H1 H4 | G3 G4 G9 G10 G25 M13 M16 | no | - | A: Frame ops, turn about origin, overlap counting (fk.geom.frame/transform); B: shape/size lines and ports on shape need new area syntax; D placement: hint choosing, footprint per rotation, polygon-keeps-machine, notch ground; D tooling: explain |
| test_hand.py | 44 | 0/0/39/5 | hand-written entity lists read as a Literal and checked; dumped back from the world or an instance | R4 | M27 B10 X1 X9 X7 L4 | no (part uses lab/sim) | data/hand (4 txt files plus bp_reference.py) | C: Literal now takes a blueprint or an entity list with no ports (M27), checks are calls (B10), world to Literal is a reading (X9); D dropped: juniper's bp.py text format and its oracle, eject, sim args |
| test_isotropy.py | 5 | 0/5/0/0 | a design built at turns 0..3 gives rotations of one layout (sealed design, Stack, negative cells, cover) | G26 | G26 | no | - | Needs tools/isotropy.py harness rewritten (test_isotropy_tool); sources use sealed and old kinds. Slow |
| test_module_rot.py | 7 | 0/7/0/0 | a sub-module's rot turns its contents about its origin; nested turns compose; nets still connect | - | G9, G10, G17, G26 | no | - | B: MinerRow/SmelterRow/AsmRow source; reads games/nauvis dir (outside tests); slow (routes in every rot) |
| test_origins.py | 4 | 0/4/0/0 | `@(x,y,rot r)` turns about the origin; Literal's origin is its file's (0,0); growth keeps pieces | G11 | G8, G9, G10, G11, G19 | no | - | B: MODULE/Chest/Assembler/Entity source; Literal test writes a json blueprint on the fly; target fk.geom / fk.lang |
| test_placement.py | 3 | 0/0/3/0 | corner hints place cells via Transform at every rot; deep local converts in one call; turned port record | G8, G9, R0-R2 | G8, G9, G21, G22 | no | - | C: spec has no corner hints (G8: nothing past the parser holds a corner); keep the one-call conversion tests |
| test_rail_signals.py | 6 | 0/0/0/6 | rail signals planned from a rail network | 2.1.32 | - | no | none | D dropped: "Rails are not covered" |
| test_rot_bugs.py | 3 | 0/2/1/0 | turned module keeps beacons; combinator turns with module; unturn inverts turn | ISOTROPY rules 4-6 | G9,G10,G12,G26 | no | none | B: Machine/Entity/Decider kinds; C: expand._own2 doubled-int form, rewrite on fk.geom.transform inverse |
| test_template_frames.py | 4 | 0/2/2/0 | template frame is not an obstacle, only its entities; sealed frame blocks | - | M14, M13, M27 | no | - | B: templates/free tiles; C: the two sealed-module tests (M14 module wall is a port rule now) |
| test_vector_readings.py | 5 | 0/2/1/2 | each thing turns as a pure turn of its frame: pump, machine, Stack cell 0, bus letters | G9-G12 | G9, G11, G12, M21 | no | - | B: pump/machine (G11/G12). C: Stack grows from origin (M21 `along`). D oldkinds: Bus |

### 2.3 design: 28 files, 317 tests (A 21, B 102, C 73, D 121)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_burner_row.py | 6 | 0/3/0/3 | burner drills in MinerRow, labs fed from one chest, clog finding | - | A2 P2 N2 | no; slow-ish | - | B: library MinerRow/SmelterRow modules; D dropped: CLOG/SUSHI_LIMIT checks |
| test_bus.py | 32 | 6/16/9/1 | Bus<> template: staircases, ports, rates, joints not leaks, priorities, lane flow | N6 J1 N4 F1 | N6 M29 J1 N4 F1 A3 | no; slow (routes) | agent/docs/examples/bus4.json (outside tests, absent) | B: Bus becomes a library module (fk.library); A: LaneTest/BusFlowTest splitter-priority lane graph; C: rate model/routed report; D dropped: explain |
| test_busbase.py | 6 | 0/1/0/5 | bus base example routes clean; staircase stands before its spine port; contract | - | N6 M29 | no; slow | agent/docs/examples/busbase.fk (outside tests, absent) | D placement/oldkinds: automatic staircase positions from pins, contract module, mouth nets; B: it routes clean |
| test_chest_request.py | 4 | 0/0/0/4 | requester chest asks the robots for its item | - | M28 | no | - | D oldkinds: Chest<requester> request policy (would be a `set` on a library module) |
| test_circuit_stack.py | 6 | 0/0/0/6 | CircuitStack template of circuit assemblers | - | M29 | no; slow-ish | - | D oldkinds: core template (a library module would be written fresh) |
| test_cleanup_2053.py | 10 | 0/10/0/0 | advanced-oil three fluids, electric furnace row, `modules=`, furnace column example | A2 N5 | N5 A2 M29 M20 J1 | no; slow-ish | agent/docs/examples/furnace-column.fk (outside tests, absent) | B: SmelterRow/Assembler/ChemPlant/InfinityPipe become library modules |
| test_elaborate.py | 7 | 0/6/0/1 | elaboration: net endpoints and items, type checks, duty, malformed source, imports | M2 M4 A2 | M2 M4 M5 M23 A2 | no | games/spm10/main.fk (absent) | fk.design.elaborate; sources use SmelterRow/AsmRow/Assembler; D dropped: net * (star endpoints) is not in M23 |
| test_ends.py | 8 | 0/8/0/0 | E1: finding every end (belt stop, underground exit, hold chest, even-sided turned machine) | E1 G11 G12 | E1 G11 G12 | no | - | fk.judge.ends; cases use Chest<>/Assembler<> source with hand-laid carriers |
| test_lab_megabase.py | 6 | 0/0/4/2 | Literal of a captured megabase: rails sharing tiles, Literal hands as nets, Literal poles used | - | M27, Q3, S3, X3 | no | - | D dropped: rails (not covered). C: Literal nets found by connectivity is now X3 found nets; Literal poles pass in as standing (Q3) |
| test_library.py | 14 | 0/0/7/7 | kickoff template cells take parameters, `auto` counts for the mall, old names | - | M29, M8, M11 | no | tests/library/*.fk | C: write the library cells tests fresh against fk/library. D oldkinds: `auto` gates and amounts, old names, the old kinds' refusals |
| test_limits.py | 24 | 0/5/8/11 | chest `limit=`, clog/no-limit checks, `inserter=` on rows, rip estimate, stale belts on apply | - | M28, R4, X10, X11, P2 | no (FakeLink) | - | B: ChestLimit. D dropped: LimitedProductionChecks (6) and RipEstimate (5), not promised. C: PlayerPatches, Fresh (paste removes only what stands on its cells; removal is a call) |
| test_literal.py | 12 | 11/0/1/0 | Literal import: entity list, blueprint string, capture cut, turned Literal, errors | G25 | M27, G19, G25, L4, Y8 | no | games/nauvis/plant-w3.json, plant.fkp (outside tests/) | C: the kickoff plant test asserts nets found inside a Literal (now X3 found nets); Literal area is box/shape (G25) |
| test_literal_cb.py | 4 | 1/0/3/0 | Literal control_behavior kept; `set LIT.NAME: cb.X=` | - | M28, Y8 | no | - | C: set syntax is now `set ENTITY: field = value` with the game's blueprint field (Y8) |
| test_literal_ports.py | 12 | 0/0/10/2 | JSON Literal `ports`: belt/pipe port at a frame edge, refinery outputs, capture writes ports | U4 | M27, M16, M20, X9 | no | - | A Literal has no ports now (M27); module edge ports hold the Literal. D dropped: bad_ports, ports_of_reads_file (the JSON `ports` key) |
| test_literal_settings.py | 3 | 3/0/0/0 | entity list carries a chest request, recipe, game fields verbatim | - | M27, Y8, G19 | no | - | Renames only |
| test_module_alone.py | 11 | 0/0/8/3 | `fk alone`/rates/check model a sealed module alone: open in-port a supply, open out-port a sink | - | A8, M15, M20, O2 | no | - | C: a unit judged alone (A8) is a build-script call now; 3 D (labs_measure, labs_last_line = lab; no_string_prints_a_person = tooling) |
| test_module_overlap.py | 11 | 0/0/1/10 | overlapping sealed-module frames are a warning, both route through shared tiles | - | I1 | no | - | D dropped (sealed frames); only two_entities_on_one_tile_still_stop maps to I1 (C) |
| test_modules3.py | 13 | 0/7/3/3 | sealed module ports are tiles routers meet, route inside frame, crosses-frame report | U1 | M13, M14, M16, I1 | no | - | B: port edges, parent routes around child; C: seal_reports_a_crossing, contents_past_declared_size, module_without_frame stays out of layout; D dropped: size_alone_seals, transparent module |
| test_platform.py | 23 | 0/0/0/23 | space platform: foundation tiles under every entity, hub, mouth, islands, sim paste order | - | - | no | - | D dropped: space platforms are not in the spec |
| test_port_unpinned.py | 1 | 0/1/0/0 | three unpinned ports on one side are placed and routed | - | G14, M16 | no | - | B: sealed module source with `@e`; uses fk alone (unit alone); target port placement for unpinned `@w` |
| test_ports.py | 38 | 0/17/10/11 | ports on module definitions: size/box, sealed refs, pairs and lanes, stars, direction/items checks | V1 | M14, M16, M20, M22, G13, G14, M4 | no | data/elaboration-baseline.json (and games/ designs) | B: port/ref/refusal tests; C: lane-pair and lane-pin tests (lane pair ports routed as a pair now; fluid pair refused); D dropped: stars `s.*`, every_existing_design_elaborates_identically (baseline), sealed per instance, transparent modules, module without size |
| test_ports2.py | 17 | 0/10/0/7 | whole-belt `X\ | X` ports on both lanes, unpinned ports face partner, recorded port tiles | - | M16, M20, G14, F1, N2 | no | - |
| test_smelter_array.py | 10 | 0/8/0/2 | SmelterArray template: side-loaded ore+coal columns, 24/column, full belt, routed rates | - | M21, M29, F1, A4 | no | games/v2-bench/smelter-stack-ghosts.json, agent/docs/examples/smelter-array.fk (outside tests) | Becomes a library Stack module; B rewrite. D oldkinds: n_auto, as_examples_md_says |
| test_spm10.py | 7 | 0/5/2/0 | spm10 factory: shape, nets never merge, red+green 10/min, iron binds, plates hand calc | - | J1, A4, P1 | no | games/spm10/main.fk, data/bad_sushi.fk | Good corpus/acceptance candidate; old kinds in source. C: the two sushi-sink warning tests (leak finding now J1) |
| test_stack_auto.py | 6 | 0/0/0/6 | Stack `n=auto` sized by the rate model | - | M21 | no | - | D oldkinds (auto) |
| test_stacks.py | 11 | 0/5/6/0 | Stack of cells: mating ports, net per pair, refs to end cells, turned stack growth/head | - | M21, M22, G26 | no | - | C: M21/M22 mating and `s[k].p` naming are new; B: routing/filter/literal tests |
| test_unsized_modules.py | 3 | 0/0/1/2 | module sealing changes; a lane pair named by either half | - | M14, N2 | no | - | D oldkinds: sealed/unsized (2). C: lane pair naming (recent lane-pair work) |
| test_void_end.py | 12 | 0/0/0/12 | `Void` end kind: unlimited sink, never built, on lava | - | - | no | - | D oldkinds |

### 2.4 asks: 1 files, 1 tests (A 0, B 0, C 1, D 0)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_unbounded_demand.py | 1 | 0/0/1/0 | no-rate line names the demand and points at fk stock | - | A9, P1 | no | - | C: A9 now means joining only |

### 2.5 judge: 12 files, 172 tests (A 53, B 64, C 40, D 15)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_connect.py | 45 | 38/0/0/7 | carrier graph and per-net connectivity: belts, undergrounds, inserters, leaks, sinks | J1 F1 E1 J2 | J1 F1 E1 J2 J7 M16 | no, fast | games/spm10 (outside tests, absent) | A: fk.judge on hand-built layouts (.fkp text, endpoints dict); D placement/oldkinds/dropped: place-left-out, plot-per-factory surface, redgreen rows (3), `_sinks` report line, infinity-chest kind |
| test_connect_fluids.py | 10 | 10/0/0/0 | fluid net connectivity and fluid leaks over fluid boxes, from .fkp layouts | J1 N5 | J1 J7 N5 F1 | no | games/nauvis/plant.fkp (absent in prototype) | fk.judge.reach/leaks; takes router-form layouts via fk.router.crossing; no .fk source; one case reads a plant file that is not in the tree |
| test_flowcut.py | 26 | 0/17/9/0 | unit judge, cuts (max-flow elements), bounds that bind, Short rows | W7 W13 J3 J7 B9 A3 | J1 J3 J7 B9 A3 A4 A8 | no | tools/route_bench, tools/shortfall (not in tests/) | fk.judge.shortfall/flow; B: cut/bound/Short tests need bench-job source rewritten; C: unit-judge tests (units are the script's choice, M15; judge sees the flat design, J7) |
| test_fuzz_cases.py | 4 | 0/3/0/1 | fuzz designs: side-load onto tunnel exit, lone drop belt turned, design-bound vs unresolved boxed in | J1 J2 J3 | J1 J2 J3 F1 | no | tools/fuzz_bench.py, tools/shortfall.py | B: sources from fuzz_bench in old kinds; D placement: 'boxed in by what the toolkit placed' (no placer) |
| test_hold_sides.py | 5 | 0/5/0/0 | sink bound: a chest takes one hand a side, so a row is design-bound | V1 | J3, R1 | no | - | Chest source and flowcut.judge_unit; reads agent/docs/examples/bus4ribs.fk (outside tests/, old bus kind, needs a library rewrite). Slow (~1 s each: routes) |
| test_judge.py | 33 | 1/24/8/0 | one judge: reach, leaks, asks met, shortfall classes, verdict line, port lanes | A1 A4 A5 A7 A8 C5 E1 J1 J2 J3 J4 J5 J6 N3 P1 P2 R2 | J1-J6, J7, A1, A4, A7, A8, E1, N3, P1, P2, C5, B20 | yes (1 test, AgainstTheOracle) | - | Core judge target fk.judge. Uses steps.place (placement!) only to read source positions. B: Chest/AsmRow/SmelterArray and `lanes` source. C: steps.Cap/allow lists, "limited by setting" via source settings, shipped build script calls, build ends with verdict (B20 run context). Imports tests.test_paired_drivers, test_examples_docs. Slow |
| test_lane_trace.py | 11 | 4/7/0/0 | lanes.contents traces items along lane physics; no item on a lane of a net not carrying it | A5 J1 N4 T6 | J1, F1, A5, N4 | no | - | A: hand-laid belt traces. B: routed smelter pair, paired column (SMELT, `lanes`); uses the corpus entry bay-yelbay (the corpus has bay-redbay, not that one) |
| test_net_any.py | 3 | 0/3/0/0 | `net X any:` connected when each driver reaches some consumer and each consumer is reached | - | N3, J1, M24 | no | - | B: Chest/Assembler source; reach word `any` is in spec; target fk.judge |
| test_routed.py | 15 | 0/2/6/7 | routed-rate solver V2: delivered rates, too-thin lines, settle | CORE-V2 | J1,A1,A4,R1 | no | none (games/redgreen) | C: capacity per connection/binding hand against fk.judge.flow; D dropped: prediction/settle tests (A1: flow not promised) |
| test_shortfall_rows.py | 13 | 0/0/13/0 | each root shortfall names what binds it; limited-by reads net word; sinks take shares | 5.0 W1 | J3,J4,A6,A9,P1,M24 | no | none (tools/shortfall.py, route_bench jobs) | C: rewrite against fk.judge.shortfall; `limited` net word and intermittent-with-rate |
| test_sushi_rates.py | 3 | 0/3/0/0 | multi-item requester on one net: warning, mixed cell like two chests, unwanted report | - | J1, F1, A4 | no | - | B: Chest<requester> multi-item source |
| test_unit_ports.py | 4 | 0/0/4/0 | unit judge reads boundary ports and literal belts like the whole-layout judge | A8 | J7, A8, M16 | no | - | C: judge handed the flat design (J7) |

### 2.6 router: 50 files, 523 tests (A 130, B 248, C 86, D 59)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_beltless.py | 3 | 0/3/0/0 | machines 1-3 tiles apart: router lays zero belts, only inserters | P2 N2 | P2 N2 M17 | no (docstring only); slow-ish | agent/docs/examples/beltless.fk (outside tests, absent) | B: sources use Chest<>, Assembler<>, Lab; fk.router via fk.router.crossing |
| test_build_speed_2126.py | 4 | 2/0/2/0 | rate solver settles with smaller step; router walk budget | - | A3 U5 | no; slow (<=60 s bound) | golden/live-20261101/world.fk, agent/docs/examples/gears.fk (absent) | A: WALK_BUDGET tests on carried router (U5 effort in work units); C: old rate solver, ask table is fk.asks now |
| test_carry.py | 7 | 0/3/4/0 | carry prices: inserters as carriers in the search, hop branches | N2 P2 | N2 P2 B19 U2 | no; slow-ish | - | B: FAN source uses Chest<>/Assembler<>; C: cost words parsed from strings (B19), prices owned by the call |
| test_centres.py | 33 | 5/0/22/6 | router's centre record and the enter/leave crossing | G7 G11 | G7 G11 G22 L1 L3 I1 | no, fast | - | C: fk.router.crossing has a different shape (G22, keys ~net/...); A: hand-cell/centre tables; D: rails, claims, surface, corner-held instance, .fkps names |
| test_direct_share.py | 9 | 0/9/0/0 | one hand per (driver machine, consumer machine) pair; shared hands; riders | H1 H2 N2 W12 | H1 H2 N2 J1 | no | - | fk.router (carried); sources use Chest<> and Assembler<>; rewrite on library modules |
| test_driver_side.py | 29 | 26/3/0/0 | lane search driver side: drill starts on drop tile, carry hop, one tunnel for two hands, tree fronts | F1 N2 W6 | F1 N2 P2 | no | - | fk.router.carried.lanesearch/handopts, called directly as the private form; 3 B tests build via Literal<file=row.json> names and Chest<> |
| test_far_priced.py | 9 | 9/0/0/0 | far (long-handed) hand priced against belts and short hands in one search | P2 N2 | P2 N2 | no | - | fk.router.carried.handopts/lanesearch/steiner direct; no source; rename only |
| test_fluid_2129.py | 2 | 2/0/0/0 | fluid_route distance map equals a whole-box BFS | N5 | N5 | no | - | fk.router.carried.fluid_route; no source |
| test_fluid_boxed_port.py | 2 | 0/2/0/0 | a walled-in fluid connection tile is left by a pipe-to-ground; judge grades fluid ends by pipes | B9 N4 | N2 N4 N5 J1 | no | - | sources use InfinityPipe/ChemPlant/Chest<> |
| test_fluid_route.py | 10 | 1/8/0/1 | fluid router: pass-through boxes, water/steam, crossings, keep off connection tiles, determinism | N5 D2 | N2 N5 U4 L4 | no | games/lab-fluids (absent) | Boiler/SteamEngine/InfinityPipe kinds; D tooling: committed layouts equal what the game's flow writes; the game folder is missing from the prototype |
| test_hand_options.py | 21 | 1/18/2/0 | inserter options per machine end: rungs, types, force, perimeter tiles, reuse at another flow | P2 A2 W10 W12 W13 P1 | P2 A2 P1 N2 U2 | no | - | B: Chest<>/Assembler<> source; C: ForceTest (force and --hand any/hands step; P2 effort is now asked in the build script) |
| test_hand_sizing.py | 13 | 0/6/7/0 | hands counted per link (more than 3, bulk), too-thin check, unit key carries hand count | A1 A5 A7 W16 | R1, P2, A1, A7, U2, J3 | no | - | Chest/Assembler source (B). C: compile key with hand count, force.json hand-size read, `hands` step and its too-thin lines are gone. Target fk.router (carried hands/handopts) |
| test_handopts.py | 21 | 21/0/0/0 | inserter option sets for a machine end: arithmetic over the catalog | W5 | R1, P2, F2 | no | - | Pure functions of fk.router.carried.handopts and the catalog; renames only. Settings tests (fixed type/count/off) become options of the call |
| test_hands.py | 20 | 2/6/12/0 | hands step: lowest rung raised where flow needs, modes, allow lists, downgrade, research read | B5 R1 R4 | R1, R4, P2, B10 | no (builds a scratch game folder, no server) | - | Builds through surface files and the `hands` step: gone. A = RungTest arithmetic. C: maximize/minimize modes, `settings NET: inserter only`, force read, single-machine `inserter=` (R4 now differs, DIFFERS 3) |
| test_inserter_moves.py | 6 | 0/6/0/0 | inserters as carriers in the lane search (long hand carries a net over a belt, branches, coal line to burners) | J1 | N2, J1, P2 | no | - | Old kinds in source (rows, Chest); kernel behaviour kept. Slow (routes) |
| test_join.py | 7 | 0/6/1/0 | several iron works and consumers on one net: elaborate, route, connect, plates arrive, trunk binds | V2 | N1, N2, A4, J1, J3 | no | - | SmelterArray source. C: `tier_minimize` (belt tier is build-script effort, P2). Slow |
| test_lane_growth.py | 3 | 0/1/2/0 | one net over three stages grows (a->b, a->b,c, a,x->b,c) | - | S2, N6, S4 | no | - | C: dnp/stage-cut forms (stages gone); B: grown form |
| test_lane_growth_kinds.py | 11 | 0/11/0/0 | wide, pinned, pair, seed and rider nets grow from what stands | W9 | S2, S4, N6, H2, H4 | no | - | Old kinds and `width`/lane words in source; imports from test_lanejob and test_lanes_pairs. Slow |
| test_lanejob.py | 24 | 0/22/0/2 | lane job variants (plain, pair, wide, pin), tiers of search, no fallback engine | W16 W4 W6 | N2, N3, P2, R2 | no | - | All source driven with `width`/`lanes`/pin words; imports test_lanes_pairs, test_pair_ports, test_width2, test_stacks. D dropped: "the bridges are gone", "no net is the old engine's" (structure tests). Slow |
| test_m2m.py | 15 | 12/0/1/2 | flow above one belt: augmenting lane search, m2m net, balancer plans, max-flow | W14 | N2, N3, P2 | no | - | A: augment, Net, balancer plan, maxflow (carried m2m/maxflow). C: `width 4` ribbon default (width asked in script). D dropped: GoneTest (module-structure checks) |
| test_main_routes.py | 2 | 0/2/0/0 | two fuzz designs the router must route whole (tail in tree, driver reaching no stem) | J2 | J1, N2 | no | - | B: Assembler/Chest source; uses tests.test_stacks helpers (flat_of, routed); target fk.router.crossing; slow |
| test_module_scope.py | 3 | 0/0/2/1 | `route --module X`: a module's patch scope; other routes kept | - | B9, S2, M15 | no | - | C: per-unit routing now a script call (B9); D dropped: not_sealed report |
| test_native.py | 7 | 0/0/0/7 | Rust fkroute kernel against its Python mirror (walk, lane physics, check mode, fallback) | K1, W16 | - | no | - | D parity; skipIf kernel not installed |
| test_near_box.py | 3 | 1/2/0/0 | net searched in its own box first, then whole frame (`route._near_box`) | - | - | no | - | A: test 1 builds a NetJob directly against the carried router; B: 2 use Chest/Assembler source; tests a private router optimisation; fast |
| test_patch_ends.py | 5 | 0/5/0/0 | a standing belt as a new end of a standing route (branch past corner, splitters, port corner) | - | N6, S3, S4, S7 | no | - | B: Chest/Assembler source; target fk.router standing routes |
| test_pipe_material.py | 5 | 0/0/0/5 | `route --pipe` material and pack default (copper for Sea Block) | - | - | no | - | D dropped: pipe material option/pack default not promised |
| test_presearch.py | 3 | 0/0/0/3 | route._Near local graph equals whole-layout walk; seal_checks equal whole walks | 54-presearch | S2,U1 | no | none | D parity: private fast path vs slow path equivalence; sources use sealed module + MinerRow |
| test_pump.py | 6 | 2/3/1/0 | Pump ends two nets; pipe segment past 320 tiles; needs a pump is design-bound | N5 | N5,J3 | no | none | A: connect.long_pipes tests (fk.judge.carriers.long_pipes exists); B: Pump<..>/Boiler kinds; C: `net a: x -> pp -> y` chain form |
| test_ribbons.py | 21 | 2/0/0/19 | width/bundle/net each ribbons: belts routed together in order, ribbon tunnels | 2.1 ribbons | N2,P2 | no | nest/bus-ribbon.fk | A: 2 direct ribbon(Grid) searches (fk.router.carried.ribbons); D dropped: `width N`, `bundle`, `net each` words and their elaboration/route tests (12 use old Chest/Src/Dst modules) |
| test_route.py | 28 | 1/25/0/2 | route small nets (splits/merges, sushi, fluid, patches, redgreen) and judge them | R1,N2,S2,F1 | J1,N2,N4,N5,R1,S2,Z5,M27,F1 | no | none (reads games/redgreen, agent/docs/examples/*.fk, bus4.json outside tests) | B: all use MinerRow/SmelterRow/AsmRow/Chest/Assembler text; 6 patch tests use route_layout(patch=) -> go through fk.router.crossing; A: bus4.json Literal read; D placement: Spm10 shelf-pack; D oldloop: lab-kxm game. Slow: redgreen |
| test_route_calls.py | 6 | 0/6/0/0 | whole route = unit calls in turn; one-net call; table passed in | B9,U1,A3 | B9,U1,A3,M15 | no | agent/docs/examples/{plastic-cell,furnace-column,beacon-cells,library-lines,blue6,power-shed}.fk | B: examples are sealed-module/stack sources; slow-ish |
| test_route_cost.py | 14 | 8/3/1/2 | router prices (belt, ug, split), open-ground tunnels, memo key | 4.0.17 | P2 (prices are private; no id) | no | none (games/redgreen for 1) | A: pure lanesearch/RouteCtx tests on fk.router.carried; B: 3 on old text; C: routestep.settings option check (B19 values); D parity: FK_NATIVE native_same and check_mode |
| test_route_cycle.py | 2 | 2/0/0/0 | two nets with one way: one laid, bounded searches | W10/W12 | - | no | none (imports test_unitroute Made helper) | A: unitroute.negotiate internals, no source; needs test_unitroute helper too |
| test_route_guard.py | 16 | 0/16/0/0 | underground pairing guard, merge spare output, tapped belt end on adversarial layouts | F1 | F1,J1,N4 | no | none | B: MinerRow/Chest source plus pinned Literal "wall" in old .fkp lines |
| test_route_keep_2074.py | 2 | 0/0/2/0 | new module port patched into standing net; moved chest keeps belts | 2.0.74 | S2,U1,M14 | no | none | C: sealed Mil module, place line, buildrun steps |
| test_route_orders.py | 6 | 0/2/0/4 | nets in shuffled orders: all route, spread of carriers | W12 | N4,H1,J1 | no | data/line11.fk, early-mall example | B: 2 (every net routes in any order; no two riders on a lane); D tooling: route_orders measure and spread bars (4); slow (~50 s) |
| test_route_overlap.py | 3 | 0/3/0/0 | judge fails two carriers on one tile | 5.0 overlap | J1,I1 | no | none (imports test_stacks LINE) | B: Stack/old line source |
| test_route_policy.py | 9 | 1/8/0/0 | order (first), skip, failed-net memory, retry, fluid pass budget | 3.0 | S6,B9,U5 | no | none | A: _named patterns; B: Chest source, mocks on private route funcs |
| test_route_promote.py | 4 | 0/4/0/0 | band too wide to tunnel crossed by promotion | 5.0 | P2,F1 | no | none | B: old text, route_layout |
| test_route_review50.py | 8 | 2/5/0/1 | review defects: drills linked, pair carry prices, fit ladder, straight nets | 5.0 review | F1,R1 | no | none (imports test_stacks, test_pair_ports) | A: arms/fit tests; B: flat_of(PAIR/LINE); D tooling: ROUTER version constant |
| test_route_source.py | 3 | 0/2/1/0 | route printed as `seed NET "PIECE"` lines and read back | S4,S5 | S4,S5,S7 | no | none | B: seed lines/lang read-back; C: net-file record (design.write_net store) |
| test_route_speed.py | 10 | 6/4/0/0 | no repeated work: searches, solves, host walks, hand rows | 5.0 review | U1,U5 | no | none | A: lanephys/ls internals; B: 4 use GREEN_CELL old text and rates.solve inside router |
| test_route_taps.py | 7 | 0/7/0/0 | k inserters on one machine when one hand carries too little | 3.0 | R1,N2,A4,F2 | no | none | B: module Cab/Pair sources via build steps and avail |
| test_route_units.py | 3 | 0/3/0/0 | route-once across units; seeded net left to its seed | 3.0.1 | M15,B9,S3,S4 | no | none | B: sealed-unit text |
| test_settings_words.py | 8 | 0/0/8/0 | routing settings in plain words, three places, no escalation | P2 | P2,B19,H3,U2 | no | none | C: words become values (Effort/Scoped in fk.router.options); source words dropped (R3, M24) |
| test_sink_side.py | 14 | 0/12/0/2 | 1x1 chest end: hands by lane search, wrap/tunnel, splitter branch per hand, flow down a tree | W5 | N2, M17, A4 | no | - | fkcore.handopts/steiner internals via router crossing; source uses Chest<...> (library cell now). D oldkinds: the_bridge_names_are_gone, the_switch_is_gone |
| test_tap_order.py | 2 | 0/2/0/0 | taps ordered by what each takes above its ask (route._over_asks) | - | A4, N2 | no | - | router internals, source old kinds |
| test_tiers.py | 17 | 0/0/17/0 | belt tier per connector: minimize/maximize/only yellow, budgets, tunnels | - | P2, F2 | no | - | C: belt tier is a P2 effort asked in the build script; marked slow |
| test_unit_hosts.py | 21 | 0/20/1/0 | sharing a belt: host/rider, free lane, hand refusals, share off, seeds, stale riders | H1-H4 | H1, H2, H3, H4, S4 | no | data/mall-shared.fk, data/line11.fk | Corpus-like designs mall-shared, line11 (carry as corpus entries). C: net file keeps `rides` (old store form) |
| test_unitroute.py | 36 | 24/10/0/2 | unit route negotiation: prices, clashes, give way, soft ground, known routes, no clock | U4 | U4, B9, N2 | no | - | A: pure loop tests on a made-up search (carried router, renames only). B: build-level tests with Chest/AsmRow. D oldkinds: switch gone, claims gone |

### 2.7 lanes: 21 files, 196 tests (A 76, B 76, C 15, D 29)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_balance.py | 15 | 5/10/0/0 | reach/balance net words, lane-graph split judge, Balancer templates and routed chains | N3 F1 | N3 M24 J1 F1 N2 | no, slow-ish (routes) | uses fkcore/data balancers | A: lane-graph tests (fk.judge/fk.physics); B: sources use Chest<>, `width`, Balancer<> kind (library module) |
| test_drill_cells.py | 9 | 2/7/0/0 | drill drop tile and drop lane, drill cells in Stacks, MinerRow lays no belt in a cell | F1 N2 | F1 N2 M21 G11 | no | - | A: the drop-tile fact and the measured drill lane; B: DrillCell/MinerRow/Chest<>/module box source and Literal<file=> with named ports (M27 gives a Literal no ports) |
| test_lane_goal.py | 6 | 4/2/0/0 | lane graph reach on hand-laid belts; pair routed by the lane goal | N3 | F1, N3, H1 | no | - | A: lanes.reach on Entity belts (game centres; new judge lanes take cells, port converts). B: smelter pair and wide net sources (`lanes`, `width`). Imports tests.test_lanes_pairs.SMELT, test_width2 |
| test_lane_lead.py | 5 | 5/0/0/0 | which driver leads the trunk (steiner LaneJob) | - | - | no | - | Synthetic jobs; carried steiner, renames only. No promise id |
| test_lane_overlap.py | 10 | 10/0/0/0 | a lane tree lays nothing over itself (known seeds, fuzz) | - | I1 | no | - | Synthetic fields on fk.router.carried.steiner; fuzz is slow |
| test_lane_reroute.py | 4 | 4/0/0/0 | reroute rounds never leave a hand over no belt (fuzz) | - | I1 | no | - | Synthetic; renames only |
| test_lane_state.py | 16 | 12/0/0/4 | lane-state search on synthetic fields, confirmed by the lane graph; lane table as data | N1 | F1, N2 | no | - | A: pairs, hosts, drops, taps, table. D parity: NativeParityTest (kernel vs Python). Entity rows are in game centres |
| test_lanephys.py | 9 | 9/0/0/0 | the lane physics table, every row | V2 | F1 | no | - | Target fk.physics.lanephys; renames only |
| test_lanes_check.py | 8 | 0/0/0/8 | `could-pair` advice: a design that feeds one row on two belts | - | - | no | - | dropped: the advice is for the `lanes` source word, which no longer exists (P2) |
| test_lanes_pairs.py | 30 | 2/14/13/1 | `lanes A \ | B` source, `net=A\ | B` record, judge, route, patching pairs, rates per lane | V2 W9 | N3, H1, H2, H4, I1, F1, S2, F2 | no |
| test_pair_join.py | 10 | 0/9/0/1 | lane-pair join, seeds on either net of a pair, gear maker drops onto seeded belt | J1, N3, P5, S4, S5, S7 | F1, J1, S4, S5, S7, N3 | no | - | B: `lanes a\ |
| test_pair_leak.py | 2 | 0/2/0/0 | two nets at a paired port are one belt; a pass-through is not served with both lanes | T6 | J1, F1 | no | - | B: uses library column cells and `lanes` lines; slow (build) |
| test_pair_ports.py | 1 | 0/1/0/0 | paired belt between two ports routes round corners | - | J1, F1, N2 | no | - | B: PairM/Arm module source with `lanes`; uses tests.test_stacks helpers |
| test_paired_drivers.py | 3 | 0/3/0/0 | paired belt port to port with makers of either net on either side | J1, N4 | J1, F1 | no | - | B: `lanes a\ |
| test_port_line.py | 5 | 0/0/0/5 | `port-not-in-line` check: a pinned pair port feeds a straight stem of lanephys.STEM tiles | D3 | - | no | - | D dropped: check line for the side-load stem has no promise |
| test_port_pairs.py | 6 | 0/6/0/0 | two nets into a cell's paired port, one per lane; lane feeds; own lane alone | G1, J1, J2, N4 | J1, F1, M20 | no | - | B: SmelterPair/ChemCell, `lanes` source via elaborate_file; reads library files |
| test_split_lanes.py | 14 | 0/6/0/8 | filtered loader from a multi-item chest; `net X split:` one item per lane | F1 | F1, N2 | no | - | B: filtered-inserter tests (pick-up merge unless filtered). D dropped: `split:` net word is not in M24 (8 tests) |
| test_tap_filters.py | 5 | 0/5/0/0 | chest tapped off a two-item belt: hand filtered to its item | F1 | F1, N2 | no | - | B: TapArm/Chest source |
| test_through_belt.py | 6 | 0/6/0/0 | a stack's through belt that cells add to: lane asked per cell, cut names a lane | - | M21, A4, F1 | no | - | B: Stack of sealed cells source |
| test_throughput.py | 23 | 23/0/0/0 | lane graph + flow solver: F1 rules on hand-built .fkp, inserter rates, smelter and balancer benchmarks | F1, F2 | F1, F2, A4, C5 | no | games/v2-bench/*-ghosts.json (outside tests) | A: carries as is (judge/lane physics, .fkp text). 7 tests need the v2-bench ghost json copied |
| test_width2.py | 9 | 0/5/2/2 | a net on both lanes of one belt: 24 furnaces, 15/s on one yellow belt, lane pair | - | N2, P2, F1 | no | - | B: routing tests. C: left/right and pair-cannot-be-wide (lane pair). D oldkinds: `width` source word parsed/refused |

### 2.8 covers: 12 files, 187 tests (A 37, B 5, C 69, D 76)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_beacon_cover.py | 5 | 0/0/5/0 | `cover beacons`: count asked per machine, shortfall by machine | Q1 Q4 Q8 Q10 | Q1 Q4 Q8 Q10 Q9 Z5 | no, fast | - | C: fk.covers.beacons takes layout + targets + count as inputs; `beacons=N` in source and keep_out names change |
| test_cover.py | 25 | 17/0/8/0 | power cover: every electric entity in a supply area, one wire network, gaps, keep-out, standing poles | Q1 Q3 Q4 Q6 Q9 Q10 | Q1 Q3 Q4 Q6 Q9 Q10 Z5 | no | games/spm10 (path only) | fk.covers.power; C: pinned poles that move/vanish, apply_cover/record, per-sealed-unit alike poles, rerun replacing its own poles (Q3 says no memory), one network per power id (Q6) |
| test_cover_checks.py | 4 | 4/0/0/0 | cover checks (power/robots/beacons) as calls; power targets subset; split network parts | Q10 Q11 | Q10 Q11 | no | - | fk.covers.*; layouts are .fkp text; rename only |
| test_power_cover.py | 2 | 0/2/0/0 | `cover power` lays poles from the layout alone, last build's poles laid again | Q3, Q6 | Q1, Q3 | no | - | B: elaborate with machine kinds, then steps; target fk.cover.power |
| test_power_domains.py | 28 | 0/0/18/10 | power domains covered apart, copper lines, PowerSwitch, Accumulator, Decider/Arithmetic, no-source/power-short/switch-never | - | M19, M26, Q6, Q12, Y13, Y14, B10 | no (fake read) | - | C: domains become power net ids and switch power ports; D oldkinds: typed Decider/Arithmetic/conditions/preludes (Y8 is raw `set`); `tests.plot_box` helper |
| test_power_grid.py | 31 | 0/0/14/17 | world grid as a power parameter, pole kinds as input and mixing, bridge to grid poles, grid read | P1, P2, G1 | Q3, Q6, Q9, M26, Y13 | no (mock reads) | - | C: pole kinds list and mixing, bridging to standing poles passed in (Q3); D dropped: `power_grid` source line, grid read/avail/record, no-power report |
| test_power_robust.py | 26 | 0/0/0/26 | power robustness tiers/budget/seed and the copper wire cap | P7 (PLAN-POWER) | - | no | none (imports test_power_grid, test_terrain_flow helpers) | D dropped: robust option, wire cap, terrain-read grid, dnp poles are not in SPEC |
| test_power_tool.py | 11 | 7/0/3/1 | power.poles/check, robots.ports/reach, stock.bill as build-script tools | Q1-Q11 | Q1,Q3,Q4,Q6,Q7,Q10,Q11 | no | none (reads kickoff/template, agent/docs/examples/build-power.py outside tests) | A: fk.covers.power/robots on a fk.layout.Layout; C: stock bill/read and the 3 example-build tests; D dropped: small poles when stock short |
| test_reach_offline.py | 9 | 0/0/4/5 | roboport reach checked offline against standing roboports; terrain --reach blocks ground | 3.4 | Q4,Q7,Q10,Q11 | no | none (imports test_terrain_flow) | C: check_reach(4) as Q11 check with standing roboports passed in; D terrain: floorplan/read_terrain --reach (5) |
| test_roboport.py | 4 | 0/3/0/1 | roboport as 4x4 machine with robot-feeder chest and inserter | 0317/0928 friction | M29,Q4,M17 | no | none | B: roboport must become library module; D dropped: "coverage roboport not unfed" check |
| test_robots.py | 32 | 9/0/13/10 | cover robots: logistic/build modes, joins (Chebyshev), standing/kit roboports, no-robots surface check, stock/bill | SPEC 16 (old Q1-Q11) | Q1,Q4,Q5,Q7,Q10,Q11,Q3,G26 | no | none | A: pure cover tests (mode error, build/logistic reach, far chests, touching squares, split, gates); C: standing roboports, checks, area, minimal set; D oldloop: kit/stock/surface/apply (10) -- split taken from test names, bodies not all read |
| test_stage_cover.py | 10 | 0/0/4/6 | cover power across DNP stages: poles kept, lent, trim, steps | - | Q1, Q3, Q10 | no | power/p0 | D oldloop: dnp/stage tests (6). C: no committed pole moved, twins share, unserved machine named, pinned poles suffice (Q3 standing poles) |

### 2.9 circuits: 7 files, 115 tests (A 10, B 4, C 62, D 39)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_circuit_poles_order.py | 8 | 0/0/8/0 | circuit poles after routes, on free tiles; wire-port pole deterministic | - | Y9 Y10 M18 Y4 Q6 | no; slow-ish | games/redgreen (docstring), imports tests.test_circuits, test_wire_ports, test_words | C: fk.circuits wire-laying step; sources use old `when` guard and sealed hulls |
| test_circuits.py | 48 | 5/0/18/25 | circuit language: limits, guard, selectors, wires, gated nets, codec, re-lay | - | Y1 Y2 Y3 Y5 Y6 Y7 Y8 Y9 Y10 Y12 M28 L4 X7 | no (server only in comments) | imports tests.test_own, test_sense | D oldkinds: stock limits, `when`/guard, gated nets, selector-on-router-hand, fill=; C: wire/signal/long-wire/set tests; A: blueprint codec round trips |
| test_cut_wires.py | 2 | 0/0/0/2 | a captured wire between two Literals cut from one capture is laid again | - | Y5 | no | - | D dropped: the core adds no wire (Y5); Literal<box=> cuts and captured-wire laying are gone |
| test_ghost_wires.py | 12 | 5/0/7/0 | pasted layout's wires ride with the paste; ghost wire ends; raw circuit setting fields checked against the game's | - | X10 Y8 Y13 Y14 M28 | no | - | A: codec.unknown_raw_field and blueprint field data (fk.layout.blueprint); C: sim paste carrying wires, ghost ends (Y14, Y16), wire pass |
| test_open_circuits.py | 31 | 0/4/17/10 | raw `cb.`/`bp.` settings, signals from game, any building with a connector on a wire, drift on raw fields | - | Y1, Y2, Y4, Y5, Y7, Y8, M28, X7 | no | data/blueprint_fields.json | C: raw settings become `set ENTITY: field = value`; B: the `$p`-in-condition parser tests; D oldkinds: typed template/prelude presets, `a_roboports_default_signals`, no-wire lines |
| test_plant.py | 5 | 0/0/4/1 | games/plant builds plant-w3 entity for entity: 28 entities, 8 copper + 1 red wire, fuel saver settings | - | Y3, Y4, Y5, Y8, Y13 | no | games/plant (outside tests/) | C: core adds no wire now (Y5); D tooling: the_paste_puts_it_where_the_kickoff_does; slow |
| test_wire_ports.py | 9 | 0/0/8/1 | wire port on a module edge; check lines for unused/unwired; long wire through a pole | - | M18, Y4, Y5, Y7, Y9, G26 | no | - | C: wire port is a connector of a Literal entity (M18). D oldkinds: core gates inner inserters on outer wire (Y5) |

### 2.10 planner: 6 files, 157 tests (A 33, B 2, C 76, D 46)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_freereads.py | 4 | 0/0/4/0 | free-read production stats, series and chart from fixture reads | - | K19 K20 K22 | no | - | C: stats and charts are made from the play record (K22) over every item (K20), not a watched list |
| test_play_lines.py | 3 | 0/0/3/0 | a play's log lines: game command output lines kept; paste names instances whose rows it ordered out | - | K18, X11, X16 | no | - | C: play record (K18/K22) replaces log lines; imports fkcore.placements, sim |
| test_runstats.py | 27 | 0/0/11/16 | live-run stats: deltas, recorder file, sampler, history page, research line | 2.0.x | K19,K20,K22 | no | none (scenario/fk-play/fk_stats.lua, kickoff/stats_sample) | C: delta windows (6), history/page (5) as K19/K22 on the record; D oldloop: rcon sampler, recorder file, capital (10); D dropped: research stall diagnosis (6) |
| test_sim.py | 102 | 33/2/45/22 | plan parse, K1-K9 timing, triggers, checkpoints, game verbs, background play, stock claims | K1-K9, 2.0.61 | K1-K9,K10,K13,K15-K18,K21,K24 | no (FakeSim) | data/, packs (inline) | A: plan grammar/timing/triggers/checkpoint keys (33); B: stage-file checkpoint tests (2); C: runner/readers/game verbs/minute line with fixed watch list; D dropped: `paste over`, hands, relabel, free-stock claims, wall-time estimate, old-plan refusals |
| test_sim_posix.py | 15 | 0/0/12/3 | fk sim spawn on POSIX: portal mods dir, niceness, own session, zombie reads as gone | - | K10, K11, O1 | no (spawns real procs, POSIX only) | - | C: process launch/stop of the private game (fk.planner.game); D oldkinds: the 3 portal_mods_dir tests (portal mod is old) |
| test_simview.py | 6 | 0/0/1/5 | sim save-state tree graph, explore V/H places, page graph | - | K12 | no | - | C: lineage/parent kept (K12). D dropped: places, graph page, module defs, map-coords build |

### 2.11 ratio+facts: 15 files, 221 tests (A 82, B 13, C 13, D 113)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_beacons.py | 8 | 1/4/3/0 | beacon bonus in the rate model, reach, counts on instances | A2 | A2 M20 M28 | no, fast | - | A: beacon_bonus formula; B: old `kind X = Machine<>`; C: `beacons=N` instance params and their errors |
| test_bob_inserters.py | 25 | 0/0/0/25 | Bob's adjustable-inserter vectors: capability, fkp/blueprint, router, rates, lane drop | - | - (F1 F2 L4 touched) | no (fake cat) | - | D dropped: SPEC is silent on vectors although fk/facts/arms.py carries them; add a promise first if they are to be kept |
| test_choices.py | 7 | 0/0/0/7 | `machine=auto`/`modules=auto` cheapest picks | - | - | no | kickoff (outside tests) | D oldkinds: `auto` |
| test_facts.py | 24 | 24/0/0/0 | the game's facts as data: energy, mining, modules, signals, wire connectors, fluid boxes, reach | F2 Q9 G6 | F2 Q9 G6 K24 | no | fkcore/data/facts.json, catalog.json | fk.facts.*; a few cases read old module dicts (catalog.FUEL_USE_W, templates.MODULE_SLOTS, elaborate.PRODUCTIVE): point them at fk.facts |
| test_fluidbox.py | 5 | 5/0/0/0 | fluid box connections as the game reports them (Catalog.fluid_boxes_at) | F2 Q9 | F2 G6 | no | fkcore/data/fluidboxes.json | fk.facts; data copied whole |
| test_learn.py | 14 | 7/7/0/0 | `fk catalog learn`: learned.json overlay, rows, foundry/biochamber machines | - | F2, A2, K24 | no | data/learned/foundry.json | A: overlay, rows, show/forget (fk.facts.learned). B: MachineTest sources use old kinds |
| test_material.py | 16 | 0/0/4/12 | material bill (recipes to plates), stock lines in build/paste/apply output | - | X2, K24 | no | - | D dropped: bill and stock sentences are not promised; 4 stock-view tests (stock_is_said_in_what_it_holds, bill_against_stock, avail_json_partial_read, area_bill) could be rewritten over a reading for X2 `stock` |
| test_plan.py | 24 | 22/0/0/2 | fk plan: machines and raw inputs for an item and rate, modules, byproducts, errors | - | K24, A2 | no | - | A: `plan.plan(CAT, item, machines=/rate=)` only needs a rename; 2 D tooling (fk_plan_runs_here, the_player_hears_of_it = CLI output); fast |
| test_probabilities.py | 5 | 3/0/0/2 | recipe product probabilities in catalog; expected() | 2.1 data fix | F2,K24 | no | none | A: fk.facts.catalog (expected exists), fk.ratio; D dropped: cost.item_cost; D tooling: read_facts.apply_probabilities |
| test_quality.py | 32 | 16/0/2/14 | quality as item identity, roll tables, machine/module quality, quality planner | 4.1 | F2,K24 (no promise id) | no | none | A: Key/Roll/Facts (12) + 3 plan-with-modules + blueprint round trip against fk.facts.quality and fk.ratio; D oldkinds: templates.machines, rates model, Machine kind (9); D dropped: qualityplan (5) and quality words in the tokenizer |
| test_rail_tiles.py | 4 | 4/0/0/0 | tiles a rail piece takes per direction | 2.1.32 | G12,I1,F2 | no | none | A: fk.facts.railtiles exists; tests call Catalog.tiles with game-centre floats, so rewrite arguments to cells |
| test_rate_parts.py | 2 | 0/0/0/2 | rate model settles disjoint parts on their own | 2.1.33 | - | no | none | D dropped: the toolkit has no flow/utilisation solver (A1; K24 only) |
| test_rates.py | 12 | 0/0/0/12 | rate model: utilisation, shortage sharing by appetite, waterfill | A1,A2,P1 (old) | - | no | data/red_green.fk, data/swarm_oil/oil7b_std.fk | D dropped: contradicts P1 "no fixed split"; no solver in the design |
| test_size.py | 31 | 0/2/4/25 | size step: `n=auto` rows/stacks sized to targets, asserts, consumers | - | K24, M11, A2, G4, I1 | no | - | D oldkinds (auto, size step, placement-tied tests). C: hand numbers, what_each_count_serves, duty, `fk rates` -> fk ratio calc (K24). B: polygon module area (G4), writer refuses two entities on a cell (I1) |
| test_spoil.py | 12 | 0/0/0/12 | Gleba spoilage in netlist/facts; heating tower, chamber, bacteria | - | - | no | data/learned/foundry.json | D dropped (spoilage not in SPEC) |

### 2.12 game+oracle: 27 files, 317 tests (A 16, B 13, C 181, D 107)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_apply.py | 11 | 0/0/8/3 | apply/paste against a fake link: scope, anchor, shifted paste, ghosts, refused rows | W1 | X10 X12 X16 W1 G7 | no (fake rcon) | tests.test_sense.surface | C: fk.game paste (X10) with the new single write path; D lab (free-surface lab force, ore seeding, plot-key scope) |
| test_cleanpaste.py | 5 | 0/0/3/2 | free apply keeps the record, destroys dropped entities, fulfils module requests | - | X10 X11 X17 X16 | no (fake rcon) | tests.test_apply, test_sense | C: fk.game paste/remove/record; D oldkinds: infinity-chest source kind, module-refused check |
| test_friction_2073.py | 11 | 7/0/4/0 | one-line Lua join, ring of belts settles in the throughput coupling, budget is work not clock, paste history kept | U4 U5 W1 | X13 X14 U4 U5 X17 | no | - | A: lua_one_line (fk.game.link), belt ring and budget (carried throughput, lanes); C: decon script, layout-before and newest-kept, belts a paste takes up (X10 X11 X17) |
| test_in_place.py | 18 | 0/0/18/0 | paste codec reset control behaviour, setting compare, copper-wire pass, upgrade in place | P0 P1 P2 | L4, X7, X10, X13, Y13, Y14, Y15, Y17 | no (fake link) | - | Uses half-cell rows (0.5) and fkcore.wires/apply/compose; rewrite against fk.game.write/compare and the new wire rules (layout wires listed in the paste, no pass after) |
| test_keep_settings.py | 8 | 0/0/8/0 | `paste FILE as base keep-settings` in a play, settings-only stage trigger | M0 | K14, K3, X10, X7 | no (FakeGame) | - | Stage files and stage-based plan words are gone (K14 no stages); C against fk.planner paste. Imports tests.test_paste, test_settings_only |
| test_link.py | 10 | 6/0/4/0 | link Lua is safe and registers nothing, box to game area, RCON batches, error replies | A1 | X15, G7, G5, X16 | no (fake RCON) | - | C: underground-pair snapshot read, FK_LINK switch, alert/stats reads, statistics window (record K19 form). Target fk.game.link |
| test_look.py | 18 | 0/0/12/6 | `fk look`: applied design ok N of N, foreign entities kept, unpaired undergrounds, marks, notify | - | X1, X2, X4, X5, X6, X7 | no (fake link and captures) | - | C: views as functions of a reading (X2, X5, X6). D oldloop: notify, marks, fair-play, policy overrides; D dropped: lab look |
| test_measure.py | 1 | 0/0/1/0 | measure: rates per instance from fake reads, matched by position, against the model | - | X1, X2, X4 | no (fake reads) | - | C: fk.game view over a reading, matched by cell+name (L2), not by position |
| test_oracle.py | 12 | 3/6/3/0 | oracle in a real game: teardown, belt ends, 15/s belt, capped sink, intermittent end, same layout twice, no Lua | B18, C3, O1-O5 | O1, O2, O3, O4, O5, F2, A6 | yes (Factorio 2.1; skipUnless) | corpus hourglass | A: teardown x2, same_layout_twice, scripts_send_no_lua (A count 3 + error teardown counted B); C: intermittent_end now carries a rate (A6/O2), sealed_module_ports, machine_end (connections are ports now); B: layouts built from machine-kind source; slow |
| test_oracle_lua.py | 2 | 0/0/2/0 | Lua mode: stack makes full-speed figure; balancer passed over | - | O6, O7 | yes (Factorio 2.1) | corpus designs | C: Lua mode stands library-module entities, not kinds (DIFFERS O6); slow |
| test_oracle_more.py | 11 | 0/7/4/0 | oracle: fluids, pair/multi-item ports, pipe ends, modules and beacons, settle, hands | - | O2, O5, N5, M20 | yes (Factorio 2.1) | - | C: pair_port, multi_item_port, set_hands_measure_as_research, machine_end_two_products (ports/asks by new form); B rest; reuses test_oracle helpers; slow |
| test_own.py | 23 | 0/0/14/9 | fkcore.own: the toolkit's own entities, applies, dropped rows, old poles, ghost handling | A3 | X10, X11, X16, X17, L2 | no (fake link) | - | C: one record of what was laid (X17), removal by call (X11); D oldloop: watch plots/policy/claims/sense (old sense loop); imports tests.test_sense |
| test_paste.py | 28 | 0/0/16/12 | paste engine from snapshots: upgrades, fast-replace, holds on foreign things, turned/replace | P1, P2, P3, P4, T1, T2 | X10, X11, X13, X16 | no (fake game link) | - | C: paste lays and removes only what stands on its cells (X10); D oldloop: foreign/owned/adopt holds and the `watch` surface; imports tests.test_own and tests.test_sense |
| test_placements.py | 26 | 0/0/12/14 | registry of pasted placements: ids, rows, rebuild replaces, fk paste/register/capture/look/diff by id, adopt | G9, P3, P4 | X7, X10, X16, X17, G17 | no (fake links) | - | C: the one record X17, compare X7; D oldloop: placement ids, adopt set-line proposals, plots, mating/owner rules |
| test_probe.py | 8 | 0/0/8/0 | fk inspect lines from a read: census, ghosts, taps, limit, safe Lua | exp10 inspect | X1,X2,X5,X6 | no (fixture rows from a game) | none | C: rewrite on one Reading (fk.game.reading/views); old probe.py has its own reader |
| test_robots_reach.py | 9 | 0/0/0/9 | REACH line in report_bom, apply scaffold holds no old roboport | 2.1.3 | - | no | none | D oldloop: apply/togame scaffold and BOM report |
| test_sense.py | 15 | 0/0/6/9 | sense(area): verdicts, marks, claims, keep, adopt, from_capture | 2.0 | X1,X4,X7,G7,G11,L2 | no | none (imports test_fkp, tools.fkp_cells) | C: layout verdicts, from_capture (cells), turned splitter match, foreign thing; D oldloop: marks/claims/keep/adopt/revert/duration (8); D dropped: rail half turn |
| test_settings.py | 9 | 0/0/9/0 | standing entity settings against design's as hand edits | 2.0.12 | X7,Y17,X13 | no | none (blueprint export from laptop server inline) | C: X7 comparison "other settings or wires"; rewrite on Reading and layout |
| test_settings_only.py | 10 | 0/0/9/1 | settings-only paste: recipe/request/cap/wires on standing rows | 5.0.14 | X10,X11,X13,X17,Y17,K3 | no | none (imports test_paste) | C: uses own record, placements, stage; D oldloop: ghost/mark taken back |
| test_stale_hands.py | 11 | 0/0/1/10 | paste relays input inserters after a recipe swap | - | X10, X16 | no (mocked) | - | D dropped: relay logic not in SPEC; C: "paste only says it swapped" (X16) |
| test_stats_graphs.py | 11 | 0/0/0/11 | fk stats: pollution, kills, built/mined, power-network graphs | - | - | no (fixture reads) | - | D dropped |
| test_stock.py | 6 | 0/0/6/0 | fk stock: robots in chests/roboports, flying robots, pack, largest first | - | X2, K19 | no (fixture reads) | - | C: stock is a view of a reading (X2) |
| test_togame.py | 16 | 0/0/14/2 | build reads/writes no game; diff and apply are commands on the written layout | B2, B3 | B2, B3, X7, X10, X16 | no (fake link) | - | C: fake-link tests for new paste/compare. D oldloop: python_build_runs_here, place/report-not-commands |
| test_togame_live.py | 1 | 0/0/1/0 | the written layout pasted, diffed and held in a real game | B2, B3 | B3, X10, X7 | yes (FK_LIVE_GAME=1, ~8 s) | - | skipUnless env; needs project's private game |
| test_turned.py | 8 | 0/0/5/3 | factory built over another: old belts stand turned; diff says turned; hand edit | - | X7, X10, L2 | no | data/south-over-iron/{iron,south}.fkp | C: compare/hand-edit (X7). D dropped: uncharted-ground paste tricks |
| test_wait.py | 20 | 0/0/4/16 | fk wait built: ghosts polled until gone, bound, exit codes, link errors | - | K16, K3 | no (fake link) | - | D oldloop: CLI/exit-code/budget wrapper, wire pass after wait (Y15). C: ghost counts and "built" condition |
| test_walk.py | 9 | 0/0/9/0 | net walker in world mode over kept reads: nets, ends, roots, frame crossings | - | X3, X1, E1 | no | data/walk/*.json | C: found nets from a reading (X3); readings in new form (fixtures to regenerate) |

### 2.13 corpus: 2 files, 31 tests (A 0, B 0, C 23, D 8)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_corpus.py | 24 | 0/0/23/1 | corpus entry format, admission vs a fake oracle, rounds, judge-vs-oracle 5% | C1 C2 C4 C5 C6 A3 A5 A6 P1 | C1 C2 C4 C5 C6 C7 A3 A5 A6 P1 | no (fake oracle) | repo corpus/ (entry dirs), tools/corpus.py | fk.corpus.*; entries are now design.fk + entry.txt; intermittent now carries a rate (A6); D=tooling: the hourglass bench-spec test |
| test_nauvis.py | 7 | 0/0/0/7 | games/nauvis surface: main, plant, boot factory, blueprint wires, rebuild | V1 | - | no | games/nauvis (outside tests/) | D dropped: old games/ surface designs and kinds; slow |

### 2.14 picture: 3 files, 41 tests (A 10, B 0, C 3, D 28)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_picture.py | 9 | 9/0/0/0 | fk picture: file and metadata, attributes drawn, items on belts, box/zoom, tiles, V8 as data | G23, V1-V8 | V1-V8 | yes (viewer needs game + graphics; skips otherwise) | - | A: names V ids already; terrain test feeds a terrain file (Z1 form may change); slow |
| test_picture_lock.py | 1 | 1/0/0/0 | a viewer start whose process is gone leaves a stale lock | - | V2, V8 | no | - | A: viewer internals only (fk.picture); fast |
| test_vision.py | 31 | 0/0/3/28 | fk look: zoom, layers, map mode, robots/power/defense/pollution overlays, PNG | - | V1, V5 | no (fake reads) | data/vision/look-z1-2.0.78.json | D dropped (fk look layers/live reads). C: png valid, image path default, text+image from one render |

### 2.15 build+reuse: 37 files, 338 tests (A 7, B 66, C 212, D 53)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_background.py | 11 | 0/0/11/0 | progress line per step and net, stop request, background build process | B6 | B6 B20 B1 | no; subprocess; slow (~10 s) | games/nauvis (outside tests, absent) | C: fk.build run context; old stage steps (place) gone; builds a copy of games/nauvis |
| test_boot_friction.py | 8 | 2/3/2/1 | crowded-connection finding, report_bom, `--fresh` build, port-feed graph | - | J2 R2 U1 J7 M16 | no; fast/slow mix | - | A: PortFeed (fk.judge graph over layout text); B: crowded finding sources use Chest<>; C: fresh build; D dropped (report_bom) |
| test_build.py | 23 | 0/0/15/8 | default script build, pinned second build, moved rows reroute, steps never stop, tier/hand allow lists, bootstrap | B5 B17 U3 S2 J6 | B5 B17 B20 U3 S2 J6 P2 B10 B16 | no; slow | games/nauvis, games/redgreen, kickoff/template (outside tests, absent) | C: fk.build with the new script/run context; D oldloop/dropped: cover_power(fresh), any-tier avail, report_bom, roboport reach, kickoff template, bootstrap, frames.json |
| test_build_commands.py | 10 | 0/0/9/1 | verdict line, stop only on malformed, design is an input, commands return data | J5 J6 U2 U4 B7 | J5 J6 U2 U4 B7 B2 | no; slow | agent/docs/examples (outside tests, absent) | C: fk.build/fk.api; D tooling: removed-flag messages (--from/--to/.fkb) |
| test_build_stopped.py | 1 | 0/0/1/0 | a refused option ends with verdict line and leaves no stale judge.txt | J5 J6 | J5 J6 | no | games/redgreen (outside tests, absent) | C: fk.build; old `route(cost=...)` refusal |
| test_buildrun.py | 15 | 0/0/13/2 | build as a plain Python script plus run context: steps saved, stop, patches, verdict, candidates | B1 B5 B6 B10 B14 B15 B17 U3 J5 B2 B13 | B1 B5 B6 B10 B14 B15 B17 B19 B20 B21 U3 J5 B2 B13 | no; subprocess; slow | agent/docs/examples, kickoff/template (outside tests, absent) | C: fk.build run context; D dropped: force/hands input file, live stock + .fkb refusal |
| test_code_keyed_stores.py | 2 | 0/0/2/0 | stores keyed by the toolkit's code | U1 | U1 U2 | no, fast | - | C: fk.build store keys; old compiled.Store/stepstore internals |
| test_compile_fluids.py | 6 | 0/0/6/0 | pipe nets laid with their unit, twin takes them, store holds unit whole | U1 U3 N5 | U1 U3 M15 N5 B9 | no; slow-ish | agent/docs/examples/plastic-cell.fk (comment) | C: units are chosen by the build script (M15); sealed twin concept to be decided |
| test_compile_once.py | 12 | 0/0/11/1 | sealed module routes once, twin takes its routes, store reuse | U1 U3 | U1 U2 U3 M15 B9 | no; slow | - | C: fk.build units; D tooling: old-store-said-once message |
| test_compiled.py | 10 | 0/0/6/4 | one compile store keyed by unit key; `fk compile`, reuse-lab | U1 U2 U3 | U1 U2 U3 M15 B9 | no; slow | - | C: store keys/seed in key; D tooling/lab/dropped: `fk compile`, `--reuse-lab`, force-can't-build, old store message |
| test_contract.py | 14 | 0/0/14/0 | build-script surface: step data search, judge per net/unit, step timing, add refusals, B18 surface file | B1 B9 B11 B12 B18 U2 U6 P2 T2 | B1 B8 B9 B11 B12 B18 U2 U6 P2 T2 | no | data/contract-surface.json; agent/docs/examples (absent) | fk.build / fk.api; steps read_surface/read_terrain/size/place are gone; rewrite on new step names; surface file regenerated; slow (~15 s) |
| test_cut.py | 1 | 0/0/1/0 | fk cut: rows under named instances written as a file of their own | - | B4 M3 K15 | no | repo corpus/bay-redbay/layout.fkp | new form is a script writing layouts by instance path (B4); needs a layout fixture from the new corpus |
| test_cut_pairs.py | 11 | 0/5/6/0 | pieces cut from a routed world (lane-pair branch/trunk), stack chain end against an outside machine, route again | S4 N2 E1 | B4 M3 M21 S4 F1 | no | agent/docs/examples (absent); imports test_stage_cut | C: stage.settings_of/piece_nets cuts and route(again=) become layouts by path (B4) and unroute (S4); B: Stack chain-end cases (old stack/port lines, ~ore_ |
| test_design.py | 12 | 0/0/9/3 | design database on disk: one file per net as routes land, held nets, route_area/try, unroute, chained nets | S2 S4 S5 U3 B17 | S1 S2 S4 S5 U3 B17 N6 | no | games/redgreen, kickoff/template (both absent) | C: standing routes and the store are now keyed by content (U2); D oldkinds: 3 tests of chained nets (net a -> wp -> b) and the Waypoint/Merge/Split routing library, not in M23 |
| test_fresh_vs_normal.py | 5 | 0/0/5/0 | reuse is invisible: warm vs empty stores, build on history vs fresh | U1 | U1 U2 U3 S2 | no | tools/fresh_vs_normal.py cases (54 in prototype tools) | slow (~45 s a case); rewrite on the new store and cases; the pole-keep case follows Q3 |
| test_friction_2062.py | 6 | 0/2/4/0 | port net gaining a consumer is routed, reroute again, pipes in a sealed module, capture of a design | S2 S4 | S2 S4 X1 X9 M14 | no | - | B: sources with Assembler<>/module; C: route(again=) becomes unroute (S4); capture tests become reading to a Literal (X1, X9) |
| test_hull.py | 10 | 2/0/5/3 | frame inverse/minus (A); achieved hull of a unit, no-op rebuild keeps it (C); territory and layout --write (D) | G9 H5 H6 | G9, G21, B9, M15, U3 | no | - | A: Frame.placed/unplaced/minus (fk.geom.frame). C: hull of a unit is now returned by the unit call (B9), units are chosen by the script (M15), no out/frames.json. D placement: territory + `fk layout --write` + shape.fk docs quote; one D is the old frames.json "form" refusal (dropped). Imports tests.test_examples_docs, tests.plot_box. Slow |
| test_kept_asks.py | 5 | 0/3/2/0 | a kept net records the ask it was laid for; a risen ask is judged and laid again | S2 | S2, A3, U1 | no | - | C: net files with `asked` line are an old store form. Imports tests.test_unit_hosts. Slow |
| test_ladder_script.py | 1 | 0/0/1/0 | build-ladder.py climbs hands and tier --allow lists until fewer nets are limited by setting | - | P2, J3, B10 | no | agent/docs/examples/*, belt-switch.fk | A script written fresh against the new API (effort is asked in the script, P2). Slow (~6 s, runs a subprocess) |
| test_levels.py | 11 | 0/3/8/0 | `fk check` flat levels, per-level route lines, cover why-not without a size, fluids touching at ports | D5 | J1, U6, M15, Q10 | no | - | B: PortsTouch (adjacent different fluids, J1 leak). C: sealed-unit level report (units now chosen by script) and cover `_why_not` |
| test_merge.py | 6 | 0/0/0/6 | merge two factories linked by robots: chests-to-net, net-to-chests, split-to-chest | U5, V1 (old CORE-V1) | - | no | games/merge, games/redgreen (outside tests/) | D dropped: merge/plot command and old games/ fixtures; slow |
| test_net_contract.py | 41 | 0/4/24/13 | kept / seeded / held / manual routes are judged; hand-edited net file read; hold words; straight net | D3, N2, S3, S4, S5, S7, W9, W15 | S2, S3, S4, S5, S7, J1, N3, U1 | no | games/redgreen (outside tests/) | C: judged kept/seeded/held routes (S2-S5); D dropped: net files, manual nets, `straight` word, accept-by-hand; B: mode tests (router same route whatever the mode, only the judge reads the mode) and wide-net seed; slow |
| test_patches.py | 14 | 0/0/14/0 | `build.patch` after a step, target by cell + kind, reapplied every build, reported on miss | B14, B15, R3, S7 | B14, B15, B20, S7 | no | games/nauvis (outside tests/) | C: patches run in the run context (B20), no stages; fixture is old games/nauvis (needs a new design); 1 test self-skips; slow |
| test_rebuild_same.py | 4 | 0/0/4/0 | kept route keeps a seed; fresh build re-writes seed; tool poles not carried over | U4,S4 | S3,S4,U1,Q3 | no | none (imports test_route helpers) | C: use route_layout patch=/kept_seeds, net files and steps._pinned_covers, all replaced by committed layout as input |
| test_rebuild_stubs.py | 1 | 0/0/1/0 | second build keeps every route of a lane-pair design | - | S2,U1,F1 | no | ../corpus/bay-yelbay (outside tests) | slow (95 nets); surface/place/stage script, rewrite as build-script test on corpus/bay-yelbay |
| test_rekind.py | 1 | 0/0/1/0 | instance whose kind changed is routed again, says why | FRICTION 11-11 | S2,U1 | no | none | C: Chest/Assembler -> Literal; uses surface/place/stage script |
| test_router_keep.py | 11 | 0/0/11/0 | renamed/swapped/moved instance keeps or patches its routes | 67-router-keep | S2,U1,M3,M15 | no | none (imports tests.plot_box) | C: sealed/plot/buildrun mechanics; keep by instance path (M3) |
| test_snapshot.py | 4 | 0/0/4/0 | a build reads its source as it began (snapshot of files, imports, CRLF) | - | U2, B17, B20, M2 | no | - | Not named in SPEC; keep as behaviour of the run context; write fresh |
| test_stack_keys.py | 1 | 0/1/0/0 | stack cells compile key by lanes asked through them (cells asked alike share a store entry) | - | U1, U2, A3, M21 | no | agent/docs/examples/belt-switch.fk (outside tests) | Needs belt-switch rewritten as a Stack library module |
| test_stage_cut.py | 7 | 0/0/5/2 | stage.cut: layout subset with dnp marks, kept carriers, starved makers | - | B4, M3 | no (example script subprocess) | - | C: a layout of instances named by path (B4), no dnp. D tooling: example_script_runs and purity-of-old-function |
| test_state_leaks.py | 11 | 0/0/8/3 | no module global holds a build's settings; contexts share nothing; settings scopes | - | B19, B21, U2, P2 | no | - | C against the new run context. D oldkinds: avail snapshot, hand modules twins, frames.json |
| test_step_inputs.py | 3 | 0/0/1/2 | saved steps keyed by content; read tick / learned overlay are/aren't inputs | B17 | U2, B20, B2 | no | - | C: changed inputs said. D dropped: game-read tick and learned overlay (build reads no game, B2) |
| test_step_options.py | 2 | 0/2/0/0 | step called with an unknown option is refused by name (TypeError) | B16 | B16, B19 | no | games/redgreen (outside tests) | fk.steps; redgreen design source is old kinds |
| test_steps.py | 39 | 3/27/7/2 | steps are pure functions: ask table (A2,A3,A5,A6,A9,P1), findings as data, no prints, one tolerance | B7,B8,B13,B16,J2,A2,A3,A5,A6,A9,A7,C7 | B7, B8, B13, B16, J2, A2, A3, A5, A9, P1, A7, C7 | no | - | A: 3 tolerance tests. C: intermittent tests (A6/M25: states a rate), unrated-consumer (A9 now joining only), burner fuel ask. D: placement port tables, split-net rate test. Rest B (Chest/AsmRow source) |
| test_steps_golden.py | 3 | 0/0/1/2 | build writes byte-for-byte what tests/golden/steps.json holds | B7 | B7, L3, U1 | no | golden/steps.json | D tooling: golden cases from tools/build_cases (old); C: regenerate fresh golden |
| test_store_keys.py | 3 | 0/3/0/0 | compile key holds what the unit judge reads; failure memo key holds settings | - | U2, U3 | no | - | B: inline source old kinds; fk.build store keys |
| test_words.py | 13 | 0/13/0/0 | seed, unroute, hold, skip, owners on games/redgreen built to route | S1, S3-S6, R2 | S1, S3, S4, S5, S6, R2 | no | games/redgreen (outside tests) | B: redgreen design in old kinds; ~15 s sized build |

### 2.16 terrain: 8 files, 97 tests (A 3, B 0, C 36, D 58)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_fixes_213.py | 11 | 0/0/8/3 | terrain merge/replace of read areas, stop_on word matching, request and lua commands | - | Z1 Z2 Z3 J6 X13 X14 | no (fake Rcon) | agent/fk.py (absent) | C: terrain merge, stop_on, request/Lua calls are all new forms; D oldloop: the player's agent fk.py, the flow-writes-no-fkp case, the capture Lua slot |
| test_fluid_standing.py | 6 | 0/0/6/0 | standing pipes read from a game become blocked tiles and join tiles for the fluid router | - | Z5 Z3 N5 S3 | no | data/swarm_oil | C: standing things now reach the router as a script-supplied set of cells to stay off (Z5) or as seeds (S3), not read by a step |
| test_footprint.py | 29 | 3/0/10/16 | Frame set ops; footprint expression language over design and terrain; text/PNG; route --avoid/--within; surface keep-out lines | W8 | G3 G4 Z4 Z5 | no | - | A: Frame set ops (fk.geom.frame); C: avoid/within as the Z5 set of cells to stay off; D dropped: footprint expressions, saved names, png/text, keep-out lines in source or surface (R3, Z4) |
| test_nauvis_terrain.py | 7 | 0/0/0/7 | two factories on real nauvis terrain: drills on ore, nothing on water/cliffs, tunnels | - | Z4, Z5 | no | - | D terrain: steps read terrain on their own |
| test_pack.py | 9 | 0/0/0/9 | mod pack, Sea Block landfill: water as ground with landfill, offshore pump | - | - | no (mock) | - | D dropped: pack file/link.json and landfill steps are not in the spec |
| test_terrain.py | 17 | 0/0/8/9 | fkcore.terrain: cliff tiles, patches, frames, file save/merge, block read | - | Z1, Z2, Z3, Z4 | no (Lua text checked) | - | C: file format, merge, read in blocks, command (Z1-Z3). D terrain: cliff-to-tiles math, frames, unowned-blocks (decisions are the script's, Z4) |
| test_terrain_flow.py | 12 | 0/0/4/8 | flow on a fixture terrain: routes and poles go round water/cliffs; on-water checks | - | Z5, B2, S2 | no | built in-test (map.terrain.json) | C: cells-to-stay-off option (Z5). D terrain: cliffs_ignore/block, on_terrain/off_water/off_ore checks |
| test_void_drop.py | 6 | 0/0/0/6 | inserter dropping onto lava/void said as VOID from tile read | - | - | no | - | D dropped |

### 2.17 placement: 9 files, 118 tests (A 0, B 0, C 0, D 118)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_cliff_layout.py | 12 | 0/0/0/12 | modules laid out around cliffs, world placer over cliffs | - | - | no | - | D placement (and terrain read in steps) |
| test_compact.py | 11 | 0/0/0/11 | layout Lagrangian compaction, rigid bodies, Python/Rust agree | - | - | no | agent/docs/examples (outside tests) | D placement (also parity) |
| test_layout.py | 23 | 0/0/0/23 | routability-driven placer (Lagrangian loop, stems, prices, Rust parity), `fk layout --write` | R1 R2 R3 W8 | G8 | no | - | placement |
| test_layout_ports.py | 1 | 0/0/0/1 | `fk layout` names a child on a port tile | - | G8 | no | - | placement |
| test_placer.py | 7 | 0/0/0/7 | MinerRow placed onto real ore, every drill on ore, row turns on a thin patch | - | - | no | - | D placement (and terrain read inside the step) |
| test_placer_mixed.py | 14 | 0/0/0/14 | mixed-patch placement, `n=auto` from patch, patch picks | M1, M2, M3 | - | no | - | D placement |
| test_root.py | 18 | 0/0/0/18 | root design: `design FILE`, plots as sealed instances, place-line migration | 2.0.43 | - | no | none | D placement: surface file, plots, migrate; not in SPEC |
| test_techcost.py | 11 | 0/0/0/11 | tech-cost metric for the placer (worth, vertical, go) | - | - | no | - | D placement |
| test_territory.py | 21 | 0/0/0/21 | world placer: power-diagram territories, Python vs Rust | - | - | no | data/flower | D placement (and parity) |

### 2.18 oldloop: 24 files, 263 tests (A 0, B 0, C 0, D 263)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_agent_kit.py | 12 | 0/0/0/12 | agent kit texts, ssh/stdin lua transport, run-dir sync, planned-run command routing | - | - | no (fake ssh/subprocess) | agent/, kickoff/ (outside tests, absent) | D oldloop: the old agent/chat/claude loop |
| test_alerts.py | 10 | 0/0/0/10 | alert-panel polling, tracking and push notices from fake link | - | - | no (fake rcon) | - | D dropped: no alerts in SPEC |
| test_avail.py | 21 | 0/0/0/21 | `any` picks the inserter/pole tier the force can build, from a stock read | - | - | no (subprocess agent wrapper) | - | D dropped: tier choice from a game read (B2, P2); also agent wrapper |
| test_capital.py | 9 | 0/0/0/9 | working-capital score from game reads | - | - | no | - | D oldloop: the old run-scoring loop |
| test_cells.py | 4 | 0/0/0/4 | kickoff starter cells game/cells.fk stack, route, connect | - | - | no; slow | kickoff/template/game/cells.fk (outside tests, absent) | D oldloop: the kickoff template's own cell file |
| test_chat_ack.py | 5 | 0/0/0/5 | unanswered-chat queue and `fk ack` | - | - | no | - | D oldloop |
| test_claude_loop.py | 12 | 0/0/0/12 | claude loop world line and health text | - | - | no | kickoff/claude_loop.py (outside tests) | D oldloop |
| test_commons_join.py | 5 | 0/0/0/5 | shared-save run folder, plot line, replica mods | - | - | no | kickoff (outside tests) | D oldloop (SPEC: shared saves are not covered) |
| test_dnp.py | 14 | 0/0/0/14 | DNP (do not populate): laid out and routed but not built, scaling rows, dnp poles, take-up of what stands | - | - | no | - | D dropped: dnp is the staged build's word; no dnp in SPEC.md (stages gone, K14) |
| test_explore.py | 9 | 0/0/0/9 | Go-Explore speedrun planner: cells by log of items made, trajectories, goals | - | - | no (planner optional) | - | D oldloop: the speedrun agent; no spec promise |
| test_helpers_template.py | 4 | 0/0/0/4 | kickoff template helpers (fk lua chunks, fair-play readme) | - | - | no (mocks subprocess) | - | oldloop: kickoff/template/helpers for the old agent |
| test_lab.py | 23 | 0/0/0/23 | module built alone on a lab-surface slot, stand-ins, `fk lab` | - | - | no (Lua text and fake link; game checks were on a laptop server) | - | dropped: lab surface/alone/slots; the oracle's own stand-ins (fk.oracle.standin) cover O2/O3 differently |
| test_lab_feed.py | 6 | 0/0/0/6 | lab `feed` stand-in: loaders per lane, infinity pipe, wrapping a sealed module | G11 G12 | - | no | - | dropped (lab); loader geometry is in fk.oracle.standin already |
| test_lab_ore.py | 6 | 0/0/0/6 | `standin ore` on a lab slot: copy from map, batches | X0 X1 | - | no (fake link) | - | dropped (lab ore stand-in) |
| test_lab_scenario.py | 6 | 0/0/0/6 | Lua lexer and rules of scenario/fk-play (lab, chat journal, stats recorder) | - | - | no | scenario/fk-play Lua files | oldloop: fk-play lab/chat/stats scenario (the oracle and planner have their own scenarios) |
| test_mark_default.py | 1 | 0/0/0/1 | sanctioned-space mark with no duration lasts 2h (sense/watch) | - | - | no | - | D oldloop: old worker sense/watch loop |
| test_sample_when_due.py | 5 | 0/0/0/5 | stats sampled after a command at most every 5 min | 2.1.4 | - | no | none | D oldloop |
| test_spider.py | 14 | 0/0/0/14 | spidertron robot body, research keeper verbs and their Lua | - | - | no | - | D dropped (spidertron, research keeper, agent verbs) |
| test_stage.py | 23 | 0/0/0/23 | fk stage: staged plan in git, folders, checks, horizon, replay | - | K14 | no (git subprocess) | - | D oldloop (stages gone, K14) |
| test_supply.py | 13 | 0/0/0/13 | supply/grouped alerts: ghost states, BOM, research/tech/recipe lines | - | - | no (fixture reads) | - | D dropped (fk tech, recipes, alerts) |
| test_surface.py | 9 | 0/0/0/9 | surface file: modes, properties, notify, load_game surface | - | - | no | - | D dropped |
| test_wait_budget.py | 9 | 0/0/0/9 | fk wait is the only wait: budget, "are you sure" message | - | - | no | - | D oldloop |
| test_watchdog.py | 12 | 0/0/0/12 | kickoff watchdog restarts a dead player loop | - | - | no (subprocess) | - | D oldloop |
| test_workers.py | 31 | 0/0/0/31 | Claude lead + worker subagents run setup, notes hook, loop log, one fk build at a time | - | - | no (subprocess, no claude) | - | D oldloop |

### 2.19 tooling: 20 files, 129 tests (A 0, B 0, C 0, D 129)

| File | Tests | A/B/C/D | Covers | Old ids | New ids | Game? | Fixtures | Note |
|---|---|---|---|---|---|---|---|---|
| test_cell_scan.py | 4 | 0/0/0/4 | old repo's cell_scan source scanner | - | - | no | tools/cell_scan.py (outside tests) | D tooling |
| test_examples_21.py | 3 | 0/0/0/3 | the five EXAMPLES.md examples and the kickoff cells.fk build on paper | - | - | no | agent/docs/examples (absent) | D tooling: tests the old docs and kickoff template |
| test_examples_docs.py | 8 | 0/0/0/8 | player docs: every example builds and is quoted right, every fk word is a command, chapter tables | D4 R3 | - | no | agent/docs/*, power/ (absent) | D tooling: tests the old documentation set (START.md, EXAMPLES.md) |
| test_fuzz_bench.py | 1 | 0/0/0/1 | tools/fuzz_bench two fuzz designs routed, graded and tabled | - | - | no | tools/fuzz_bench.py | D tooling: old bench worker process |
| test_gateway.py | 26 | 0/0/0/26 | fk-gateway against a fake RCON server: keys, rate limits, answers, claims, backups | - | - | yes (localhost sockets) | data/ (inline) | D dropped: shared saves and the commons gateway are not covered (SPEC intro) |
| test_gateway_link.py | 15 | 0/0/0/15 | FK_LINK=gateway relay, fk replica install and pull against stub gateway | - | - | yes (localhost stub) | data/base/info.json | D dropped: shared saves / commons |
| test_golden.py | 3 | 0/0/0/3 | tools/golden.py corpus, snapshot, compare verdicts | - | - | no | golden/live-20261030, golden/live-20261101 | D tooling: old golden check |
| test_isotropy_tool.py | 4 | 0/0/0/4 | tools/isotropy.py harness: source rewrites and undo | - | - | no | - | tooling (the harness itself is needed for G26 but its tests are of the old tool) |
| test_kickoff_kernel.py | 2 | 0/0/0/2 | kickoff new_run takes the built Rust kernel along | - | - | no | - | tooling (kickoff/new_run.py) |
| test_lab_fluids_tool.py | 3 | 0/0/0/3 | tools/fluids_live.py lakes and fixtures lie in the fluids worker region | - | - | no | - | tooling |
| test_lane_parity.py | 9 | 0/0/0/9 | Rust kernel against Python legs over a fixed corpus of LaneJobs (FK_NATIVE=check) | D4 N3 W11 W17 W2 | - | no | - | parity (Python-vs-Rust) |
| test_mapctl.py | 6 | 0/0/0/6 | `fk map` saves, loads, start-over, pause of the live map (fake RCON) | - | - | no (fake RCON) | - | D dropped: live-map management is not in the spec (K12 covers planner save states only) |
| test_plan_kickoff.py | 4 | 0/0/0/4 | kickoff/new_plan_run.py: example designs build complete, run folder holds brief and docs | - | - | no | - | D tooling: old repo kickoff scripts; uses subprocess |
| test_portal_mods.py | 4 | 0/0/0/4 | portal mods in a game folder's sim: hard-linked, listed, missing stops | - | - | no (mock) | - | D tooling |
| test_route_done.py | 11 | 0/0/0/11 | tools/route_done.py distances and bridge count | 5.0 W1 | - | no | none | D tooling |
| test_router_tests_tool.py | 8 | 0/0/0/8 | tools/router_tests.py timing table | - | - | no | none | D tooling |
| test_spec_status.py | 7 | 0/0/0/7 | tools/spec_status.py promise-vs-test status tool | D2 | - | no | - | D tooling |
| test_sync_2128.py | 3 | 0/0/0/3 | fk.py pull skips unchanged files; fk lua pulls nothing | - | - | no (subprocess) | - | D tooling |
| test_transplant.py | 4 | 0/0/0/4 | tools/transplant.py: move ore/water/cliffs in a lab map | - | - | no | - | D tooling |
| test_upgrade_run.py | 4 | 0/0/0/4 | kickoff/upgrade_run.py: record tag commit, refuse while busy | - | - | no (subprocess) | - | D tooling |

## 3. Promises by test status

SPEC.md has 235 promises. An old test file "reaches" a promise when one of its A, B or C tests maps to it; a new test names it when its name carries the id.

- Reached by an old file (A, B or C): 213 of 235.
- Named by a test in `C:\fk\tests` now: 126 of 235.

### 3.1 Promises no old file reaches (A, B or C)

| Part | Ids |
|---|---|
| 0 Preamble | D1 D2 D3 |
| 2 Geometry | G2 G15 G18 G24 |
| 3 Who decides what | R3 R5 T1 |
| 12 The corpus | C3 |
| 14 Pictures | V9 |
| 15 The planner and its plans | K23 |
| 16 Covers | Q2 |
| 17 The language | M1 M25 M30 M31 |
| 18 Working with a game | X8 X18 |
| 19 Circuits | Y11 Y16 |

### 3.2 Promises named by the new tests (count of tests)

| Part | Ids |
|---|---|
| 2 Geometry | G2 (1) G3 (4) G4 (3) G5 (1) G6 (8) G7 (6) G8 (4) G9 (4) G10 (2) G11 (1) G12 (1) G13 (1) G14 (2) G15 (1) G16 (2) G17 (3) G18 (4) G19 (4) G20 (2) G21 (2) G22 (2) G23 (13) G24 (1) G25 (5) G26 (2) |
| 3 Who decides what | R1 (1) R3 (1) R4 (1) T2 (1) |
| 4 Nets | N1 (2) N3 (1) N5 (3) N6 (2) |
| 5 Asks | A1 (1) A2 (12) A3 (2) A5 (3) A6 (3) A9 (3) |
| 6 Judging and the verdict | J6 (1) J7 (3) |
| 7 What stands | S4 (5) S5 (2) |
| 9 Reuse | U4 (1) |
| 10 The build script | B4 (2) B11 (6) B12 (2) B16 (7) B19 (1) |
| 12 The corpus | C3 (10) |
| 13 The layout and the game | L1 (3) L2 (1) L3 (7) L4 (5) I1 (12) F2 (7) |
| 15 The planner and its plans | K1 (1) K2 (6) K3 (16) K4 (1) K5 (4) K6 (1) K8 (1) K9 (1) K14 (2) K15 (1) K16 (10) K20 (1) K21 (1) K24 (17) |
| 16 Covers | Q1 (8) Q2 (2) Q3 (9) Q4 (12) Q5 (1) Q6 (8) Q7 (5) Q8 (1) Q9 (6) Q12 (5) Q10 (10) Q11 (6) |
| 17 The language | M1 (2) M2 (4) M3 (4) M4 (14) M5 (5) M6 (2) M7 (2) M8 (6) M9 (8) M10 (10) M11 (8) M12 (1) M13 (4) M14 (2) M16 (3) M17 (3) M18 (2) M19 (3) M20 (10) M21 (19) M22 (7) M23 (6) M24 (5) M25 (2) M26 (5) M27 (5) M28 (5) M29 (2) M30 (6) M31 (3) |
| 19 Circuits | Y1 (3) Y2 (4) Y3 (3) Y4 (3) Y5 (3) Y6 (2) Y7 (2) Y8 (6) Y9 (6) Y10 (2) Y11 (4) Y12 (2) Y13 (6) |
| 20 Terrain | Z5 (3) |

## 4. Brought in so far

`C:\fk\tests\` holds unittest modules (pytest is not installed on the laptop; pytest would run them too). Run: `cd /c/fk && python -m unittest discover -s tests -t .`. No game server, no network; the suite takes about 5 s. `tests\_marks.py` gives `xfail(reason)`: strict, it becomes `pytest.mark.xfail(strict=True)` under pytest and `unittest.expectedFailure` otherwise. Every xfail is a defect of the new code against SPEC.md; its reason names the promise. The tests were rewritten against the new interfaces with new-language sources inline; no old fixture file was copied.

| File | Tests | xfail |
|---|---|---|
| `tests\test_asks.py` | 33 | 0 |
| `tests\test_circuits.py` | 33 | 2 |
| `tests\test_covers_power.py` | 39 | 0 |
| `tests\test_covers_robots_beacons.py` | 31 | 0 |
| `tests\test_design_elaborate.py` | 47 | 2 |
| `tests\test_design_power_search_edit.py` | 29 | 3 |
| `tests\test_design_stack.py` | 22 | 1 |
| `tests\test_facts.py` | 25 | 0 |
| `tests\test_geom.py` | 34 | 2 |
| `tests\test_lang_expr.py` | 18 | 0 |
| `tests\test_lang_parser.py` | 71 | 2 |
| `tests\test_layout.py` | 39 | 3 |
| `tests\test_planner_conditions.py` | 17 | 1 |
| `tests\test_planner_plan.py` | 29 | 0 |
| `tests\test_ratio.py` | 17 | 0 |
| **all** | **484** | **16** |

The 16 xfails, as defects (each test's reason says the same):

| Promise | What is wrong | Where |
|---|---|---|
| G7 | game positions converted with `fk.geom.cells` directly, outside the boundary | `fk/facts/catalog.py` (`centre_of`, `origin_of`, `drop_tile`, fluid boxes), `fk/facts/railtiles.py` |
| G23 | a fraction rounded by `int()`, not refused | `fk/geom/frame.py` (`from_box`, `from_tiles`, `from_runs`, `moved`); `fk/layout/record.py:Layout.at`; `fk/layout/text.py:record_lines` (instance origin) |
| L3 I1 | an attribute value with a newline passes the invariants and is written so `loads` refuses it | `fk/layout/text.py:_quote`, `fk/layout/invariants.py` |
| M4 M10 | `rate=2/day` is advised `$day if it is a parameter`, not a unit | `fk/lang/expr.py:parse_expr` |
| M28 Y8 | a float like 0.00001 in a `set` value unparses as `1e-05`, which the tokenizer cannot read | `fk/lang/unparse.py:value_text` |
| M21 | two pairs one way and one against them refused without `along=`, not mated backwards | `fk/design/stack.py:step_of` |
| M30 | an instance's `data` lost when its module carries `data` too | `fk/design/elaborate.py` (`_Elab.module` overwrites `self.data[path]`) |
| M30 (U2/U3) | a data-only edit changes the design's content key, through `Design.files` (arguable: the asks key does stay the same) | `fk/design/model.py:Design` |
| B16 | `add_net` on a standing path and `add_connection` to a missing net raise `TypeError` (Misuse takes no `advice=`) | `fk/design/edit.py:add_net`, `_net` |
| Y11 | a machine marked not flowing still asks its rate (port paths compared with entity keys) | `fk/asks/step.py:asks`, `fk/design/edit.py:not_flowing` |
| Y4 M18 | a wire end naming a child's wire port is refused as `wire-end` | `fk/circuits/wires.py:_end` |
| Y9 | the library `PowerSwitch`'s wire connector `circuit` is refused as a connector word | `fk/circuits/lay.py:_lay_one` |
| K16 | `flow` averages back to the newest look at least a minute old, not over the last game minute | `fk/planner/conditions.py:_flow` |

## 5. Other checks the prototype holds (not unit tests)

Carried from the earlier map; still true. Same classes.



#### 5.2  Part 2: Geometry

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| G8 G9 G10 G11 G12 G18 G19 | check_cells (`cells`) | `tools/laptop_server.py` | B carries over, source rewritten | machines 1x1, 1x2, 2x2, 3x3 at each rot and a module holding the four, tiles read from the game's bounding box against plain arithmetic; the source uses core machine kinds, now library source |

#### 5.4  Part 4: Nets

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| N3 | measure_lanes `balancer` | `tools/measure_lanes.py` | A carries over as is | Rory's 4-in 4-out balancer, one copy per setup; its ghosts file `games/v2-bench/balancer-4x4-ghosts.json` is not in the folder (the corpus holds it as `rory-4x4.txt`) |

#### 5.5  Part 5: Asks

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| A3 A5 A6 P1 M25 C4 | corpus.py `check` / `check_entry` | `tools/corpus.py` | B carries over, source rewritten | entry format: files present, every asks.json connection is in the design and the layout with the design's role, a rate on every connection (or null plus intermittent), each net's total = P1's lesser-of; the new entry format is `entry.txt` plus `design.fk` plus `layout.fkp`, so the check is rewritten, the P1 arithmetic carries |

#### 5.10  Part 10: The build script and the oracle

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| O6 O7 C4 | corpus.py `lua` (32 entries) | `tools/corpus.py` | B carries over, source rewritten | the design's nets carried by script, no routes: the design's own figure per consumer (`lua.json`) |

#### 5.12  Part 12: The corpus

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| C1 C6 J1 J2 J3 J5 J7 A7 | corpus.py `route` (32 entries) | `tools/corpus.py` | B carries over, source rewritten | each entry built round by round (`ROUNDS.json`, 5 rounds) and judged; verdict complete = every net connected, no leak, every ask met within the ask tolerance; rounds' keys (`hands`, `tier`) rewritten to the new build's |
| C5 J1 J5 A7 | corpus.py `judge` (32 entries) | `tools/corpus.py` | B carries over, source rewritten | the stored layout judged offline, then the judge's figure against the oracle's `admitted.json` per consumer (judge tolerance) |
| C2 O1 O2 O3 O5 M25 | corpus.py `admit` (32 entries) | `tools/corpus.py` | B carries over, source rewritten | layout.fkp placed in the oracle, free supply at drivers, counted sink at consumers, passes when every consumer gets 95% of its ask; writes `admitted.json` |
| C1 | corpus.py `make` (hourglass generator) and `_make/bays.py` | `tools/corpus.py, corpus/_make/bays.py` | B carries over, source rewritten | generate the 9 hourglass entries and the bay entries; their output is old-language source |

#### 5.13  Part 13: The layout and the game

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| L4 Y3 Y4 X10 | check_ghost_wires (`ghostwires`) | `tools/laptop_server.py` | B carries over, source rewritten | two combinators and two chests with three wires pasted as a .fkp and built by robots; wires now written in source (Y3, Y5) |
| F1 | check_drops (`drops`) | `tools/laptop_server.py` | A carries over as is | drill drop lane: north-facing drill onto a belt across, in line away, in line toward, east onto a belt; drill into a chest; every prototype's `vector_to_place_result` printed as JSON |
| F1 F2 | check_recipe_boxes (`recipeboxes`) | `tools/laptop_server.py` | A carries over as is | every fluid crafter built once per fluid recipe in Space Age and Sea Block packs, live fluid boxes against the catalog's recipe rule; writes out/laptop-server/recipeboxes-<pack>.json |
| F2 | measure_lanes `protos` | `tools/measure_lanes.py` | D no longer applies | prototype values; the catalog reads them (the oracle port says not ported) |
| F1 | measure_lanes `drop` | `tools/measure_lanes.py` | A carries over as is | inserter drop lane per side and facing; the oracle version below is the same set |
| F1 | measure_lanes `sideload` | `tools/measure_lanes.py` | A carries over as is | belt side-loading onto a belt: items by lane |
| F1 | measure_lanes `ugside` | `tools/measure_lanes.py` | A carries over as is | belt side-loading an underground end |
| F1 | measure_lanes `splitter` | `tools/measure_lanes.py` | A carries over as is | splitter lane behaviour |
| F1 | measure_lanes `drill` | `tools/measure_lanes.py` | A carries over as is | drill drop lane; has no oracle version (a bare world has no ore); needs a game with ore |
| F1 | measure_lanes `pickup` | `tools/measure_lanes.py` | A carries over as is | inserter pick-up from a stopped belt with one item a lane into a furnace, assembler, chest |
| F1 F2 | measure_lanes `rates` | `tools/measure_lanes.py` | A carries over as is | chest to chest per inserter type, belt to chest, chest to belt, full belt between loaders |
| F2 | measure_lanes `stack` | `tools/measure_lanes.py` | A carries over as is | Rory's smelter stack by bands (about a minute); `stackcoal` is a 4 minute variant; ghosts file not in the folder (corpus smelter-stack holds the design) |
| F1 O1 O3 O5 | measure_lanes_oracle `drop` | `tools/measure_lanes_oracle.py` | A carries over as is | the same lane facts as layouts fed and read through the oracle's calls |
| F1 O3 O5 | measure_lanes_oracle `sideload` | `tools/measure_lanes_oracle.py` | A carries over as is |  |
| F1 O3 O5 | measure_lanes_oracle `ugside` | `tools/measure_lanes_oracle.py` | A carries over as is |  |
| F1 O3 O5 | measure_lanes_oracle `splitter` | `tools/measure_lanes_oracle.py` | A carries over as is |  |
| F1 O3 O5 | measure_lanes_oracle `pickup` | `tools/measure_lanes_oracle.py` | A carries over as is |  |
| F1 F2 O4 | measure_lanes_oracle `rates` | `tools/measure_lanes_oracle.py` | A carries over as is | 3600 ticks a case; the oracle's tick counting |
| F2 O4 | measure_lanes_oracle `stack` | `tools/measure_lanes_oracle.py` | A carries over as is | 1 unit of 13 bands, 2 of 12, 3 of 12 with coal by one fast inserter; plates/s a unit |
| F1 F2 O5 | measure_onto_belt.py | `tools/measure_onto_belt.py` | A carries over as is | inserter onto an empty moving belt as a share of chest to chest, every inserter type, hand size and belt tier, with the judge's model figure beside it (`lanes.inserter_rate`) |
| F1 | FK_NATIVE=check (Python leg vs Rust leg) | `fkcore/lanesearch.py, layout.py` | D no longer applies | raises on a difference between the Python lane search and the kernel, step for step; the new router carries the kernel whole behind one crossing; `physics_lookup` exists "for the parity test". `tests/test_lane_parity.py` (not in the folder) held the two together |

#### 5.14  Part 14: Pictures

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| V1 V6 | check_vision (`vision`) | `tools/laptop_server.py` | C behaviour changed, write fresh | `--layers all` at zoom 1, 4, 16 as text and PNG, a 60k-entity base timed, fair-play map look; pictures are now of a layout (V1-V9); the timing promises nothing (U6) |

#### 5.15  Part 15: The planner and its plans

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| K1 K2 K3 K4 K6 K10 | check_sim_plan (`sim-plan`) | `tools/laptop_server.py` | B carries over, source rewritten | plan text and `fkcore.sim.play` rewritten to the new planner; the checks (all statements start at once; a `[ ]` item waits; a trigger acts in the look it is ready; end line) are the K1-K6 promises |
| K19 K20 K22 | check_stats (`stats`) | `tools/laptop_server.py` | C behaviour changed, write fresh | the run-stats recorder (every 5 game minutes: items, fluids, power, research, machines); now the plan's record (K19, K20) |

#### 5.16  Part 16: Covers

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| Q6 M26 Y13 Y14 | check_domains (`domains`) | `tools/laptop_server.py` | C behaviour changed, write fresh | two power domains 4 tiles apart pasted twice and built by robots; the wire pass must leave two networks; now no wire pass (Y15) and the paste lists poles in reach (Y14) |
| Q12 M19 M26 | check_powershed (`powershed`) | `tools/laptop_server.py` | B carries over, source rewritten | `SHED_FK` switch: accumulators filled, supply cut, radars run them down; switch opens below 20%, closes past 80%; source rewritten to a switch module with its two power ports |

#### 5.17  Part 17: The language

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| M18 Y8 | check_wire_ports (`wireports`) | `tools/laptop_server.py` | B carries over, source rewritten | a sealed module's hand gated by its wire port (`if=`), a constant outside on the wire; hand moves below 5, stops above; source rewritten to a Literal's wire port |
| M20 M21 | check_fluidports (`fluidports`) | `tools/laptop_server.py` | B carries over, source rewritten | a Stack of three acid drill cells on a uranium patch copy, acid from an infinity pipe outside the Stack; acid in every drill, 0.25 ore/s a drill; needs ore on nauvis |
| M21 M27 M29 | check_machines (`machines`) | `tools/laptop_server.py` | B carries over, source rewritten | Space Age: `fk catalog learn foundry`, three stacked cells of a foundry wrapped as a Literal; every net connected, molten iron, 6 gears/s against the model |
| M28 R4 X7 | check_bobinserters (`bobinserters`) | `tools/laptop_server.py` | B carries over, source rewritten | Sea Block pack: Bob's adjustable inserters with pick/drop vectors built from a paste and a single ghost; diff all ok; a hand edit named and set back |

#### 5.18  Part 18: Working with a game

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| X10 X17 | check_own (`own`) | `tools/laptop_server.py` | C behaviour changed, write fresh | old `apply` in play mode dropping its own rows; now a paste removes only what the record (X17) says the toolkit laid; imports `tests/test_fkp.py`'s mini factory, which is not in the folder |
| X10 X12 | check_ghosts (`ghosts`) | `tools/laptop_server.py` | C behaviour changed, write fresh | paste refused on uncharted ground, placed as single ghosts; X12 direct placement is now a named call |
| X10 | check_turned (`turned`) | `tools/laptop_server.py` | C behaviour changed, write fresh | entities left facing the old way on the design's tiles ordered out and laid fresh; refusal simulated |
| X7 X8 R4 M28 | check_settings (`settings`) | `tools/laptop_server.py` | C behaviour changed, write fresh | settings set by hand named by a diff and written back in place; now the comparison (X7) and its resolution calls (X8) |
| X10 M28 | check_defaults (`defaults`) | `tools/laptop_server.py` | C behaviour changed, write fresh | the measurement of what a paste does over entities with hand settings, wired and not, as two codec versions wrote it |
| X10 X13 | check_stale_hands (`stalehands`) | `tools/laptop_server.py` | C behaviour changed, write fresh | recipe written in place while the input hand holds the old item; paused game stepped by hand between the apply's reads and the paste |

#### 5.19  Part 19: Circuits

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| Y13 Y16 Y17 X10 | check_robots (`robots`) | `tools/laptop_server.py` | C behaviour changed, write fresh | robot-built pole joins standing poles, the wire pass cuts what the design lacks, hand wire cut; in-place upgrades; Y15 now says no wire pass follows a write |
| Y3 Y4 Y8 | check_circuits (`circuits`) | `tools/laptop_server.py` | B carries over, source rewritten | chest - speaker - poles - panel built from `ALERT_FK`; wires read back; speaker condition `fulfilled` at 100, 20, 100 plates |
| Y13 Y14 Y17 | measure_copper round 1 | `tools/measure_copper.py` | A carries over as is | pastes with and without listed wires, robots and script builds, cuts, removal, reach; lines are read by a person, no assertion |
| Y14 | measure_copper round 2 | `tools/measure_copper.py` | A carries over as is | a paste that also lists the poles in reach of the new ones |
| Y13 Y16 | measure_copper round 3 | `tools/measure_copper.py` | A carries over as is | two nets in one space; poles die and robots rebuild them |

#### Checks that check no promise

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| - | check_chat (`chat`) | `tools/laptop_server.py` | D no longer applies | the fk_chat scenario handler; no handler is registered by a write (X15) |
| - | check_health (`health`) | `tools/laptop_server.py` | D no longer applies | the agent loop's world-line read (reactor fuel, robots, stalled makers) |
| - | check_lab (`lab`) | `tools/laptop_server.py` | D no longer applies | the lab surface's edge (`fk lab`) |
| - | check_capital (`capital SAVE.zip`) | `tools/laptop_server.py` | D no longer applies | working capital of a played save; reads a save that is not in the folder |
| - | check_fixes (`fixes`) | `tools/laptop_server.py` | D no longer applies | capture takes its own slot, the REACH read of roboports, `fk request`, scaffold order: all old loop commands (REACH read: compare Q7, Q9) |
| - | corpus_connections.py | `tools/corpus_connections.py` | D no longer applies | one-off rename of `end` to `connection` in entry files |


## 6. Fixtures

### 6.1 The unit tests' own fixtures (`prototype\tests\`)

| Folder | What | Read by |
|---|---|---|
| `data\` | old-language designs (`red_green.fk`, `line11.fk`, `mall-shared.fk`, `greenb-stack.fk`, `bad_sushi.fk`, `link-legs.fk`, `swarm_oil\`), `contract-surface.json`, `elaboration-baseline.json` (old form, dropped), `hand\`, `learned\foundry.json`, two `.fkp` pair layouts, `flower`, `grove`, `stacks`, `vision`, `walk`, `south-over-iron` | test_rates, test_route_orders, test_unit_hosts, test_contract, test_hand, test_learn, test_ports, others (section 2 Fixtures column) |
| `golden\` | `steps.json`, recorded live sessions `live-20261030`, `live-20261101` (`world.fk`) | test_golden (D tooling), test_steps_golden, test_build_speed_2126 |
| `library\` | 24 old-language cells and rows (`gear_cell.fk`, `steel_pair.fk`, `mall.fk` ...) | test_library |
| `nest\` | `bus.fk`, `bus-ribbon.fk`, `cells.fk`, `labs.fk` | test_cells_within, test_ribbons |
| `params\` | `cells.fk`, `smelt.fk` | test_module_params |
| `power\` | empty | - |

All of these are old-language source or old-form records. None was copied this round: every test brought in writes its source inline in the new language, or reads `C:\fk\fk\library\*.fk`, `C:\fk\corpus\*\design.fk`, `C:\fk\corpus\*\layout.fkp` and `C:\fk\story\*.fk` read-only.

### 6.2 Fixtures of the other checks


| Fixture | Where | Used by | Notes |
|---|---|---|---|
| 32 corpus entries (design source, `layout.fkp`, `asks.json`, `build.json`, `README.md`, imported `.fk` and Literal files) | `C:\fk\prototype\corpus\<name>\` (7.5 MB) | corpus route, judge, admit, lua, check | the bays and chains are megabase parts copied from a "lab-session" folder that is not in this tree; their layouts were laid by the lab, so they are not reproducible from source here. hourglass entries are generated by `corpus.py make`; bays by `corpus/_make/bays.py` |
| Oracle records: `admitted.json`, `oracle-last.json`, `lua.json` | each entry folder (96 files) | corpus judge (C5 compares judge to `admitted.json`), baseline | recorded readings of Factorio 2.1.27; stale if the game changes (C3) |
| `layout.meta.json` | each entry folder | corpus | which toolkit laid the layout (sha, router) and when |
| `ROUNDS.json`, `BASELINE.md` | `C:\fk\prototype\corpus\` | corpus route, baseline | the five rounds (defaults; red belts, every hand; ...; round 5 turbo belts) and the router's recorded results: 29 of 32 complete at some round, 30 with outer consumers met |
| `rory-4x4.txt` (hand-laid balancer, 52 ghosts) and the balancer templates `b2 b4 b8` (+ `-mix`, `-small`) | `corpus\balancer-4x4-rory\`, `prototype\fkcore\data\balancers\` (copied to `C:\fk\fk\facts\data\balancers`) | corpus, measure_lanes balancer | the ghosts file `games\v2-bench\balancer-4x4-ghosts.json` and `smelter-stack-ghosts.json` that measure_lanes `balancer` and `stack` read are not in the folder |
| Game facts: `catalog.json`, `facts.json`, `fluidboxes.json`, `blueprint_fields.json`, `recipe-tags.json`, `replace-groups.json` (Factorio 2.1.27) | `prototype\fkcore\data\` (3.1 MB), copied to `C:\fk\fk\facts\data\` | every check; check_recipe_boxes compares live boxes with them | produced by `tools/read_facts.py`, `dump_catalog.lua`, `read_blueprint_fields.py` against a game |
| Sea Block pack: `catalog.json facts.json fluidboxes.json pack.json` | `prototype\fkcore\data\packs\seablock\` | check_recipe_boxes, check_bobinserters | the mods themselves are read from `C:\fk-mods\sb-mods-21` (exists on this laptop, with `fk-early-bots`, `resolve.py`); not copied to `C:\fk\fk` |
| Scenarios: `fk-oracle/control.lua` (the oracle's bare world), `fk-play/` (lab surface, chat, stats recorder) | `prototype\scenario\` (38 KB) | oracle runs (fk-oracle); every laptop_server check (fk-play) | `C:\fk\fk\oracle\scenario` holds the oracle's; fk-play is for the old loop |
| Lab-surface Lua fixtures (`ALERT_FK`, `SHED_FK`, `PAIR_FK`, `VISION_SETUP`, `_HAND`, the 4-machines module, plan text of check_sim_plan) | inline strings in `tools/laptop_server.py` | the check that names it | old-language source embedded in Python |
| Game saves | none in the prototype folder; `check_capital` takes `SAVE.zip` from the command line; check_fluidports uses the server's own nauvis uranium patch; check_sim_plan makes a map with `factorio --create` | | |
| Recorded readings | `out\lab-lanes.json`, `out\lab-lanes-oracle.json`, `out\onto-belt-oracle.json`, `out\laptop-server\recipeboxes-*.json`, `out\vision-check\` are written by the tools and are not in the folder | | |
| Already in `C:\fk` | `C:\fk\corpus\` (`bay-redbay`, `hourglass-8to8`, `smelter-stack`, each `entry.txt` + `design.fk` + layout), `C:\fk\story\` (iron story: `iron.fk`, `cells.fk`, `build.py`, `play.py`, `plan.txt`, `ground.py`) | the new corpus runner `fk\corpus` | NOTES.md: the story is the project's one main test case |
| Game program | `C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe` 2.1.27 | all game checks and the oracle | the checks' docstrings name 2.0.77 |

## 7. Second batch: the planner and the game side

Brought in for parts 15 and 18, the oracle and the corpus. Rewritten against the new interfaces or written fresh (class C) where the old tests drove the old forms: `test_sim.py`'s timing tests (A) became scheduler tests driven look by look; `test_apply`, `test_paste`, `test_own`, `test_placements`, `test_cleanpaste`, `test_settings*`, `test_probe`, `test_look`, `test_walk`, `test_stock` (C) became fake-link tests of `fk.game`; `test_corpus.py` (C) became admit/entry/rounds tests on scripted figures. Nothing needs a game except `test_game_live.py`.

Helpers (no tests): `tests\_fake_link.py` (`FakeGame`: a `fk.game.game.Game` over a fake RCON that keeps every Lua text and answers each call from a reply scripted by its Lua file; read dumps in `lua/read.lua`'s shape), `tests\_fake_planner.py` (`FakePlanner`: the same, free like the planner, with `run_to`, `speed`, save states and the sample Lua answered from functions of the tick), `tests\_oracle_fakes.py` (designs, ask rows, judge rows, measurements, `WindowOracle` with scripted windows).

| File | Tests | xfail | Promises named |
|---|---|---|---|
| `tests\test_planner_play.py` | 102 | 1 | K1 K2 K3 K4 K6 K7 K8 K9 K11 K12 K14 K16 K17 K18 K19 K20 K21 K22 X10 X11 X12 X14 X15 X17 X18 |
| `tests\test_planner_record.py` | 51 | 1 | K5 K6 K10 K11 K12 K13 K17 K19 K20 K22 K23 X17 |
| `tests\test_game_read.py` | 14 | 0 | X1 X2 X3 X15 G7 |
| `tests\test_game_views.py` | 17 | 0 | X2 X3 X4 X5 X6 X17 G17 L2 |
| `tests\test_game_compare.py` | 29 | 1 | X1 X7 X8 X9 K21 Y17 L4 M20 G17 |
| `tests\test_game_record.py` | 10 | 0 | X11 X17 L2 G17 |
| `tests\test_game_write.py` | 47 | 0 | X10 X11 X12 X13 X14 X15 X16 X17 X18 K17 Y14 |
| `tests\test_oracle_report.py` | 39 | 0 | O1 O2 O3 O4 O5 O7 C7 F2 |
| `tests\test_corpus_admit.py` | 33 | 1 | C1 C2 C3 C4 C5 C6 C7 O7 |
| `tests\test_corpus_entry.py` | 18 | 1 | C2 C3 C4 C6 F2 |
| `tests\test_game_live.py` | 7 | 0 | K6 K10 K11 K12 K13 K16 K18 X1 X7 X10 X11 X17 X18 (skipped unless `FK_FACTORIO` and `FK_LIVE=1`; about 6 s) |
| **all** | **367** | **5** | |

The 5 xfails, as defects:

| Promise | What is wrong | Where |
|---|---|---|
| X11 | `remove --dropped LAYOUT` (and `decon --dropped`) with no `--of` takes every record row the layout does not hold, also what pastes of other layouts laid: `perform` clears the layout's name, so `record.dropped` scopes to every row | `fk/planner/play.py:perform` (`remove`/`decon` branches), `fk/game/record.py:dropped` |
| K17 | the plan actions `speed` and `warn` are no command (neither `fk WORD` nor `fk sim WORD`) | `fk/cli.py` (`COMMANDS`, `cmd_sim`) |
| X7 K21 | the plan's `compare` action never passes the game folder's record, so a game-only row cannot say whether the toolkit laid it (`recorded` is None) | `fk/planner/play.py:perform` (`compare`); `fk/cli.py:cmd_compare` has the same omission |
| C2 | a consumer with a Lua-mode figure the oracle gave no row for is never checked, so the design is admitted | `fk/corpus/admit.py:admit` |
| C4 | `corpus/smelter-stack/design.fk` changed after its entry's digest, with no reason written in the entry (data, not code) | `corpus/smelter-stack/entry.txt` |

Still without a test of their own (named only in part, or not at all): O6 (Lua mode's moves run inside `lua_mode._run` against a game); O1, O2, O4 beyond what runs offline (teardown leaves nothing, supply and sinks at rate, same result twice need a game); K10's "never touches the live game" (only the planner's own folder and refusals are checked); K15 (`place` takes an entity name in `perform`, while K15 and the plan parser's message say it takes a layout); C3 as a process (only that results name the game version).

## 7. Third batch: the judge, the router crossing, lane physics, the build

New files (unittest; no game; together about 5 s). Hand-laid layouts use `tests\_judgekit.py`
(inline source with `Src`/`Dst` chest modules, rows of route pieces); lane tests use
`tests\_lanekit.py`; build tests `tests\_buildkit.py`. Each module states the force
(`force("none")`) in `setUpModule` and clears it in `tearDownModule`.

| File | Tests | xfail | Promises named (count) |
|---|---|---|---|
| `tests\test_judge_core.py` | 38 | 5 | J1 (7) J2 J6 A4 (3) A5 A6 (4) A7 (2) C5 J3 (9) J4 J5 (3) J7 (3) A8 B9 (2) B3 (2) N3 (2) |
| `tests\test_judge_lanes.py` | 15 | 2 | F1 (4) J1 (5) N2 Q9 G12 N5 N10 (2) N8 E1 (3) |
| `tests\test_router_calls.py` | 38 | 4 | B8 S1 B9 (2) R2 J2 P2 (8) B19 N2 M17 J3 J4 Z5 S6 S2 (3) U1 (2) N6 S3 N1 (3) S5 (4) S4 U2 (3) G26 F1 J7 G14 (2) |
| `tests\test_lanes_physics.py` | 36 | 0 | F1 (the lane table, every row; the lane graph's edges), F2 (rates, from_belt, pumps, the force) |
| `tests\test_lanes_graph.py` | 25 | 0 | F1 (flow solver on hand-laid belts), A4 A6 C5 (first come first served) |
| `tests\test_build_context.py` | 44 | 5 | B6 B10 B15 B20 B21 J5 J6 U6 B5 |
| `tests\test_build_store.py` | 43 | 2 | U1 U2 U3 U4 U5 B17 M30 |
| `tests\test_build_api.py` | 14 | 2 | B18 B6 |
| **all** | **253** | **20** | |

Prototype sources: judge 2.5 (test_connect, test_judge, test_flowcut, test_net_any, test_pump:
rewritten, not copied); lanes 2.7 (test_lanephys and test_throughput's class A ported nearly as
is; the v2-bench ghost cases are absent and skipped); router 2.6 (rewritten on small chest
designs: effort, tiers, hands, standing routes, seeds, units, turns).

The 20 xfails, as defects:

| Promise | What is wrong | Where |
|---|---|---|
| A5 J3 | a consumer's written `rate=` is cut to what the drivers supply (and a driver's to the need), so "supply below the ask" never shows | `fk/asks/policy.py:automatic` |
| A5 A6 | a driver's written rate is cut to the net's need without the intermittent connection; the intermittent alone test is capped at it | `fk/asks/policy.py:automatic`, `fk/judge/calls.py:_grade` |
| A6 J3 | an unrated driver's policy figure caps an intermittent connection and the shortfall is called design-bound "written to supply" | `fk/judge/shortfall.py:bounds` |
| J1 | an inserter dropping one net's item into another net's consumer chest is no leak | `fk/judge/leaks.py:trace` (`passes`) |
| J3 | a chest walled one deep is "shut in" though a long-handed inserter reaches over | `fk/judge/shortfall.py:_shut_in` |
| Q9 N5 | a pump cuts its fluid net: no move from its input box to its output box | `fk/judge/carriers.py:_fluid_joins` |
| G12 Q9 | a turned pump's fluid boxes are off its footprint (east: boxes 3,0/4,0, cells 4,0/5,0) | `fk/facts/catalog.py:fluid_boxes_at` |
| J3 J4 | a capped belt tier at an edge port is design-bound "port narrower" (the toolkit's own belt read as a bound) | `fk/judge/shortfall.py:_port_capacity` |
| J3 | a failure no setting touches (no item named) is "limited by setting (effort.lanes)" | `fk/judge/shortfall.py:_limited` |
| S5 | a held route with one belt gone is not completed; the call says "routed" | `fk/router/standing.py` / `crossing.py` |
| J1 G14 | a routed net between unpinned edge ports is judged not connected | `fk/judge/flat.py:flatten` (edges in `RouteRec.edges` not read) |
| B6 B20 | the run context never asks for a stop between nets | `fk/api.py` (`route`), `fk/build/context.py:step` |
| B6 B18 | `stop_requested` is not in `fk.api.__all__` | `fk/api.py` |
| B10 J5 (2) | a script's own shortfall finding is not counted by the verdict, judged or not | `fk/build/context.py` (`Run.close`, `step`) |
| B14 B15 | `patch` with no `catalog=` raises AttributeError | `fk/build/patch.py:patch` |
| B21 | the run context keeps the design, asks, layout and routes (arguable: B20 judges the last result) | `fk/build/context.py:Run` |
| U1 U2 | a design's key holds each instance's source path | `fk/design/model.py` (`Instance.file`), `fk/build/content.py` |
| U1 | a saved elaboration is keyed on the source path, not the content read | `fk/api.py:_elaborate_keyed` |
| B18 | `story/build.py` uses `fk.facts.catalog.Catalog` and `fk.layout.load`, not in the API | `story/build.py`, `fk/api.py` |

Still with no test in parts 4-9 and 13: N4, S7, H1, H2, H3, H4, W1.
