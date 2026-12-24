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
| M1 | Far iron; ports; a real smelter; robots | 3.3 to 4.3 | iron 27, steel 1 | iron 5, power 12, coal 0.7 | reach-east robots-many |  | 500 | 275,-67; smelters at the bus head |  |
| M2 | Defence and military science | 4.3 to 5.0 | military 0.5 | iron 3, copper 0.2, steel 0.5, stone 0.4, power 1 | mines walls armed-spider land-cleared |  | 700 | bus, slot 3 west; nests at 87,-300 and 484,-41 first |  |
| M5 | Lasting power: uranium and the first four reactors | 4.3 to 5.5 | power 480 | power 5 | nuclear |  | 900 | uranium 418,96; the lake east of it |  |
| M3 | Far copper, coal, oil and stone | 5.5 to 6.8 | copper 30, coal 15, crude 98, stone 8 | power 20 | lubricant all-oil |  |  | 521,-164; 375,-165; 168,234; 377,315 |  |
| M4 | Electric smelting, purple, yellow, modules | 6.8 to 8.3 | purple 0.5, yellow 0.5, steel 5 | iron 22, copper 17, stone 3, coal 2, crude 70, power 40 | modules electric-furnaces processing-units |  | 3500 | ribs, y 176 to 300 |  |
| M6 | First silos, white science, two freighters | 8.3 to 9.5 | white 1, launch 0.0055 | iron 5, copper 9, crude 40, power 20 | silo freighters space | 25 | 3000 | east of the bus, y 250 |  |
| M7 | Vulcanus | 9.5 to 12.0 | metal 1, tungsten 0.3 | - | foundries tungsten | 30 | 1000 | its own |  |
| M8 | Fulgora | 9.5 to 12.0 | electro 1, holmium 0.6 | - | em-plants superconductor holmium-known | 30 | 1000 | its own |  |
| M9 | Gleba | 9.5 to 12.5 | agri 1, carbonfibre 0.4 | - | biolab-eggs bioflux carbon-known | 30 | 1500 | its own |  |
| M8b | The second far oil and the next iron field | 9.5 to 10.5 | crude 153, iron 30 | power 10 |  |  |  | -202,-618 (4.6M); 460,-224 |  |
| M10 | Home rebuilt: foundries and plants, 60 of each pack | 12.0 to 14.0 | iron 50, copper 45, lds 0.85, pu 1.17, launch 0.0125, red 0.5, green 0.5, blue 0.5, purple 0.5, yellow 0.5, military 0 | iron 36, copper 42, crude 115, power 165 | four-silos beacons | 10 |  | beside the silos; the bus's south | LowDensity (0.85/s measured), 2 x Processors (0.585/s each, measured) |
| M11 | Biolabs | 14.0 to 14.7 | - | power 20 | biolabs |  | 4500 | where the labs were |  |
| M12 | A ship for Aquilo, and Aquilo | 14.7 to 18.2 | cryo 1, lithium 0.8, quantum 0.3, power 100 | pu 0.2 | quantum fusion | 70 | 10000 | its own | FusionPlant (100 MW measured), Quantum (0.3/s measured) |
| M13 | The ship's research | 18.2 to 19.7 | - | - | railgun edge-known |  | 12500 | the biolabs |  |
| B2 | The shipyard: Ram built and loaded | 19.7 to 23.7 | - | lds 0.61, pu 0.61 | ram | 170 |  | over Nauvis | Ram (gun deck and feeds) |
| B1 | The voyage | 23.7 to 25.7 | - | - | THE-EDGE |  |  | Fulgora, Aquilo, the edge |  |

**It ends at hour 26** with 365 launches and 41,300 units of research.

## Holes the check finds: 2

- M4 (Electric smelting, purple, yellow, modules): iron is short by 1.4 a second from hour 8.3
- M6 (First silos, white science, two freighters): iron is short by 6.4 a second from hour 9.5
