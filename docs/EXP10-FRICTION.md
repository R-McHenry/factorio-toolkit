# exp10: toolkit friction seen live, and what was done

The exp10 run (`C:\fk-exp\exp10`, toolkit 4.3.0 = `cf7bdb6`, 2026-12-05/06) was watched from a
companion session. Its fixes are on branch `exp10`, and each one was dropped into the run's
`.toolkit\` as it passed its tests. Evidence lines are the play session's transcript (line numbers
in its jsonl) and `plan\run.log`.

## Fixed

| friction | evidence | fix | commit |
|---|---|---|---|
| Plays idle ~90% of wall time: each RCON call ran `tasklist`, ~1 s on a loaded laptop | 53-85 ticks/s against ~1,000; the run's own patch reached ~770 | `sim._alive`: OpenProcess + GetExitCodeProcess (259 = alive), tasklist as fallback | df1753d |
| An empty `.fkp` was refused (`no entities in it`); 4.0.22 took the placement up, and v16's `*-off.fkp` steps rely on that | v16 script stopped at 1:25:50 | an empty layout under a standing placement's name orders its rows out; with no such placement it is still refused | df1753d |
| `fk sim stop` then `play` right away: `WinError 183` on `sim\write\mods` | tx 281, 286, 534, 642 (four times) | mods dir retried for up to 10 s while the dying server holds it; `exist_ok` | df1753d |
| `research A --first` with a full queue did nothing: the new names were refused before the reorder ran | run.log 1:55:10 `at the front of the queue now: battery, robotics, construction-robotics not queued: construction-robotics (the game refused it: the queue is full)`; hand-written `gunfirst.lua`, `milfirst2/3.lua`, `lmfirst.lua` | the front goes down whole; the old tail that no longer fits (7) is printed as `off the end of the queue` | df1753d |
| `fk walk` stopped on any entity without a fluidbox key | tx 2580 `walk read failed: ... LuaEntity doesn't contain key fluidbox` | `e.fluidbox` read under pcall (laptop server: old Lua fails on a wall/turret/mine area, new reads 7 rows) | df1753d |
| `fk request` on a maker that was still a ghost failed (`nothing of the force stands at ... named assembling-machine-1`), so bills were gated on `built:X>=100%` | tx 1507 (2:21:10), tx 1516, 2942 (`scq2`), `asmkq` | with only a ghost there, the request goes on the ghost's insert plan (as a blueprint's item request); robots bring it once built. Crafter input: one stack at the item's ingredient slot (a wrong slot is dropped silently by the game) | 9929493 |
| About 25 read-only Lua probes in `plan\*.lua` for an area or the base: machines with recipe, state and contents (`area.lua`, `ac.lua`, `plastic.lua`, `blue.lua`, `cudrills.lua`), belts and hands (`belts.lua`, `tiles2.lua`), ghosts (`cellghosts.lua`, `ghostsat.lua`), requesters (`req.lua`), storage chests (`storage.lua`), poles (`chk2/7.lua`, `poles.lua`). `fk look` judges against the design, and `fk walk` follows one machine | the files themselves; tx 2937 runs three of them in a row | `fk inspect [AREA\|X,Y] [--name] [--type] [--count] [--ghosts]`: one line per entity, a census, or ghosts against stock. Run's live planner: 4,697 entities, whole-surface `--ghosts` in about 2 s | c660349 |
| `fk sim game walk` / `inspect` waited while a play ran, so the run stopped its play to look | tx 2937 (stop, then `area.lua`); first live `inspect` refused | both added to `GAME_READS` | 29c5f8b |
| Factorio 2.1.26 has no `LuaEntity.fluidbox`, so fluids in `walk`, `inspect` and the vision's fluid layer (`FLUID_OPEN`/`FLUID_DRY`) read nothing. The run hand-wrote `fb.lua` / `fb2.lua` for a chemical plant's pipe connections and hit `LuaEntity doesn't contain key fluidbox` | monitor, `plan\fb.lua`; laptop server reports base 2.1.26 | 2.1's `get_fluid_contents` / `fluids_count` / `get_fluid_box_pipe_connections` when present, 2.0's `fluidbox` otherwise; `inspect` prints `unconnected boxN input to X,Y` (pipes left out). `fk snapshot` already had the 2.1 fallback | ad1bb03 |
| Hand-written searches for space: a hand+chest spot beside a machine (`sulf.lua`) or a coal belt (`coalbelt.lua`), a free WxH inside roboport reach near a pole (`freespot2.lua`, `freecol.lua`, `pumpspot.lua`) | the files; `sulf.lua` arrived during the watch | `inspect --taps`, `--carrying ITEM`, `--room WxH`. Live: `--taps` on the sulfur plant at 151.5,37.5 gave four spots | c0ee33a |
| `rgtech.lua`: open technologies taking only red and green packs, and their effects | the file | `fk research --packs red,green`: the filter, and each line names its unlocks; stays a read during a play | 1e5379e |
| `inspect --type oil-refinery,chemical-plant,storage-tank` gave 0 entities (both are `assembling-machine`s); `--name` gave 13 | tx 3345 / 3350 | each word of `--name` and `--type` matches a name or a type | 7d49a5e |

