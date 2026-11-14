# 68-paste: a paste that behaves like the player's

Branch `claude/68-paste-engine-7223bc`, cut from main 2e45435 (3.4.3), 2026-11-12. The plan is
`..\assessment-20261112\PLAN-PASTE.md`, steps P0-P4 (section 5), designed in sections 2, 3 and 6.

## P0: measurements

Laptop server, Factorio **2.1.24** (build 87808, Steam, the laptop's own install), scenario
`fk-play`, surface and force `lab`. The probe is `tools/paste_probe.py` (`python
tools/paste_probe.py`, `... more`, `... cursor`); the raw answers are in
`out\laptop-server\paste68-*\probe-*.json`. "Foreign" below is an entity made by
`create_entity`: no `own` record holds it. Directions: north 0, east 4, south 8, west 12.

### 1. Superforced `build_blueprint` (today's `lua_paste`)

| Case | What the paste does |
|---|---|
| splitter over two belts | a splitter **ghost**, both belts marked for deconstruction |
| underground (input) over a belt | an underground ghost, the belt marked for deconstruction |
| asm-2 over a foreign asm-1 | **an upgrade order** (`to_be_upgraded`, target asm-2): nothing placed, the 20 plates stay. The game sends the upgrade whoever placed the T1 |
| fast belt over a belt | an upgrade order |
| identical belt | nothing (0 placed) |
| belt a quarter turn off | a new ghost facing east, the old belt marked |
| belt, inserter, splitter a **half** turn off | **turned in place** (same unit number, 0 placed) |
| underground, the other end (output over input) | a new ghost, the old one marked |
| drill with a new circuit condition | **nothing written** (no control behaviour at all after) |
| inserter with a new circuit condition | written in place |
| asm-2 with a new recipe | written in place; **the 20 plates it held are gone** (not on the ground, not anywhere) |
| a ghost of asm-2 with another recipe | **written in place on the ghost** (same unit number): no need to take the ghost out |
| asm-2 with 2 speed modules, pasted with 2 productivity | an item-request proxy: `insert_plan` productivity:2, **`removal_plan` speed:2** |

### 2. `create_entity{fast_replace=true}`

| Case | Result |
|---|---|
| asm-1 -> asm-2 (recipe, 23 items, a red wire to a pole, a circuit condition) | asm-2, recipe, all 23 items, the wire and the condition kept (`spill=false`); a new unit number |
| belt -> splitter over two belts | one splitter, both belts gone; with `spill=false` the plate on the belt is **deleted**, with `spill=true` it **stays on the splitter** (0 on the ground) |
| belt -> splitter over one belt (the other tile empty) | works the same |
| belt -> underground | works; `spill=false` deletes the plate |
| inserter -> fast inserter | the condition kept |
| belt -> fast belt | its item kept with `spill=false` |
| wooden -> iron chest | 30 items kept |
| belt -> fast belt facing another way | works, takes the new direction |
| asm-1 the paste marked for upgrade -> its target | asm-2, 20 items and recipe kept, the mark gone |
| a splitter ghost the paste laid over belts: destroy it, `create_entity{fast_replace}` its name there | one splitter, both belts gone |

So on a free surface an upgrade and a replace never need a destroy: `fast_replace` with
`spill=false` for the same box (contents kept) and `spill=true` for another box (the belt's
items land on the new carrier).

### 3. Control behaviour writes

`get_or_create_control_behavior()` works on all three by script: electric mining drill (type
16), pumpjack (16), offshore pump (2). `circuit_enable_disable`, `circuit_condition` and
`circuit_read_resources` (the drills) are written and read back. No wire is needed to set them.
So the paste's one gap (it writes nothing on `PASTE_SKIPS`) is closed by a Lua writer, never a
re-lay.

### 4. `direction` and `rotate()`

| Entity | `direction = east` | `rotate()` after it |
|---|---|---|
| belt (with a plate) | 0 -> 4, same unit, plate kept | 4 -> 8 |
| inserter | 0 -> 4 | 4 -> 8 |
| splitter | **no change** (a quarter turn can't stand) | 0 -> 8; `direction = south` also works (0 -> 8) |
| underground input | no change | 0 -> 8 **and input -> output** |

An underground's direction write or rotate turns the pair's flow: input facing north becomes
output facing south (and back). So `rotate` reaches only the same flow reversed; **the other end
of the same flow (output facing north over input facing north) is not reachable by turning**: it
is a replace.

### 5. A module change

The proxy's `removal_plan` names what comes out (speed:2), its `insert_plan` what goes in.
`lua_fulfil` reads only `insert_plan` and `set_stack`s the named slots, so it overwrites the old
modules slot by slot (the same count here: 2 out, 2 in). A plan with fewer modules than stand
leaves the extra old ones in (code read; the removal plan is now read, P2).

### 6. The lab after a superforced paste

The free path's follow-ups over all the cases above: `revive 1 4` (the ghost with a new recipe
revived; 4 failed), `unmark 0`, `fulfil 1 2 0`. Then:

- **The 4 ghosts that failed to revive are gone, and their decon marks with them**: the splitter
  over belts, the underground over a belt, the quarter-turned belt, the other underground end.
  Measured alone: `revive()` on a blocked ghost returns nil and leaves ghost and marks; then
  `cancel_deconstruction` on one belt **removes the splitter ghost** (the game drops a superforced
  ghost whose obstacle is no longer leaving). And `cancel_deconstruction` returns nil, so
  `lua_unmark`'s count is always 0: the `unmarked` note never shows. Today's lab silently keeps
  the old belts where the design has a splitter; the diff calls it `other-entity`.
- **asm-1 under an asm-2 design stays asm-1, marked for upgrade** (and so does the belt under a
  fast belt): nothing carries the order out, and no line says so.
- The half-turned belt, inserter and splitter stand as designed (the paste turned them).

### 7. The player's own paste (`LuaPlayer.build_from_cursor`)

**Not driveable by the toolkit; not measured in game.**

- It needs a `LuaPlayer` with a cursor: a **connected** client. A headless server (the live game,
  every laptop server) has a player only while someone is joined. `cursor_stack` is nil for a
  spectator (the API docs, 2.1.24), so the `/lab` controller can't paste; it builds "on the surface
  the player is on" (no surface parameter), so the player is moved first; every entity it builds
  gets that player as `last_user`, which `sense` reads as a hand edit (the 2.0 rule: the toolkit's
  own carry none).
- A second game client on the laptop can't be started by a script: the Steam build relaunches
  itself through Steam (`client.log`: "Steam requires game restart, restarting...") and Steam
  brings Rory's running client forward instead. A headless client doesn't exist. Measuring it
  means Rory's own client joining a laptop server, or a `steam_appid.txt` in the Steam install
  folder; neither is done.
- What the API says it adds over `build_blueprint`: the player's undo queue, `on_pre_build` /
  `on_built_entity`, and cursor bookkeeping. `LuaRecord/LuaItemStack.build_blueprint` itself takes
  `by_player` (fires `on_built_entity`, and `on_blueprint_settings_pasted` for standing entities it
  updates) and `raise_built`. Nothing in the docs says the cursor paste does a fast-replace a
  blueprint doesn't; the player's blueprint paste in the game lays a splitter ghost and orders the
  belts out (PLAN-PASTE section 2), which is what case 1 measured for `build_blueprint`.

So the play executor stays `build_blueprint`, and it already does what the player's blueprint
paste does in every case measured: an upgrade order over a foreign T1, nothing for an identical
entity, settings written in place (but not on drills, pumpjacks and offshore pumps), half turns in
place, a ghost plus decon for another size. The toolkit's own rules sit on top: the classifier
(`fkcore.paste`), the `PASTE_SKIPS` writer, rotate where the paste won't, and the free executor.

### Consequences for P1-P4

- `settings` on a drill, pumpjack or offshore pump: written by Lua, nothing ordered out.
- A ghost with old settings: the paste writes them on the ghost; no decon (today's re-lay goes).
- `rotate`: belts and inserters by `direction`, a splitter's and an underground's half turn by
  `direction` (an underground's flips its end with it); a quarter-turned belt or inserter by
  `direction` (the paste would lay a ghost). The other underground end of the same flow is a
  `replace`.
- `upgrade` over a foreign T1: the game's paste orders it anyway; the toolkit holds it (P4) as a
  `foreign` line until `fk own` or `fk adopt`.
- The lab: `upgrade` and `replace` by `create_entity{fast_replace}` before the revive; an upgrade
  mark left with nothing to carry it out is `stuck`, and a ghost that would vanish at the unmark is
  reported, not silent.
- A recipe change deletes what the machine held (the paste and `set_recipe` both; `set_recipe`
  hands the items back to the script, which drops them). Rory, 11-12: whatever the game does on a
  remote recipe change happens; it is not a scripted move. Recorded, not changed.

## P1-P4: what was built (3.5)

- **P1, the classifier** (`fkcore/paste.py`): `classify(diff, design, cat, own, free,
  over_foreign)` gives every design row one `Move` (`same new settings rotate upgrade replace
  clear refuse stuck`) from the diff before the paste: the sense verdicts, the snapshot's
  directions, underground ends and upgrade marks (`link.lua_snapshot` reads `up` now), the settings
  drifts and the own record's re-settled rows. `swap(old, new)` reads the game's fast-replace
  groups and boxes (`data/replace-groups.json`). The play `apply` runs on it: `refuse` rows leave
  the paste with a `foreign` line, `settings` on a drill, pumpjack or offshore pump are set by
  `lua_settings` after the paste, `rotate` by `lua_rotate`, `upgrade` by today's `lua_upgrade`.
- **P2, the lab executor**: `lua_fast_replace` (spill=false for `upgrade`, true for `replace`;
  a refusal falls back to destroy and lay new, said), `clear` destroyed, `stuck` and the
  unrevived ghosts named.
- **P3, `fk paste`** on the engine: `placements.paste_surface` + `apply.paste_at`; rows under
  `paste/<id>` in the own record.
- **P4**: `own.take` (`fk own AREA`), `adopt.machine_proposals` / `retier` / `write_retiers`
  (`fk adopt AREA --write` for machines), `fk build --over-foreign --hold`, `apply.release_held`
  in `fk wait built`. Carriers into nets stay `fk adopt X,Y --into` (P5).

### The engine on a laptop server (`python tools/paste_probe.py engine`, 2.1.24)

| Case | Result |
|---|---|
| A1 lab: a block (asm-1, iron chest) pasted | `paste: 2 new`, 2 placed, 2 revived |
| A2 the same again | `paste: 2 same`, 0 placed, 0 written |
| A3 the asm-1 holding 10 iron plates, the file now asm-2 | `paste: 1 same, 1 upgrade`, 0 placed; an assembling-machine-2 stands with the 10 plates and the recipe |
| B1, B2 robot rules: pasted, then again | 2 placed, then `paste: 2 same`, 0 placed, 0 written |
| C1 robot rules: a T2 over a foreign T1 (`create_entity`) | `paste: 1 new, 1 held (foreign)`: one `foreign` line naming `fk adopt 40,0,43,3 --write` and `fk own 40,0,43,3`; the T1 untouched |
| C2 after `own.take` of the area | `paste: 1 same, 1 upgrade`: the T1 marked for upgrade to asm-2 |
| C3 again, before robots come | `paste: 2 same`, nothing ordered out |

The probe found two bugs the unit tests had not: after `fk own`, `fk paste` still held the T1
(its sub-record held only its own `paste/<id>` rows: the owned rows on its tiles now join it),
and a paste again during the upgrade ordered the T1 out and laid a ghost (an upgrade in flight to
the row is now `same`, and what a kept row stands on is never dropped). Both have tests
(`FoundOnTheLaptopServerTest`).

### Not done

- The `fk adopt AREA` area form for carriers (as their nets' held routes) and for foreign things
  off the design's tiles: P5/P7 (B1, B4). Today's lines for those stay (`--into`, a Literal patch).
- `fk build --hold` is tested offline (`hold_carriers`, `release_held`), not yet on a server with
  robots.
- A module change's `removal_plan` is read (P0 5) but the lab's `lua_fulfil` still fills only the
  insert plan.
