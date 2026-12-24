# Combat study: walls against waves

1. Find out which walls hold against which waves of biters, and what each costs to build and to keep. Measure it in the game: spawn waves, let them attack walls of many designs, and
   count what falls.
2. Leave the toolkit able to do this for anyone: a way to spawn waves against a layout and read how it held, and a few wall defences, measured, as library modules and examples.

The rest is yours to decide. What follows is meant to help, not to bind.

## What would make the answer useful

- **A wall is a whole defence:** stone walls (how thick, solid, broken up or staggered), what shoots behind them (gun, laser, flamethrower turrets and what comes later), mines in front, distances between
  these, and what keeps it going: ammunition by belt or by robot, power, fluid, repair packs, roboports, replacements.
- **A wave is a size, a mix and a direction.** The mix follows the enemy's evolution, from small biters to behemoths with spitters and worms' reach. Say for each design the
  largest wave it holds without losing the line, and what a wave it holds takes from it.
- **Cost beside strength:** raw materials and power a tile of front, ammunition, repairs and replacements a wave, and the research it needs. What is best for its price at each stage of a run matters more than
  what is strongest.
- **One wall section is not a base.** Corners, gaps for belts and trains, and the ends of a section are where walls fail. An attack from the side is worth trying.
- **Is a spawned wave a real one?** Compare a few with attacks the game sends by itself, from nests fed with pollution, before leaning on hundreds of spawned ones. Several seeds for every number, and say how
  far they spread.
- Damage and shooting speed research change everything; fix a few levels that belong to each stage and say which.

## In the toolkit

- You are building the toolkit here, so its `CLAUDE.md` applies: a change of behaviour edits `SPEC.md` in the same commit, tests name the promises they check, decisions go in `NOTES.md`.
- Waves fit beside the trains of the oracle (`fk/oracle/trains.py`, `fk oracle trains`, promise O9): a layout in a bare private world, something let loose on it, and a result that says what happened. The oracle's
  world has peaceful mode on and no enemies now. Something for a running planner game may be useful too.
- `fk/library/defence.fk` has single turrets and mine strips, and no wall. Modules should join end to end by their faces (`plug`, `socket`; `fk/library/belts.fk` shows how), so that a front of any length is
  a row of them. `Stack` does it too. An example or two under `examples/defence/`, each with its measured figures.
- What a player could write from the toolkit's own calls is a script in `scripts/`; the toolkit itself never chooses where a thing stands.
- `workbench/networks/README.md` is a study of the same kind, with the shape a result can have. `fk draw` makes a picture of a layout without the game.

## What others have seen

On the branch `claude/keystone-run`: `keystone/cards.md` (a raid with turrets carried by a spider; a mine that lost 1,856 pieces to one attack), and `ember/KILNWAY-PERIMETER.md` (a ring of
mines tested against 171 small biters). Their numbers are their own; check what you lean on.

## Where you work

- A cloud machine with four cores that does not last: commit and push after every finished step, to the branch `claude/combat`, which you are on. Not to `main`, and no pull request.
- `combat/setup.sh` installs the game (2.1.28) and builds the fast router in about a minute. Then `export FK_FACTORIO=$HOME/factorio-2.1.28/factorio/bin/x64/factorio`.
- Keep the study in `combat/`: scripts, results as data, pictures, and a `README.md` that begins with the answer. Commit no saves and no game folders.
- Run many small cases at once, each on a surface of its own, and keep a single command under a minute or two.
- `python3.12 -m unittest` over `tests/` takes about five minutes in three parts. Run all of it before you say the toolkit part is done.

## When you report

Plain words and short: what holds, for how much, and what surprised you, then a table. Say what is measured and what is a guess. No quotes from the person who asked; put it in your own words.
