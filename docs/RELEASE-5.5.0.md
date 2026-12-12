# 5.5.0: cells, one judge, sim plans that start at once, Factorio 2.1 (2026-12-12)

115 commits on `main` since 5.2.1. `SPEC.md` is the one spec; this release is the toolkit on it.

## Not readable across this release

A run folder on 5.5.0 reads no layout, own record, placements, terrain, surface or frames file
written by 5.2.1 (`.fkp` text is `fkp 2`). A sim plan written for 5.2.1's play spine is refused
with the line to write in its place. A run starts from a new folder.

## What changed

**Geometry on cells (SPEC part 2).**
- An entity is an origin cell and a direction in its layout's node. Positions are whole cells
  everywhere they are written or printed, and an area is its first and last cells.
- Placement is on `fkcore\transform.py`. The router side holds game centres behind
  `fkcore\centres.py`.

**One judge, and commands as functions.**
- `fkcore\flow.py` is gone (`fkb.py`, `script.py`, `routestep.py`, `togame.py`, `commands.py`,
  `design.py`).
- `fk build` resumes from saved steps, ends with a verdict line, reads no game and pastes
  nothing. `fk apply` is the diff, then the paste of what is stale.
- Removed: `fk step`, `fk compile` (`fk build --with 'route --compile MODULE'` stores a
  module's insides), `--from`, `--to`, and the run wrapper's `fk place` and `fk report KIND`.

**No silent defaults.** `hands` needs `--allow`; `any` with no stock read needs an `unread`
line or a named kind; `route --ug any` follows the build's `tier --allow` list or stops; a
burner with more than one fuel needs `fuel=`. `docs\RELEASE-NOTE-no-silent-defaults.md` says
what to write for each.

**Sim plans (SPEC section 15).**
- Every statement of a plan starts when the play does, as a trigger.
- `[ ... ]` runs its items one after another, each starting once the one before has acted.
  `( ... )` runs its items together and is done when all are. Blocks nest; a comma at the end
  of a word is a newline.
- `end TIME` is optional: with none the play ends once every statement is done.
- One time driver looks at the game every 10 game seconds while something waits on a condition,
  and at each `at` time. A checkpoint's key covers what had started by its tick.
- Refused, each with the line to write: `run N`, a `when` or `at` that nothing waits on, and
  `when ... by T`.

**Pictures (SPEC section 14).** `fk picture LAYOUT`, drawn in the viewer (`fkview\`);
`docs\PICTURES.md` is its note.

**The oracle's Lua mode (SPEC O6, O7).** `fkcore\oraclelua.py`, `tools\corpus.py lua`. A corpus
entry is admitted against the design's own figure (`lua.json`): 32 of 32.

**Terrain.** `cliffs block | ignore` in the surface file. With `ignore`, cliff tiles are open
to routes, rows and poles, and `on-water-or-cliff` lists each cliff a design crosses, to blast.

**Factorio 2.1.**
- The template plant's offshore pump stands at -27,-37, where 2.1's shore takes one
  (`kickoff\commons\pump-21.lua` is gone).
- The Sea Block pack is read from 2.1.27: Sea Block 0.7.0, Bob's 3.0.x, Angel's 2.1.x, from
  the sources' `dev2.1` branches (`C:\fk-mods\sb-mods-21`). A product's chance is read as 2.1
  gives it, and a fuel's category from `fuel_categories`.

**Rates and lanes.** The lane trace starts items at the design's rated in-ports; an inserter's
rate onto a belt follows the belt's speed, measured; hands and tier size a two-lane consumer by
its figure across both lanes.

**Kickoffs.**
- `kickoff\new_plan_run.py` makes a planned run: one player in the speedrun planner from a kit
  start, brief `agent\prompts\plan-v1.md`, overlay `kickoff\template-plan`.
- The rehearsals (`tools\rehearse_v1.py`, `rehearse_commons.py`, `rehearse_plan.py`) and
  `kickoff\commons\setup-commons.sh` paste with `fk apply` after a build.
- The gateway's overlap refusal gives the other plot in cells.

**Removed.** `sim._lua_clear_marked`, `sim._lua_fill`, `explore.levels_of`, `chat.CURSOR`, the
prompts `opus-v1`, `opus-v3` and `seablock-v1`, `kickoff\seablock-server\`.

## Checked

- **Full suite (12-12, `12dce18f`):** 3643 tests; the five modules below fail.
- **Corpus:** 32 of 32 stored layouts judged complete and admitted against Lua figures.
- **Live, on a headless 2.1.27:** a base-game start (kit 16 of 16, the plant 35 of 35 with
  steam and both turbines running, a gears plot 35 of 35, first gears after 65 s); a shared
  save with two agents through the gateway; a planned run's kickoff and first plan; a sim
  plan's blocks; the Sea Block kit (16 of 16) and its adjustable inserters.

## Known faults

- **Carry inserters on by default (since 5.2.1)** are behind four failing tests:
  `test_fluid_route` (a failed net routes the whole build again with carry off, fluid nets
  included), `test_width2` (a wide net whose hop leaves a lane unfilled falls back to one
  lane), `test_route_orders` (early-mall's spread across net orders is 10.8%), and a net
  routed through its seed (`test_design`, `test_circuit_poles_order`:
  `no way out of the seed`).
- `test_design` also fails on a lane mix in the routing library pieces.
- `hourglass-32to16` and `hourglass-32to32` do not route fresh: they ask 64/s of one trunk.
- Sea Block on 2.1 comes from development branches of its mods.
- The sim's explorer, the spider and research have no live rehearsal.
- 43 of 133 spec promises have no test (geometry 20, pictures 9, lanes 4).
