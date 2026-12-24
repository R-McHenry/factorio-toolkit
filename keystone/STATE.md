# State of Keystone, 24 December 2026

The goal is in `GOAL.md`, facts and fair play in `REFERENCE.md`. This says what stands. **Played**: a game ran it from ghosts on what the stages before it had made. **Whole-base test**: put down at once and free on
the real base before it. **Bench**: alone, on free input. *Estimated*: arithmetic. The real run has not been started, and most stages after M4 are not drawn.

## The hand plan
**Oil runs down** (12 % of what is left in an hour of pumping): the sketch now steps through it, and from M10 on nearly all oil has to come from coal: 24 refineries on 48 coal a second.
`sketch.py` holds the whole run as data and checks it (needs, flows, research, and since this session launches against silos); `python3.12 keystone/sketch.py` rewrites `SKETCH.md`. 25 stages, about 25 hours, 590 launches, no holes. It checks needs, flows, launches against silos, research against labs, and each planet's packs against the time left for them.
Changed on 24 December, second session:
- **Purple and yellow science moved behind foundries** (M4 to M10). Nothing before Vulcanus and Fulgora asks for them in the game's tree. M4 now makes only rocket parts. Both old iron holes closed by this.
- **The raid (M2) comes before the far copper (M3)**: without it the base was taken apart in 15 minutes.
- **The labs were never fast enough.** Twelve plain labs do 12 units of 60 s a minute; the plan counted on 30, and the played base did about 6 in M3, five labs short of green packs while M1's iron reached nothing. New stages: **L1** (30 labs, M1's iron onto the
  old bus, a third copper shelf) and **L2** (red, green and blue doubled, 60 labs). Built from finished modules; neither is sited or drawn.
- **Robots before the far copper (R1).** M3 played again with 60 free robots added (`m3_swarm.plan`): **60 minutes with 100 robots, 122 with 40**; pieces placed a minute grew in step, 58 against 23. SwarmWorks makes 100 in about 30 minutes on the bench. Not sited.
  Next limit: the mall keeps 20 drills and M3 wants 80 (8 of those 60 minutes).
- **The launch yard holds** (`modules/tests/launch.fk`): four silos, one LowDensity, two Processors and eight fuel cells send 58 an hour on the bench without productivity research, on free plates, ore and fluids. They burn 140 crude a second, more than all M10 had been given; now 220 is, with speed modules in the pumpjacks (*estimated*).
- **Launches**: Ram as flown weighs about 530, with piercing rounds 410, not 170. The planets' stages were lengthened to what one silo can send.

| stages | standing |
|---|---|
| F1 to F6 | **played in a chain from the kit**, twice now with the same minutes. F6 saved at 3:03:40 |
| M1: far iron | **played from F6** twice: 57 minutes, saved at 4:15:50 |
| M2: the raid | **played from M1**: turrets, rounds and research by the base, four nest clusters fought; saved at 5:35:10. Part of one was left |
| M0: the reactor's other half | **played from M2**: 50 seconds |
| M3: far copper and coal | **played from M2**: 2 hours 2 minutes with 40 robots, standing at 7:37:40; then **1,861 copper plates a minute** (31 a second). After eight minutes the plate belts were full, since nothing takes them yet, and biters began to take the mine apart: nests had grown back in new places during the build |
| M4: rocket parts, robots, silo | **whole-base test** on M1 with M3 and stand-ins S7 to S9: 18 structures and 17 to 19 processing units a minute, with rocket fuel to match, while the robot works beside them filled its chest of 50 robots; on the drawing before the last coal drills **a finished rocket stood in the silo**. Not built from ghosts yet (`m4.plan` is written, never played) |
| M10, M12: LowDensity, Processors, Quantum, FusionPlant | modules on the **bench**; the stages round them *estimated* |
| M7, M8, M12: Vulcanus, Fulgora, Aquilo | Spine's works **measured free on our map's planets**; nothing of our own drawn |
| L1: science at full work | **played from M1**: 6 minutes, saved at 4:22 |
| R1: robot works, home's oil on advanced refining | **played from L1**: 116 robots at 5:00, 160 at 5:07; plastic tripled |
| M5, M6, M9, M8b, M11, M13, B2, L2 | *estimated*, nothing sited |
| B1: the voyage | the ship built and loaded free: **from Nauvis by Fulgora and Aquilo to the edge in 86.5 minutes, 2 of 2 with every railgun, gun and bay and the whole floor** |

