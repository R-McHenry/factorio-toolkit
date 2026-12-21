# Kilnway • frontier and flight

[Continuous plan](kilnway.plan) · [Observed construction and future sites](Kilnway-frontier.svg) · [Science belt map](Kilnway-science.svg) · [Two platform configurations](Kilnway-orbit.svg)

## Three northern sorties

[Expansion survey](Kilnway-expansion.png) · [Metals and circuits](Kilnway-ridge.png) · [Current plan](kilnway.plan) · [Survey reader](kw_frontline.py)

### Built in the game

The `kw_wave187` record uses local commit `3a4d285` and starts at `steady50_ninety`. The plan ran on a single clock through 3h07. The 3h06m50s survey counts standing equipment and reads the furnaces' finished-product counters. Both eastern iron stacks and the copper stack were complete by 2h55m50s.

| Line | Drills installed | Furnaces installed | Plates made | Drills working at the last survey |
| --- | ---: | ---: | ---: | ---: |
| East iron | 32 | 24 | 31,402 | |
| East iron II | 27 | 24 | 4,490 | |
| Both iron lines | 59 | 48 | 35,892 | 25 |
| North copper | 24 | 20 | 5,466 | 4 |

The eastern survey groups the two mines together. At the last reading, 34 iron drills and 20 copper drills were waiting for space to unload. The spare capacity can feed the next factories. The two circuit banks had 236/244 and 237/244 parts installed. The fifteen missing parts were all belts. The return to the starter had all 86 parts.

The main and inserter workshops had all 375 parts. From 1h30 the factory produced 8,412 yellow belts, 518 underground ends, 93 splitters, 145 AM2s, 122 drills, 100 steel furnaces, 22 roboports and 102 construction robots. The fleet grew from 104 to 179 active construction robots. Four more remained in storage and 23 had been lost. At the end 1,401 yellow belts, 60 underground ends, 11 splitters and eight ports were still owed. Only two yellow belts were in stock.

### What cleared the northern nests

The [coal reserve](kw_reserve.fk) supplied grenades while the western furnace belts filled. The [shared explosives plant](kw_blast.fk) took over a requester freed by [belting the western coal junction](kw_pitfuel.fk). Supplying the four green pack assemblers with inserters unlocked mines at 2h45m30s. The output stalled at 16 mines because the storage chest was still a ghost. Direct collections from the assembler started at 2h56m01s. At 2h58 the network had 50 mines and 87 idle builders.

| Target | 50 mines ordered | First survey showing the spawners gone | Spawners removed |
| --- | --- | --- | ---: |
| Above the copper mine | 2h58m00s | 2h59m50s | 3 |
| Scout group | 3h00m30s | 3h02m00s | 2 |
| Far north | 3h03m10s | 3h05m00s | 4 |

The game recorded three biter spawners, six spitter spawners, four worms and 341 small biters killed across the run. The map marks vanished spawners using consecutive enemy surveys. One separate worm at (226,−255) was still visible. The mine workshop made 272 mines, with 88 in stock at the end. The eastern relay at (222,−67) was missing its roboport. The fourth attack and full perimeter remain open. Logistic robotics finished and logistics 2 reached 16.3%.

### Changes after the field run

* The starter's green-pack belt at (19,60) was spilling finished goods onto the new iron return. The temporary pickup recovered 296 belts at (36,−32) but displaced the two frame-supply pipe ends. The current plan removes that tail before building the crossing and puts the filtered pickup at (8,−31) inside the starter network. The nearby requester also sends iron to the four circuit machines.
* The mine assembler, arms and output chest are ordered with the explosives plant. The land-mine unlock only switches the recipe. The chest shop gets more steel and circuits. The old emergency collections are recorded in version `3a4d285`.
* Six of eight bus steel furnaces lacked fuel at the final survey. A seventh coal drill now drops directly onto the northbound belt. A 36-coal delivery per steel furnace covers the belt filling. All seven footprints were checked against [the local survey](kw_reserve_ore.csv).
* Six missing belt tiles in the oil shop left the pumpjack maker empty. Stock stayed at two and the changeover required seven. The plan supplies five more pumpjacks and six refineries from the same press. The [sulfur plant](kw_sour.py) and [uranium works](kw_leach.py) use physical pipe routes. One pump and 32 underground ends carry acid to 20 uranium drills. The line to the uranium patch still lacked both ports in the field.
* The updated plan passed parsing, placement, power coverage, module and recipe checks. These changes still need a field replay. Check the mine bench and the clean return before 2h30, then the seven pumpjacks, steel fuel and eastern relay. Purple, yellow and space science, new nuclear fuel and flight are still ahead.

