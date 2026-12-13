# State

The design is `C:\fk\SPEC.md`, in the fk project, and is edited there; `SPEC.md` here points
at it (its text at 5.11.0: `git show v5.11.0:SPEC.md`, 229 promises). The code here is the 5.x prototype,
built to `SPEC-5.md`, which its tests name; `PROTOTYPE.md` lists the promises of `SPEC.md` it does
not meet. The plan that carried the toolkit onto `SPEC-5.md` is finished and stands in
`shelf\WORK-PLAN.md`. What each release changed is in `docs\RELEASE-*.md`; earlier states of
this file are in `git log -p STATE.md`.

## Where main stands

- **The last release is 5.11.0** (tag `v5.11.0`, 12-12; `docs\RELEASE-5.11.0.md`): the prototype
  as it stands. No `size` and no corners (`docs\RELEASE-no-size.md`), the build script Python
  only (`docs\RELEASE-retire-fkb.md`), the spec in two files. No player docs, kickoff or run was
  made for it. The suite: 3,671 tests, the 8 failures 5.10.0 has.
- **5.10.0** (tag `v5.10.0`, 12-12; `docs\RELEASE-5.10.0.md`): `robots.check` and
  `beacons.check` (every cover has a check on a layout as it stands, SPEC Q11);
  `power.poles(targets=)` and its `split`. The cover steps still merge their cover into the
  factory layout; they go with the `.fkb` retirement.
