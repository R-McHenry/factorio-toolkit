# State of Keystone, 24 December 2026

The goal is in `GOAL.md`, facts and fair play in `REFERENCE.md`. This says what stands. **Played** means a game ran it on what the stages it rests on had made; **bench** means a game ran it alone on
free input; *estimated* means arithmetic. The real run has not been started.

## The hand plan
`sketch.py` holds the whole run as data and checks it; `python3.12 keystone/sketch.py` rewrites `SKETCH.md`. 22 stages, 26 hours, 365 launches, 41,300 research units. Research was sized at 60 packs of each
kind a minute (`notes/endgame.md`). The check finds **two holes**: iron is short by 1.4 a second at M4 and 6.4 at M6. They opened when M1's iron went from an estimated 36 a second to the 27 its drills dig.
`notes/middle.md` is an older outline whose stage numbers differ from the sketch's.

| stages | standing |
|---|---|
| F1 to F6: kit, near fields, mall, red and green, steel, oil and blue | **played in a chain from the kit**, every plan exit 0. F6 saved at 3:03:40. Measured numbers in `cards.md` |
| M1: far iron and its smelters | **played once from F6's save**, a trial of one base building another, below |
| M4, M10: LowDensity, Processors. M12: Quantum, FusionPlant | these modules **bench**; the stages round them *estimated* |
| M0, M2, M3, M5 to M9, M8b, M11, M13, B2 | *estimated*, nothing drawn |
| B1, the voyage | flown with a ship and hold built free, 1 arrival in 3 flights at the same speed |

## The M1 trial (24 December)
The base at F6's end put up 1,762 pieces from ghosts with its own 40 robots and its own goods: `m1.fk`, `m1_trunks.fk`, `make_m1.py`, `m1.plan`.
- **57 minutes** from the paste (3:03:40) to the last piece (4:00:50); the smelters stood at 3:46:10.
- **Robots were what it ran short of**: all 40 busy throughout, about 30 pieces a minute. Goods never held it up in what was read: the mall kept its stock of belts, poles and drills, and made the furnaces and roboports still missing at the start.
- At its peak **1,580 more iron ore a minute (26 a second) and about 1,560 more plates** than before. After about five minutes the rate fell back to the old 320 to 375: the four plate belts end at y 92 with nothing taking
  from them (I take the fall for full belts; no furnace was out of fuel). So a long steady rate is not measured.
- Power rose from 8 to 11.4 MW of the kit's 20. Copper fell from about 206 to 130 plates a minute during the building, and blue packs were at 10 to 24 a minute; neither was looked into.
- The first attempt built only the smelters' ghosts: the paste refuses ground that is not generated. `m1.plan` now says `force`.
- To play it again: a bench holding save `f6` (see "On another machine"), then `python3.12 -m fk sim play keystone/m1.plan --fresh --background --folder .game/BENCH`. About five minutes of real time.

## Modules
`MODULES.md` lists them with rates and tests (`modules/`, `modules/tests/`). Bench results: RedGreen 30 and 30 a minute, steel 30 or 60, OilWorks 120 plastic, RedCircuits 45, BluePacks 30, LowDensity 51,
Processors 35, Quantum 0.3 a second with three plants, FusionPlant 100 MW (it needs 1,000 cold fluoroketone and 10 MW to start; its cells were put in by hand).
Mine and PortWorks have run only inside a base, not on a bench. FromStock's top rate and iron plates from SmeltRow have no bench of their own either.

## The ship
`ship/ram.py` draws Ram: 60 wide, 28 railguns, 30 gun turrets, 20 launchers, 31 bays, 4 thrusters, 3,780 floor. `ship/loads.sh` holds its load and research, `lab/voyage.py` flies it, `notes/ship.md` has every flight.
With 4,000 railgun rounds and 12,000 rockets, from Nauvis by Fulgora and Aquilo to the edge at speed 28: **one arrived in 86 minutes, damaged; two repeats were lost** at 54 % and 73 % of the last leg. At speed 40 it was lost at 75 %.
In one of the losses 15 of 20 launchers ran dry with rockets presumably still in the hold; the cause is not known. The open stand-ins (`standins.md`) are its load, the ship itself, its research, its 40 MW of power and its thruster
fuel. Making ammunition, fuel and power aboard is not drawn.

## Tried and failed
- Spine's Albatross with other loads: five flights, one stopped, the others lost short of the edge (`cards.md`).
- Railguns that also shoot at medium asteroids: ammunition gone at 33 % of the last leg.
- Shelves of drills beside furnaces on the far iron: only about 15 ore a second fit, so M1 mines densely and smelts elsewhere.
- Routing 300-cell trunks with the router: slow or no route. `make_m1.py` draws them by hand, and `belt_ends()` in `base.py` lists where hand-drawn belts end or collide. The compiler does not know such lines are joined.

## Half done
- M1's plates reach y 92 and stop; no layer takes them. The trial's research line and its robots are F6's.
- `ship/out/ramb.*` is a variant of Ram with railguns also at medium asteroids, the one that failed.

## What cost time
- **Toolkit** (`friction.md`): the paste refusal above shows only in the record; a source feeding one consumer beside it and one by belt crashes `write_layout`; fusion machines that join by touching are reported as unrouted;
  `sim table` counts Nauvis only; a short item in a background play shows only in `fk alerts`.
- **Benches**: many faults that looked like a module's were the bench's (split power, missing signal wires, two feeds on the same cells, several ships on one bench). `lab/bench.sh` now says NOT A TEST for split power and overlaps.
- **Ground**: robots build only within 55 cells of a roboport, and hands with a stock limit work only within 25. `base.py` checks both.
- **Machine**: 4 cores carry two or three games. A chain from the kit takes 1 to 6 minutes of real time a stage; a ship flight is the slowest thing run.

## On another machine
`keystone/setup.sh` fetches the game and builds the router. Then `export FK_FACTORIO=$HOME/factorio-2.1.28/factorio/bin/x64/factorio` in each shell. Benches and saves live in `.game/`, which is not in git, so **the save `f6` and all flight
logs are not on the branch**. `keystone/lab/chain.sh BENCH` plays F1 to F6 from the kit and leaves the saves `f1` to `f6` in `.game/BENCH`; `f1.json` to `f6.json` are committed readings of the base after each stage, used by the compiles.
