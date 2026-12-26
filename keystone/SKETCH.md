# The whole run, in one sketch

Written by `sketch.py`, which holds the data and checks it. Rates are items a second. **Bold ids have been played or measured**; the rest are estimates, good to a factor of two.

| | stage | hours | gives | draws | opens | launches | research | where | modules drawn |
|---|---|---|---|---|---|---|---|---|---|
| **F1** | Opening from the kit | 0.0 to 0.3 | iron 1.5, copper 0.5, power 20 | power 0.5 | robots reach-home drills |  |  | round 8,8 | opening |
| **F2** | Near fields smelt in place | 0.3 to 0.6 | iron 3.1, copper 1.6, coal 1.5 | iron 1.5, copper 0.5, coal 0.4, power 1.6 | bus |  |  | the near fields | Shelf, Tap, FromStock |
| **F3** | Mall | 0.6 to 1.1 | - | power 0.5 | mall-basic |  |  | bus, slot 1 west | FirstMall |
| **F4** | Second shelves; red and green; labs | 1.1 to 1.5 | iron 3.1, copper 1.9, red 0.5, green 0.5, lab 0.2 | iron 3.75, copper 1.25, coal 0.4, power 2.5 | labs steel-known |  | 100 | bus, slot 2 west | RedGreen, LabRow |
| **F5** | Steel, brick, stone | 1.5 to 1.9 | steel 0.5, brick 0.5, stone 0.5 | power 0.5 | poles mall-steel |  | 200 | 118,141 and the near quarry | SmeltRow |
| **F6** | Oil, red circuits, blue science | 1.9 to 3.1 | blue 0.5, coal 1 | iron 0.8, copper 1.7, steel 0.5, crude 22, power 2, coal 0.7 | oil plastic redcircuits roboports acid |  | 885 | wells at 11,-10; x 46..151, y 62..89 | OilWorks, RedCircuits, BluePacks, PortWorks |
| M0 | The reactor's other half | 3.1 to 3.3 | power 20 | - |  |  |  | beside the kit's plant: 2 of its exchangers and 4 of its turbines are left in the store | drawn (m0.fk), not played |
| **M1** | Far iron; ports; a real smelter; robots | 3.3 to 4.3 | iron 27, steel 1 | iron 5, power 3, coal 0.7 | reach-east robots-many |  | 100 | 275,-67; smelters at the bus head |  |
| **L1** | Science at full work: 18 more labs, M1's iron onto the old bus, a third copper shelf | 4.3 to 4.5 | lab 0.3, copper 1.5 | power 1 | labs-30 |  |  | labs beside the twelve, at 84..114,150; M1's iron onto the old bus | LabRow, Shelf. Played from ghosts in 6 minutes: red, green and blue 30 a minute; the blue only while red circuits lasted, until R1's refinery |
| **R1** | A robot works, and home's oil through its one advanced refinery | 4.5 to 5.1 | - | iron 2, copper 1.3, steel 0.25, power 1.5 | robots-100 |  |  | 110,-52; iron off L1's line, copper off the near trunk | SwarmWorks. Played from ghosts: 98 robots 33 minutes after L1's save |
| P1 | Ports before science: a bench for them on all red circuits; blue stands | 4.3 to 4.7 | port 0.0111, copper 4.5 | iron 5.1, copper 2.5, blue 0.5, power 2 | ports-made |  |  | at F6's red circuits | not drawn: one plain bench makes 540 an hour; three more copper shelves at the near field. First an arm east to the seven wells and the far copper, then to the great field at 922,-247, then the ground between |
| M2 | Mines: explosives, land-mine, their works; a hundred military packs | 4.7 to 5.2 | mine 0.28 | iron 0.4, coal 0.1, power 0.5 | mines land-cleared |  | 270 | beside the oil | make_mines.py works() makes 3,600 an hour. 270 red and green packs, 100 military, no blue. The ring of guns is out |
| **M3** | Far copper and its smelters; stone | 5.2 to 6.1 | copper 30, coal 15, stone 8 | power 4 | lubricant all-oil |  | 900 | 521,-164; smelters 165..188,-19..14. Stone at 377,315 not drawn | Mine, SmeltRow. Played from ghosts: 2 h 2 min with 40 robots, 40 min with 174 and the mall stocked ahead; 31 copper a second |
| O1 | The seven wells, first of all the ground the ports reach | 5.2 to 5.6 | - | power 1 | wells |  |  | 375,-165 | Spine's pumpjacks; its refinery is M4's, brought forward |
| P2 | A second line of ports twice the first, on the seven wells, and blue science again | 5.6 to 6.1 | port 0.0222, blue 0.5 | iron 10, copper 5, crude 22, power 4 |  |  |  | beside the wells' refinery | not drawn: 8 plain benches of red circuits, 2 green, 3 cable, 1 gears, 1 ports, 2 plastic plants, 10 steel furnaces |
| C1 | The great copper field: 7.6 million, held long before it is wanted | 6.1 to 7.6 | copper 30 | power 8 | copper-for-good |  |  | 922,-247; the arm of P1 has stood since hour 5 | make_eastcopper.py's mine and belt, on ground that is ours |
| M8b | The second far oil, the next iron field, five times the coal | 5.2 to 6.5 | iron 30, coal 52 | power 6 |  |  |  | -202,-618 (4.6M); 460,-224 |  |
| W1 | Steam at the new coal: 34 boilers, 67 engines | 6.5 to 6.9 | power 60 | coal 15 |  |  |  | 460,-224 | not drawn. The kit's reactor has forty megawatts, and every port idles at fifty kilowatts: 500 of them are 25 |
| PI | Five hundred ports idling | 6.9 to 7.0 | - | power 25 |  |  |  | everywhere |  |
| M4 | Rocket parts on plain machines: structures, blue circuits, rocket fuel, 0.3 a second each | 6.9 to 7.9 | lds 0.3, pu 0.3, rf 0.3 | iron 11, copper 18, coal 1.5, crude 60, power 6 | processing-units modules |  | 1000 | 170..316, 92..245; its own seven wells | BlueCircuits, Structures, RocketFuel, Refinery3: 0.37, 0.3 and 0.3 a second measured on M1's base with M3, put down free |
| M5a | The fuel works: uranium and cells for the kit's reactors, whose own 100 are gone by hour 12 | 7.9 to 8.7 | cells 0.01 | power 3 | cells |  | 150 | uranium 418,96; acid from M4's at 296,150 along row 151 | Spine's uranium works; our way there drawn (make_m5a.py). Four centrifuges to be made by hand of a bench |
| M5 | Lasting power: four reactors | 8.7 to 12.7 | power 480 | power 2 | nuclear |  | 800 | 443,63, by the eastern lake | Spine's plant: 4 reactors, 48 exchangers, 96 turbines, 196 heat pipes, some 21,000 plates and parts for its first half |
| M6 | First silo, white science, the first freighter | 7.9 to 9.9 | white 0.5, launch 0.0064 | lds 0.28, pu 0.28, rf 0.28, power 3 | silo freighters space | 33 | 3000 | 286,178 | Silo (drawn in m4.fk); Spine's Lantern (261 floor, 7 launches) and Swallow (908 floor, 24), two starter packs. Floor is steel, 20 a piece: 20,000 for both, 6 a second out of 48 furnaces for an hour. Four productivity modules in the silo: 43 of each part a launch, one in 156 s: 1.5 hours |
| M7 | Vulcanus | 9.9 to 13.9 | metal 0.6, tungsten 0.3 | - | foundries tungsten | 30 | 1000 | Spine's site, 4,-85 | Spine's works put down free: 36 packs a minute, 18 launches and the silo's parts |
| M8 | Fulgora | 9.9 to 13.9 | electro 0.29, holmium 0.6 | - | em-plants superconductor holmium-known | 30 | 1000 | Spine's site, -46,-104 | Spine's works put down free: 17 packs a minute, 24 launches and the silo's parts |
| M9 | Gleba | 9.9 to 15.5 | agri 0.5, carbonfibre 0.4 | - | biolab-eggs bioflux carbon-known | 30 | 1500 | its own | served by the one freighter too: its trips take minutes, its loads hours of launching |
| M10 | Home rebuilt with foundries and plants: purple and yellow for the first time, 60 of each pack | 13.9 to 16.4 | iron 50, copper 45, lds 0.8, pu 1.17, rf 0.8, launch 0.016, red 0.5, green 0.5, blue 0.5, purple 1, yellow 1, white 0.5, steel 5, crude 276, military 0.5 | iron 39, copper 42, stone 2.5, crude 220, coal 48, power 172 | four-silos beacons electric-furnaces pumpjack-modules | 10 | 1500 | beside the silos; the bus's south | LowDensity (0.85/s measured), 2 x Processors, RocketFuel, four silos: benched together, 58 launches an hour on 13 iron, 21 copper and 140 crude a second |
| M11 | Biolabs | 16.4 to 17.1 | lab 1 | power 20 | biolabs |  | 4500 | where the labs were |  |
| M12 | A ship for Aquilo, and Aquilo | 17.1 to 20.6 | cryo 0.4, lithium 0.8, quantum 0.55, power 100 | pu 0.2 | quantum fusion | 70 | 10000 | Spine's site at 0,0; brine at 79..92, 2..17 | FusionPlant (100 MW measured), Quantum<6> (414 in the first 12 minutes on the bench); Spine's works with brine to spare: 24 packs a minute, 31 launches and concrete, silo. Lithium only with speed-2 modules and four beacons at each of three brine wells |
| M13 | The ship's research | 20.6 to 22.6 | - | - | railgun edge-known |  | 12500 | the biolabs |  |
| B2 | The shipyard: Ram built and loaded | 22.6 to 24.6 | - | lds 0.61, pu 0.61 | ram | 410 |  | over Nauvis | Ram: 3,780 floor, 20 railguns; its own power, fluids and ammunition not drawn |
| B1 | The voyage | 24.6 to 26.6 | - | - | THE-EDGE |  |  | Fulgora, Aquilo, the edge | flown whole from Nauvis: 86.5 minutes, 2 of 2 without a loss, on stand-ins S1 to S6 |

