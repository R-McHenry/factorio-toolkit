# Kilnway | science, expansion and flight

[Interactive factory atlas](Kilnway-atlas.html) · [Continuous plan](kilnway-open.plan) · [Working method](KILNWAY.md) · [Eastern survey](kw_prospect.json) · [Production tests](KILNWAY-LAB.md) · [Flight arithmetic](FOUNDRY-SCOUT.md)

## District deployment from 1h30

The [operating plan](kilnway-open.plan) releases the surveyed works at 1h36. The [district compiler](kw_districts.py) places 165 original FK modules using their own coordinates. Fourteen district blueprints absorb 139 modules. The other 26 keep individual completion signals, including the uranium mine which waits for the mining unlock. The spider crosses the north rim, passes north of the eastern lake, cuts through the future bus and checks the metal deposits. Two fast underground ends carry copper across the cliff beside (338,−87).

| Campaign evidence | Earlier opening at 1h40 | District run at 1h40 | District run at 1h50 |
|---|---:|---:|---:|
| Distinct new sites accepted | 2,829 | 19,555 | 20,723 |
| Matching sites confirmed built by that time | 732 | 718 | 2,270 |
| Net change in standing buildings | +1,291 | +1,206 | +2,380 |
| Underground belts made | 6 | 48 | 108 |
| Roboports made | 0 | 1 | 3 |

The earlier run is `kw_cleanhand100`. The district run is `kw_reach110`. Both start at `steady50_ninety`. The [site counter](kw_acceptance.py) excludes inherited equipment and counts the same prototype at the same position once. Net building growth includes replacements and removals. The atlas pairs the plan with survey evidence from each replay. New components added after a run stay dim.

At 1h50 all 20,723 submissions were accepted with zero paste or wire findings. The 18,388 open ghosts included 11,699 yellow belts. The 1h49m55s survey and completed orders confirmed 650 eastern iron sites, 154 industrial sites, 120 bulk-supply sites, 177 brick sites and 151 stone sites. The three new roboports and the starter workshop support the expansion. The main mall, advanced rows and launch district still need builders to reach them. Both silos and all 24 advanced pack assemblers appeared as ghosts. Nuclear generation and flight stores were added after this replay.

The factory made 1,820 belts, 108 undergrounds, 148 inserters, 19 steel furnaces, 16 AM2s and 27 builders. It finished with 114 of 128 builders busy, four loaded turrets and no losses. Green packs slowed to one in the final five minutes. The inserter shop at (−8,46) had an empty circuit pickup, its shared chest was still a ghost and the circuit press at (−8,40) had three completed boards. The builder output arm at (−22,3) was also waiting for construction. Prioritize these physical connections as the large orders come up.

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

### Western supply and laboratory capacity

The [western quarry](kw_masonry.py) covers 1,287,460 stone with 30 drills. A 900/min trunk supplies eight steel kilns at 300 bricks/min and 300 raw stone/min. The original site adds up to 120 raw and 75 bricks/min. After full production science, combined headroom is 34.29 raw and 117.86 bricks/min. The trunk, smelters and starting kilns need full power, fuel and ore for those rates.

The [western mill](kw_westmill.py) puts 20 drills on 364,140 iron ore. At full supply, 32 stone furnaces deliver 600 plates/min. Twelve additional stone furnaces divert 225 plates/min into 45 steel/min. Their upgrades double that draw and output. Four bins offer iron to construction robots and the rest continues into the starter. The [steam shop](kw_steamfeed.py) draws an independent 75 plates/min from four furnaces, replacing 1,922 scheduled plate deliveries.

The [additional labs](kw_supplement.plan) take red and green packs from seven and eight AM2s on the board bay. At full supply they add 63 red and 60 green packs/min, costing 456 iron and 153 copper plates/min. Research speed 3 brings the 44 labs to 83.6 units/min on 60-second research. The two lab groups can receive 79.4 red/green pairs per minute after accounting for the starter feed. The two blue lines deliver at most 60 chemical packs/min before competition for engines.

### Material balance

* The two supplied circuit outlets are shared with other consumers. Split off further iron and copper capacity for local green and red production before budgeting spare circuits for launch.
* Give the lab and red circuit branches sustained plate supply. Count working drills, backed-up furnaces and network stock separately. A full furnace output can sit beside an empty requester when a plate pickup is missing.