## The ship
`notes/ship.md` has every flight, what killed the older ones and what cured it. Ram as it stands: `python3.12 keystone/ship/ram.py --bow --spread --walls` (`ramlw`). Load and research: `ship/loads.sh`.
- The last leg alone with **piercing rounds** instead of uranium (PLOAD): **3 of 3 whole**. They can be pressed aboard at 6 kg each; a finished uranium magazine weighs 40.
- **A lean hull** (`--lean`, 2,336 floor instead of 3,780, some 30 launches less): 3 of 3 arrived, but with 9 to 12 of 20 railguns. It saves launches at the cost of margin; not adopted
- Its price as flown: hull 112 launches, spares 111, ammunition as materials 126 for railguns and rockets, uranium magazines 180 more. With piercing rounds about 56 in their place.
- Not drawn: making ammunition aboard, its power (S5) and its thruster fluids (S6).

## What to do next
In no order; the plan is open from both ends.
- ~~L1 and R1~~: both played, see `cards.md`. As it looked before: Join M1's belts (156..159,92) to the bus, labs, SwarmWorks. Looked at, not drawn: the old iron trunk carries plates on one lane only,
  and a belt coming down on 100,96 would fill the other (row 96 from the west is free to it). M1's belts are shut in by M3's columns on the west (153..155), so the way out is south, off M2's belt at x 159. Moving M3's columns before M3 is built would open a shorter one.
- **A standing guard for the far copper.** Free test: six stands of twelve turrets (`guard_free.plan`) kept every belt and drill for 50 minutes, but the mine was idle for most of it. Not a stage yet.
- **M4 from ghosts** (`m4.plan`, never played). Concrete and the silo's own maker are not drawn.
- **What feeds the launch yard**: 13 iron, 21 copper, 4.5 plastic and 89 light oil a second at one place. Foundries and refineries for it are arithmetic.
- **The planets** (`notes/planets.md`). Spine's works put down free: Vulcanus 36 packs a minute and Fulgora 17, enough for our bill; Aquilo 4, held by one brine well, and 24 with brine to spare. To draw: beacons at Aquilo's three wells and a
  power source to carry them. Landing, fighting and hours of building are still guesses.
- **Ram aboard**: fluids, power, ammunition works. Quantum with six plants made 414 in its first 12 minutes on the bench, so Ram's 3,750 or so take under two hours; what feeds it on Aquilo is not drawn.

## Known gaps
- M2 makes no military packs, which the ship's research needs from M11 on. Stone for them is not drawn either.
- In M2's play a cluster was left at 471..483,-256..-250; `make_raid.py` has had a further stand for it since, not played.
- M3 and M4 are compiled on `m1.json` with M2's files kept off, not on a reading of M3's base.
- The compile calls eight hands of BlueCircuits short. It is their ceiling at full speed, above what the stage needs.

## On another machine
`keystone/setup.sh`, then `export FK_FACTORIO=$HOME/factorio-2.1.28/factorio/bin/x64/factorio FK_CHECKPOINT_HOURS=0` (the second keeps every checkpoint: a play deletes old ones otherwise) in each shell. Saves live in `.game/`, not in git. To have them again, about 45 minutes of real time:
`keystone/lab/chain.sh BENCH` (F1 to F6), then `fk sim play keystone/m1.plan` (5 minutes), `m2.plan` (6), `m3.plan` (13), each with `--fresh --background --folder .game/BENCH`.
`m1.json` is the reading M0, M2, M3 and M4 are compiled on (`make_m0.py`, `make_m2.py`, `make_m3.py`, `make_m4w.py`, `make_m4c.py`, `make_m4.py`). The free tests: `m3_free.plan`, `m4_free.plan`, `raid.plan` (on the save `m3` that `m3_free.plan` leaves; the real `m3.plan` writes a save of the same name, so use another bench), `guard_free.plan`.
Ships: `lab/voyage.py`, and `lab/duel.sh` for the hard stretch alone in 40 seconds.
