# State

`SPEC.md` is the one spec. The plan that carried the toolkit onto it is finished and stands in
`shelf\WORK-PLAN.md`. What each release changed is in `docs\RELEASE-*.md`; earlier states of
this file are in `git log -p STATE.md`.

## Where main stands

- **The last release is 5.2.1** (tag `v5.2.1`, `d3bdb45`). `main` is past it and has no
  version or tag of its own. Nothing is pushed.
- **Not readable across the tag:** a run folder made from `main` reads no layout, own record,
  placements, terrain, surface or frames file written by 5.2.1 (`.fkp` text is `fkp 2`).
- **On main since the tag:**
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

## Tests

- **Full run (12-12, `a0ec005c`):** 295 modules, 5 fail, each failing at `v5.2.1` too.
  - Router faults, from carry inserters being on by default:
    - `test_fluid_route`: the whole build is routed again with carry off when any net fails,
      fluid nets included;
    - `test_width2`: a wide net whose carry hop leaves a lane unfilled falls back to one lane;
    - `test_route_orders`: early-mall's spread across net orders is 10.8% (bars 2% and 6%);
      the mechanism is not traced.
  - `test_design`: routing library pieces (a lane mix), and a net through its seed (Open).
    `test_circuit_poles_order`: the failed seed's `routed again` line lacks its tail.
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

- **Geometry, none decided:** whether a `.fk` placement hint names a corner or an origin
  (`hints["at"]` is a corner inside the elaborator); what a stack turns about; rails (piece
  origin, joints); a turned, non-square root plot's origin; the native placer kernels and
  `territories.json` `"at"` hold corners and half-open boxes. The cover, one design's routes
  and three designs' hulls differ under a turn.
- **The cover under a turn:** the pole and roboport placers break ties between equal spots
  north, then west, in the layout's coordinates, so a turned design gets a valid cover that
  is not the same cover turned. A design that stays put gets the same cover every build.
  `claude/iso-s5` (deleted 12-12, tip `e88134d2`, its own commit `17929d10`) broke the ties in
  the unit's frame through a context variable, on `frames.py` before cells.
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
  ends `no way out of the seed at 9,31 to its consumers`; it failed the same way at `v5.2.1`.
- **Docs:** `agent\docs`, `kickoff\` and `docs\AGENT-KIT.md` name no removed command and no
  `hands` line without `--allow`. The notes and release notes under `docs\` are as written at
  their time.

## Branches

Not on main, each with work of its own (`python tools\branches.py` lists them):

- `claude/m2m-32to16` (11-25, on 4.0.34): m2m's hub searched with `route._TAPS` masked; main
  has no `_TAPS`.
- `claude/lane-routing-03f94f` (10-25): the negotiated router's prototypes, from before the
  lane search.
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
