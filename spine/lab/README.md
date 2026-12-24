Tools for looking, and for benches: game folders of their own (`C:\fk\.game\spine-lab` and the like) where things may be made from nothing. Nothing of a bench
goes into the run but what it taught. The first line of each file says what it does and how it is called.

- the design, on paper: `checks.py` (runs `clash` `techs` `cut` `touch` `runon` `laps` `fed` `idle` `whole` `hang` `reach` `hands` `drops`), `nets.py`, `grid.py` and `ground.py` (letters), `cargo.py`, `dryway.py`,
  `farmsite.py`, `footing.py`
- a game as it stands: `all.sh`, `last.py`, `said.py`, `lacks.lua`, `short.lua`, `find.lua`, `stores.lua`, `ports.lua`, `power.lua`, `columns.lua`, `ores.lua`, `nests.lua`,
  `units.lua`, `onbelt.lua`, `gleba_now.lua`
- ships: `ship.lua`, `sched.lua`, `hold.lua`, `crush.lua`, `flight.lua`, `toll.lua`, `watch_ship.sh`
- `missing.py FOLDER [SURFACE]`: what the plan wants there and does not stand as drawn (gone, a ghost, turned, another trade); `strays.py` asks the other way round. The first thing to
  run when a rate falls and nothing says why: one belt tile gone looks like a shortage three ribs away.
- `eats.lua ITEM`: what an item went into, the last hour and the last ten. When everything waits for steel it says who had it; `silo.lua` the same for a silo's time; `plot.py` where the ground is free.
- `wanting.lua SURFACE` (a game's word): what chests ask for that no chest in reach of a robot holds.
- `dry.lua SURFACE`: pipes that hold nothing, run by run: on a base that has run for hours, one that joins nothing.
- `early.py`: what stands before a rocket flies of things that only packs from orbit unlock, against what the kit brought.
- `rates.lua ITEM...`: made and used a minute, over ten minutes, an hour and ten; `makers.lua RECIPE...`: every maker of a thing, what it waits for and what it holds; `segments.lua X0,Y0,X1,Y1`: which fluid boxes hang
  on one length of pipe, by the game's count.
- `stuck.lua SURFACE...`: hands that hold what the machine before them will not take.
- `covered.py`: what stands out of every gun's reach. `reached.py FILE X,Y …`: pieces of a file further than twenty cells from every one of the spider's stands, which its robots will not build. `unmet.lua PLATFORM`: what a ship's hub asks for and has not got, from where, and what that planet's ports hold of it.
- `stocked.py`: what a ship is told to fetch from another planet, and which chest there puts it by; nobody, and the list waits for ever.
- `ground.py X0,Y0,X1,Y1`: which file of the plan takes each cell. `whole_rocket.py`: the ship pieces a silo leaves lying, for the store never holds a rocket of them.
- `lifts.py`: does the store of each thing a ship asks for hold the least a rocket goes with?
- `refused.py [RECORD]`: the lines of a play that failed or were refused; its log shows them like any other.
- benches only: `ahead.py` (a save of the run, all that is still to come up to the silo built free, then the plan played on from there; `ahead.py go PLANET END` goes on with a planet's block), `landing.sh` (a planet's block from nothing), `block.py`, `splice.py`, `freight.py`, `dock.lua`, `stock.lua`, `restock.lua`, `levels.lua`, `albatross.sh`,
  `far.sh`, `edge.sh`
- `back.py OLD NEW HOUR`: where a changed plan would go on from, and which words send it back. Before every change that goes to a standing run.
- `walls.lua SURFACE`: every stand of lasers and guns in squares of forty, their ghosts, the empty and the dark ones, and the enemies beside them.
- `unmade.py`: what the layouts want that no machine on Nauvis makes.

`live/`: what watches a game while it plays, copied from the temporary folder it grew in (they still name it as `$TMP`): `again.sh` restarts the run with this folder as it is,
`ci.sh` commits, `watch.py HOUR` ends on trouble, `line.py HOUR` prints rates, the `.lua` files print one part of a planet each. `equip.lua`, `fill.lua` and `gone.py` build free: benches only.
Since 13.3 h of the run and 159 h of the bench both games play on another machine: `python zfk.py` (in `C:\Users\Admin\zybo\factorio-design\elitedesk`, with a note beside it) is `python -m fk` for them, and
`zfk.py py lab/live/watch.py 17 0.5` runs one of these there.