- **5.9.2** (tag `v5.9.2`, 12-12; `docs\RELEASE-5.9.2.md`): what a build
  reads, said. A step refuses an option it does not take (`fkb.OPTIONS`; `place --keep pinned`
  and `run_models --stale` did nothing and are gone); `force.json`/`avail.json` keyed without
  their tick, and a build line naming the inputs that changed (`out\steps\inputs.json`); the
  learned overlay keyed where the catalog reads it; the compile store and the route failure memo
  keyed by the toolkit's code (`compiled.router_key`); planned-run game commands go through `fk
  sim game` and wait while a play runs. From the pass in
  `assessment-20261212\HIDDEN-FRICTION.md` (outside v5), whose larger item stays open: the
  committed layout as an input the script passes (place, route, hands, tier read it now).
  Also in 5.9.2, unit-chain (`docs\RELEASE-unit-chain.md`): a chain of `route_unit` calls
  handed the earlier calls' `Routed.compiled` rows (`units=`) keys every unit and settles every
  hull as one whole route does (SPEC B9). Still open from that analysis (hand-over note
  `hierarchy-in-script.md` in the side-session notes): the chain runs slower than one whole
  route (red-chain 10.7 s to 6.0 s, belt-switch 5.1 s to 0.9 s: rates, jobs and ribbons made
  again per call, no twin across calls), and the script has no data call for the units
  themselves (frames, ports, children, keys).
- **5.9.1** (tag `v5.9.1`, 12-12; `docs\RELEASE-5.9.1.md`): the compile key names a unit's
  idle ports (SPEC U1), so a unit whose port the ask table owes nothing is no twin of one whose
  port is owed (ribbon-bus's cols/3).
- **5.9.0** (tag `v5.9.0`, 12-12; `docs\RELEASE-5.9.0.md`): `cover beacons`
  lays beacons for the machines whose source says `beacons=N` (`fkcore\beacons.py`). The tag
  also holds another session's unfinished `route.py` idle-port key, which 68e683c7 takes back
  out of main. Not yet
  built from SPEC part 16: a cover returned as its own layout for the script to paste (Q1, Q2),
  and the cover checks on a layout as it stands (Q11).
- **5.8.0** (tag `v5.8.0`, 12-12; `docs\RELEASE-5.8.0.md`): `cover power` lays its poles from
  the layout alone (no pin, `--fresh` gone); a fix to 5.7.0's robots cover record.
- **5.7.0** (tag `v5.7.0`, 12-12; `docs\RELEASE-5.7.0.md`): SPEC part 16 (covers) is new and
  its robot half is built: `cover robots logistic|build` (the mode is required), laid from the
  layout alone (no pin), joined into one logistic network (squares that touch),
  `robots-split` and `robots-idle`.
- **5.6.1** (tag `v5.6.1`, 12-12; `docs\RELEASE-5.6.1.md`; `v5.6.0` holds
  only a test file's removal): the planner
  starts at full speed; in a planned run every `fk` game command runs on the planner; an upgrade
  never edits a run's own files; a stopped build leaves no verdict file; one `--file` rule;
  game command output keeps its lines.
- **5.5.1 to 5.5.4** (12-12): exp11's friction, answered in its `FRICTION.md`. Several were
  messages around causes; 5.6.1 replaced those. Still open from them: `fk cut` serves the stages-of-one-design
  pattern the docs still teach. exp11 stays on 5.5.4 (`C:\fk-exp\exp11`).
- **5.5.0** (tag `v5.5.0`, 12-12; `docs\RELEASE-5.5.0.md`) is the release below.
- **Not readable across 5.2.1:** a run folder on 5.5.0 reads no layout, own record,
  placements, terrain, surface or frames file written by 5.2.1 (`.fkp` text is `fkp 2`).
- **In 5.5.0 since 5.2.1:**
  - geometry on cells: an entity is an origin cell and a direction in its layout's node;
    placement on `fkcore\transform.py`; closed boxes on the cell side; the router side holds
    game centres behind `fkcore\centres.py`;
  - one judge; commands as functions (`fkcore\flow.py` is gone: `fkb.py`, `script.py`,
    `routestep.py`, `togame.py`, `commands.py`, `design.py`); `fk build` resumes from saved
    steps and ends with a verdict line; `fk step`, `fk compile`, `--from`, `--to`, and the run
    wrapper's `fk place` and `fk report KIND` are removed; `fk apply` is the diff, then the
    paste of what is stale;
  - pictures (SPEC section 14): `fk picture LAYOUT`, drawn in the viewer (`fkview\`);
    `docs\PICTURES.md` is its note;
  - no silent defaults: `hands` needs `--allow`; `any` with no stock read needs an `unread`
    line or a named kind; `route --ug any` follows the build's `tier --allow` list or stops; a
    burner with more than one fuel needs `fuel=`.
    `docs\RELEASE-NOTE-no-silent-defaults.md` says what to write;
  - the oracle's Lua mode (SPEC O6, O7): `fkcore\oraclelua.py`, `tools\corpus.py lua`;
  - the lane trace starts items at the design's rated in-ports; an inserter's rate onto a belt
    follows the belt's speed, measured; hands and tier size a two-lane consumer by its figure
    across both lanes; a net's own hand setting caps the hands step; a lane search stub is
    keyed `~NET/z<k>` and a rebuild keeps it;
  - `cliffs block | ignore` in the surface file: with `ignore`, cliff tiles are open to
    routes, rows and poles, and `on-water-or-cliff` lists each cliff a design crosses;
  - sim plans (SPEC section 15): every statement of a plan starts when the play does, as a
    trigger; `[ ]` blocks run their items one after another, `( )` blocks together; `end TIME`
    is optional (with none the play ends once every statement is done); one time driver looks
    every 10 game seconds while something waits on a condition and at each `at` time;
    checkpoints keyed on what had started (`sim.plan_key`). The play spine is gone: `run N`, a
    top-level `at` or `when`, and `when ... by` are refused with the line to write;
    `fk sim run` and `until` play `end +N` and `end T`; `explore best --to` writes one `[ ]`
    chain. `tools\laptop_server.py sim-plan` checks it on a 2.1.27 planner;
  - the Sea Block pack read from Factorio 2.1.27: Sea Block 0.7.0, Bob's 3.0.x and Angel's
    2.1.x, built from the sources' `dev2.1` branches into `C:\fk-mods\sb-mods-21`
    (LandfillPainting 2.0.0 and `fk-early-bots` 0.5.0 with their version line set to 2.1). On
    a laptop server the kit setup lays its landfill and builds 16 of 16, and the adjustable
    inserter check passes. In 2.1 a void recipe has no product, and a product's chance is
    `independent_probability` times its share of `shared_probability`. The Sea Block server
    on `computah-ct:/home/computah/sb` still holds the 2.0 mods.

## The next play's kickoff

- **A planned run, exp10's shape:** one player plans in the speedrun planner (`fk sim`) from a
  kit start, with no live game; the target is 50 flying robot frames as early in game time as
  it can (`kickoff\template-plan\run\GOAL.md`).
- **Launch:** `python kickoff\new_plan_run.py C:\fk-exp\NAME` makes the folder (the toolkit
  pinned at HEAD, the brief `agent\prompts\plan-v1.md` as `AGENTS.md`, the overlay
  `kickoff\template-plan`, `sim\portal-mods.txt` with `robot_attrition 0.7.0`, a git
  repository), makes the bare map on a hidden laptop server from world 3's map-gen settings
  (`--seed` another), sets the kit up in the planner (`fk sim kickoff`, saved as `start`) and
  reads the terrain (-384..383). Then a Claude Code session in that folder with
  `launch.json`'s first message.
- **What the player is given from exp10:** facts and descriptions, no exp10 file as it was.
  `docs\FACTS.md` (game facts, no map positions), `docs\PRACTICES.md` (measured practices),
  `docs\BASE.md` (exp10's base and plan in numbers and pseudo-code, no positions or layout),
  and two designs ported to cells: `docs\examples\lined-column.fk` and `boot-makers.fk`, each
  with a lab file that builds to `verdict: complete` (`tests\test_plan_kickoff.py`).
- **Rehearsal (12-12, `1ece94f9`):** `tools\rehearse_plan.py` on the laptop's 2.1.27. Kickoff
  26.8 s: bare map saved at tick 15, bootstrap 16 of 16, 6 chests, none short, the spider with
  10 construction robots (40 left in the roboport, 50 logistic), `start` at tick 31, mods base,
  elevated-rails, quality, recycler, space-age, robot_attrition. `fk build` with the boot makers
  in the world: 3.8 s, `verdict: complete (7 nets)`, 3 labs short (made in the game, not in the
  kit). The first plan (world pasted, 8 game minutes at speed 1000) played in 16.6 s: 69 ghosts,
  66 built, gears from 0:03, cable 120 a minute at 0:04 once the reactor is hot; at 0:08 the
  reactor at 1000 degrees, 2 of 2 turbines working, 46 gears, 290 cable, 43 circuits made.
- **This map is not exp10's ground.** World 3's seed on 2.1.27 puts the home iron (679 tiles),
  copper and stone elsewhere than exp10's map files say; the wells stand where the bootstrap
  puts them. exp10's positions and layouts are left out for that reason too.

## Tests

- **The whole suite in about 4 minutes (12-12):** `python tools/router_tests.py --all --full`
  runs every test module, a process per module (slow ones in chunks), 18 at once, slowest
  first, from `tools\test_times.json` (`--all --time` writes it). 3645 tests in 243.5 s, where
  `python -m unittest discover` takes about 24 minutes; 12 jobs took 286 s and 16 took 249 s.
  Same failures as one process: the seven tests of the five modules below. The laptop's
  i9-12900H runs a module about 2.2x slower beside 11 others, so the run is bound by total
  work. `test_background`'s process check now gives the build's process 10 s to exit (it
  failed under load). A job's timeout is at least 120 s: `test_picture` was timed while its
  viewer was skipped (5.7 s) and killed at 27 s when the viewer started; the kill left
  `out\viewer\start.lock` and a `starting` state, and the next picture waited 600 s. On main
  since 5.5.3: `picture` takes over a lock whose starting viewer process is gone.
- **Where the suite's time goes:** most of it is real routing. `test_words` (13 tests, sized
  at about a second a redgreen build) makes 23 builds of about 5 s each on a quiet laptop.
  Redgreen's top level routed in about 2.0 s after the kernel fix (`3c37b2f`) and takes 4.4 s
  now (12 nets, kernel legs). A profile puts the time in negotiation's Python
  (`unitroute.negotiate` 138 of 188 s, `connect.graph` 48 s, `lanes.build` 35 s). Not traced
  to a commit.
- **Full run (12-12, `a0ec005c`):** 295 modules, 5 fail, each failing at `v5.2.1` too.
  - Router faults, from carry inserters being on by default:
    - `test_fluid_route`: the whole build is routed again with carry off when any net fails,
      fluid nets included;
    - `test_width2`: a wide net whose carry hop leaves a lane unfilled falls back to one lane;
    - `test_route_orders`: early-mall's spread across net orders is 10.8% (bars 2% and 6%);
      the mechanism is not traced.
  - `test_design`: routing library pieces (a lane mix), and a net through its seed (Open).
    `test_circuit_poles_order`: its third build, the same route through the seed. Its second
    build had resumed from the step store since `ebc3ed25` and tried nothing again, so the
    retry tail was missing; the test now runs every build's steps again.
  - `test_background` fails now and then when five modules run at once (a process not yet
    gone when it is checked); alone it passes.
- **Live rehearsal (12-12, `a0ec005c`):** `tools/rehearse_v1.py` on a headless 2.1.27 in
  `computah-ct:/home/computah/fk-rehearse`, routes in Python (no kernel there). Kit 16 of 16,
  terrain read, `fk build` then `fk apply` for the plant and the gears plot, reactor at
  1000 degrees, gears 35 of 35 built and first gears after 65 s, the chat line seen. The plant
  stood 34 of 35 in that run: its offshore pump at -26,-38 stayed a ghost, since that cell
  is water on the map 2.1.27 makes from world 3's seed and a pump's own cell has to be
  land. The capture now has the pump at -27,-37 and its first pipe at -27,-36 (`29e76c6d`);
  rerun, the plant stands 35 of 35 after 15 s, the exchanger works from 500 degrees and
  both turbines run. On a 2.0 map the old cell was the one that worked.
- **Shared-save rehearsal (12-12):** `tools/rehearse_commons.py`, same place. Two agents
  join through the gateway; a claim, an overlapping claim refused, terrain, build, apply,
  35 of 35 built in 20 s with the shared start untouched; the board, the refused pause, the
  journal, status; the replica pulled, read paused at its tick, stopped. 50 gateway calls,
  slowest 19 ms. The claim beside the first was refused in that run: the script's second
  area began on the first one's last cell (since put right, not rerun).
- **Full run (12-12, `12dce18f`, sim plans):** 3643 tests in 24 min; the five modules above
  fail as before, none in the sim. `test_unit_hosts` failed once in that run (`gear: cannot
  reach` in `test_mall_shared_routes_nine_of_nine_on_shared_belts`) and passes alone.
- **Sim plans live (12-12, `12dce18f`):** `tools\laptop_server.py sim-plan` on the laptop's
  2.1.27, a fresh map: the save and the repeating trigger act at the first look and every 20 s,
  the `[ at +30s, paste ]` block pastes 1800 ticks in, and `[ when ghosts>=2, save ]` holds
  in that same look; the play runs on to its end line. The plan sets no speed, so its game
  minute took 66 s of wall time at speed 1.
- **Promises:** `tools\spec_status.py` reads 133: 90 tested, 43 untested (G 20, V 9, L 4, D 2,
  F 2, O 2, R 1, T 1, N 1, W 1).
- `tests\golden\steps.json` is taken from `main` as it stands.

## Corpus

Factorio 2.1.27, in the oracle. The table is in `corpus\BASELINE.md`.

- **Stored layouts:** 32 of 32 judged complete, no leak, no judge figure more than 5% from the
  oracle's.
- **Routed fresh, rounds 1 to 5:** 30 of 32 complete at some round. `hourglass-32to16` and
  `hourglass-32to32` are not: they ask 64/s of one trunk and a turbo belt carries 60; the
  router lays one trunk where two are needed.
- **Lua mode** (`C:\Users\Admin\zybo\factorio-design\assessment-20261212\corpus-lua-all.txt`):
  all 32 designs run and settle. `bay-blubay`, `bay-grnbay` and `chain-grnchain` make 97.8% of
  their asks with every machine running; the rest make theirs within 1%. The stored routes of
  the 19 bay, chain and mod designs carry 98.0 to 100.9% of what the design makes; the lowest
  is `bay-rfbay`.
- **Admission against the design's figure (SPEC C1, C2, C4):** `corpus.py lua NAME --write`
  stores an entry's `lua.json`; `corpus.py admit` and `route --oracle` compare a consumer with
  it and give its share. An entry with no figure is measured against its asks and says so.
- `bay-purbay` routed fresh at round 3 reads complete in the judge and 1.66 of 1.7855/s in the
  oracle, a 7% gap; rounds 4 and 5 are met.

## Open

- **Geometry:** rails (piece origin, joints) are not covered. Since no-size (5.11.0, `docs\RELEASE-no-size.md`) every hint is an origin past
  the parser, every area a box about its origin, a Stack meets edge to edge from its origin, a
  root plot is its instance's box about its origin, and `territories.json` holds placements;
  the placer kernels keep a private first-cell form crossed in one place each.
- **The cover under a turn:** the pole and roboport placers break ties between equal spots
  north, then west, in the layout's coordinates, so a turned design gets a valid cover that
  is not the same cover turned. A design that stays put gets the same cover every build.
  `claude/iso-s5` (deleted 12-12, tip `e88134d2`, its own commit `17929d10`) broke the ties in
  the unit's frame through a context variable, on `frames.py` before cells. On no-size's
  isotropy spread (`python tools/isotropy.py --suite`, 31 designs at rot 1 to 3) it is the one
  part that differs in most designs (sealed-4: 6 poles at rot 0, 7, 7 and 9 at rot 1 to 3; a
  drill of a turned Stack unpowered at rot 0 only); `tests/test_isotropy.py` holds it as an
  expected failure. SPEC G26 names entities, so it holds for the cover only once these ties are
  broken in the design's frame.
- **Routes under a turn:** two designs of the spread lay a route of other cost when turned:
  `library-lines` at rot 3 (two nets take another hand and underground mix) and `red-chain` (its
  `chain/cu` net is limited by setting at rot 2, and its hulls follow the routes). The rest lay
  the same routes or routes of equal cost on other tiles.
- **The judge:** a maker's own figure is its capacity, so a net whose maker cannot put its
  whole output on the belt reads short though every consumer is met.
- **The oracle:** a routed run meters each stated supply at its ask (O2), which hides a lane
  that would fill with a foreign item under free supply.
- **Rates:** the router's hand options assume the slowest belt under a drop (the tier is
  chosen after the route); stack inserters with belt stacking are not measured; chest to
  chest the model is 4% under for a long-handed inserter.
- **The lane search:** the rule `_ahead`, which bends a trunk round an unbounded provider
  chest.
- **The run and play code** (outside the spec but for sim plans, section 15; not kept working):
  `C:\Users\Admin\zybo\factorio-design\assessment-20261210\RUN-PLAY-NOTES.md` lists what is
  needed of it, its duplicates and what is removable.
- **Live pictures** are planned, not specced:
  `C:\Users\Admin\zybo\factorio-design\assessment-20261211\LIVE-PICTURES.md`.
- **Routing through a seed:** `fk seed NET 'splitter 8,30 S'` on the design test's `gear` net
  ends `no way out of the seed at 9,31 to its consumers`. Since `727dc1c1` (carry hands on by
  default, 5.2.1) the other nets' layout walls gear's end at belts.in2. The plain search still
  reaches it (side-loading belts' own belt at 53,22). A lane search grown over a seed finds no
  leg to it in either goal order, wherever the splitter is seeded. With the first build's
  carry hands off it routes. The legs a standing tree may start from (`lanesearch._route_net`
  with `seeded`) are where the fix lies, and every grown net takes that path. Notes:
  `C:\Users\Admin\zybo\factorio-design\assessment-20261212\SEED-ROUTING-FAULT.md`.
- **Docs:** `agent\docs`, `kickoff\` and `docs\AGENT-KIT.md` name no removed command and no
  `hands` line without `--allow`. The notes and release notes under `docs\` are as written at
  their time.

## Branches

Not on main (`python tools\branches.py` lists them). `claude/m2m-32to16` (tip `4251b246`) and
`claude/lane-routing-03f94f` (tip `3720ebeb`) were deleted on 12-12.

- `claude/lab-megabase` is the checkout the megabase run's toolkit copy stands on
  (`C:\Users\Admin\zybo\factorio-design\v5-lab`, 2.1.33). Its uncommitted edits (poles by
  unit, rail signal blocks, `FK_RCON_TIMEOUT`) are on main.
- Two stashes: build-cost figures for `agent\docs\STRATEGY.md` (it applies to main as it
  stands), and lane search work of 12-07 from `claude/router50-finish`, untested.

## Figures worth keeping

- **Typed geometry values:** binding, placing and reading an entity record is about 4.5
  microseconds against 0.4 for plain tuples, and 129 bytes held; a 6,000-entity layout is
  about 30 ms a pass. Inner loops can use a `Transform` on plain tuples.
- **An inserter onto a belt:** a hand of n takes (n - 2) item spacings of the belt longer a
  swing; 124 of 125 measured figures are within 5% (`tools\measure_onto_belt.py`,
  `out\onto-belt-oracle.json`).
- **`tools\cell_scan.py`:** 92 files on `tools\cells_converted.txt`, no line listed, 173
  marked.