### Reproduce the survey

From `C:/fk/ember` with `PYTHONPATH=C:/fk`, use the local FK play records for the field checks. The report uses the compiled modules on disk for its placement counts. Use the tested commit when comparing the old pickup and coal reserve.

```powershell
python -B kw_frontline.py kw_wave187 --map
python -B kw_materials.py kw_wave187 --map --ridge --bill
python -B kw_sortie.py kw_wave187
python -B -m fk sim play kilnway.plan --check
python -B kw_check.py
```

For new field trials, shorten the observation horizon in a working copy and run `python -B kw_looks.py kw_new_name` with a unique record name. The helper checks its construction observations against FK and falls back to FK on disagreement. The play still starts from the plan's declared origin. Only compatible prefixes are reused. FK reports future orders as unfinished at the horizon. Check the final tick and actual builds before interpreting an exit code of 1.

## Ore supply and the second iron line

[Planned routes and field counts](Kilnway-materials.png) · [Continuous plan](kilnway.plan) · [Report generator](kw_materials.py)

### What limited construction

The earlier play `kw_mall141` had 640 yellow belts, 120 underground ends and 48 splitters in network stock at 2h21. Those were the starter limits. The same minute still showed 3,866 belt orders and all 135 construction robots busy. A belt in the starter bin could be hundreds of tiles from its job. Raising the belt limit would have spent more iron in the same bin.

The reason for waiting on AM2s changed during the run. First the output cap was 12. Later, the AM1 maker at (24,32) ran out of iron even with gears and circuits at the machine. The [new branch](kw_amspur.py) takes iron off the mixed line at (26,52) and divides it between that maker and the drill assembler. The AM2 reserve is now 36. The green machine at (8,−4) gets its iron request back as the pole reserve fills. The planned [iron junction](kw_cuscale.py) will share the starter's northbound plates between gear production and the green circuits for the roboport line.

### Matched production counts

All columns count products made since 1h30 in the field, including items already placed. The 2h21 rows include different orders. A smaller backlog alone cannot prove more production.

| Time | Record | AM1 | AM2 | Drills | Furnaces | Ports | Basic arms | Yellow belts | Underground ends | Splitters |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1h59 | kw_mall141 | 39 | 18 | 23 | 23 | 4 | 611 | 2,752 | 172 | 39 |
| 1h59 | kw_supply141 | 41 | 27 | 22 | 28 | 5 | 581 | 2,786 | 174 | 48 |
| 2h21 | kw_mall141 | 43 | 29 | 26 | 76 | 9 | 1,074 | 4,370 | 240 | 76 |
| 2h21 | kw_metals141 | 71 | 56 | 49 | 56 | 9 | 897 | 4,472 | 276 | 77 |
| 2h21 | kw_supply141 | 106 | 60 | 60 | 66 | 9 | 917 | 4,078 | 252 | 71 |

In `kw_metals141` all eight lead drills were standing, but six belt positions still broke the mine outlet at 2h20m45s. No iron reached the new furnaces. In `kw_supply141` the plan released the large bus extension once the first eight drills and both junctions were installed. At 2h11m30s the robots also got the orders for the remaining 24 drills on the first line, the separate 27-drill line and the second 24-furnace stack. All 375 workshop parts were in place.

At 2h14m55s the first stack had made 216 plates. At 2h16m50s iron was on the bus at x=115 and x=142. The furnace count rose from 236 plates at 2h15 to 1,616 at 2h20m45s, averaging 240 plates per minute. The steel row had produced 112 steel plates by the last survey. Of 39 installed eastern drills, 12 were working and 27 were waiting for output space. The first collector still needed 37 belts. The second route had seven drills and nine furnaces. Two of the three northern relays were active. The 12 copper furnaces had no ore and none of the 15 northern drills were standing.

At 2h21 there were 638 yellow belts in stock, 1,557 outstanding belt orders, 145 busy construction robots and no reported losses. Output rose by 236 yellow belts in the last three minutes while stock stayed within two of its cap at both endpoints. Keep the belt reserve at 640 and focus on delivery.

The northern iron junction had two splitters and a belt still waiting for placement after the old line was removed. After this replay I changed the plan to keep the old belt intact until two splitters and one belt are free and at most 100 belt placements remain. This change passed the plan and geometry checks. Its timing in game is untested.