The run's `docs\TOOLKIT-REF.md` got a line for each of these (its own reference, not the plan).


`makers.lua` counted machines by recipe with every state on one line, and `furn.lua` read each
furnace's fuel, which inspect left out (16 furnaces at 76,108 said no_fuel and nothing else). Now
`inspect --count` folds to one line per name and recipe, giving how many, where (around X,Y) and
each state's count. Every burner's line gets `fuel coal=5` or `fuel none`. furn.lua had also failed
on its own (`defines.inventory.fuel` is nil on 2.1).


`beltload.lua` (and before it `drawmap.py` over `dumpmap.lua`) drew character maps by hand, so
I checked `fk look`, the toolkit's map. On the planner its layers (recipes, power, robots, pipes)
came back empty over standing machines ("recipes: no crafting machine here" over 9 assemblers).
The cause: a play read skips uncharted chunks, and the planner charts none
(`is_chunk_charted` false at 0,0, 1,1 and 3,3). Now `fk sim` sets `FK_PLANNER=1` and a look
there reads every chunk; the same look shows red/green/circuit makers and their states.


The player waited on its replays by hand: 24 shell loops of the form `until fk sim game status |
grep -qE "at tick (39[6-9][0-9]{3}|4[0-9]{5})"; do sleep 20; done`. 42 commands grepped
`plan/run.log` after `L=$(grep -n "^== run.sim" plan/run.log | tail -1 | cut -d: -f1)` for the
`game capital:` lines of the current play. Of 261 shell calls since the opening redesign, these
two patterns were the most common after `fk game`. `fk sim read` already followed a play from its
last read, but could not stop at a game time. Now `fk sim read --until 1h40m` holds until the play
gets there or ends, `--grep RE` keeps only the matching lines, and `--stop` ends the play once
it is there.


`fk look` on the planner judged the run's own pastes (`paste c30y.fkp @-1000,-1000 as core` and
the rest) as nobody's. Over 100,100,130,115 it listed 160 `marked` verdicts and about 180
`no last_user` changes, roughly 350 lines above the map. There were three causes:
1. The planner's paste records live in `sim\out\own` and `sim\out\placements`, and a game command
   `fk sim` runs read `game\out\...`. `fk sim` now passes `FK_RECORDS` (its folder), and
   `own.path`, `placements.path`/`find`/`resolve` and `fk placements` use it.
