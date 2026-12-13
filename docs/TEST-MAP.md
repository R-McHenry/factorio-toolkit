# Test map: the prototype's old tests against SPEC.md promises

Facts only. Read from `C:\fk\prototype` (read-only) and `C:\fk\fk`; nothing else was changed. Classes: **A** carries over as is; **B** carries over with the source rewritten in the new language; **C** the behaviour changed, write fresh; **D** no longer applies (automatic placement, terrain read inside steps, old language kinds, the old agent loop).

## 1. What the prototype holds

**There is no unit-test suite in the prototype folder.** No `tests\` folder, no `test_*` file, no `pytest`/`unittest` import, no Rust `#[test]` (0 of them). The code names eight test files that are not here (table in 2.9). What is here that runs and checks something:

| Kind | Where | How it is run | Count |
|---|---|---|---|
| Game checks | `tools/laptop_server.py`, functions `check_*` | `python tools/laptop_server.py NAME`; each starts a private headless Factorio server on the laptop (its docstring says 2.0.77; the project's game is 2.1.27), checks, stops it. Print-and-eyeball with some asserts; no runner, no pass/fail summary | 26 checks |
| Lane, inserter, rate measurements | `tools/measure_lanes.py` (game server, Lua fixtures), `tools/measure_lanes_oracle.py` (same cases through the oracle), `tools/measure_onto_belt.py` | `python tools/measure_lanes.py [protos drop sideload ugside splitter drill pickup rates balancer stack stackcoal]`; each case prints `want` against `got` and writes `out/lab-lanes*.json` | 10 + 7 + 1 = 18 cases (`stackcoal` is an extra variant of `stack`) |
| Copper-wire measurement | `tools/measure_copper.py` | `python tools/measure_copper.py [1|2|3]`; prints lines "read by a person"; no assertion | 3 rounds |
| Corpus | `corpus/` (32 entries), `tools/corpus.py`, `corpus/ROUNDS.json`, `corpus/BASELINE.md` | `corpus.py list / route NAME|all / judge / admit / lua / check / baseline / make`; `route` and `judge` run offline, `admit` and `lua` need the oracle | 32 entries x 4 graders (route, judge, admit, lua) + 1 format check |
| Router parity | `FK_NATIVE=check` in `fkcore/lanesearch.py` and `layout.py` | environment switch: runs the Python leg and the Rust leg of the lane search and raises on a difference | 1 harness |
| Fact readers (they produce data, they do not check) | `tools/read_facts.py`, `read_blueprint_fields.py`, `dump_catalog.py/.lua` | RCON / `/sc` against a game | 3 (not counted as tests) |

Corpus entries by family: bay 10, chain 8, hourglass 9, balancer 2, mod 2, smelter-stack 1 = 32. Corpus records beside each: `admitted.json` (the oracle's pass), `oracle-last.json`, `lua.json`, `layout.meta.json`, `asks.json`, `build.json`: 32 x 6.

### Tally by area and class

| Area | Tests | A | B | C | D |
|---|---|---|---|---|---|
| Game checks | 26 | 2 | 9 | 10 | 5 |
| Lane and rate measurements | 21 | 20 | 0 | 0 | 1 |
| Router parity | 1 | 0 | 0 | 0 | 1 |
| Corpus | 7 | 0 | 6 | 0 | 1 |
| Named in the code, file not in the folder | 8 | 0 | 0 | 4 | 4 |
| **All rows of section 2** | 63 | 22 | 15 | 14 | 12 |

The Corpus row counts commands and the generators (7 rows); the 32 entries are tallied by what their source needs:

| Corpus entries | Count | Class |
|---|---|---|
| `balancer-4x4-rory`: a module with ports and a `Literal<file=...>`; the new language's own form (M13, M20, M27); only the port `rate=` words need checking | 1 | A |
| 28 entries not yet in `C:\fk\corpus` (bay x9, chain x8, hourglass x8, balancer-4x4, mod x2): `design.fk` and imported `.fk` use old kinds (`Chest<requester,...>`, `SmelterArray`, row kinds, `auto`, lanes/width) | 28 | B |
| 3 entries already brought to `C:\fk\corpus` with new-language source: `bay-redbay`, `hourglass-8to8`, `smelter-stack` (the hourglass-8to8 `admitted`/Lua records were re-measured, see NOTES.md) | 3 | B, done |
| Their `layout.fkp`, `asks.json`, `admitted.json`, `oracle-last.json`, `lua.json` records | 32 sets | A (the layouts are a router product, not source; re-measure when the game changes, C3) |

## 2. Old tests against the promises, by area of SPEC.md

A test is listed under the part its first promise belongs to; promise ids sit in the first column. A "-" means the test checks no promise of the spec.

### 2.2  Part 2: Geometry

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| G8 G9 G10 G11 G12 G18 G19 | check_cells (`cells`) | `tools/laptop_server.py` | B carries over, source rewritten | machines 1x1, 1x2, 2x2, 3x3 at each rot and a module holding the four, tiles read from the game's bounding box against plain arithmetic; the source uses core machine kinds, now library source |

### 2.4  Part 4: Nets

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| N3 | measure_lanes `balancer` | `tools/measure_lanes.py` | A carries over as is | Rory's 4-in 4-out balancer, one copy per setup; its ghosts file `games/v2-bench/balancer-4x4-ghosts.json` is not in the folder (the corpus holds it as `rory-4x4.txt`) |
| N3 | tests/test_balance.py | `(absent)` | C behaviour changed, write fresh | the 4-belt `Balancer` piece is balanced and throughput-unlimited (corpus balancer-4x4 README) |

### 2.5  Part 5: Asks

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| A3 A5 A6 P1 M25 C4 | corpus.py `check` / `check_entry` | `tools/corpus.py` | B carries over, source rewritten | entry format: files present, every asks.json connection is in the design and the layout with the design's role, a rate on every connection (or null plus intermittent), each net's total = P1's lesser-of; the new entry format is `entry.txt` plus `design.fk` plus `layout.fkp`, so the check is rewritten, the P1 arithmetic carries |
| A5 C1 C2 | tests/test_corpus.py | `(absent)` | C behaviour changed, write fresh | README of 22 entries: "checks" that `steps.asks` gives asks.json's figures from the `rate=` on port lines |

### 2.10  Part 10: The build script and the oracle

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| O6 O7 C4 | corpus.py `lua` (32 entries) | `tools/corpus.py` | B carries over, source rewritten | the design's nets carried by script, no routes: the design's own figure per consumer (`lua.json`) |

### 2.12  Part 12: The corpus

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| C1 C6 J1 J2 J3 J5 J7 A7 | corpus.py `route` (32 entries) | `tools/corpus.py` | B carries over, source rewritten | each entry built round by round (`ROUNDS.json`, 5 rounds) and judged; verdict complete = every net connected, no leak, every ask met within the ask tolerance; rounds' keys (`hands`, `tier`) rewritten to the new build's |
| C5 J1 J5 A7 | corpus.py `judge` (32 entries) | `tools/corpus.py` | B carries over, source rewritten | the stored layout judged offline, then the judge's figure against the oracle's `admitted.json` per consumer (judge tolerance) |
| C2 O1 O2 O3 O5 M25 | corpus.py `admit` (32 entries) | `tools/corpus.py` | B carries over, source rewritten | layout.fkp placed in the oracle, free supply at drivers, counted sink at consumers, passes when every consumer gets 95% of its ask; writes `admitted.json` |
| C1 | corpus.py `make` (hourglass generator) and `_make/bays.py` | `tools/corpus.py, corpus/_make/bays.py` | B carries over, source rewritten | generate the 9 hourglass entries and the bay entries; their output is old-language source |

### 2.13  Part 13: The layout and the game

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
| L1 L3 L4 | tests/test_fkp.py | `(absent)` | C behaviour changed, write fresh | the mini factory used by check_own; the .fkp codec; nothing else is known of it |
| F1 | tests/test_lane_parity.py | `(absent)` | D no longer applies | Python leg vs Rust leg of the lane search (see above) |

### 2.14  Part 14: Pictures

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| V1 V6 | check_vision (`vision`) | `tools/laptop_server.py` | C behaviour changed, write fresh | `--layers all` at zoom 1, 4, 16 as text and PNG, a 60k-entity base timed, fair-play map look; pictures are now of a layout (V1-V9); the timing promises nothing (U6) |

### 2.15  Part 15: The planner and its plans

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| K1 K2 K3 K4 K6 K10 | check_sim_plan (`sim-plan`) | `tools/laptop_server.py` | B carries over, source rewritten | plan text and `fkcore.sim.play` rewritten to the new planner; the checks (all statements start at once; a `[ ]` item waits; a trigger acts in the look it is ready; end line) are the K1-K6 promises |
| K19 K20 K22 | check_stats (`stats`) | `tools/laptop_server.py` | C behaviour changed, write fresh | the run-stats recorder (every 5 game minutes: items, fluids, power, research, machines); now the plan's record (K19, K20) |
| K19 | tests/test_runstats.py | `(absent)` | D no longer applies | the recorder's Lua text matches `fk_stats.lua` |

### 2.16  Part 16: Covers

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| Q6 M26 Y13 Y14 | check_domains (`domains`) | `tools/laptop_server.py` | C behaviour changed, write fresh | two power domains 4 tiles apart pasted twice and built by robots; the wire pass must leave two networks; now no wire pass (Y15) and the paste lists poles in reach (Y14) |
| Q12 M19 M26 | check_powershed (`powershed`) | `tools/laptop_server.py` | B carries over, source rewritten | `SHED_FK` switch: accumulators filled, supply cut, radars run them down; switch opens below 20%, closes past 80%; source rewritten to a switch module with its two power ports |

### 2.17  Part 17: The language

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| M18 Y8 | check_wire_ports (`wireports`) | `tools/laptop_server.py` | B carries over, source rewritten | a sealed module's hand gated by its wire port (`if=`), a constant outside on the wire; hand moves below 5, stops above; source rewritten to a Literal's wire port |
| M20 M21 | check_fluidports (`fluidports`) | `tools/laptop_server.py` | B carries over, source rewritten | a Stack of three acid drill cells on a uranium patch copy, acid from an infinity pipe outside the Stack; acid in every drill, 0.25 ore/s a drill; needs ore on nauvis |
| M21 M27 M29 | check_machines (`machines`) | `tools/laptop_server.py` | B carries over, source rewritten | Space Age: `fk catalog learn foundry`, three stacked cells of a foundry wrapped as a Literal; every net connected, molten iron, 6 gears/s against the model |
| M28 R4 X7 | check_bobinserters (`bobinserters`) | `tools/laptop_server.py` | B carries over, source rewritten | Sea Block pack: Bob's adjustable inserters with pick/drop vectors built from a paste and a single ghost; diff all ok; a hand edit named and set back |
| M14 N2 | tests/test_net_contract.py | `(absent)` | C behaviour changed, write fresh | route.py: a sealed unit's net searches in its unit's frame; the top level's blocks every sealed frame |

### 2.18  Part 18: Working with a game

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| X10 X17 | check_own (`own`) | `tools/laptop_server.py` | C behaviour changed, write fresh | old `apply` in play mode dropping its own rows; now a paste removes only what the record (X17) says the toolkit laid; imports `tests/test_fkp.py`'s mini factory, which is not in the folder |
| X10 X12 | check_ghosts (`ghosts`) | `tools/laptop_server.py` | C behaviour changed, write fresh | paste refused on uncharted ground, placed as single ghosts; X12 direct placement is now a named call |
| X10 | check_turned (`turned`) | `tools/laptop_server.py` | C behaviour changed, write fresh | entities left facing the old way on the design's tiles ordered out and laid fresh; refusal simulated |
| X7 X8 R4 M28 | check_settings (`settings`) | `tools/laptop_server.py` | C behaviour changed, write fresh | settings set by hand named by a diff and written back in place; now the comparison (X7) and its resolution calls (X8) |
| X10 M28 | check_defaults (`defaults`) | `tools/laptop_server.py` | C behaviour changed, write fresh | the measurement of what a paste does over entities with hand settings, wired and not, as two codec versions wrote it |
| X10 X13 | check_stale_hands (`stalehands`) | `tools/laptop_server.py` | C behaviour changed, write fresh | recipe written in place while the input hand holds the old item; paused game stepped by hand between the apply's reads and the paste |

### 2.19  Part 19: Circuits

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| Y13 Y16 Y17 X10 | check_robots (`robots`) | `tools/laptop_server.py` | C behaviour changed, write fresh | robot-built pole joins standing poles, the wire pass cuts what the design lacks, hand wire cut; in-place upgrades; Y15 now says no wire pass follows a write |
| Y3 Y4 Y8 | check_circuits (`circuits`) | `tools/laptop_server.py` | B carries over, source rewritten | chest - speaker - poles - panel built from `ALERT_FK`; wires read back; speaker condition `fulfilled` at 100, 20, 100 plates |
| Y13 Y14 Y17 | measure_copper round 1 | `tools/measure_copper.py` | A carries over as is | pastes with and without listed wires, robots and script builds, cuts, removal, reach; lines are read by a person, no assertion |
| Y14 | measure_copper round 2 | `tools/measure_copper.py` | A carries over as is | a paste that also lists the poles in reach of the new ones |
| Y13 Y16 | measure_copper round 3 | `tools/measure_copper.py` | A carries over as is | two nets in one space; poles die and robots rebuild them |

### Tests that check no promise

| Promises | Old test | File | Class | What it checks |
|---|---|---|---|---|
| - | check_chat (`chat`) | `tools/laptop_server.py` | D no longer applies | the fk_chat scenario handler; no handler is registered by a write (X15) |
| - | check_health (`health`) | `tools/laptop_server.py` | D no longer applies | the agent loop's world-line read (reactor fuel, robots, stalled makers) |
| - | check_lab (`lab`) | `tools/laptop_server.py` | D no longer applies | the lab surface's edge (`fk lab`) |
| - | check_capital (`capital SAVE.zip`) | `tools/laptop_server.py` | D no longer applies | working capital of a played save; reads a save that is not in the folder |
| - | check_fixes (`fixes`) | `tools/laptop_server.py` | D no longer applies | capture takes its own slot, the REACH read of roboports, `fk request`, scaffold order: all old loop commands (REACH read: compare Q7, Q9) |
| - | corpus_connections.py | `tools/corpus_connections.py` | D no longer applies | one-off rename of `end` to `connection` in entry files |
| - | tests/test_lab_scenario.py | `(absent)` | D no longer applies | the `fk-play` scenario's Lua block structure and rules (no handler through RCON) |
| - | tests/library/mall.fk | `(absent)` | D no longer applies | a MallCell library source measured 30 game minutes on the lab (elaborate.py comment) |

### Parts with no old test at all

Part 0 Preamble (3 promises); Part 7 What stands (7 promises); Part 8 Sharing a belt (4 promises); Part 9 Reuse (6 promises); Part 20 Terrain (5 promises).

Part 7 (what stands), 8 (sharing a belt), 9 (reuse), 20 (terrain) and the build-script promises of part 10 (B1-B21) had no old test: the prototype's build and step interfaces are replaced. `terrain.py` is read inside the old steps (Z4 forbids it), so nothing there carries.

## 3. Promises by test status

Promises with a `# TEST:` line: 221 of 236. Without one (`python tools/promises.py --tests`): 15.

### 3.1 Promises with no `# TEST:` line anywhere

| Id | Part | Old test exists | First words |
|---|---|---|---|
| D1 | 0 Preamble | no | This file is the only normative description of the toolkit's behaviour. |
| D2 | 0 Preamble | no | Every promise has an id. A test that checks a promise names its id. |
| D3 | 0 Preamble | no | A change in behaviour edits this file in the same commit. |
| N2 | 4 Nets | yes (A/B/C row above) | A net is carried by route pieces: belts, undergrounds, splitters and inserters f |
| U6 | 9 Reuse | no | The toolkit promises nothing about how long a step takes. Each step reports its |
| B5 | 10 The build script | no | With no script, the toolkit runs its default build. That default is an ordinary |
| B8 | 10 The build script | no | Each step is a function. It takes documented data and returns documented data: t |
| C7 | 12 The corpus | no | The oracle tolerance and the judge tolerance are configuration, held in the same |
| M8 | 17 The language | no | A module or a file may declare parameters, each with or without a default. `$nam |
| M15 | 17 The language | no | Which modules are routed and stored as one is the build script's choice. |
| M18 | 17 The language | yes (A/B/C row above) | A wire port names an entity of the module's Literal and one of that entity's |
| X4 | 18 Working with a game | no | Given a layout, each entity of the reading is matched to a layout entity by cell |
| Y3 | 19 Circuits | yes (A/B/C row above) | `wire NAME red|green: drivers -> readers` is one wire network of one colour. |
| Y9 | 19 Circuits | no | Laying a wire is a build step. It turns each written wire into wire segments bet |
| Y10 | 19 Circuits | no | The step reports each wire it could not lay and lays nothing in its place. |

### 3.2 Promises with a `# TEST:` line and no old test

151 promises. By part:

| Part | Count | Ids |
|---|---|---|
| 2 Geometry | 19 | G1 G2 G3 G4 G5 G6 G7 G13 G14 G15 G16 G17 G20 G21 G22 G23 G24 G25 G26 |
| 3 Who decides what | 6 | R1 R2 R3 R5 T1 T2 |
| 4 Nets | 5 | N1 N4 N5 N6 E1 |
| 5 Asks | 5 | A1 A2 A4 A8 A9 |
| 6 Judging and the verdict | 2 | J4 J6 |
| 7 What stands | 7 | S1 S2 S3 S4 S5 S6 S7 |
| 8 Sharing a belt | 4 | H1 H2 H3 H4 |
| 9 Reuse | 5 | U1 U2 U3 U4 U5 |
| 10 The build script | 19 | B1 B2 B3 B4 B6 B7 B9 B10 B11 B12 B13 B14 B15 B16 B17 B18 B19 B20 B21 |
| 11 Default policies | 1 | P2 |
| 12 The corpus | 1 | C3 |
| 13 The layout and the game | 3 | L2 I1 W1 |
| 14 Pictures | 7 | V2 V3 V4 V5 V7 V8 V9 |
| 15 The planner and its plans | 15 | K5 K7 K8 K9 K11 K12 K13 K14 K15 K16 K17 K18 K21 K23 K24 |
| 16 Covers | 10 | Q1 Q2 Q3 Q4 Q5 Q7 Q8 Q9 Q10 Q11 |
| 17 The language | 19 | M1 M2 M3 M4 M5 M6 M7 M9 M10 M11 M12 M13 M16 M17 M22 M23 M24 M30 M31 |
| 18 Working with a game | 10 | X1 X2 X3 X5 X6 X9 X11 X14 X15 X16 |
| 19 Circuits | 8 | Y1 Y2 Y5 Y6 Y7 Y11 Y12 Y15 |
| 20 Terrain | 5 | Z1 Z2 Z3 Z4 Z5 |

### 3.3 Promises with a `# TEST:` line and an old test (class A, B or C row above)

70 promises: G8 G9 G10 G11 G12 G18 G19 R4 N3 A3 A5 A6 A7 J1 J2 J3 J5 J7 O1 O2 O3 O4 O5 O6 O7 P1 C1 C2 C4 C5 C6 L1 L3 L4 F1 F2 V1 V6 K1 K2 K3 K4 K6 K10 K19 K20 K22 Q6 Q12 M14 M19 M20 M21 M25 M26 M27 M28 M29 X7 X8 X10 X12 X13 X17 Y4 Y8 Y13 Y14 Y16 Y17

An old test of class C or D for a promise (behaviour changed) is counted as having an old test only for A, B and C; promises named only by D rows are counted as having none.

## 4. Fixtures the old tests leaned on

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