An earlier trial, `kw_ore125`, lost oil and science buildings after the 1h55 raid. The guard assemblers had finished guns and magazines, but their output bins were still ghosts. The revised order requests chest materials earlier, takes the first turrets and magazines directly from the machines and spreads cover across the northern and western approaches. The four specific relocations avoid the copper belt at (30,−46). The later mine orders remain in place.

### Material flow

* [First eastern route](kw_eastcap.py) starts with four drills on each side of a collector. The first trunk and pit need 91 placements, plus two permanent splitters. Underground crossings replace long stretches of surface belt. The remaining 24 drills join the same line after the first eight are connected. Its yellow belt carries at most 900 ore per minute.
* [Second eastern route](kw_ore2.py) adds 27 drills on the edges of the same patch. Its separate belt runs west along y=−2 to the [second stack](sb_second.fk) at x=133. The x=139 splitter balances the two iron lanes. At 30 ore per drill per minute the second line can supply 810 plates per minute. The two ore surveys overlap, so their resource totals cannot be added. Some edge drills cover as little as 1,130 ore.
* Northern copper has 15 planned drills and 12 steel furnaces for 450 plates per minute. At full load the two circuit banks alone need 1,800 copper plates per minute. This remains a shared supply for commissioning. The [new branches](kw_bankfeed.py) take copper downstream of the furnaces at (105,49) and iron after the balancer at (143,59). They reach both banks from the north while preserving both through lanes. The plan builds the branches before cutting the two original belt tiles.

### What it costs to order the next blocks

The [recipe model](foundry_numbers.py) prices the actual compiled modules without salvage credits. Iron includes steel production. Figures round to the nearest whole plate, with half plates rounded up.

| Group | Placements | Iron | Copper | Steel included |
|---|---:|---:|---:|---:|
| First eight drills, final trunk and two splitters | 93 | 496 | 67 | 0 |
| Remaining 24 drills and belts | 81 | 638 | 108 | 0 |
| Second mine line and stack | 501 | 2,667 | 233 | 144 |
| Northern mine and relays | 176 | 1,743 | 761 | 135 |
| Northern copper intake and stack | 376 | 1,013 | 67 | 72 |
| Two plate branches and their taps | 168 | 571 | 30 | 0 |
| Both green circuit banks and spare outlet | 557 | 3,290 | 810 | 80 |

Run `python -B kw_check.py` for geometry and feed checks. Use `python -B kw_materials.py kw_supply141 --map --bill` to reproduce the map, field table and costs. The figure uses the planned layout above and installed counts below. Capacities are calculations. Field output comes from furnace counters in `sb_flow.lua`. The working plan continues to 3h07. The latest replay stops at 2h21 with future orders open.

## Inserter supply and workshop commissioning

[Measured workshop map](Kilnway-workshop.png) · [Iron branch](kw_armfeed.py) · [Starter plate routes](kw_prime.py) · [Inserters](kw_armwing.py) · [Belt tiers](kw_speed.py)

The comparison uses production since `steady50_ninety`. The two runs share the same 1h30 world. The counters below include machines and parts the bots have already installed.

| Game time | Run | Basic | Long | Fast | Storage chests | AM2s | Belts | Underground ends | Splitters |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1h46 | kw_rush119 | 180 | 24 | 0 | 0 | 15 | 1,492 | 154 | 9 |
| 1h46 | `kw_mall141` | 315 | 51 | 0 | 0 | 12 | 1,490 | 130 | 21 |
| 1h59 | kw_rush119 | 255 | 27 | 0 | 5 | 34 | 2,830 | 214 | 45 |
| 1h59 | `kw_mall141` | 611 | 80 | 12 | 36 | 18 | 2,752 | 172 | 39 |
| 2h21 | `kw_mall141` | 1,074 | 128 | 78 | 54 | 29 | 4,370 | 240 | 76 |

The original inserter assembler at (20,32) was waiting for iron in the middle of its production run. Two pickups at (8,56) and (9,56) now supply the green circuit maker and cross under the gear return directly to that assembler. By 1h39m45s all 39 components were standing. At 1h54m30s the plan orders two fast arms for the circuit output and the gear and circuit input. The new fast and long cells in the starter keep their recipes. The old late switch from fast back to basic inserters has gone.

The bus shops now get early power and construction coverage from (87,86) and (127,88). The iron and copper pickups at (27,52) and (30,28) filter the mixed starter belts. They merge with the full smelter lines at (90,58) and (105,63). The plan briefly redirects iron from the belt shop and orders first batches from the western iron buffers and northern copper furnaces. The field runs use the base's own inputs.

