# State of Keystone, 24 December 2026, evening

The goal is in `GOAL.md`, facts and fair play in `REFERENCE.md`. This says what stands. **Played**: a game ran it from ghosts on what the stages before it had made. **Bench**: alone, or on lent goods. *Estimated*: arithmetic. The real run has not been started.

## Where the played chain has got to
All of it from ghosts, in one play of the joined plan from R1 on (`make_run.py l1 m7`, `lab/stages.sh`), each stage on what the ones before it had really made.

| stage | stands at | what it gave |
|---|---|---|
| F1 to F6, M1 | 3:04, 4:16 | from the kit; the far iron |
| L1 | 4:26 | 30 labs, both lanes of M1's iron on the old bus, the gun works |
| R1 and the ring | 5:00 | robots, home's oil through one advanced refinery, 44 stands of four turrets round home, the bench for chests |
| M3 and M0 | 6:07 to 6:23 | both nest clusters by the road struck from depots at the ports, the far copper and coal, the reactor's other half |
| arms | from 5:30 | military packs: brick cell, grenades, walls, a bench at the blue packs' belt |
| M4 | 6:48 to 6:59 | structures, processing units and rocket fuel; the second ring; 30 carriers |
| the silo | 7:35 | a rocket ten minutes later |
| M8b | 7:42, whole 8:07 | platform floor, 250 in stock and the belts full |
| M6 | station whole 8:25 | nine launches; white packs in the labs at 8:31 |
| the freighter | being played | on the bench whole after 30 launches |

**Vulcanus on the bench** (from the freighter's save, goods lent): landing, the first worm dead with the spider unhurt, the yard, the works of trip 2, trip 3 delivered. The second worm took its stand there; the cure (block out of reach, bait, bullet damage 5) is measured and drawn, not yet played in the plan. Fulgora's stage is drawn after it.

## What the plays overturned
- **The raid is out.** M3 creeps to the nests from roboport to roboport, a depot of turrets at the last port, blocks placed where the nests are when the order is given (`make_creep.py`, `lua/creep.lua`): 7 to 40 turrets a run.
- **Home needs a closed ring before hour 5** (`make_ring.py`), and one round of refills every ten minutes for as long as the run lasts, for those with fewer than four rounds only: a round that tops everybody up empties the store before a strike.
- **The mall was the hidden brake**: too much iron on its ring kept steel off, one slow hand emptied its goods belt, R1's splitters cut its copper and iron for half an hour. M4 comes thirty minutes earlier since.
- **Vulcanus needs no yellow science**: plain magazines, which the ship presses from plates, at bullet damage 5 and speed 4 (1,600 military packs).
- **The kit's reactor stops at fifty spent cells**, hour 9.4, and its hundred cells last to about hour 12: a hand takes the spent ones out, and the fuel works (M5a) are due before the big plant (M5).
- **Platform floor is steel**: 22,000 for the station and the first freighter. Hence M8b before M6.
- **Oil runs down** 12 % an hour of pumping; from M10 on nearly all of it has to come from coal.

## The hand plan
`sketch.py` holds the run as data and checks needs, flows, oil hour by hour, launches, research, packs, fuel cells; it writes `SKETCH.md`: about 26 hours, 613 launches, one small hole (home's oil between R1 and M3).
`make_run.py` joins the stages' plans into one, `run.plan`, now from the kit to Fulgora's works; `make_run.py l1 m7` gives a stretch. The sketch's hours are older than the table above.

| stages | standing |
|---|---|
| M5a: uranium and fuel cells | drawn (`make_m5a.py`, Spine's works); not played |
| M10, M12: LowDensity, Processors, Quantum, FusionPlant | modules on the **bench** |
| the works of Vulcanus, Fulgora, Aquilo | Spine's works **measured free on our map's planets** (`notes/planets.md`) |
| M5, M9, M10, M11, M13, B2 | *estimated* |
| B1: the voyage | the ship built and loaded free: **from Nauvis by Fulgora and Aquilo to the edge in 86.5 minutes, 2 of 2** |

## The ship
`notes/ship.md` has every flight, what killed the older ones and what cured it. Ram as it stands: `python3.12 keystone/ship/ram.py --bow --spread --walls` (`ramlw`). Load and research: `ship/loads.sh`.
- The last leg alone with **piercing rounds** instead of uranium (PLOAD): **3 of 3 whole**. They can be pressed aboard at 6 kg each; a finished uranium magazine weighs 40.
- **A lean hull** (`--lean`, 2,336 floor instead of 3,780, some 30 launches less): 3 of 3 arrived, but with 9 to 12 of 20 railguns. It saves launches at the cost of margin; not adopted
- Its price as flown: hull 112 launches, spares 111, ammunition as materials 126 for railguns and rockets, uranium magazines 180 more. With piercing rounds about 56 in their place.
- Not drawn: making ammunition aboard, its power (S5) and its thruster fluids (S6).

## What to do next
- See the freighter, then `m7.plan` and `fulgora.plan`, through from the play's own save.
- M5a has not been seen working (its big poles stood on cliffs; moved).
- M5, the big plant (Spine's `nuclear.fkp`, 480 MW): needed by M10 at about hour 16.
- Gleba, M10 and what feeds the launch yard are still arithmetic. Ram's own fluids, power and ammunition works are not drawn.

## Known gaps
- M3, M4 and all after are compiled on `m1.json` with each other's files kept off, not on a reading of the base as it stands.

## On another machine
`keystone/setup.sh`, then `export FK_FACTORIO=$HOME/factorio-2.1.28/factorio/bin/x64/factorio FK_CHECKPOINT_HOURS=0` (the second keeps every checkpoint: a play deletes old ones otherwise) in each shell. Saves live in `.game/`, not in git. To have them again, about 45 minutes of real time:
`keystone/lab/chain.sh BENCH` (F1 to F6), then `fk sim play keystone/m1.plan --fresh --background --folder .game/BENCH` (to its save `m1`), then `keystone/lab/stages.sh .game/BENCH l1:l1b r1:r1 m3:m3b m4:m4s m8:m8b m5a:m5a` (some 15 minutes).
`m1.json` is the reading M0, M2, M3 and M4 are compiled on (`make_m0.py`, `make_m2.py`, `make_m3.py`, `make_m4w.py`, `make_m4c.py`, `make_m4.py`). The free tests: `m3_free.plan`, `m4_free.plan`, `raid.plan` (on the save `m3` that `m3_free.plan` leaves; the real `m3.plan` writes a save of the same name, so use another bench), `guard_free.plan`.
Ships: `lab/voyage.py`, and `lab/duel.sh` for the hard stretch alone in 40 seconds.
