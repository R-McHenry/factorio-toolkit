# State of Keystone, 24 December 2026

The goal is in `GOAL.md`, facts and fair play in `REFERENCE.md`. This says what stands. **Played**: a game ran it from ghosts on what the stages before it had made. **Whole-base test**: put down at once and free on
the real base before it. **Bench**: alone, on free input. *Estimated*: arithmetic. The real run has not been started, and most stages after M4 are not drawn.

## The hand plan
`sketch.py` holds the whole run as data and checks it (needs, flows, research, and since this session launches against silos); `python3.12 keystone/sketch.py` rewrites `SKETCH.md`. 22 stages, 26 hours, 710 launches, no holes.
Changed on 24 December, second session:
- **Purple and yellow science moved behind foundries** (M4 to M10). Nothing before Vulcanus and Fulgora asks for them in the game's tree. M4 now makes only rocket parts. Both old iron holes closed by this.
- **The raid (M2) comes before the far copper (M3)**: without it the base was taken apart in 15 minutes.
- **Launches**: Ram as flown weighs about 530, not 170. The planets' stages were lengthened to what one silo can send.

| stages | standing |
|---|---|
| F1 to F6 | **played in a chain from the kit**, twice now with the same minutes. F6 saved at 3:03:40 |
| M1: far iron | **played from F6** twice: 57 minutes, saved at 4:15:50 |
| M2: the raid | **played from M1**: turrets, rounds and research by the base, four nest clusters fought; saved at 5:35:10. A few nests are left (below) |
| M0: the reactor's other half | **played from M2**: 50 seconds |
| M3: far copper and coal | **whole-base test** on M1: 1,834 copper plates a minute, as drawn. From ghosts: M3_RESULT |
| M4: rocket parts, silo | **whole-base test** on M1 with M3 and stand-ins S7 to S9: 22 structures, 18 blue circuits, 18 rocket fuel a minute at once. Not built from ghosts yet |
| M10, M12: LowDensity, Processors, Quantum, FusionPlant | modules on the **bench**; the stages round them *estimated* |
| M5 to M9, M8b, M11, M13, B2 | *estimated*, nothing drawn |
| B1: the voyage | the ship built and loaded free: **from Nauvis by Fulgora and Aquilo to the edge in 86.5 minutes, 2 of 2 with every railgun, gun and bay and the whole floor** |

## The ship
`notes/ship.md` has every flight, what killed the older ones and what cured it. Ram as it stands: `python3.12 keystone/ship/ram.py --bow --spread --walls` (`ramlw`). Load and research: `ship/loads.sh`.
- The last leg alone with **piercing rounds** instead of uranium (PLOAD): **3 of 3 whole**. They can be pressed aboard at 6 kg each; a finished uranium magazine weighs 40.
- **A lean hull** (`--lean`, 2,336 floor instead of 3,780, some 30 launches less): 3 of 3 arrived, but with 9 to 12 of 20 railguns. It saves launches at the cost of margin; not adopted
- Its price as flown: hull 112 launches, spares 111, ammunition as materials 126 for railguns and rockets, uranium magazines 180 more. With piercing rounds about 56 in their place.
- Not drawn: making ammunition aboard, its power (S5) and its thruster fluids (S6).

## What to do next
1. Build M4 from ghosts on M3's save. The mall makes all of it but two pumps and the silo (1,000 steel, 1,000 concrete, 200 processing units, 200 electric engines, 100 pipes).
2. Place RobotWorks (`modules/robots.fk`, bench: 50 robots in 20 minutes) beside M4's refinery, which gives its lubricant and acid. All timed stages wait on the same 40 robots, and the silo wants its electric engines.
3. Draw M5, M6, then the planets. Spine (`spine/`) has a plan and rehearsed works for all four, tied to its home only by freight: the cheapest start.
4. Ram's fluids, power and ammunition works aboard.

## Known gaps
- After M2 a cluster stood at 471..483,-256..-250, and a lone worm at 399,-12. `make_raid.py` has a further stand for the first since; that version has not been played. Nests found new ground elsewhere in each replay, so
  M3's mines need something standing guard; nothing is drawn.
- M2 makes no military packs, which the ship's research needs from M11 on. Stone for them is not drawn either.
- The compile calls eight hands of BlueCircuits short. It is their ceiling at full speed, above what the stage needs.

## On another machine
`keystone/setup.sh`, then `export FK_FACTORIO=$HOME/factorio-2.1.28/factorio/bin/x64/factorio` in each shell. Saves live in `.game/`, not in git. To have them again, about 25 minutes of real time:
`keystone/lab/chain.sh BENCH` (F1 to F6), then `fk sim play keystone/m1.plan`, `m2.plan`, `m3.plan`, each with `--fresh --background --folder .game/BENCH`.
`m1.json` is the reading M0, M2, M3 and M4 are compiled on (`make_m0.py`, `make_m2.py`, `make_m3.py`, `make_m4w.py`, `make_m4c.py`, `make_m4.py`). The free tests: `m3_free.plan`, `m4_free.plan`, `raid.plan` (on the save `m3` that `m3_free.plan` leaves).
Ships: `lab/voyage.py`, and `lab/duel.sh` for the hard stretch alone in 40 seconds.
