# The `tinj` branch

Our copy of `fk` (C:\fk, branch `main`) for thought-injector, whose DeepSeek player designs a
planned Factorio run with it in a sandbox. thought-injector's side is in
`C:\Users\Admin\zybo\thought-injector\SPEC.md`.

Take in new work from `main`:

    git fetch origin && git rebase origin/main

The words differ from `main`'s: there the design-time act is a build and its program a build
script; here it is a compile (`fk compile`, `fk/compile/`) and a make script, and build is
kept for the game. The rename is `tools/reword/build-compile.toml`, applied by
`tools/reword.py`: after taking in work from `main`, `python tools/reword.py
tools/reword/build-compile.toml` lists what came in under the old words and what the rules do
not decide, `--write` renames it, and `--check` passes when nothing is left.

Deploy: see thought-injector's PLAYBOOK.md.

## What differs from `main`

Built:

- A record of Lua that gets into the game through a value: it is left to run and recorded in
  `fk.game.link.INJECTED`, and thought-injector then scores the episode 0. Watched:
  `link.lua_text` (a value spliced into another) and `PlannerGame.save` (a quote in the name).
  A new place where a value is written into Lua without `link.q` needs the same line.
- `mine_lane_at` in the Python lane tree (04ec340).
- `fk help` pages; overlaps and covered drill drops as named errors (6daccf7).
- Requester and Provider pieces; research data with every bonus effect (31ff87a).
- Machine-to-machine links keep to `Effort.inserters`, the hand sized by flow (4e50e46).

Built in the runner pass (each in `SPEC.md` at its id):

- L5: a layout header `fkp NAME`, the version left out, reads as the current version.
- K29, K30, K31: a plan line short of its words is refused with the action written out
  (`fk.planner.plan.USAGE`), `paste NAME` and `turn` read `N` `E` `S` `W`, and a name the game does
  not have is refused as `nothing in the game is named 'X'`: by a play before anything runs
  (`check_names`), by a command before it asks for a game. `wire` and `cut` now name the entity
  at each end (`wire @X,Y NAME @X,Y NAME red`); written with cells alone they never worked.
- K7: `play(..., look=TICKS)` (`fk.api.play` too): the time between looks, 600 unless named;
  thought-injector passes 60.
- K27: `fk.api.record_table(record, items, columns=, step=, extra=)`: the time to the second,
  what was made since the row above (`-` on the first row), an action's report and findings and
  a view's result under their lines, `the play stopped: REASON` (the record's `stopped`, kept
  in its `end` row when a play raises), the never-done lines. `scripts/capital.py` gives
  `columns(record)`: working and idle.
- K28: `fk sim table RECORD [--items A,B] [--columns N] [--step N] [--with FILE.py]`, no game.
- K31 also: a paste of a layout that names what the game does not have is refused with the name
  (it raised a bare `KeyError`).
- X1, X2: `fk.game.read.read(game)` with no area reads everything the force has on the surface
  (the reading's `area` is the box that holds it); `fk read|inspect|census|stock [AREA]`,
  `fk walk [AREA] NET`, and in a plan `read`, `walk NET`, `compare FILE [@X,Y]`. A reading's
  `seen[key].requests` is what a requester or buffer chest asks for, and its inspect line shows
  it (`request stone=80 | chest stone=50`). `fk.api.read_reading(FILE)` loads a kept reading.
- B24: notes are `TOPIC.md` files in `notes` here or in the folder `FK_NOTES` names; `fk note
  TOPIC TEXT...` adds a line; `fk help` lists the pages, `fk help TOPIC` and `fk CMD --help`
  end with the page under `Your notes`.
- B25: `FK_SERVES=inspect,census,note` serves those commands only: `fk help commands` lists
  them, each with its line (`fk.cli.command_line`), and says nothing of `--sim`, `--folder` or
  exit codes; any other command answers `fk CMD: not served here`. `fk help` is always served.
  A name of two words (`sim table`, `sim compare`) serves that word of the command alone, and
  a served installation's `--help` leaves out `--folder` and `--sim`.
- Q3: `fk.api.join_standing(layout, reading)` -> `(layout, poles, roboports)`: the poles
  (with their copper wires) and roboports a reading shows standing, in a compile's layout, for
  `place_poles(standing=)` and `place_roboports(standing=)`. thought-injector's examples carried
  this as a helper of their own (`ground.py`), which is gone. `fk help compile` shows it.
- X2 also: an area that starts below zero (`fk inspect -22,18,-18,22`) is read as the area;
  argparse took it for an option.
- X2 also: `fk read|inspect|walk|census|stock|compare|terrain read --sim --from SAVE` loads
  that save state before the read (thought-injector's sandbox takes the word itself and puts
  the game back as the last play left it).
- X19: `fk look [AREA] [--layout FILE --at @X,Y] [--scale N]` draws an area as text, a
  character a cell: the ground (terrain read of the area) and what stands (a reading) on one
  picture, with axes and a legend; a layout is drawn where it would stand, `!` where it cannot.
  The view is `fk.game.views.look(reading, terrain, layout)` (`fk/game/look.py`); the command
  does the two reads. Players had been printing `/scratch/ground.txt` as a grid with their own
  Python, without what stands.

## The runner pass

The player's report is fk's own output and its looking is fk's own views, so what the report
or the views lacked was built here: every item of the pass is in the list above, and none is
left to build. thought-injector still carries its own patches for K29, K30, K31 and L5
(`factorio.py` `USAGE`, `_DIRS`, the `KeyError` message, `_fetch`); they can go once it runs
this branch.

Measured for these (computah, seed 1, example 01-power; thought-injector's
RUNNER-INVENTORY.md has the rest):

- A look costs about 0.09 s of wall time. A plan waiting on one condition for 180 game seconds
  takes 10.2 s with a look every 10 s and 24.9 s with one every second. The plant was built at
  13 s; with 10 s looks the plan went on at 20 s.
- A read of a 10,000-tile square with 57 entities in it takes 0.47 s; of a 2,000-tile square
  0.05 s. A read with no area costs what its box costs: 0.02 s for 4 entities in a box of 29 by
  60 tiles (the planner's own scenario).
- A record with a row every 30 s is 25 KB for a 3-minute play; with a row every second, 510 KB,
  and the play takes 42 s of wall time in place of 14.

Help pages the player reads (`fk/help/*.txt`) keep to the game: a planned run, designs, make scripts
and plans. They say nothing of scoring or of how commands reach the game.