### What was built

At 1h55m55s the two initial plate lines had all 173 components installed. At 1h58m50s the main shop had 276 of 285, the inserter shop had 80 of 90 and the mall section of the bus had all 94. The missing 19 parts were all basic inserters. The base had 12 AM2s in stock at its starter limit at 1h59. Delaying the larger circuit orders reduces AM2 demand in this interval.

The first complete field read at 2h03m50s counted all 285 parts of the main shop and all 90 in the arm wing. By then the six arm machines and nine of the twelve main machines had produced at least once. The first AM1 and AM2 crafts in this block were recorded by 2h06m45s. The lab assembler completed the first lab by 2h18m45s and a second by 2h20m45s. All 18 machines had then completed a craft. These are observations of the individual machines in [the instrumented replay](kw_mall_watch.lua), separate from the factory-wide totals.

After the initial burst of production, the arm pickups left little iron for the main shop. The last test tried a [four-piece bypass](kw_share.py) around those pickups. Both splitters and one of the two belts were standing at 2h20m45s. The belt at (98,59) was still a ghost. The test does not establish sustained throughput. At 2h21 the construction queue still needed 3,866 belts and 92 AM2s. The interval reports recorded no losses in `kw_mall141`.

The earlier workshop plan extended to 3h07. Its field run ended at 2h21. The old midgame hall still issued several duplicate orders from 2h15m20s in that test. The checked-in version replaces those groups with the tested upgrade modules. It also drops the rejected water placements and keeps the new observer in a separate file. Treat the measured times as evidence from the named experiment. Later orders and the final cleanup have been checked statically.

The queue treats `made` as a lifetime count. The start had 1,743 basic inserters already made. Both shops were complete when the next circuit orders went out at 2h03m50s. The fallback checks that another 680 have been made and at most four basic arms remain as ghosts, or that another 800 have been made. The mine, metal stacks, coal route and two workshops build in parallel. The earlier `kw_bench125` had released the circuit orders at 1h53m30s and still had 28 basic inserters missing from the two shops at 2h04m50s.

A northwest attack in `kw_arms128` reached the oil and smelting lines. The revised plan moves the rear guns at 1h55m55s. Two emplacements at (−37,−30) and (−32,−30) were supplied before the raid. The game rejected a second row on water and its two ammunition orders. Those failed commands are removed from the working plan. The northern line also saw combat. The counters record 14 additional small biter kills between 2h00 and 2h01, without identifying which turrets made them. The eastern coal pit gets two of the spare turrets at 2h04m50s while mine research is pending.

### What the supplied tests prove

* The 90-part inserter shop at (99,60) makes gears, wire, circuits, basic arms, long arms and fast arms from the two plate belts. All six assemblers are AM1s. The test stocked 120 basic, 60 long and 120 fast arms by minute 24. The west side has two more cells for bulk and stack inserters. With 24 advanced circuits and regular fresh deliveries of jelly, carbon fiber and processors, the extension reached 12 bulk and eight stack arms by minute 39. Stack production needs the Gleba chain.
* The iron tail continues to the red and blue workshop at (99,89). Three aligned columns serve belts, undergrounds and splitters. The red and blue machines share one gear belt. The first red batch uses yellow parts and green circuits delivered by the swarm. Blue machines draw from red bins above their reserves and branch lubricant off the frame supply at (201,89). The test stocked 48/10/6 red and 20/4/2 blue items in 30 minutes with both tiers enabled. A separate fixture checked the automatic requester feeds.
* The plan orders logistics 2 and bulk inserters at 1h47, logistics 3 after the purple technology and lubricant, and the logistic system after space science. The bulk, stack and belt upgrades have separate build conditions. Eight recipe positions in the later hall are now supplied by the three western modules. The checks still cover the original 47 distinct products.

## Early construction mall

[Measured production](Kilnway-mall-output.png) · [Starter feeds](kw_gearfeed.py) · [Local smelting](kw_beltmill.py) · [Bus workshop](kw_shopline.py)

`kw_rush119` and the previous `kw_tap187` start from the same 1h30m world. Each number is production since that start. A pair of underground belt ends counts as two items. Bots install equipment while the sites are being measured.

| Elapsed game time | Plan | AM2s | Belts | Underground ends | Splitters |
|---|---|---:|---:|---:|---:|
| 1h40 | Previous | 2 | 826 | 20 | 0 |
| 1h40 | Revised | 9 | 876 | 68 | 3 |
| 1h52 | Previous | 9 | 1,812 | 22 | 2 |
| 1h52 | Revised | 30 | 2,110 | 212 | 30 |
| 1h59 | Previous | 16 | 2,228 | 22 | 2 |
| 1h59 | Revised | 34 | 2,830 | 214 | 45 |