## Construction and supply

* [Eastern smelter](kw_firstmill.py) uses four relays to reach the lead drills. Eight drills and 14 stone furnaces start at 240 plates/min. The full row of 24 steel furnaces has a 900/min ceiling. The 32 drills cover 1,751,923 ore. Using 56 additional surface belts frees 28 underground ends.
* [Shared output bins](kw_stores.py) remove 27 storage chests from the bill, saving 216 steel and 27 advanced circuits. The extra routes consume 77 belts and ten underground ends.
* [Starter arm line](kw_foundryarms.py) takes iron from the paired return and boards from the swarm buffer. Its normal and fast arms flow back to that same chest. A filtered pickup at (−22,3) lets the frame assembler change to construction robots without putting stray frames onto the launch belt.
* [Twin iron pickup](kw_twintap.py) retains the original circuit feed at x−3 and takes plates at x−2 through a second long inserter. Four local belts and one ordinary inserter bring them to the same circuit AM2. The second arm provides up to 50.4 plates/min. The first 24 finished inserters go toward construction before the fast inserter press joins the output belt.
* [Quarry opening](kw_pitstart.py) reserves three of five stocked drills at 1h30. At 1h32m20s the other 81 placements follow. [Two extra drills](kw_nearstone.py) and the seven-piece [quarry head](kw_firebox.py) raise nominal capacity to 210 stone/min. Four kilns consume 150 stone/min at full output, producing 75 bricks/min. The 60 stone/min left over can supply 12 furnaces/min if all of it reaches the [quarry press](kw_stonepress.py). The press also needs frequent robot pickups. The 81-piece brick export waits for the shop port.
* [Logistic robot press](kw_airlift.py) shares the frame belt and the live roboport at (−14,−23). The second shop at the bus mall commissions batches of ten of either type. Production throttles at 320 haulers on the starter line. The mall sends robots up to 500 haulers and 800 builders.

## Field measurements

The [perimeter test](KILNWAY-PERIMETER.md) verified a closed loop and self-replacement after contact in the supplied game lab. Commission the same design from real production by following `kw_window.py` and the patrol readings.

**Earlier opening, kw_cleanhand100.** Changing the recipe before installing the arm gave three AM2s by 1h33 and ten by 1h40. At 1h38 the machine held all four ingredient types. Use **View** in the atlas to compare **Recipe first** and **Retained AM2 feeder** at that time. Hover over the arm at (3,0) and the machine below it. The final plan removes a redundant second paste at 1h32m50s that created zero ghosts in this replay.

The 10-minute run made 554 stone, 228 bricks, 248 poles, 16 drills and 138 inserters. It had 94 busy builders out of 129 at 1h40, four armed turrets and zero losses. The 1h39m45s survey found five of seven quarry drills installed. The quarry press was waiting for its input arm, and two of the 17 pieces on the second inserter line were still ghosts. Forty stone furnaces and 178 inserters were owed at 1h40. Prioritize those feed arms in the next opening. The 1h40 reading covers startup. The campaign still needs to prove mine production, territorial clearance and flight.

Compare the earlier openings from 1h30 to **1h45**. All three observations used the same four-gun guard.

| Record | Inserters made | Underground belts made | Splitters made | Builders busy / total at 1h45 | Open ghosts |
|---|---:|---:|---:|---:|---:|
| kw_fortress116 | 156 | 90 | 13 | 12 / 159 | 1,357 |
| kw_transfer105 | 196 | 6 | 1 | 5 / 134 | 1,399 |
| kw_lift105 | 470 | 66 | 1 | 138 / 138 | 1,100 |

The second run placed the inserter line ahead of 107 smelter arms. It completed the machine and stalled on the outlet for underground belts. In the third run, robots collected underground belts and splitters from the machines and carried copper from three reserve furnaces to the two wire presses. At 1h44m55s all 78 starter pieces, 17 ordinary and seven fast inserter line pieces, and 18 military science pieces stood. The splitter press held three circuits against a five-circuit recipe. The quarry had 80 of 84 pieces, with three drills and its storage chest missing. The long inserter machine held ten completed arms next to another chest ghost.

