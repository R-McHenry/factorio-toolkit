# Kilnway | science, expansion and flight

[Continuous plan](kilnway.plan) · [Working method](KILNWAY.md) · [Eastern survey](kw_prospect.json) · [Production tests](KILNWAY-LAB.md) · [Flight arithmetic](FOUNDRY-SCOUT.md)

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

The spider's [survey](kw_prospect.lua) found 3,092,828 copper, 4,865,371 coal and 12,173,305 iron in the observed eastern region. Reuse [the mine layouts](kw_basin.py) and [the westbound smelter](kw_eastmill.py). Sixty copper drills cover 3,005,022 copper. Eight coal drills supply two 24-furnace stacks. [Two dedicated belts](kw_boulevard.py) cross under the mine screen and supply the four alloy rows through a pair of splitters.

The [relay chain](kw_frontier_east.py) joins the mill, fuel, pit and attack sites. Place the 60 mines together at the two spawners and five worms above the deposit. Survey after impact, then extend the perimeter to enclose the working pits. Apply the same concentrated attack to each nearby group. Keep the defense rows separate from the stock reserved for a sortie.

## Field measurements

* **kw_foundry155** ran from 1h30 to 2h35. The base manufactured 149 construction bots and the fleet grew from 104 to 249. Production included 5,324 yellow belts, 100 steel furnaces, 49 AM2s, 13 roboports, 591 green packs and 288 blue packs. At 2h28 the main grid served 21% of demand. Seven straight pipe positions were empty on the turbine feed at 2h27m50s. All six added turbines worked by 2h31m50s. The revised plan moves the pipe shop to 1h40 and turbine orders to 1h44, adds a dedicated pipe press and orders two more 18 MW steam rows.
* **kw_wave187** used commit `3a4d285`. By 3h06m50s, the two eastern iron lines had 59 drills, 48 furnaces and 35,892 plates produced. The northern copper line had 24 drills, 20 furnaces and 5,466 plates. Three concentrated 50-mine sorties cleared three, two and four spawners respectively. Four worms also died during that run. [Expansion survey](Kilnway-expansion.png) · [Metals and circuits](Kilnway-ridge.png)

## Uranium and flight

The uranium site holds 1,943,313 ore across 484 surveyed tiles. In an isolated ten-minute test with 120 acid barrels and 100 iron, 20 drills and six centrifuges completed 271 processing cycles and produced enough material for 20 fuel cells. Isotope yield varies. Deliver acid at (410,99), feed iron at (446,56), and track fuel cells and depleted cells independently. Route the returned barrels back to the acid plant.

[Two platform configurations](Kilnway-orbit.svg) share 31 solar panels, three forward collectors, three crushers, two furnaces, one magazine machine and 12 guns. The orbit layout uses 594 additional tiles and the transit layout 498. Four supplied orbital AM2s delivered 60 white packs/min in the zero-gravity test. The propulsion fixture delivered both fluids to the engine inlets.

Keep the silo and platform construction lines operating alongside science. A 50-part load consumes 50 each of processors, low-density structures and rocket fuel. The eight original rocket-fuel machines deliver 24/min with a 2,640/min light oil supply. Verify the actual cargo manifest, hub requests and return of white packs at launch. Check ammunition on both belts, collector overflow, propellant, power and repair stocks on the transit deck. The plan includes the orbit deck and Vulcanus refit. Departure and orbital science delivery still require a live flight.