2. With the records found, sense still called a paste's own rows "dropped from the design: the next
   apply removes it", since the run's pastes aren't in `game\*.fkp`. A row whose key is
   `<surface>:paste/<id>/` for a registered placement is now `ok`: "as placement ID pasted it".
   `fk build` used to order such rows out, and on a free surface destroy them. Now it keeps them
   standing and in the record. A re-paste of the same placement still clears what it drops: its
   callers pass the other placements only.
3. Underground pairs came from `LuaEntity.neighbours`, which 2.1 renamed to
   `underground_belt_neighbour`. The look then walked for partners inside its area only, and every
   underground whose partner stood past the edge read UNPAIRED.

After the fix, the same look is 26 lines (`ok 174/174`, no UNPAIRED), `--area mall` gives
`ok 102/102`, and the burn area gives `ok 33/33`.


The player drew the terrain around its base by hand four times: `drawmap.py`, and inline Python
over `game/map.terrain.json` with `i`/`c`/`k`/`s` per ore, last for the bus layout. `look
--layers terrain` drew water, cliffs and ore as three panels of `~`, all ores alike. It is now
one panel with a letter for each resource. On the run's ground (-20,0,210,200, zoom 4) it shows
`k coal 27, c copper-ore 35, i iron-ore 72, s stone 24` cells. `look --image` also kept its
`--fp` footprints only by accident before (the View was rebuilt without them); it now keeps
them and the terrain.


