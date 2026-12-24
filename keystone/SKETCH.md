# The whole run, in one sketch

Written by `sketch.py`, which holds the data and checks it. Rates are items a second. **Bold ids have been played or measured**; the rest are estimates, good to a factor of two.

| | stage | hours | gives | draws | opens | launches | research | where | modules drawn |
|---|---|---|---|---|---|---|---|---|---|
| **F1** | Opening from the kit | 0.0 to 0.3 | iron 1.5, copper 0.5, power 20 | power 0.5 | robots reach-home drills |  |  | round 8,8 | opening |
| **F2** | Near fields smelt in place | 0.3 to 0.6 | iron 3.1, copper 1.6, coal 1.5 | iron 1.5, copper 0.5, coal 0.4, power 1.6 | bus |  |  | the near fields | Shelf, Tap, FromStock |
| **F3** | Mall | 0.6 to 1.1 | - | power 0.5 | mall-basic |  |  | bus, slot 1 west | FirstMall |
| **F4** | Second shelves; red and green; labs | 1.1 to 1.5 | iron 3.1, copper 1.9, red 0.5, green 0.5 | iron 3.75, copper 1.25, coal 0.4, power 2.5 | labs steel-known |  | 300 | bus, slot 2 west | RedGreen, LabRow |
| **F5** | Steel, brick, stone | 1.5 to 1.9 | steel 0.5, brick 0.5, stone 0.5 | power 0.5 | poles mall-steel |  | 400 | 118,141 and the near quarry | SmeltRow |
| **F6** | Oil, red circuits, blue science | 1.9 to 3.1 | blue 0.5, crude 90, coal 1 | iron 0.8, copper 1.7, steel 0.5, crude 60, power 6, coal 0.7 | oil plastic redcircuits roboports acid |  | 1500 | wells at 11,-10; x 46..151, y 62..89 | OilWorks, RedCircuits, BluePacks, PortWorks |
| M0 | The reactor's other half | 3.1 to 3.3 | power 20 | - |  |  |  | beside the kit's plant: 2 of its exchangers and 4 of its turbines are left in the store |  |
| **M1** | Far iron; ports; a real smelter; robots | 3.3 to 4.3 | iron 27, steel 1 | iron 5, power 12, coal 0.7 | reach-east robots-many |  | 900 | 275,-67; smelters at the bus head |  |
| M2 | Defence: the spider armed, mines, military packs | 4.3 to 5.0 | military 0.5 | iron 3, copper 0.2, steel 0.5, stone 0.4, power 1 | mines walls armed-spider land-cleared |  | 700 | bus, slot 3 west; nests at 87,-300 and 484,-41 first |  |
| M5 | Lasting power: uranium and the first four reactors | 4.3 to 5.5 | power 480 | power 5 | nuclear |  | 900 | uranium 418,96; the lake east of it |  |
| M3 | Far copper and its smelters; the seven wells; stone | 5.0 to 6.3 | copper 30, coal 15, crude 98, stone 8 | power 15 | lubricant all-oil |  | 900 | 521,-164; 375,-165; 168,234; 377,315 |  |
| M4 | Rocket parts on plain machines: structures, blue circuits, rocket fuel, 0.3 a second each | 6.3 to 7.3 | lds 0.3, pu 0.3, rf 0.3 | iron 11, copper 18, coal 1.5, crude 60, power 20 | processing-units modules |  | 1000 | new bus, y 100 to 200 |  |
| M6 | First silo, white science, two freighters | 7.3 to 8.5 | white 0.5, launch 0.0055 | lds 0.28, pu 0.28, rf 0.28, power 6 | silo freighters space | 10 | 3000 | new bus, y 210 |  |
| M7 | Vulcanus | 8.5 to 11.0 | metal 1, tungsten 0.3 | - | foundries tungsten | 30 | 1000 | its own |  |
| M8 | Fulgora | 8.5 to 11.0 | electro 1, holmium 0.6 | - | em-plants superconductor holmium-known | 30 | 1000 | its own |  |
| M9 | Gleba | 8.5 to 11.5 | agri 1, carbonfibre 0.4 | - | biolab-eggs bioflux carbon-known | 30 | 1500 | its own |  |
| M8b | The second far oil and the next iron field | 8.5 to 9.5 | crude 153, iron 30 | power 10 |  |  |  | -202,-618 (4.6M); 460,-224 |  |
| M10 | Home rebuilt with foundries and plants: purple and yellow for the first time, 60 of each pack | 11.0 to 13.5 | iron 50, copper 45, lds 0.85, pu 1.17, rf 0.6, launch 0.0125, red 0.5, green 0.5, blue 0.5, purple 1, yellow 1, white 0.5, steel 5 | iron 36, copper 42, crude 115, power 165 | four-silos beacons electric-furnaces | 10 | 1500 | beside the silos; the bus's south | LowDensity (0.85/s measured), 2 x Processors (0.585/s each, measured) |
| M11 | Biolabs | 13.5 to 14.2 | - | power 20 | biolabs |  | 4500 | where the labs were |  |
| M12 | A ship for Aquilo, and Aquilo | 14.2 to 17.7 | cryo 1, lithium 0.8, quantum 0.3, power 100 | pu 0.2 | quantum fusion | 70 | 10000 | its own | FusionPlant (100 MW measured), Quantum (0.3/s measured) |
| M13 | The ship's research | 17.7 to 19.2 | - | - | railgun edge-known |  | 12500 | the biolabs |  |
| B2 | The shipyard: Ram built and loaded | 19.2 to 23.2 | - | lds 0.61, pu 0.61 | ram | 170 |  | over Nauvis | Ram (gun deck and feeds) |
| B1 | The voyage | 23.2 to 25.2 | - | - | THE-EDGE |  |  | Fulgora, Aquilo, the edge |  |

**It ends at hour 25** with 350 launches and 41,600 units of research.

## Holes the check finds: 0

None: every stage's needs are given by one before it, and no flow runs short.
