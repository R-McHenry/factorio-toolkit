# A planned Factorio run

This folder is a fresh Factorio 2.1 Space Age map and the fk toolkit to plan on it. There is
no live game: the game is the speedrun planner (`fk sim`), a headless copy of the map on this
machine that moves only when a play or a `run` moves it, and the same plan from the same save
plays the same way every time.

## The task

Write a plan that reaches the target in `GOAL.md` as early in game time as you can, and keep
making it earlier.

The plan is `game\plan\plan.sim` with the designs it pastes. It plays from the save state
`start` (`fk sim play plan/plan.sim --fresh`: a plan's path is read from `game\`, and the paths
inside it from the plan's own folder, so `paste ../world.fkp @-1000,-1000 as world` pastes the
world design). The score is the game time its goal line reads in a fresh play of that file;
nothing else counts.

## What is in the folder

| path | what |
|---|---|
| `GOAL.md` | the target and how it is read |
| `docs\FACTS.md` | the game and the kit: recipes, rates, research costs, robots, power, the sim's speed |
| `docs\BASE.md` | a base that was planned for this target, in numbers: its stages, what gates each, sizes and rates measured, and its plan as pseudo-code |
| `docs\PRACTICES.md` | what was measured to work or to fail in planned runs, with numbers |
| `docs\examples\lined-column.fk`, `boot-makers.fk` | two designs from that base, each with a lab file that builds to a complete verdict |
| `docs\TOOLKIT.md`, `LANGUAGE.md`, `BUILDING.md`, `EXAMPLES.md` | the toolkit: commands, the design language, how a base is built of modules, examples |
| `docs\FAIR-PLAY.md` | what counts as playing the game |
| `game\` | the world design: `nauvis.fk` (one plot), `world.fk` (the plant and the kit stand in it), `nauvis.build.py` (the build script: Python, one step call a line), `map.terrain.json` (the ground at tick 0) |
| `game\plan\` | your plan and its notes |
| `sim\` | the planner: `write\saves\start.zip` is the map with the kit set up, a few ticks in; `bare.zip` the map before it |
| `RESULT.md` | yours to write: the best score so far, the tick, the commit and what the plan does |

## What the start holds

At the start the kit stands at the map's origin: one roboport with 50 construction and 50 logistic
robots, 6 solar panels, 2 accumulators, the kit spider, and six chests with the rest of the kit
(`docs\FACTS.md`, "The kit"). Electronics, steam power, robot speed 1 and robot cargo 1 are
researched. The plant (`game\plant.fk`) is in the design and goes in with the first paste of the
world; the robots build it from the kit.

## How a plan is written and played

- `fk build` lays out the world design and writes `game\world.fkp` (and a layout for each
  placement you cut from it). It reads no game and pastes nothing.
- A plan pastes layouts as ghosts and the game's robots build them from what the base holds:
  `paste FILE @X,Y as NAME`, `decon AREA`, `game research ...`, `save NAME`, waits (`at`,
  `when COND`) and triggers (`on NAME when COND do ...`). Every statement starts when the play
  does; `[ ]` blocks run one after another, `( )` blocks together (`docs\TOOLKIT.md`, "The
  speedrun planner"). A plan uses no `place` and no `remove`, and no Lua that makes, moves or
  removes items or entities.
- `fk sim play plan/plan.sim --fresh` returns within 30 s and the play goes on; `fk sim read`
  prints its lines (a line every game minute), `fk sim status` where it is, `fk sim stop` ends it.
  `fk sim game CMD ...` runs a toolkit game command on the planner (`stats`, `stock`, `look`,
  `research`, `lab NAME`, `robots`).
- A module can be tried alone on the lab surface first: `fk sim game lab NAME`, then
  `fk sim game lab NAME --measure 60` once it has run a few minutes.

## Done

`game\plan\plan.sim` plays fresh from `start` to the goal line, and `RESULT.md` holds the best
score measured, the tick, the commit, and a few lines on what the plan does. The folder is a git
repository (the planner's saves and the builds' `out\` folders are left out of it); commit each
plan that scores.
