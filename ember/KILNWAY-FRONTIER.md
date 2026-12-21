# Kilnway | science, expansion and flight

[Interactive factory atlas](Kilnway-atlas.html) · [Continuous plan](kilnway.plan) · [Working method](KILNWAY.md) · [Eastern survey](kw_prospect.json) · [Production tests](KILNWAY-LAB.md) · [Flight arithmetic](FOUNDRY-SCOUT.md)

## Twelve benches per advanced colour

Each row has 12 AM2s with a 21-second recipe, crafting speed 0.75 and three packs per craft. That gives 540/7 or **77.14 packs per minute per colour**. The two lines share y141 to y185 on four-tile centres. The [paired Factorio test](kw_dozen_test.py) ran both rows together from empty, feeding materials only at their edges. From minute 6 to 10 the purple chest gained 308 packs and the yellow chest 306. This measures the machines and belts with supplied inputs. Use lab consumption in the campaign to measure useful research.

| Line | Production at full duty per minute | Material to supply per minute |
|---|---|---|
| [Purple](kw_violet12.fk), x253 | 77.14 packs | 771.43 rails, 25.71 productivity modules, 25.71 electric furnaces |
| Rails, x249 | 12 direct handoffs to x253 | 385.71 each of stone, iron sticks and steel |
| Sticks and furnaces, x253 | Three stick machines, four furnace assemblers | 192.86 iron, 257.14 steel, 257.14 brick, 128.57 reds |
| Productivity modules | 25.71 modules | 128.57 green and 128.57 red circuits |
| [Yellow](kw_gold12.fk), x239 | 77.14 packs | 25.71 frames, 51.43 processors, 77.14 low-density structures |
| [Frames](kw_air12.fk), x207 | 27 frames, 27 electric engines, 54 batteries | 135 greens, 27 engines, 27 steel, 54 each iron and copper, 1,080 acid and 405 lubricant |
| [Processors](kw_chip12.py) | 19 AM2s, 85.5 processors | 1,710 greens, 171 reds and 427.5 acid |
| [Extra structures](kw_alloy_row.fk) | 32 AM2s, 96 nominal and 90 on two yellow copper belts | 1,800 copper, 450 plastic and 180 steel at 90/min |

The eight original structure machines add another 24/min. With those feeds filled, the two structure wings provide 114/min and leave 36.86/min after yellow. Processors leave 34.07/min. The two green circuit belts carry 1,800/min together. The processor line and its own red ingredients consume 2,052/min at peak. Add independent circuit production at the consumers. Supply purple with both steel lanes and keep the last red belt at (250,117) turned east. A straight belt there sent red circuits into the iron sticks and starved the last four rail machines.

## Eastern district

The spider's [survey](kw_prospect.lua) found 3,092,828 copper, 4,865,371 coal and 15,977,954 iron in the observed eastern region. Reuse [the mine layouts](kw_basin.py) and [the westbound smelter](kw_eastmill.py). Sixty copper drills cover 3,005,022 copper. Eight coal drills supply two 24-furnace stacks. [Two dedicated belts](kw_boulevard.py) cross under the mine screen and supply the four alloy rows through a pair of splitters.

The [relay chain](kw_frontier_east.py) joins the mill, fuel, pit and attack sites. Place the 60 mines together at the two spawners and five worms above the deposit. Survey after impact, then extend the perimeter to enclose the working pits. Apply the same concentrated attack to each nearby group. Keep the defense rows separate from the stock reserved for a sortie.

### Steel for both science and launch

The [southern iron mine](kw_ferrous.py) and [northern iron mine](kw_highiron.py) each supply two yellow belts of ore. Their 120 drills feed [96 pairs of steel furnaces](kw_cast.py). The first furnace in each pair smelts ore. One arm feeds iron plates directly to the second furnace. Ten further coal drills supply these four blocks independently of copper. The [export line](kw_metalway.py) gives priority to purple and carries surplus to alloy. Feed the balance through the original steel bus.

In the [isolated steel test](kw_cast_test.py), the export chests gained **2,830 plates over minutes 5 to 9**, or 707.5/min, from supplied ore and coal. The last three minutes delivered 716, 724 and 716. This result includes both ore splits, all 192 furnaces and the final merger. The first trial exposed a full ore belt blocking the coal sideload. The current design uses opposing feeds at each turn. Before deploying the east pair, the plan sends 90 mines at the five spawners and three worms along the southern edge of the new works.

