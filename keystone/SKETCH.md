# The whole run, in one sketch

Written by `sketch.py`, which holds the data and checks it. Rates are items a second. **Bold ids have been played or measured**; the rest are estimates, good to a factor of two.

| | stage | hours | gives | draws | opens | launches | research | where | modules drawn |
|---|---|---|---|---|---|---|---|---|---|
| **F1** | Opening from the kit | 0.0 to 0.3 | iron 1.5, copper 0.5, power 20 | power 0.5 | robots reach-home drills |  |  | round 8,8 | opening |
| **F2** | Near fields smelt in place | 0.3 to 0.6 | iron 3.1, copper 1.6, coal 1.5 | iron 1.5, copper 0.5, coal 0.4, power 1.6 | bus |  |  | the near fields | Shelf, Tap, FromStock |
| **F3** | Mall | 0.6 to 1.1 | - | power 0.5 | mall-basic |  |  | bus, slot 1 west | FirstMall |
| **F4** | Second shelves; red and green; labs | 1.1 to 1.5 | iron 3.1, copper 1.9, red 0.5, green 0.5, lab 0.2 | iron 3.75, copper 1.25, coal 0.4, power 2.5 | labs steel-known |  | 100 | bus, slot 2 west | RedGreen, LabRow |
| **F5** | Steel, brick, stone | 1.5 to 1.9 | steel 0.5, brick 0.5, stone 0.5 | power 0.5 | poles mall-steel |  | 200 | 118,141 and the near quarry | SmeltRow |
| **F6** | Oil, red circuits, blue science | 1.9 to 3.1 | blue 0.5, coal 1 | iron 0.8, copper 1.7, steel 0.5, crude 22, power 6, coal 0.7 | oil plastic redcircuits roboports acid |  | 885 | wells at 11,-10; x 46..151, y 62..89 | OilWorks, RedCircuits, BluePacks, PortWorks |
| M0 | The reactor's other half | 3.1 to 3.3 | power 20 | - |  |  |  | beside the kit's plant: 2 of its exchangers and 4 of its turbines are left in the store | drawn (m0.fk), not played |
| **M1** | Far iron; ports; a real smelter; robots | 3.3 to 4.3 | iron 27, steel 1 | iron 5, power 12, coal 0.7 | reach-east robots-many |  | 100 | 275,-67; smelters at the bus head |  |
| M2 | The raid: turrets, rounds, the spider | 4.3 to 5.7 | - | iron 0.5, power 1 | mines walls armed-spider land-cleared |  | 350 | works at 140,172; four nest clusters round 480,-44 to 410,-235 | GunWorks; the raid (make_raid.py), all four clusters in 40 minutes in rehearsal. |
| L1 | Science at full work: 18 more labs, M1's iron onto the old bus, a third copper shelf | 4.3 to 4.8 | lab 0.3, copper 1.5 | power 2 | labs-30 |  |  | labs beside the twelve; a join of M1's belts at 156..159,92 to the bus at 100,96; the near copper | LabRow, Shelf (finished modules); nothing sited |
| R1 | A robot works, before anything large | 4.8 to 5.7 | - | iron 2, copper 1.3, steel 0.25, crude 20, power 3 | robots-100 |  |  | not sited: plates and steel from the bus, the spare crude and water of F6 | SwarmWorks: 100 robots in 30 minutes, benched. Its building time is a guess, and it must run beside M2 |
| M5 | Lasting power: uranium and the first four reactors | 4.3 to 5.5 | power 480 | power 5 | nuclear |  | 450 | uranium 418,96; the lake east of it |  |
| M3 | Far copper and its smelters; the seven wells; stone | 5.7 to 6.7 | copper 30, coal 15, stone 8 | power 15 | lubricant all-oil |  | 900 | 521,-164; 375,-165; smelters 165..188,-19..14. Stone at 377,315 not drawn | Mine, SmeltRow. Played from ghosts: 2 h 2 min with 40 robots, 60 min with 100 (60 of them a stand-in); 31 copper a second |
| L2 | Red, green and blue doubled, 60 labs | 6.7 to 7.7 | lab 0.5, red 0.5, green 0.5, blue 0.5 | iron 9.75, copper 5, crude 30, power 8 | labs-60 |  |  | new bus | RedGreen, BluePacks, RedCircuits, LabRow (finished modules); nothing sited |
| M4 | Rocket parts on plain machines: structures, blue circuits, rocket fuel, 0.3 a second each | 6.7 to 7.7 | lds 0.3, pu 0.3, rf 0.3 | iron 11, copper 18, coal 1.5, crude 60, power 20 | processing-units modules |  | 1000 | 170..316, 92..245; its own seven wells | BlueCircuits, Structures, RocketFuel, Refinery3: 0.37, 0.3 and 0.3 a second measured on M1's base with M3, put down free |
| M6 | First silo, white science, two freighters | 7.7 to 8.9 | white 0.5, launch 0.0055 | lds 0.28, pu 0.28, rf 0.28, power 6 | silo freighters space | 10 | 3000 | 286,178 | Silo (drawn in m4.fk) |
| M7 | Vulcanus | 8.9 to 12.5 | metal 0.6, tungsten 0.3 | - | foundries tungsten | 30 | 1000 | Spine's site, 4,-85 | Spine's works put down free: 36 packs a minute, 18 launches and the silo's parts |
| M8 | Fulgora | 8.9 to 12.5 | electro 0.29, holmium 0.6 | - | em-plants superconductor holmium-known | 30 | 1000 | Spine's site, -46,-104 | Spine's works put down free: 17 packs a minute, 24 launches and the silo's parts |
| M9 | Gleba | 8.9 to 14.0 | agri 0.5, carbonfibre 0.4 | - | biolab-eggs bioflux carbon-known | 30 | 1500 | its own |  |
| M8b | The second far oil and the next iron field | 8.9 to 9.9 | iron 30 | power 10 |  |  |  | -202,-618 (4.6M); 460,-224 |  |
| M10 | Home rebuilt with foundries and plants: purple and yellow for the first time, 60 of each pack | 12.5 to 15.0 | iron 50, copper 45, lds 0.8, pu 1.17, rf 0.8, launch 0.016, red 0.5, green 0.5, blue 0.5, purple 1, yellow 1, white 0.5, steel 5, crude 60, military 0.5 | iron 39, copper 42, stone 2.5, crude 220, power 165 | four-silos beacons electric-furnaces pumpjack-modules | 10 | 1500 | beside the silos; the bus's south | LowDensity (0.85/s measured), 2 x Processors, RocketFuel, four silos: benched together, 58 launches an hour on 13 iron, 21 copper and 140 crude a second |
| M11 | Biolabs | 15.0 to 15.7 | lab 1 | power 20 | biolabs |  | 4500 | where the labs were |  |
| M12 | A ship for Aquilo, and Aquilo | 15.7 to 19.2 | cryo 0.4, lithium 0.8, quantum 0.55, power 100 | pu 0.2 | quantum fusion | 70 | 10000 | Spine's site at 0,0; brine at 79..92, 2..17 | FusionPlant (100 MW measured), Quantum<6> (414 in the first 12 minutes on the bench); Spine's works with brine to spare: 24 packs a minute, 31 launches and concrete, silo. Lithium only with speed-2 modules and four beacons at each of three brine wells |
| M13 | The ship's research | 19.2 to 21.2 | - | - | railgun edge-known |  | 12500 | the biolabs |  |
| B2 | The shipyard: Ram built and loaded | 21.2 to 23.2 | - | lds 0.61, pu 0.61 | ram | 410 |  | over Nauvis | Ram: 3,780 floor, 20 railguns; its own power, fluids and ammunition not drawn |
| B1 | The voyage | 23.2 to 25.2 | - | - | THE-EDGE |  |  | Fulgora, Aquilo, the edge | flown whole from Nauvis: 86.5 minutes, 2 of 2 without a loss, on stand-ins S1 to S6 |

**It ends at hour 25** with 590 launches and 38,985 units of research.

## Holes the check finds: 3

- crude: from hour 4.8 to 6.7 the wells fall short of the 22 a second asked for, by 22 at worst
- crude: from hour 8.2 to 10.0 the wells fall short of the 112 a second asked for, by 25 at worst
- crude: from hour 15.1 to 25.3 the wells fall short of the 272 a second asked for, by 218 at worst
