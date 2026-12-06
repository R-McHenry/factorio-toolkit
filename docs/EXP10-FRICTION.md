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

## Seen, not changed (yet)

- **Read-only Lua probes.** About 25 of the run's `plan\*.lua` read an area or the whole base:
  machines with recipe, status and contents (`area.lua`, `ac.lua`, `plastic.lua`, `blue.lua`,
  `cudrills.lua`), belts and inserters with what they carry (`belts.lua`, `tiles2.lua`), ghosts by
  name (`cellghosts.lua`, `ghostsat.lua`), requesters and what they want (`req.lua`), storage chests
  (`storage.lua`), poles near a spot (`chk2.lua`, `chk7.lua`, `poles.lua`), network stock of a list
  (`stockq.lua`). `fk look` judges against the design (v16's inherited base reads mostly as other
  placements), and `fk walk` follows one machine. Working on a command for this next.
- `tests.test_link.LinkLuaTest.test_the_link_is_on_only_with_fk_link_on` fails on this branch and
  on `cf7bdb6` alike (an env message, not touched here).
