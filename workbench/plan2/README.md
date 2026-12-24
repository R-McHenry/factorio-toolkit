# plan2: the factory over time, with modules, beacons, better machines and quality

One linear program over time decides what is mined, made, built and researched in every step, all from one stock, starting from a bare character.
New against `timeplan`: every way to run a recipe (machine, module fill, share of beacons) is a column, the factory makes its own modules, beacons
and machines, and technologies off the way to the goal are allowed. A random search on top picks technologies, their order and their moments.

## Results

Every plan below was solved again with its step lengths held and passed `audit.py` with no broken rule. All are plans that hold, not bounds: a longer
search would find shorter ones.

### A rocket (100 parts, base game)

| | half a second a thing | one thing a tick |
|---|---|---|
| no modules, beacons or assembler 3 | 92.6 min | 43.4 min |
| with modules | 89.9 min | 42.9 min |
| with modules, beacons and assembler 3 | no better | no better |

- Modules are worth 2.7 minutes and 0.5 minutes. Beacons and assembler 3 are worth nothing for one rocket: the best plans do not build any.
- First modules at 59 of 90 minutes (37 of 43 at one a tick): about 200 productivity modules of level 1 in labs, circuits and science, and 22 speed modules, mostly in pumpjacks.
- The order of technologies matters far more. The same choices took 106 minutes in the first order and 90 in the best one. The largest change is assemblers
  at 6 minutes instead of 23.
- In a poor order beacons look worth 3 minutes; that is gone in the best order. So a choice can only be priced after the order is good.
- Technologies the silo does not need, and what the plan loses without each: electric drill 2.8 min, research speed 1 and 2 0.7, fast inserter 0.4,
  mining productivity 0.1, steel axe about nothing. The search had also picked up two uranium technologies that do nothing; without them the plan is 0.3 faster.

![What each choice saves](worth.png)
![The best plan for a rocket](story.png)

### A stock of processing units (Space Age on Nauvis, half a second a thing)

| | 20,000 | 200,000 | first used (200,000) |
|---|---|---|---|
| no modules, beacons or assembler 3 | | 399.9 min | |
| modules | | 381.5 min | 184 min |
| and beacons | | 337.4 min | beacons 148 min |
| and assembler 3 | 128.8 min | 313.5 min | assembler 3 157 min |
| and quality up to rare | 127.2 min | 290.2 min | quality modules 72 min |
| EM plants from the Fulgora stand-in, no quality | | 247.2 min | trip from 94 to 134 min |
| the same, 80 minutes away and holmium four times dearer | | 259.8 min | trip from 82 to 162 min |

- For a large goal all of it pays, and the EM plant most: 273 of them take over from assembler 3.
- Quality is used to make uncommon and rare modules (about 1,600 productivity, 400 speed), by quality modules in drills, cable and circuits.
- The order of technologies was not searched here, only the moments; all rows share one order. Rows can still move by several minutes.
- The first row still researches modules (two technologies) that it may not use, so it is a little slower than it need be, and what modules save is a little
  overstated. Not measured how much.
- Quality together with the stand-in has no result: the solver gives up on it. So nothing is known yet about recycling loops, or about EM plants with quality.

### Does the random search over kinds of plans win?

No. Same start (106 minutes), 270 seconds each, three seeds:

| | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| always go on from the best plan | 101.8 | 91.9 | 101.5 |
| keep the best of each kind | 95.2 | 101.4 | 102.6 |

The spread between seeds is larger than any difference. Both get stuck near 102 until one lucky move (assemblers early) opens the way to 90 to 95. In
these runs only 1 to 3 kinds were ever filled, after 36 to 59 tries, so the idea has hardly been tested. The 90-minute order came from passing the best plans between the
sets of choices, not from either search alone.

## How it works

- `world.py` reads the game's data (a dump of 2.1.28) and grows the set of items, recipes and technologies that can matter for a goal. For a rocket:
  83 items, 154 recipes, 68 technologies, among them solar, nuclear, coal liquefaction, efficiency modules, research speed and mining productivity.
- `lp.py` is the program over time. A machine with 4 slots has 4,300 fills and beacon layouts, so they are not all loaded: after each solve the
  program's own prices say which way would help in which step, that way is added, and it is solved again until none is worth 2% (3% for quality).
- The lengths of the steps are found by small linear moves. **A length counts only when the plan is solved again with the lengths held**, the goal is
  met to 0.01% and every technology is paid for.
- `audit.py` then replays the plan from the game's data without the program's matrix: stocks, recipes and research before their technology, machines,
  modules and beacons in use against those standing, power, fuel, inserters, the player's time, waiting times. Every time quoted here passed both.
- `search.py` changes a plan at random (move, add or drop a technology, split or join steps) and lets the program judge. `cross.py` gives the best plan of
  each set of choices to all the others as a start, so that a set with more choice does not look worse by bad luck.
- `qworld.py` is Space Age on Nauvis: items in normal, uncommon and rare, quality modules, recycling, the stand-in for Fulgora. `sat.py` runs it.
- `carry.py`: the carrying limit for belts (see Limits). `probe.py`: what hangs on one technology or one layout.

## Assumptions

- Machines are real numbers, nothing has a place, and things arrive at once. Ore and oil never run out (an oil well gives 20 crude a second). No biters.
- Every thing placed takes 0.5 s of the player's time, or one tick; walking is free. A hand-fed drill or furnace takes a tenth of a placing a second.
- Beside each machine go its inserters, belts and poles. Items beyond what those inserters move need more inserters, made and placed like all else.
- Beacons come in four layouts measured in the game (`../ways`): one beacon for 12 machines, rows beside one or both sides, a machine ringed by its own.
- Things put down in one step work from the next. Nothing is ever taken up again, so modules stay where they are.
- Space Age: a better machine is 30% faster a level, but a better drill or pumpjack is not, as measured. Nothing comes from another planet, except in the runs with
  the Fulgora stand-in: 250 rocket parts and 40 minutes for the trip, then holmium plates at 0.05 rocket parts each, and recycler and EM plant are
  known. These three numbers are guesses. Without it there is no recycling. Space science is out, so modules stay at level 1.

## Limits

- The plans are optimistic: see the first two assumptions. `carry.py` adds a belt tile for every 15 items a second and tile of way, over half the mean distance in a
  factory of that size: about 1,200 more belts and roughly 3 minutes on the rocket plan (90.1 to 93.2). That one was not searched again.
- The layout of one beacon for twelve machines is generous, above all for drills on ore. It matters for the processing-unit rows, where drills use it most, and has not been
  tested there. The rocket plan does not use it.
- Efficiency modules, nuclear power and robots are open to the rocket plans, but the search has had only minutes to try them.
- Found by the audits and put right: better drills that were faster, labs that made the Fulgora trip cheaper, an EM plant that could never be placed because its pole was locked.

## Files

`world.py`, `qworld.py` data and ways; `lp.py` the program; `audit.py`, `tables.py` the checks; `search.py`, `cross.py`, `sat.py` the runs; `probe.py`, `carry.py` the side
questions; `pics.py` the pictures; `plans/` every plan quoted, with the search logs; `old/` working files, safe to delete.

    ../timeplan/venv/bin/python audit.py plans/c4_m_0.5.json