* **kw_share121** reached 2h01 on the direct pickup design. At 1h58m50s the survey matched 191 of 200 steel row placements by building type and position. The factory made 744 inserters, 2,756 belts, 18 steel furnaces and four military science packs. Research stalled at 54% of explosives. The four green assemblers held belts and needed inserters while 121 inserters sat in (−8,43). Three south furnaces held 100 iron plates each. Surplus deliveries to green science and pickups at (5,72) and (7,72) now supplement the belts.
* **kw_quarry105** issued the whole quarry at 1h30. The pole and cable input arms remained ghosts at 1h39m45s. Only two poles were made by 1h45. **kw_pilot105** gave the starter first use of the inserters, made 366 poles, 543 stone, 96 bricks and 56 stone furnaces. The robot network owed zero stone furnaces at 1h45. All four western guns were armed. A duplicate removal order at 1h32m30s had taken out the AM2 input arm. The press made zero AM2s. This exposed a second problem in the changeover.
* **kw_guarded105** retained the arm. At 1h38 and again at 1h44m55s, its hand held the previous recipe's iron plate. The chest already held the ingredients to make AM2s. The arm could never pass the plate into the AM2 recipe. The corrected order sets that recipe before placing the arm. At 1h44m55s this run had all seven stone drills installed, three working and four paused behind a full belt. By 1h45 it had made 933 stone, 281 bricks, 54 stone furnaces, 31 drills and 356 poles. It had made no AM2s. All 134 builders were idle and the quarry still lacked three inserters and two underground ends.
* **kw_fortress116** ran from 1h30 to 1h56. Production included 107 construction robots, 2,346 belts, 295 inserters, 150 underground belts and 19 AM2s. At 1h55m55s the study had all 38 placements, the steel row had 174 of 200, and the western guard had four guns loaded with 84 magazines behind all 33 pipes. The eastern reach had 26 of its first 59 placements. The survey showed four missing inserters on the two new arm lines and three on the military science line. At 1h56 there were 209 builders with 202 idle. The base owed 144 small poles, 357 inserters and 24 steel furnaces. Use `python -B kw_window.py kw_fortress116 --fronts` to compare each order with its latest complete survey.

* **kw_outlets106** moved the four press outlets to 1h31, ordered the western mine at 1h40m10s and fitted the second iron tap at 1h42. Against **kw_ring112** over minutes 90–106, inserters rose from 166 to 352, underground belts from 6 to 82, drills from 8 to 23 and green science from 82 to 168. All four capped arms were installed by 1h39m45s. At 1h46 all 133 builders were busy. The earlier trial had 123 of 129 idle. Yellow belts fell from 1,508 to 1,362, while total open construction orders rose from 2,404 to 4,094. The two eastern mine assemblers were waiting for the poles in the explosives order. The [opening orders](KILNWAY-PERIMETER.md) bring those inputs forward.

* **kw_surge136** reached 2h16 with 157 construction robots and zero recorded losses. The second iron stack and its drill field were ordered at 1h39m45s. Engines and oil followed at 1h44m10s. At 2h12, outstanding iron had fallen from 4,172 in the earlier trial to 2,702, and chemical packs made since 1h30 rose from 192 to 228. All 150 construction bots were busy. Only 28 new drills had been manufactured against 206 still owed. The western iron expansion, arm changes and mine loop are newer than this replay.
* **kw_watch132** measured the opening defense against **kw_spring136**. The magazine maker had held 17 rounds behind an unbuilt chest. Collecting ammunition directly got 44 magazines to the four guns by 1h55m55s. Recorded losses fell from 399 to zero over minutes 115–132 while production orders also changed. Keep these guns supplied during the opening. [The mine loop](KILNWAY-PERIMETER.md) takes over the long approaches.
* **kw_foundry155** ran from 1h30 to 2h35. The base manufactured 149 construction bots and the fleet grew from 104 to 249. Production included 5,324 yellow belts, 100 steel furnaces, 49 AM2s, 13 roboports, 591 green packs and 288 blue packs. At 2h28 the main grid served 21% of demand. Seven straight pipe positions were empty on the turbine feed at 2h27m50s. All six added turbines worked by 2h31m50s. The revised plan moves the pipe shop to 1h40 and turbine orders to 1h44, adds a dedicated pipe press and orders two more 18 MW steam rows.
* **kw_wave187** used commit `3a4d285`. By 3h06m50s, the two eastern iron lines had 59 drills, 48 furnaces and 35,892 plates produced. The northern copper line had 24 drills, 20 furnaces and 5,466 plates. Three concentrated 50-mine sorties cleared three, two and four spawners respectively. Four worms also died during that run. [Expansion survey](Kilnway-expansion.png) · [Metals and circuits](Kilnway-ridge.png)