`lanes.lua` read the lab's belt lanes by hand. `inspect --surface lab` read 0 entities: it filtered
on the game's force (`player`), and the lab's 261 entities are force `lab`. inspect now takes the
named surface's force, as `_surface_force` gives it to other commands. `inspect --surface lab
--carrying automation-science-pack,logistic-science-pack` lists the lab's 50 belts and loaders
with each lane's packs.


The player cut time series out of the planner's minute lines by hand 32 times, with commands like
`tail -n +$L plan/run.log | grep -oE "^[0-9h]+m|red=[0-9]+|green=[0-9]+|research=[a-z0-9-]+" |
paste -sd' ' | sed ...`. The fields it pulled most were `research` (26), `ghosts` (22), `lbots`,
`techs`, `red`, `green` and `cbots`. `fk sim read --table FIELDS [--every 5m]` now prints them as
one table, with `--grep` lines (such as the capital reads) printed before it. The parser reads all
11,725 minute lines of the run's log.


**The labs' jam: a paired belt with makers on it.** The player's first bus science cell
(`dbus/sci.fk`, a3d23f9) jammed: red and green science both landed on lane 2 of the pack belt,
lane 1 stayed empty, and the labs waited for red behind green. All 11 makers stood in one row on
one side of the belt, and the cell declared `lanes red | grn`; the router said "a straight belt of
both lanes … (paired at its port)". `report_checks` did print `LANE-MIX … automation-science-pack
reaches its right lane (46 carrier lanes)`, but the player's builds grep only the summary line
("(4 check lines)"). The player found the jam in the game with `inspect --carrying`, and fixed it
by putting red and green on opposite sides.

The cause was in the router. A pair whose belt comes in paired at a port took the stack cells'
shortcut from release 2.0.49: `_prejoined` merged both halves' makers into one list (dropping which
lane each fills), and `_straight` laid one belt and handed each machine on where it stood, with no
lane trace. Rory's intent there was a straight belt of a pass-through in a tightly packed cell. The
full pair router (`pairs.route`, the lane search) traces lanes and would have laid it right, but it
could not start from a paired port ("no driver"). So it never saw a pair whose items come in
through a port, and the shortcut also caught pairs with makers inside.

Now (exp10, Rory: the router should route a cell with an input port, an output port and any
number of machines that take from or put onto either net):
- **The straight belt is traced** (`pairs._lanes_hold`, the router's lane judge) and laid only
  when every lane holds its own net's items.
- **Otherwise the lane search routes the pair from its paired port.** The left net's tree starts
  there holding both lanes (`pairs.paired_starts`, `lane_job`). The right net's makers attach to it
  where the lanes come out right, by a stub side-loading onto the near lane, a long-handed reach
  across, or a drop. A right net with nothing of its own inside is carried (`LaneJob.carried`).
- **A straight line that only other nets' carriers block** is still failed, so the group retry
  lifts them and lays it first, as before. Bare ground plus a lane trace decide which case it is.
- **Two bugs found on the way.**
  - `lanesearch._tree_entries` cached each trial by tile and lane but not by the feed's side, so a
    tree holding another net's lane found no entry from its good side.
  - `pairs.merge` left a half made there (a sealed cell's pass-through) without its net's items,
    so the lane judge traced "no items".

Measured:
- **The old cell (a3d23f9):** the pack belt goes by the lane search ("sci/0/red on the left lane,
  sci/0/grn on the right", 24 trunk belts and 10 underground ends) and the bus stays a straight
  belt. LANE-MIX 2 → 0, with 22 of 24 nets connected (the 2 left, `bfe`/`bcu`, failed the same way
  before).
- **A test cell with makers of both items on both sides:** 4 of 4 nets. A one-tile stub
  side-loads from the north, and a long-handed inserter reaches across onto the other side's stub.
- **The player's current `dbus` and `v16src/game` as they stand:** 22/22 and 1026/1026 connected.
- `tests/test_paired_drivers.py` fails both cases on the base commit.
- **Where no layout keeps the lanes** (2.1.31's PU-bay cell, `test_port_pairs`: 3 rows, the gear
  maker's only hand drops onto the iron lane), the straight belt is still laid as before. The route
  line says `LANES MIXED: …` and report_checks' LANE-MIX says it too, rather than failing a design
  that built before.
- **The trial-cache fix also found a cheaper layout** for an ordinary pair: `library-lines`' ore and
  fuel trunk is 16 belts, not 17 (EXAMPLES.md quotes 219 entities now).
- **Tests.** Against the base commit, 24 router, pair, lane, stack and port modules plus
  `test_examples_docs` fail the same tests on both (`ports`, `routed`, `m2m`, `lane_trace` and
  `port_unpinned` were already failing). The full suite was not rerun.


**The player's five open issues from the bus work** (its `docs/TOOLKIT-ISSUES.md`, re-tested on
0051db9):
1. **"sci/0/fe: cannot reach r4, r5", though r4 and r5 take only copper.** With a paired port, the
   left net's tree *is* the bus belt (both lanes), and copper reaches r4 and r5 only on it, so it
   must reach them. In `dbus2/sci.fk` it can't: r4 stands boxed in with one-tile gaps the gear and
   pack belts also need, and r5 sits far from the bus (the player's own reading of r4). The fix is
   to the message: the failure now names `sci/0/fe|sci/0/cu (the belt from its paired port, both
   lanes, which every taker of either net takes from)`.
2. **The lab stand-in sourced `pk_in`.** That is a stacked cell's in-port its own makers drive
   (`net red: pk_in, r1… -> pk_out`), and the infinity chest filled the pack belt. `standin.feeds`
   now leaves such a port unfed ("a pass-through the module drives itself … as a line's last
   cell"), while `bus_in` (takers only) is still fed and `pk_out` still sinks.
3. **Stale route records outside the frame after a move.** Not reproduced (a moved and turned
   test cell's routes were judged stale and routed again). A guard in `_standing` that took up
   committed carriers outside `new.size` was tried and taken out: the size during routing is the
   placed frame, which routes legitimately run past (red-chain's `cu_`/`fe_` at y 71-72 of 87x71,
   patched for nothing). Open, and it needs the layout that did it.
4. **A patched net whose new end would SPILL stays FAILED.** This is the standing-route hold
   (2.0.74), as designed: the message names `fk build --reroute NET` to lay it again whole.
5. **No active provider.** `Chest<provider, chest=active-provider-chest>` already works (routed,
   the entity laid); LANGUAGE.md now says `chest=` picks the entity for any role.
6. **`bfe|bcu` failed in one build and connected in another** ("left lane gets nothing of bfe").
   The rejected layout had two entities on one tile, a drop inserter and a belt (`~bfe|bcu/ri0`,
   `~bfe|bcu/z0` at 2.5,45.5). A maker's leg starts from its own hand, whose tile isn't in the tree
   until the leg is attached, and `_tiles_apart` didn't count it, so the leg could lay a belt on
   its own inserter. It now does (`sp.start_q`). If the native kernel's leg crosses the hand, the
   Python leg runs instead. Measured: the old cell 22 → 24 of 24 connected. The player's current
   `dbus` built fresh 18 → 22 of 22 (the base code also left 4 unrouted from fresh).

## Seen, not changed

- **One brick short** (tx 2810: 99 walls from a 500-brick bill): 99 x 5 = 495 used plus 4 left
  in the maker is 499. The last one is most likely in the hand. That's the game, not the toolkit.
- **Docs the run started from:** the run's own `docs\` (from the starter) had the reference but
  not the playbook (`agent\docs\START.md`, `STRATEGY.md`, `BUILDING.md`) or `fk capital`, and
  the user had to point the player to them over many turns (tx 1850-2200). That's run setup and
  belongs to the main process, so nothing was changed here.
- **`rgfill.lua`** (red/green research to the front while labs wait on blue) is the run's own
  research policy; `research --first` does its reorder. `fkcore.research_keep` is about infinite
  technologies draining the queue, a different job.
- **`pugate.lua`** sets two standing makers' recipe to none until rocket-silo research starts
  (352 idle processing units at 4:00). It's a production call, done with a setting a player can
  change. One case so far; a `set recipe` command waits for a second.
- **`dumpmap.lua`** (the opening redesign) dumps every entity's bounding box over 520×520 tiles
  (2,777 entities) to find free ground near the starting ore. `inspect --room WxH` does that
  search, so the player got a tip rather than a new command.
- **`fk look` on a run without designs** lists every entity twice: a `marked` verdict (160 for
  a 30x15 area) and a `no last_user (plots, keep)` change (about 180), about 350 lines above the
  map. Folding them would change the core look report; the player reads the base through
  `inspect` now. No belt-cargo layer either (what `beltload.lua` drew).
- **`rend.py`, `drawmap.py`, `cuts10.py`** (the player's own Python): a character render of a
  `.fkp` at its offset, a terrain map from `map.terrain.json`, and its cut script over the v16
  source. `fk look --design` draws the design, but not a stray `.fkp`. Not changed: they work,
  and the player owns the cut workflow.
- **`look`'s design render on a run without designs** stays blank (`239 tiles differ`): the
  pastes are judged by the registry, but not drawn as the design side.
- **The run's `./fk`** is `python -m fkcore "$@"`. The `bin\fk` that `TOOLKIT-REF.md` describes
  (the game folder implied, `fk look AREA`) is not in this run, so the doc's short forms fail:
  `fk look 0,0,200,200 --design` gives `unrecognized arguments: --design`. Run setup, not the
  toolkit: the player uses the long forms (`fk sim game game look --source world --area ...`).
## Tests

Every `tests\test_*.py` run as its own process (12-06, at 9241ac5 + the inspect filter fix):
198 files pass and 14 fail. 13 of those fail the same way on `cf7bdb6`: `test_cut_wires`,
`test_drill_cells`, `test_lane_trace`, `test_learn` (4), `test_link` (an env message), `test_m2m`,
`test_nauvis_terrain` (2), `test_plan`, `test_port_unpinned`, `test_ports` (11 design baselines),
`test_route_cost`, `test_routed` (3), `test_turned`. The 14th, `test_fluid_standing`, failed once
under load and passed three times in a row after; it's routing only, which this branch doesn't
touch. The whole suite in one process stalled in `test_own.RelayTest` (it passes alone in 0.03 s),
so run the files one by one.