In one-minute samples, the 30th AM2 arrived 61 minutes earlier, the 2,000th belt five minutes earlier, the 180th underground belt end 79 minutes earlier and the 30th splitter 72 minutes earlier.

### How the starter supplies the swarm

* The first long arms start at 1h31m05s. Two cross-bench arms have their own order. Their absence can no longer prevent the chest and long-arm makers from receiving materials.
* The AM1 press at (24,32) gets its first materials at 1h31m20s. Both its input and output arms now allow a stock of 24. The old input arm shut off at four. The requester at (3,−1) supplies AM2s and poles together. A separate iron pickup feeds the gear maker at (0,−4).
* At 1h33 two green science machines take splitter and underground belt recipes. Two reclaimed storage chests take their outputs. The four remaining green machines keep their recipes. An iron branch at (11,62) crosses beneath the belt bin and joins the crossing shops at (23,65).
* Replacing five belts removes coal that was blocking two furnace inputs. The western copper furnace at (−44,28) now feeds the cable line through an underground crossing. All four local steel upgrades were installed by 1h39m45s.
* The six-furnace row starts construction at 1h37m05s. It takes ore from x−1 and coal from y69. Long arms put plates onto y68. At 1h39m45s all six furnaces were working. The earlier 112-minute comparison without this row, `kw_mill112`, had made 1,654 ordinary belts. The revised comparison also changed the arm supply and startup orders.
* By 1h51m55s the six-furnace row, both iron feeds, both starter benches and their two links were installed. The new bus workshop had 114 of 285 parts. All 28 splitter sites visible in the bus district (x80–262, y15–105) were occupied. At 1h52m05s the plan orders a pickup at (22,65) from the iron merge, with a network limit of 160 plates. The bin at (21,65) lies just inside the logistics area of the port at (33,41).

### Bus workshop

[Compiled module](kw_shopline.fk) at (132,69) needs 12 AM1s and no AM2s to build. It takes iron, copper and steel, makes cable, circuits and gears locally, and inserts AM1s directly into the AM2 machine. Its belt outlet supplies the splitter, underground and lab cells. Finished items stay in local bins. The steel pickup shares the main bus. The original shop remains available for older plans.

The isolated supply test filled all eight bins by minute 15 with no withdrawals. It reached 24 AM2s, 160 belts, 40 underground belt ends, 16 splitters, 12 drills, 50 inserters, eight AM1s and two labs. The isolated furnace test delivered 106.5 iron plates/min from minute two to six. Both tests used supplied inputs.

### Field limits

The last survey at 1h58m50s found 130 of 285 parts standing in the bus workshop. The new plate bin was on network 3 with four plates. Its pickup inserter at (22,65) was still a ghost. The plan also draws plates directly from the three existing furnaces at (3,66), (5,66) and (7,66).

By 1h59 the starter made 255 ordinary inserters, down from 298 in the earlier run. It made 73 in the last seven minutes but had none free and 354 on order. Steel production came to 914 plates against 1,064 previously. The next constraint is getting arms and iron to the construction sites. Keep the original circuit feed until the new iron spur is built.

`kw_rush119` reached tick 428400 with future orders still open. The comparison ends here. Later construction, research and flight orders stay in the editable plan through 3h07 and need a fresh replay after the mall changes.

## Earlier field evidence

[Metal district at 3h06m50s](Kilnway-bus-live.png) · [Whole base and future orders](Kilnway-frontier.svg)

The continuous [plan](kilnway.plan) starts at `steady50_ninety`. The previous plan at 2c81c40 produced the private record `kw_tap187`. Its last complete site survey was at 3h06m50s. The end at 3h07 is a measurement point. Change any part of the plan and let FK reuse only matching history.