## Uranium and flight

The [launch service lines](kw_flightpath.py) bring iron ore and bricks to three concrete assemblers, return concrete and brick to the mall, and deliver steel and local copper wire to the platform equipment. Three additional refineries and a heavy oil cracker supply the rocket fuel header. The [static checks](kw_flightpath_check.py) verify five distinct fluid networks and 288 research trigger sequences within seven queue slots. The white science deck stays in place through the logistics unlock and Vulcanus discovery. The thruster refit then takes its space.

The uranium site holds 1,943,313 ore across 484 surveyed tiles. The earlier isolated test with 120 acid barrels and 100 iron completed 271 processing cycles and produced 20 fuel cells in ten minutes. Isotope yield varies. The [current acid pipeline](kw_leach.py) takes sulfuric acid from the processor header through a pump at (274,69) to all 20 drills. The first mined ore unlocks centrifuges. The six centrifuges feed the cell assembler at (443,56) after nuclear power research.

### Lakeside station

[Two reactors](kw_lakeside.py) at (462,80) and (467,80) share heat rails across their north and south faces. Each rail heats eight exchangers. Each exchanger feeds two turbines. The shore intakes are at (482,76) and (482,84). The new port links the plant to the uranium works. The production-row concrete tap supplies two reactor batches after the first rocket silo is made. The plan waits for 10 new fuel cells before releasing station fuel. These deliveries share the factory's inventory with the starter reactor.

The [supplied station test](kw_lakeside_test.py) installed the 155-piece plant in an isolated Factorio game. After starting the fuel arms, the test turned off lab generation and applied a 150 MW load. Over the two-minute sample, steam consumption averaged 1,546.4 units per second, equivalent to 150 MW. Both reactors were above 730 °C, all 16 exchangers were hot, all 32 turbines ran and four spent cells reached the return chests.

### Orbital science and Vulcanus

The [cargo orders](kilnway-open.plan) connect four output bins to both silos by belt. A 50-part load consumes 50 each of processors, low-density structures and rocket fuel. The first starter pack creates Kilnway over Nauvis. Automatic construction requests supply the hull. The cargo pad requests white packs for the ground labs.

The [flight stores](kw_flightstores.py) extend the production row east of the centrifuge. Iron and steel continue along their belts. An arm filters copper plate from the power department and passes it over the steel belt. The [supplied three-belt test](kw_flightstores_test.py) delivered 13 tanks and 54 piercing magazines to the shared bin in four minutes. The lab replaces logistic chests with steel chests, so it tests flow. The campaign caps output at 6 tanks and 1,000 piercing magazines.

In the [private platform test](kw_orbit_test.py), the hub held 10, 75 and 90 white packs after two, four and six minutes. The collectors provided all inputs for science. The ship then switched to propulsion, removing the two furnace feed arms so ore could reach the oxidizer plant. The [geometry check](kw_cargo.py) covers 608 added foundation tiles, three collector mouths and a clear exhaust.

The first ship ran out of thrust and drifted back. A second trial with tanks and standard ammunition lost the platform. The revised [departure order](kw_cargo.lua) checks two 16,000-unit tank reserves, both thruster inputs, all twelve guns, at least 500 spare piercing magazines, five repairs, three collectors and 31 solar panels. It requests 700 magazines to cover belt loading.

The final lab trial supplied 260 ice, 520 carbon and 520 iron ore plus ammunition, repairs and the platform hardware. The ship made both propellants. It reached the launch threshold after 560 seconds and reached Vulcanus by the 140-second flight observation. Bullet damage bonus was zero. Four guns were still loaded, 335 magazines remained in the hub and the fuel tank held about 11,041 units. Two bulk inserters at the hub gave the same measured ammunition and loaded-gun counts as the fast pair in the same zero-bonus fixture. The plan keeps fast inserters. The loaded-gun count during sustained asteroid fire remains a risk. Field integration still needs rocket deliveries, white packs returned to the ground labs and natural collection through the full propellant fill.
