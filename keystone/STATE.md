# State of Keystone, 24 December 2026, evening

The goal is in `GOAL.md`, facts and fair play in `REFERENCE.md`. This says what stands. **Played**: a game ran it from ghosts on what the stages before it had made. **Bench**: alone, or on lent goods. *Estimated*: arithmetic. The real run has not been started.

## Where the played chain has got to
Every line from ghosts, on its own goods, from the save of the line above (`lab/stages.sh .game/run l1:l1b r1:r1 m3:m3b m4:m4s m8:m8b m5a:m5a`).

| stage | stands at | what it gave |
|---|---|---|
| F1 to F6, M1 | 3:04, 4:16 | from the kit; the far iron |
| L1 | 4:26 | 30 labs, both lanes of M1's iron on the old bus (850 to 1,400 plates a minute), the gun works |
| R1 and the ring | 5:25 | robots at 6 to 8 a minute, home's oil through one advanced refinery (plastic tripled), 44 stands of four turrets round home |
| M3 and M0 | 6:22 | the road's nests cleared by creeping from port to port, the far copper and coal, the reactor's other half |
| M4 | 7:18 | structures, processing units and rocket fuel; the silo's goods; a second ring; 30 carrier robots |
| the silo | 7:43 | a rocket stands ready some ten minutes later |

**M6 on the bench**, from M4's own save with only the platform floor lent: starter pack, launch, Spine's Lantern whole in orbit after seven launches, 30 white packs a minute, the landing pad, and white packs in every lab.

## What the plays overturned today
- **The raid is out.** It hung on the kit's one spider, which died twice where it had passed twice. M3 now brings fourteen stands of its own and creeps to the nests from roboport to roboport (`make_creep.py`): 40 minutes less.
- **Home needs a closed ring before hour 5** (`make_ring.py`). Scattered stands lost the base at hour 8.
- **The kit's reactor stops at fifty spent cells**, hour 9.4, and its hundred cells last to about hour 12: a hand takes the spent ones out, and the fuel works (M5a) are due before the big plant (M5).
- **Platform floor is steel**: 22,000 for the station and the first freighter. Hence M8b, the floor works on the second iron field, before M6.
- **Oil runs down** 12 % an hour of pumping; from M10 on nearly all of it has to come from coal.
- **L2 is dropped**: the labs are ahead. They stand idle from about 7:30 until white packs come, unless military packs are made before (not drawn).

## The hand plan
`sketch.py` holds the run as data and checks needs, flows, oil hour by hour, launches, research, packs, fuel cells; it writes `SKETCH.md`: about 26 hours, 613 launches, one small hole (home's oil between R1 and M3).
`make_run.py` joins the stages' plans into one, `run.plan`; `make_run.py l1 m6` gives the stretch from M1's save to white science. It loads and starts; not played through yet.

| stages | standing |
|---|---|
| M8b: iron field 2, steel, platform floor | drawn and compiled (`make_m8.py`, `make_m8t.py`); being played |
| M5a: uranium and fuel cells | drawn (`make_m5a.py`, Spine's works); not played |
| M6 | station and pad on the bench; the freighter is Spine's Swallow (861 floor, 24 launches), not tried |
| M10, M12: LowDensity, Processors, Quantum, FusionPlant | modules on the **bench** |
| M7, M8, M12: Vulcanus, Fulgora, Aquilo | Spine's works **measured free on our map's planets** (`notes/planets.md`) |
| M5, M9, M10, M11, M13, B2 | *estimated* |
| B1: the voyage | the ship built and loaded free: **from Nauvis by Fulgora and Aquilo to the edge in 86.5 minutes, 2 of 2** |

## The ship
`notes/ship.md` has every flight, what killed the older ones and what cured it. Ram as it stands: `python3.12 keystone/ship/ram.py --bow --spread --walls` (`ramlw`). Load and research: `ship/loads.sh`.
- The last leg alone with **piercing rounds** instead of uranium (PLOAD): **3 of 3 whole**. They can be pressed aboard at 6 kg each; a finished uranium magazine weighs 40.
- **A lean hull** (`--lean`, 2,336 floor instead of 3,780, some 30 launches less): 3 of 3 arrived, but with 9 to 12 of 20 railguns. It saves launches at the cost of margin; not adopted
- Its price as flown: hull 112 launches, spares 111, ammunition as materials 126 for railguns and rockets, uranium magazines 180 more. With piercing rounds about 56 in their place.
- Not drawn: making ammunition aboard, its power (S5) and its thruster fluids (S6).

## What to do next
- Play M8b and M5a to the end; then `run_l1.plan` in one go, which shows what the joins between the stages hide.
- The freighter and Vulcanus from our own silo: landing, first power, the works by launches.
- M5, the big plant (Spine's `nuclear.fkp`, 480 MW): needed by M10 at about hour 16.
- Military packs for the idle labs: some 3,000 units of the ship's bill take only red, green, blue and military.
- Gleba, M10 and what feeds the launch yard are still arithmetic. Ram's own fluids, power and ammunition works are not drawn.

## Known gaps
- M3, M4 and all after are compiled on `m1.json` with each other's files kept off, not on a reading of the base as it stands.
- `m2.plan` and `raid.plan` are the old raid; nothing uses them. `make_raid.py` still writes the ring and the tours into the stages' plans.

## On another machine
`keystone/setup.sh`, then `export FK_FACTORIO=$HOME/factorio-2.1.28/factorio/bin/x64/factorio FK_CHECKPOINT_HOURS=0` (the second keeps every checkpoint: a play deletes old ones otherwise) in each shell. Saves live in `.game/`, not in git. To have them again, about 45 minutes of real time:
`keystone/lab/chain.sh BENCH` (F1 to F6), then `fk sim play keystone/m1.plan --fresh --background --folder .game/BENCH` (to its save `m1`), then `keystone/lab/stages.sh .game/BENCH l1:l1b r1:r1 m3:m3b m4:m4s m8:m8b m5a:m5a` (some 15 minutes).
`m1.json` is the reading M0, M2, M3 and M4 are compiled on (`make_m0.py`, `make_m2.py`, `make_m3.py`, `make_m4w.py`, `make_m4c.py`, `make_m4.py`). The free tests: `m3_free.plan`, `m4_free.plan`, `raid.plan` (on the save `m3` that `m3_free.plan` leaves; the real `m3.plan` writes a save of the same name, so use another bench), `guard_free.plan`.
Ships: `lab/voyage.py`, and `lab/duel.sh` for the hard stretch alone in 40 seconds.
