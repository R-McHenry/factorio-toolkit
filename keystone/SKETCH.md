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
| **L1** | Science at full work: 18 more labs, M1's iron onto the old bus, a third copper shelf | 4.3 to 4.5 | lab 0.3, copper 1.5 | power 2 | labs-30 |  |  | labs beside the twelve, at 84..114,150; M1's iron onto the old bus | LabRow, Shelf. Played from ghosts in 6 minutes: red, green and blue 30 a minute; the blue only while red circuits lasted, until R1's refinery |
| **R1** | A robot works, and home's oil through its one advanced refinery | 4.5 to 5.1 | - | iron 2, copper 1.3, steel 0.25, power 3 | robots-100 |  |  | 110,-52; iron off L1's line, copper off the near trunk | SwarmWorks. Played from ghosts: 98 robots 33 minutes after L1's save |
| **M2** | The raid: turrets, rounds, the spider; standing guards | 5.1 to 6.5 | - | iron 0.5, power 1 | mines walls armed-spider land-cleared |  | 350 | works at 140,172; four nest clusters round 480,-44 to 410,-235 | GunWorks. Played from R1: seven clusters down, the base whole, 75 turrets left for the copper field, 4:59 to 6:31 |
| **M3** | Far copper and its smelters; the seven wells; stone | 6.5 to 7.2 | copper 30, coal 15, stone 8 | power 15 | lubricant all-oil |  | 900 | 521,-164; 375,-165; smelters 165..188,-19..14. Stone at 377,315 not drawn | Mine, SmeltRow. Played from ghosts: 2 h 2 min with 40 robots, 40 min with 174 and the mall stocked ahead; 31 copper a second |
| M4 | Rocket parts on plain machines: structures, blue circuits, rocket fuel, 0.3 a second each | 7.2 to 8.2 | lds 0.3, pu 0.3, rf 0.3 | iron 11, copper 18, coal 1.5, crude 60, power 20 | processing-units modules |  | 1000 | 170..316, 92..245; its own seven wells | BlueCircuits, Structures, RocketFuel, Refinery3: 0.37, 0.3 and 0.3 a second measured on M1's base with M3, put down free |
| M5a | The fuel works: uranium and cells for the kit's reactors, whose own 100 are gone by hour 12 | 8.2 to 9.0 | cells 0.01 | power 3 | cells |  | 150 | uranium 418,96; acid from M4's at 296,150 along row 151 | Spine's uranium works; our way there drawn (make_m5a.py). Four centrifuges to be made by hand of a bench |
| M5 | Lasting power: four reactors | 9.0 to 13.0 | power 480 | power 2 | nuclear |  | 800 | 443,63, by the eastern lake | Spine's plant: 4 reactors, 48 exchangers, 96 turbines, 196 heat pipes, some 21,000 plates and parts for its first half |
| M6 | First silo, white science, the first freighter | 8.2 to 10.2 | white 0.5, launch 0.0064 | lds 0.28, pu 0.28, rf 0.28, power 6 | silo freighters space | 33 | 3000 | 286,178 | Silo (drawn in m4.fk); Spine's Lantern (261 floor, 7 launches) and Swallow (908 floor, 24), two starter packs. Four productivity modules in the silo: 43 of each part a launch, one in 156 s: 1.5 hours |
| M7 | Vulcanus | 10.2 to 14.2 | metal 0.6, tungsten 0.3 | - | foundries tungsten | 30 | 1000 | Spine's site, 4,-85 | Spine's works put down free: 36 packs a minute, 18 launches and the silo's parts |
| M8 | Fulgora | 10.2 to 14.2 | electro 0.29, holmium 0.6 | - | em-plants superconductor holmium-known | 30 | 1000 | Spine's site, -46,-104 | Spine's works put down free: 17 packs a minute, 24 launches and the silo's parts |
| M9 | Gleba | 10.2 to 15.8 | agri 0.5, carbonfibre 0.4 | - | biolab-eggs bioflux carbon-known | 30 | 1500 | its own | served by the one freighter too: its trips take minutes, its loads hours of launching |
| M8b | The second far oil, the next iron field, five times the coal | 7.2 to 8.5 | iron 30, coal 52 | power 10 |  |  |  | -202,-618 (4.6M); 460,-224 |  |
| M10 | Home rebuilt with foundries and plants: purple and yellow for the first time, 60 of each pack | 14.2 to 16.7 | iron 50, copper 45, lds 0.8, pu 1.17, rf 0.8, launch 0.016, red 0.5, green 0.5, blue 0.5, purple 1, yellow 1, white 0.5, steel 5, crude 276, military 0.5 | iron 39, copper 42, stone 2.5, crude 220, coal 48, power 172 | four-silos beacons electric-furnaces pumpjack-modules | 10 | 1500 | beside the silos; the bus's south | LowDensity (0.85/s measured), 2 x Processors, RocketFuel, four silos: benched together, 58 launches an hour on 13 iron, 21 copper and 140 crude a second |
| M11 | Biolabs | 16.7 to 17.4 | lab 1 | power 20 | biolabs |  | 4500 | where the labs were |  |
| M12 | A ship for Aquilo, and Aquilo | 17.4 to 20.9 | cryo 0.4, lithium 0.8, quantum 0.55, power 100 | pu 0.2 | quantum fusion | 70 | 10000 | Spine's site at 0,0; brine at 79..92, 2..17 | FusionPlant (100 MW measured), Quantum<6> (414 in the first 12 minutes on the bench); Spine's works with brine to spare: 24 packs a minute, 31 launches and concrete, silo. Lithium only with speed-2 modules and four beacons at each of three brine wells |
| M13 | The ship's research | 20.9 to 22.9 | - | - | railgun edge-known |  | 12500 | the biolabs |  |
| B2 | The shipyard: Ram built and loaded | 22.9 to 24.9 | - | lds 0.61, pu 0.61 | ram | 410 |  | over Nauvis | Ram: 3,780 floor, 20 railguns; its own power, fluids and ammunition not drawn |
| B1 | The voyage | 24.9 to 26.9 | - | - | THE-EDGE |  |  | Fulgora, Aquilo, the edge | flown whole from Nauvis: 86.5 minutes, 2 of 2 without a loss, on stand-ins S1 to S6 |

**It ends at hour 27** with 613 launches and 39,485 units of research.

## Holes the check finds: 6

- M3 (Far copper and its smelters; the seven wells; stone): power is short by 4.6 a second from hour 7.2
- M4 (Rocket parts on plain machines: structures, blue circuits, rocket fuel, 0.3 a second each): power is short by 25 a second from hour 8.2
- M8b (The second far oil, the next iron field, five times the coal): power is short by 35 a second from hour 8.5
- M5a (The fuel works: uranium and cells for the kit's reactors, whose own 100 are gone by hour 12): power is short by 38 a second from hour 9.0
- M6 (First silo, white science, the first freighter): power is short by 44 a second from hour 10.2
- crude: from hour 5.4 to 7.2 the wells fall short of the 22 a second asked for, by 5 at worst