| Survey | What the game showed |
|---|---|
| 1h58m50s | The five eastern relay sites reached (270,-22). The far port was charging. |
| 2h07m50s | Seven drills were working in the east. The first iron stack had finished 244 plates and iron was on the main bus at (142,60). |
| 2h24m | The five-machine military block completed. Grenades needed separate coal deliveries. |
| 2h31m50s | All three metals were on the bus at x115. Five northern drills were working. The construction mall had made 87 electronic circuits. |
| 2h44m30s | Land mines unlocked and the plan issued the explosives and mine workshop. |
| 2h59m50s | All three metals passed x142. New stacks had made 10,652 iron, 2,408 copper and 1,112 steel plates. The academy was installed. The frame block had 135 of 151 entities and its supplies had 207 of 281. |
| 3h03m30s | Logistic robotics finished. During the four minutes from 3h to 3h04 the factory made 57 green packs, 292 belts, 12 underground belts, seven splitters, nine AM1s, six AM2s and 40 fast or long inserters. |
| 3h06m50s | The new stacks had made 12,439 iron, 2,813 copper and 1,195 steel plates. All three metals were passing x142. The survey counted 25 active ports, 12 eastern and six northern drills working, and six working turbines in the extension. |

### Changes that moved construction forward

* Give the five eastern relays the first new roboports. The first westbound ore feed uses the installed underground belts in the head of the smelter. With the furnace outputs full and the bin arm still missing, construction robots can take stock directly from the furnace outputs. Once built, the pickup at (96,59) keeps supplying iron.
* [Study](kw_study.py) supplies iron from (9,57) to the circuit assembler at (12,31). Inserters pass four green science machines before the overflow bin. [Pipe shop](kw_pipebench.py) takes pipe directly from the starter engine block. [Power extension](kw_turbines.py) shares the reactor and uses the spare heat exchanger and six turbines. All six added turbines were working at 3h06m50s.
* [Bus stock](kw_bus_stock.py) uses free space between the iron and circuit lines. Its gear assembler takes plates from y71 and the upper pickup draws boards from y77. Both outputs have storage limits. At 2h40 the turret shop switches to chemical plants. After land mines unlock, the starter releases the basic magazine and grenade assemblers for construction. The military block would need those two assemblers and three arms back for sustained production.
* In `kw_press158`, the northern raid at 2h29–2h31 cost six drills, nine poles and 60 belts. In the revised plan two rear turrets move to the copper drills at 2h24. Both were supplied by 2h29. The 2h32 comparison recorded no lost structures. Another raid reached the circuit banks around 2h52. The attempt to send guns to the ore merge did not protect those banks. By 3h the run had lost 101 ordinary belts, 24 poles and three AM2s, among other items.
* At 2h56m01s, the relay at (61,−170) already covered the first target area. The plan issued [a concentrated wave](kw_frontier.py) of 50 mines, then a [three-row screen](kw_screen.py) of 72 at 2h57. The interval at 2h59 showed two spitter spawners and one worm killed with no further construction robot losses. The survey no longer showed the two spawners at (98,−148) and (105,−147). At 2h59m50s every mine position in both sets was filled. Seven northern and two northeastern spawners were still visible. The remaining two 50-mine waves wait for the extended northern relay line. The four rows of 234 mines behind the copper approach are only part of the planned perimeter.
* The [iron return](kw_iron_return.py) starts on the outside of the smelter at (89,60). Six underground crossings bring plates back to the old base at (−2,61). At 2h59m50s it had just 11 of 86 entities installed. Ten furnaces at x88 held 100 plates each. The 3h order draws 90 per furnace and uses the existing stocks of gears, circuits and inserters to supply the starter mall and labs in parallel.

* The mine workshop took the (3,−32) acid connection before the battery supply arrived. The [pole relocation](kw_minepost.py) keeps the mine assembler powered. At 3h05m10s the replacement pole stood at (1,−32). At 3h06m50s both (3,−32) and (13,−32) held acid and the mine assembler was working. The remaining 30 underground pipe ghosts on the frame supply still interrupt delivery to the east. The layout check now includes this overlap and the replacement pole's reach.

### Open work at 3h07 on the previous plan

* The 3h07 interval shows 169 construction robots, 50 logistic robots and concrete at 11.7%. Over the last seven minutes the factory made 502 belts, 22 underground belts, 15 splitters, 11 AM2s and 113 green packs. The game still reported outstanding demand for 1,209 belts, 146 underground belts, 21 splitters, 89 AM2s and 39 underground pipes. The main grid met demand at the final interval.
* The iron return has 76 of 86 parts installed and needs ten underground belt pieces. The splitter at (143,61) is still a ghost. Restore this iron branch and the damaged circuit rows before counting their output. Finish the return to feed the old shops without relying on furnace pickups.
* The aligned frame block has 144 of 151 parts, missing all five AM2s and two long inserters. Frame supply has 251 of 281 parts, and the steel feed 40 of 43. The two science rows await research. Purple, yellow, white, mined uranium, new fuel cells and launches have no field production yet.
* The mine shop made 408 mines, with 278 in stock. The northern relay line has 22 of 23 parts. It needs one more roboport for the two remaining waves. Check the northeast spawners as well. Keep the campaign ahead of further expansion.