**It ends at hour 27** with 613 launches and 39,405 units of research.

## Holes the check finds: 5

- M6 (First silo, white science, the first freighter): iron is short by 4.9 a second while it runs
- crude: from hour 5.4 to 5.6 the wells fall short of the 22 a second asked for, by 1 at worst
- land: 214 thousand cells held at hour 6.1 (M3), 2.8 times the 75 built on; 5 is the least
- land: 214 thousand cells held at hour 6.1 (P2), 2.8 times the 75 built on; 5 is the least
- land: 348 thousand cells held at hour 6.5 (M8b), 3.7 times the 95 built on; 5 is the least

## Land and copper

Land is a stock like power, and a larger one: aimed at ten times what is built on, never under five. Copper: the plates used so far against what the fields inside our ground can give.

| hour | after | land held, thousand cells | built on | times | copper used, thousand plates | the fields give |
|---|---|---|---|---|---|---|
| 4.3 | M1 | 57 | 35 | 1.6 | 147 | 400 |
| 4.5 | L1 | 57 | 39 | 1.5 | 152 | 400 |
| 4.7 | P1 | 57 | 40 | 1.4 | 159 | 400 |
| 5.1 | R1 | 96 | 43 | 2.2 | 170 | 400 |
| 5.2 | M2 | 113 | 44 | 2.6 | 178 | 400 |
| 5.6 | O1 | 158 | 50 | 3.2 | 190 | 400 |
| 6.1 | M3 | 214 | 75 | 2.8 | 216 | 1,700 |
| 6.1 | P2 | 214 | 75 | 2.8 | 216 | 1,700 |
| 6.5 | M8b | 348 | 95 | 3.7 | 228 | 1,700 |
| 6.9 | W1 | 482 | 95 | 5.1 | 240 | 1,700 |
| 7.0 | PI | 516 | 95 | 5.4 | 243 | 1,700 |
| 7.6 | C1 | 717 | 109 | 6.6 | 262 | 9,300 |
| 7.9 | M4 | 818 | 129 | 6.3 | 283 | 9,300 |
| 8.7 | M5a | 1,086 | 134 | 8.1 | 309 | 9,300 |
| 9.9 | M6 | 1,489 | 138 | 10.8 | 480 | 9,300 |
| 12.7 | M5 | 1,840 | 150 | 12.3 | 575 | 9,300 |
| 13.9 | M7 | 1,840 | 150 | 12.3 | 816 | 9,300 |
| 13.9 | M8 | 1,840 | 150 | 12.3 | 816 | 9,300 |
| 15.5 | M9 | 1,840 | 150 | 12.3 | 972 | 23,250 |
| 16.4 | M10 | 1,840 | 180 | 10.2 | 1,048 | 23,250 |
| 17.1 | M11 | 1,840 | 184 | 10.0 | 1,421 | 23,250 |
| 20.6 | M12 | 1,840 | 184 | 10.0 | 2,046 | 23,250 |
| 22.6 | M13 | 1,840 | 184 | 10.0 | 2,565 | 23,250 |
| 24.6 | B2 | 1,840 | 184 | 10.0 | 3,795 | 23,250 |
| 26.6 | B1 | 1,840 | 184 | 10.0 | 3,795 | 23,250 |