### Remaining supply requirements

* Feed both colours from the active quarry. The first four dedicated stone drills provide 120/min and the four brick kilns provide 75/min before other withdrawals. Full purple consumes 385.71 raw stone and 257.14 bricks/min. At 30 ore/min per drill and two stone per brick, the two branches together need 30 dedicated drills and at least 14 steel furnaces. Include the furnace workshop and concrete as additional demand.
* The two supplied circuit outlets are shared with other consumers. Split off further iron and copper capacity for local green and red production before budgeting spare circuits for launch.
* Give the lab and red circuit branches sustained plate supply. Count working drills, backed-up furnaces and network stock separately. A full furnace output can sit beside an empty requester when a plate pickup is missing.

## Field measurements

* **kw_watch132** tested the first raid from 1h30 through 2h12. The previous trial, `kw_spring136`, lost its front turrets, starter machines, labs and turbine bank. At 1h55m55s, the magazine assembler held 17 rounds while the storage chest was a ghost. The revised plan collected rounds directly, limited the first turret group to four, and supplied both approaches. The four guns held 44 magazines at 1h55m55s. By 2h12, 16 small biters were dead, the fleet was 166 and the factory had produced 111 magazines. The [common-window report](kw_window.py) counts 399 losses versus zero over minutes 115–132. The two field runs have different production orders as well as different defenses. Of 30 AM2s made, 20 were in storage while 23 AM1 orders were open. The current plan spends 12 AM2s on those jobs in steam, robot boards and arm production. That substitution and the later steel and cargo orders postdate this trial. At 132 minutes 4,172 iron plates were owed and 141 builders were idle. Feed the iron consumers by belt, including the new steam workshop. The test commissioned no steam engines or boilers. The older supply trial had produced 270 chemical packs by this time versus 192 here. Measure both iron delivery and chemical science in the next comparison.
* **kw_foundry155** ran from 1h30 to 2h35. The base manufactured 149 construction bots and the fleet grew from 104 to 249. Production included 5,324 yellow belts, 100 steel furnaces, 49 AM2s, 13 roboports, 591 green packs and 288 blue packs. At 2h28 the main grid served 21% of demand. Seven straight pipe positions were empty on the turbine feed at 2h27m50s. All six added turbines worked by 2h31m50s. The revised plan moves the pipe shop to 1h40 and turbine orders to 1h44, adds a dedicated pipe press and orders two more 18 MW steam rows.
* **kw_wave187** used commit `3a4d285`. By 3h06m50s, the two eastern iron lines had 59 drills, 48 furnaces and 35,892 plates produced. The northern copper line had 24 drills, 20 furnaces and 5,466 plates. Three concentrated 50-mine sorties cleared three, two and four spawners respectively. Four worms also died during that run. [Expansion survey](Kilnway-expansion.png) · [Metals and circuits](Kilnway-ridge.png)

## Uranium and flight

The uranium site holds 1,943,313 ore across 484 surveyed tiles. The earlier isolated test with 120 acid barrels and 100 iron completed 271 processing cycles and produced 20 fuel cells in ten minutes. Isotope yield varies. The [current acid pipeline](kw_leach.py) takes sulfuric acid from the processor header through a pump at (274,69) to all 20 drills. The first mined ore unlocks centrifuges. The six centrifuges feed the cell assembler at (443,56) after nuclear power research.

The [cargo orders](kw_cargo.plan) connect four output bins to both silos by belt. A 50-part load consumes 50 each of processors, low-density structures and rocket fuel. The eight original rocket-fuel machines deliver 24/min with 2,640 light oil/min. The first starter pack creates Kilnway over Nauvis. Automatic construction requests supply the hull. The cargo landing pad requests white science for the ground labs.

The orbital sequence builds the intake, solar wing, white science deck and gun wings, then refits the aft deck. The [geometry test](kw_cargo.py) counted 611 additional foundation tiles across the stages, with open collector mouths and thruster exhaust. The earlier four-machine zero-gravity fixture delivered 60 white packs/min from supplied ingredients. The [departure order](kw_cargo.lua) checks Vulcanus discovery, 12 loaded guns, 40 spare magazines, five repair packs, three collectors, 31 panels, and 100 units of each propellant. The game still has to demonstrate cargo throughput, white pack returns, ammunition delivery and the voyage.
