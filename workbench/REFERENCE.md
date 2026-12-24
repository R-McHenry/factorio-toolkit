# Reference for Keystone

Facts and setup. The goal is in `GOAL.md`; nothing here adds to it.

## The start and the end

`fk sim start --kickoff` makes the map, with cliffs and nests. The kit is a roboport at 8,8 with 40 construction and
50 logistic robots, a spidertron near 14,4 with ten more, six solar panels, three oil wells to the north, and six chests of
supplies at 2,8 to 4,9, including a nuclear reactor in parts with 100 fuel cells. Four small technologies are known. Read the chests
yourself: scarce things like medium poles must last until you can make them.

The shortest way to the solar system edge is 86 technologies, about 1.13 million lab-seconds before any speed bonus, with eleven kinds of
science pack. A ship that needs more research costs more than that. 29 of the 86 are unlocked by an event, not by packs.

## Testing with free items

In a private game you may fill infinity chests, build for free, grant research and jump to any stage. Give each free supply the rate or the total that
the real plan would have, so that shortages still show, and keep one list of what is still supplied for free. Only designs, plans and
measurements leave the test games.

**Skipping ahead.** Any moment of the game can be tried now, as if everything before it had gone to plan. A paste without the word `ghosts` puts a
whole base there at once, with the research and the stock the hand plan says it would have by then. Two things to learn from it:

- *How does it run?* Paste a whole factory, leave it alone, and compare what it makes and draws with the plan.
- *How long until the next one?* Paste a base that makes building materials, then give nothing more: it has to build the next, larger base from what
  it makes itself, with its own robots, from ghosts. The time that takes, and what it ran short of, are what the hours in the hand plan stand on.

## Fair play, in the real run

It must be a run that a person could have played from the map view.

- Everything is placed as ghosts and built by robots from what the base holds. In a plan, that is the word `ghosts` on every
  paste. Take things out with `decon`, never `remove`.
- Machines make items; belts, inserters, robots, trains and ships move them. Nothing is created or moved by script.
- Research is paid for with packs in labs.
- Reading the game is always free. Changing it is limited to what a button in the game could do.
- Whatever happens over time is done by the factory or by the plan, never by a script that watches and steps in.
- There is no player character. Nests fall to landmines placed by twenty or so robots at once, or to an armed spidertron.
- If the toolkit has no fair way to do something a player at the screen could do, find the closest honest way and write it down.

## Other runs to learn from

Read them and leave them as they are. Pieces from different bases will not join up, so take facts and ideas, and check the numbers you lean on.

- **Spine** (`spine/`) went furthest into the late game: `notes/design.md`, `notes/tips.md`, `friction.md`. Its far ship has reached the edge on a test bench,
  and was lost in most later flights.
- **Ember** (`ember/`) built up fast. Its plan became very long, with robots carrying items to single machines.
- **Tern** is not in the shared copy. If its folder turns up, its columns and mall are clear and its stock limits simple.

## What has worked in earlier runs

- One bus with an open end, small factories lined up along it, and more room than seems needed. All sites on one map, with the conventions written down.
- Modules with ports, joined by nets, so that moving something means compiling again.
- Stock limits, reactor fuel and oil cracking decided by circuits, not by the plan.
- Short plans: paste a district, wait for something meaningful, paste the next.
- Files that are the run. A save is a shortcut while testing, and an early decision can always be changed and replayed.

## Where you work

- You are in a cloud session, in the toolkit's repository, already on the right branch. Use the toolkit as it is. Its `CLAUDE.md` is for
  the people building it, not for you, and `workbench/` is other work that you can ignore.
- Save the goal as `keystone/GOAL.md` first, and read it again whenever you have lost the thread.
- Everything of yours goes in `keystone/`, on a branch of your own named `claude/keystone-run`. Do not push to `main`. Leave everyone else's folders alone.
- **This machine is temporary.** Commit and push after every finished step. Saves stay behind when the machine goes, so anything
  you need again must be rebuildable from your files. Write down how long that takes.
- Setting up takes about a minute, and these steps have been tried on a clean copy. Run them from the repository, and keep them as a script
  in your folder for the next machine:

  ```
  export FK_FACTORIO=$HOME/factorio-2.1.28/factorio/bin/x64/factorio
  mkdir -p ~/factorio-2.1.28
  curl -sSL https://factorio.com/get-download/2.1.28/headless/linux64 | tar -xJ -C ~/factorio-2.1.28
  python3.12 tools/native_build.py                                     # the fast router
  python3.12 -m fk sim start --kickoff --folder .game/keystone         # the map and the kit, as the save `start`
  ```

- The game folder goes under `.game/`, which git ignores. Use a separate one for each bench. Two or three games at once
  is plenty for a four-core machine.
- `python3.12 -m fk help` is the guide, with pages on designs, make scripts and plans. `fk sim play` plays a plan, `fk sim table` shows
  what happened, and `fk look` shows the ground.
- When the toolkit gets in your way, write the command, what it said and what you expected in `keystone/friction.md`, and carry on.

## Telling Rory how it goes

Every hour or so, in a few plain sentences: the hand plan as it stands now and what changed in it, what has been shown to work and at which stages, what failed, and what
comes next. Then carry on without waiting. If Rory writes, that comes first.
