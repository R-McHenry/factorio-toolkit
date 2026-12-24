# The modules

One line each. The state says what was measured; **finished** is short for: stands anywhere, ports and rates written, measured on a bench at the sizes named.

| module | file | what it is for | state |
|---|---|---|---|
| Bench | `opening.fk` | one maker on a side of a robot-fed chest, stopping at a stock | parameters yes; no ports by design (robots serve it); shown only inside F1 |
| PitPair | `opening.fk` | two burner drills over two furnaces, 30 plates a minute | parameters yes; shown only inside F1 |
| **Shelf**<ore, plate, n> | `modules/shelf.fk` | a field smelts where it lies: n drills into n stone furnaces on one belt, coal in west, plates out east | **finished** at n = 5 and 10: 94 and 188 plates a minute measured (93.75 and 187.5 worked out), at 37,-143 and -103,-61. Test: `modules/tests/shelf.fk`, `lab/modcheck.py`, `lab/modbench.sh`. In F4, copper at 5 and 6 and iron at 10 together: 375 iron and 206 copper, as worked out |
| **Tap**<item, limit> | `modules/store.fk` | a belt passes; a hand takes from it into the robots' stock, to a limit | **finished**: with a limit of 100 it rested at 122 and then held the stock at 98 to 100. Test: `modules/tests/store.fk` |
| FromStock<item, per_s, count> | `modules/store.fk` | a robot-filled chest onto a belt, one item | works in the same test; its top rate (0.83 a second, one hand) not measured by itself |
| **FirstMall** | `modules/mall.fk`, written by `modules/make_malls.py` | basic building goods from iron and copper plates, each to a limit; the products are a table | **finished**: alone on bare ground at -103,-61 every limit was met by 50 minutes, labs last; and in the chain from the kit. With fast iron hands every limit is met by 30 minutes |
| **RedGreen**<m> | `modules/redgreen.fk` | red and green packs from iron and copper plates | **finished**: 30 and 30 a minute, steady for 7 minutes, at -120,-130. Test: `modules/tests/redgreen.fk`, `lab/rgbench.sh` |
| LabRow<p1, p2, n, use> | `modules/labs.fk` | labs on one belt of two packs | compiles complete at 12; its proof is F4's play |
| **SmeltRow**<makes, from, n> | `modules/smelt.fk` | furnaces on a belt with coal: steel, or plates from ore | **finished** for steel: 30 a minute at n = 8 and 60 at 16 (as worked out), steady for 7 minutes, at -110,-120 and 90,-150. Test: `modules/tests/smelt.fk`, `lab/bench.sh`. Plates from ore not benched |
| **OilWorks** | `modules/oil.fk` | plastic and sulfur from crude, water and coal: three refineries, two plants | **finished** at its one size: 120 plastic a minute with sulfur backed up; 64 and 66 when both run free, which is all the gas (27 a second). Blue science at 30 needs 90 and 15. At -120,-140 |
| **RedCircuits**<m, n> | `modules/redcircuits.fk` | red circuits from plates and plastic, asked for 45 a minute | **finished** at n = 6: 44 to 46 a minute for 7 minutes, at -120,-140 |
| **BluePacks**<m, engines, n> | `modules/blue.fk` | blue packs from red circuits, sulfur, iron and steel | **finished** at n = 8, engines = 7: 30 a minute for 7 minutes, at -120,-140 |
| **LowDensity** | `modules/cast.fk` | low density structures cast in foundries from ore, calcite and plastic: the middle's hinge (M9) | **finished** at its one size: 51 a minute (0.85 a second) for 7 minutes against 0.8 drawn and 0.6 wanted, 10 to 11 MW, no modules or beacons, at -120,-140 |
| **Processors** | `modules/processors.fk` | processing units from copper and iron plates, plastic and acid in nine electromagnetic plants (M9) | **finished** at its one size: 35 a minute for 7 minutes against 36 drawn, 14 MW, no modules or beacons, at -120,-140 |
| **Structures**<n> | `modules/parts.fk` | low density structures on assembling-machine-2 (M4) | **finished** at n = 4: 20 to 21 a minute against 18 worked out, at -120,-140 |
| **BlueCircuits**<n, cells> | `modules/parts.fk` | processing units from plates, plastic and acid on assembling-machine-2 (M4) | **finished** at n = 2, cells = 2: 18 to 19 a minute, as worked out, at -120,-140. The compile calls eight hands short: long hands at 1.2 a second, more than it needs |
| **RocketFuel**<n> | `modules/parts.fk` | rocket fuel from light oil alone (M4) | **finished** at n = 6: 36 a minute, 6 a cell, at -120,-140. M4 uses three cells |
| **Refinery3** | `modules/refinery.fk` | three refineries on advanced oil: light oil out, two plastic belts, acid, lubricant; crackers switched by their tank's level, no pumps | **finished**: 180 plastic a minute from both plants (first drawing), 120 from one with the other full, light oil backed up; heavy oil held at its 5,000 mark, no refinery blocked, at -120,-140 |
| GunWorks | `modules/guns.fk` | gun turrets and magazines for the raid, from iron; its copper comes by robot | ran inside M2: 45 magazines a minute. No bench |
| **RobotWorks**<robots, engines> | `modules/robots.fk` | construction robots and electric engines from plates, steel, acid and lubricant | **finished** as part of SwarmWorks: 6 robots a minute. With its engines' chest filling too it gave 2 to 3 |
| **SwarmWorks**<robots, engines> | `modules/swarm.fk` | RobotWorks with one advanced refinery of its own, from plates, steel, 20 crude and water: robots before any big refinery | **finished**: 100 robots in about 30 minutes, then at rest, at -120,-140. The judge calls leaks where steel shares a belt with batteries: a label (friction.md), the bench ran clean |
| LaunchYard (a test) | `modules/tests/launch.fk` | LowDensity, two Processors, eight cells of RocketFuel, four silos | **bench: 58 launches an hour** with no productivity research, on 13 iron, 21 copper and 89 light oil a second; structures are what it runs short of |
| FusionPlant | `modules/fusion.fk` | one fusion reactor, two generators, its own cooler: a closed loop | **works**: 68 MW at a load of 60, 100 MW at a load of 120, coolant level at 454 throughout, at -120,-140. Not by itself yet: it wants 1,000 cold fluoroketone and 10 MW to start; the cells were put in by hand |
| **Quantum**<n> | `modules/quantum.fk` | quantum processors in thin air (Aquilo, a platform), 0.1 a second a plant | **finished** at n = 3 and 6 (414 in the first 12 minutes): 90 in five minutes, 0.3 a second as worked out, with one Cooler returning its coolant, on a platform. The 2,750 for Ram take 2.5 hours |
| Reader, Board, Inside, Outside | `modules/loop.fk` | the pieces a mall is written from | parts of FirstMall, not used alone |
| Bench, PitPair | `opening.fk` | the opening's robot-fed makers and burner pits | scaffolding of F1; shown only there |
| Mine<ore, n> | `modules/mine.fk` | n cells of drills either side of one belt, running west | compiles alone at n = 1 and 4 (`modules/tests/mine.fk`); only run inside the M1 trial (`m1.plan`), no bench |
| PortWorks | `modules/portworks.fk` | roboports from red circuits, steel and gears | works on the base: F6's play. No bench of its own |

F2 to F6 are drawn from modules joined by nets.
