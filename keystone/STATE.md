# State of Keystone, 24 December 2026

The goal is in `GOAL.md`, facts and fair play in `REFERENCE.md`. This says what stands. **Played**: a game ran it from ghosts on what the stages before it had made. **Whole-base test**: put down at once and free on
the real base before it. **Bench**: alone, on free input. *Estimated*: arithmetic. The real run has not been started, and most stages after M4 are not drawn.

## The hand plan
`sketch.py` holds the whole run as data and checks it (needs, flows, research, and since this session launches against silos); `python3.12 keystone/sketch.py` rewrites `SKETCH.md`. 22 stages, 28 hours, 710 launches, no holes.
Changed on 24 December, second session:
- **Purple and yellow science moved behind foundries** (M4 to M10). Nothing before Vulcanus and Fulgora asks for them in the game's tree. M4 now makes only rocket parts. Both old iron holes closed by this.
- **The raid (M2) comes before the far copper (M3)**: without it the base was taken apart in 15 minutes.
- **Launches**: Ram as flown weighs about 530, not 170. The planets' stages were lengthened to what one silo can send.

| stages | standing |
|---|---|
| F1 to F6 | **played in a chain from the kit**, twice now with the same minutes. F6 saved at 3:03:40 |
| M1: far iron | **played from F6** twice: 57 minutes, saved at 4:15:50 |
| M2: the raid | **played from M1**: turrets, rounds and research by the base, four nest clusters fought; saved at 5:35:10. Part of one was left |
| M0: the reactor's other half | **played from M2**: 50 seconds |
| M3: far copper and coal | **played from M2**: 2 hours 2 minutes with 40 robots, standing at 7:37:40; then **1,861 copper plates a minute** (31 a second). After eight minutes the plate belts were full, since nothing takes them yet, and biters began to take the mine apart: nests had grown back in new places during the build |
| M4: rocket parts, robots, silo | **whole-base test** on M1 with M3 and stand-ins S7 to S9: 18 structures and 17 to 19 processing units a minute, with rocket fuel to match, while the robot works beside them filled its chest of 50 robots; on the drawing before the last coal drills **a finished rocket stood in the silo**. Not built from ghosts yet (`m4.plan` is written, never played) |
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
1. **Something standing guard at the far copper**, before M3's drills start. In a free test six stands of twelve turrets (`guard_free.plan`, on the save `m3b`) kept every belt and drill for 50 minutes: 378 biters killed, 16 turrets lost, three out of
   rounds. The mine was idle for most of it (full belts), so it drew less than it will at work. Not drawn as a stage: it wants 72 turrets and 1,440 magazines from GunWorks, and a way to be filled again.
2. Play M4 from ghosts on M3's save. The mall makes all of it but the silo (1,000 steel, 1,000 concrete, 200 processing units, 200 electric engines, 100 pipes): **concrete and the silo's own maker are not drawn**.
   Its robots come late: M3 alone took two hours with 40, so think of RobotWorks before M3. It needs lubricant and acid, so a refinery first.
3. M5 (uranium and reactors), M6, then the planets. Spine (`spine/`) has a plan and rehearsed works for all four, tied to its home only by freight: the cheapest start.
4. Ram's fluids, power and ammunition works aboard, and a lighter way to carry its spares.

## Known gaps
- M2 makes no military packs, which the ship's research needs from M11 on. Stone for them is not drawn either.
- In M2's play a cluster was left at 471..483,-256..-250; `make_raid.py` has had a further stand for it since, not played.
- M3 and M4 are compiled on `m1.json` with M2's files kept off, not on a reading of M3's base.
- The compile calls eight hands of BlueCircuits short. It is their ceiling at full speed, above what the stage needs.

## On another machine
`keystone/setup.sh`, then `export FK_FACTORIO=$HOME/factorio-2.1.28/factorio/bin/x64/factorio` in each shell. Saves live in `.game/`, not in git. To have them again, about 45 minutes of real time:
`keystone/lab/chain.sh BENCH` (F1 to F6), then `fk sim play keystone/m1.plan` (5 minutes), `m2.plan` (6), `m3.plan` (13), each with `--fresh --background --folder .game/BENCH`.
`m1.json` is the reading M0, M2, M3 and M4 are compiled on (`make_m0.py`, `make_m2.py`, `make_m3.py`, `make_m4w.py`, `make_m4c.py`, `make_m4.py`). The free tests: `m3_free.plan`, `m4_free.plan`, `raid.plan` (on the save `m3` that `m3_free.plan` leaves; the real `m3.plan` writes a save of the same name, so use another bench), `guard_free.plan`.
Ships: `lab/voyage.py`, and `lab/duel.sh` for the hard stretch alone in 40 seconds.