### Replaying a field check

From C:/fk/ember with PYTHONPATH=C:/fk, run `python -B -m fk sim play kilnway.plan --check` first. `python -B kw_field.py kw_new_name` runs the FK planner with a new record. The optional helper checks recently written checkpoint metadata with FK's own plan and file hashes. It rejects newly added tracks that would have started earlier. The construction status read omits inventory and blueprint fields and compares the result against a full FK observation on first use. Ordinary plan reads and the game clock are unchanged. The standard FK command remains available. Both leave future orders open at the observation horizon. Check the final tick and the action findings, including requests waiting on stock and requests for more than the target can hold. FK reports unfinished tracks with exit code 1 even when the requested observation time is reached.

## Advanced production

The modules compile independently. Ground placement and power checks cover 208 new loads and compare the eastern footprints against the surveyed cliffs and water. The academy and part of the frame and steel supply are in the field. Late recipes, science delivery to labs, silo feeds, the outer mine screen and platform operations remain unverified. The following figures come from isolated tests.

| Supplied fixture | Result | Field connections |
|---|---|---|
| Purple | 18 packs/min | Isolated row with six belt inlets, local electric furnaces, sticks and rails, and three pack assemblers. |
| Yellow | 20.25 packs/min | Isolated row with belts for frames, low-density structures and processors. |
| White | 60 packs/min | Four AM2s tested at zero gravity and pressure with external ice, carbon and plates. Asteroid supply and the return to the ground still require a platform test. |
| Launch | 27 processors and 24 rocket fuel/min | Six processor AM2s, eight fuel AM2s and four solid fuel plants. The test supplied both circuit types and kept fluid networks filled. Measured minutes 2 through 6. |
| Uranium | 271 ore processing cycles, 20 fuel cells in ten minutes | Actual surveyed patch reproduced in the lab. Twenty drills, six centrifuges, one unbarreler and one cell assembler. The test supplied 120 acid barrels and 100 iron. U-235 yield varies. |

The uranium survey counted 1,943,313 ore across 484 tiles. The power line crosses north of the cliff. Sulfuric acid barrels enter at (410,99), iron at (446,56). The cell shop releases at nuclear power, independently of the earlier processing unlock. Acid barrel production, delivery and fuel reprocessing still need field work.

The circuit tails at y50 and y55 continue to the processor bank. The battery acid header continues to (273,69). Connect light oil at (285,69). At full speed budget 540 green and 54 red circuits plus 135 acid/min for the processors. The fuel machines need 2,640 light oil/min including solid fuel. The plan orders a first 50-part fill for each silo. Sustained reload, cargo delivery, starter-pack launch and creation of the platform remain open.

## Belted science

[Compare the two layouts](Kilnway-columns.svg) · [Compiled layout](Kilnway-science.svg) · [Reusable pack rows](kw_packs.py) · [Launch and quarry connections](kw_packfeed.py) · [Joined test](kw_packtest.py)

The three columns keep all machine centres within each chain at the same x coordinate. [The layout check](kw_check.py) reads the compiled entities and compares both the recipe counts and their coordinates. The science assemblers form matching rows at y124, 128 and 132.

| Column | Machines on this axis | Count |
|---|---|---:|
| x207 | Battery plant, two electric engine assemblers, three frame assemblers | 6 |
| x239 | Eight low-density structure presses and three yellow science assemblers | 11 |
| x253 | Four module assemblers, one electric furnace assembler, a stick press, two rail presses and three purple science assemblers | 11 |

Compared with 3944b3b, the seven science and supply layouts use 678 ordinary belt tiles instead of 791. Horizontal tiles fell from 234 to 206, underground pairs from 27 to 24 and splitters from one to zero. These counts exclude the unchanged bus and the upstream quarry. The two quarry lanes run east together on y106 and 107.

The joined test starts with empty launch bins. At six minutes the science bins held 33 purple and 30 yellow packs. At ten minutes they held 114 and 108. That gives **81 purple and 78 yellow in the four-minute measurement window**. Use 18/min for sizing. Transfers arrive in batches, and the two dedicated productivity assemblers supply six modules/min.

* The purple module starts at (248,105). A single branch of the launch steel line supplies both the furnace and the rail presses. The other belt beside them carries productivity modules and electric furnaces on separate lanes. Iron comes from the mall drop. Local sticks and quarry stone share the opposite belt at the rails. The separate quarry test delivered 120 stone and 75 bricks/min against a budget of 90 and 60.
* Yellow starts at (236,122). Frames from the west and structures from the north share one input belt, with processors on the other side. Steel enters the frame line at (202,66). [The frame factory](kw_frames.py) makes its own electric engines. [Its supply line](kw_framefeed.py) taps motors and green circuits, produces batteries from plates and acid, and pipes lubricant from (−19,−15). The acid tap at (2,−22) feeds both batteries and [six processors](kw_chipacid.py). The frame test delivered 6.75/min.
* Two inserters feed yellow from the launch district when the network has more than 50 of the respective item. This gives the first rocket priority. Other consumers can still draw from those stocks. Allow 18 low-density structures and 12 processors/min for yellow at 18 packs/min. Both launch bins held 50 at minutes six and ten in the joined test.
* The two output chests at (249,134) and (242,134) serve the existing laboratory requester. All ingredients arrive on belts. The ten layouts including supply routes and the academy need 1,118 straight or turning belts, 56 underground belt pieces and 152 underground pipe pieces, plus the launch spine changes.

The test uses the surveyed quarry with coal, powered buildings, and supplied plates, steel, circuits, plastic, engine units, lubricant and sulfuric acid at the factory boundaries. It exercises actual acid and lubricant routes, batteries, electric engines, frames, rails, productivity modules, furnaces, low-density structures, processors and both science rows. It does not test upstream capacity, competing rocket launches, robot construction or pack consumption. The field run has yet to unlock either pack recipe.

## First flight

The platform branch assumes the first surface is platform-1, with hub origin (0,0). Verify these at creation. The two alternatives share a 31-panel hull with three leading collectors, three crushers, two furnaces, one magazine machine and 12 guns on two ammo belts. The deck checks found no footprint overlap or disconnected island. The orbit configuration uses 594 occupied tiles outside the original deck. The transit configuration uses 498. Budget spare tiles and ammo in addition to that geometry. The older 26-flight estimate is a planning allowance. Repack the actual bill, including 128 belts and eight long inserters in orbit.

The plan waits for platform creation before placing the hull and for the collector unlock before placing the white row. It orders the south refit only after Vulcanus discovery. This ends local white production. The separate propulsion fixture produced water and delivered both correct fluids to the two thruster inlet positions. It did not fly. Check collector filters and overflow, hub inventory, solar production, plate and ammo reserves, cargo transfers, rocket requests, repair stock, thruster clearance and asteroid damage before setting a destination. The plan does not command departure.

## Reproduction

Run from C:/fk/ember with PYTHONPATH=C:/fk. For a short workshop replay, set the last line of kilnway.plan to the observation horizon and run python -B kw_field.py kw_recheck with a fresh record name. Pass that name to kw_workshop_report.py after a site read at 119 minutes or later. The two earlier reports use historical play records. The working plan retains its full 187-minute horizon. Only the isolated Oracle tests modify test-world conditions. The fuel fixture uses the kw_range119 ore survey and the clearance check reads kw_switch124 and kw_defend132. The stone test reads ember2survey.txt.

```
python -B launch_build.py
python -B kw_packs.py --check
python -B kw_quarryfeed.py --lab
python -B kw_frames.py --test
python -B kw_framefeed.py --test
python -B kw_packfeed.py
python -B kw_frontier.py
python -B kw_launch.py --check
python -B kw_chipacid.py --test
python -B kw_packtest.py --debug
python -B kw_packmap.py
python -B kw_columns.py
python -B kw_gearfeed.py --check
python -B kw_beltmill.py
python -B kw_beltmill_test.py
python -B kw_shopline.py --test
python -B kw_mall_report.py kw_rush119
python -B kw_study.py
python -B kw_armfeed.py
python -B kw_armwing.py --test
python -B kw_speed.py --test --test-requesters
python -B kw_prime.py
python -B kw_share.py
python -B kw_workshop_report.py kw_mall141
python -B kw_pipebench.py
python -B kw_turbines.py
python -B kw_bus_stock.py
python -B kw_minepost.py
python -B kw_iron_return.py kw_bore168 kw_relay176
python -B kw_screen.py
python -B kw_ship.py
python -B kw_check.py
python -B -m fk sim play kilnway.plan --check
python -B kw_atlas.py kw_tap187
python -B kw_bus_report.py kw_tap187
python -B kw_packs.py
python -B kw_launch.py
python -B kw_fueltest.py
python -B kw_drivetest.py
```
