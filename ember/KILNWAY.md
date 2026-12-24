# Kilnway | live factory plan

**Active field.** [Continue the protected three-hour save](THREE-HOURS.md) · [Inspect the mine coverage](Kilnway-mines.html). The operating branch is in `ember-parallel`. It starts at the three-hour save from `kw_shopflight180` and reaches uranium processing with six working centrifuges. The table in the field report identifies each plan and the corresponding saved game.

**Earlier campaign.** [kilnway-open.plan](kilnway-open.plan) starts from **steady50_ninety**. Edit the earlier campaign to change the bootstrap. Git preserves the design and FK can reuse a matching prefix automatically.

[Interactive factory atlas](Kilnway-atlas.html) · [Mine loop and patrol](KILNWAY-PERIMETER.md) · [Campaign and field evidence](KILNWAY-FRONTIER.md) · [Sizing arithmetic](FOUNDRY-SIZING.md) · [Supplied factory tests](KILNWAY-LAB.md) · [Midgame equipment](KILNWAY-MALL.md)

The 4h [robot workshops run](KILNWAY-FRONTIER.md) reached 17,526 standing structures, 530 builders and 42 roboports. It made 414 chemical packs and finished on concrete research. All seven wells backed up at two missing underground pipes. The current plan gives western iron its own [pipe shop](kw_wellpipe.fk), sends refinery water with the oil order and feeds a second [acid plant](kw_eastacid.fk) from eastern iron. In the supplied test, seven wells supported 4,341 uranium ore and 40 stored fuel cells in 15 minutes. The campaign has yet to demonstrate that chain.

The three-hour `kw_shopflight180` replay reached **13,821 structures, 26 roboports and 269 builders** including 16 on the spider. It placed 11,110 net additional structures. All 13,036 submitted sites were accepted. At the cutoff, 10,452 of those sites had direct evidence of construction, 1,831 ghosts remained and land mine research had reached 21.6%. The game reported the roboport intake missing during an upgrade, and two pickup orders selected the parked spider. The current plan waits for the installed roboport shop before upgrading its intake and parks clear of the two pickup rows. No paste or wire orders failed.

The same run made 69,960 iron plates, 4,244 steel plates, 1,391 red circuits, 182 AM1s, 93 AM2s, 171 engines and 165 electric engines after minute 90. It produced 46 blue packs, 56 military packs and no purple, yellow or space packs. It had no processed uranium, rockets or ship. The following changes are in the newer plan.

## Bringing the iron and inserter lines online

[The western iron line](kw_ironworks.fk) uses eight top-level nets to connect six construction orders. Run `python -B kw_ironworks.py --cuts` to match all 522 sites to the orders and check that FK detects twelve separate breaks in the line. The [steel row](kw_relayworks_steel.fk) checks the two plate pickups, the coal pickup and every furnace through to storage. The [steel export](kw_steelexport.fk) checks the pickup at the engine lift. FK checks 177 named nets across the two pits, the coal mixer, the 32 furnaces, the two shared bins and the steel tunnel. In the supplied mill, 20 mining drills sustained 600 plates/min over the last nine minutes. In the field, look for all 64 furnace hands. The [survey checker](kw_netwatch.py) matches square furnaces by their four occupied tiles and checks each assembler recipe.

In `kw_pitload106` the second pickup dispatched eight drills, all installed at 1h42m18s. In `kw_gearfront136` nine drills had power by 1h51m50s. At 1h57m55s 32 belt ghosts still separated the first row from its outlet, and the mixer had 40 belt and three long arm ghosts. Keep the two mining routes separate in the surveys.

The [starter gear press](kw_clockwork.fk) transfers gears straight to the long inserter assembler. Its second arm supplies the network. The fast inserter press now sits at (5,12). With plates, circuits and regular inserters supplied, the starter stored 50 long inserters, 50 spare gears and 20 fast inserters in four minutes. All three remain within the original power grid. The [engine branch](kw_crank.fk) orders its four crossings and pipe arm at 101m30s, just after the planned pit pickup. Wire it after the west relay and steam feed are ordered. At 2h40 in the older run all five long arm jobs were still pending, while the long inserter press had 48 inserters, 58 plates and zero gears.

The [western drill shop](kw_rigshop.fk) draws from the existing plate return. In six supplied minutes the original storage chests reached their limits of 24 drills and 120 gears. The lab consumed no supplied gears. Deliver green circuits to the drill assembler and let the adjacent gears go straight into it. The spare gear press supplies the mall. The [eastern wing](kw_armworks.fk) builds all three kinds of inserters from iron and copper. In a supplied test it stored 120 basic, 60 long and 120 fast inserters by minute 21. Iron continued down the bus.

### Compare the opening at the same game minute

Run `python -B kw_window.py --brief kw_shopflight180 kw_gearfront136 kw_directarms108 kw_pitfirst108 --end 108`. The first columns count standing sites, ports, builders and open ghosts. The following columns count output since 90 minutes. A full production count can include items already consumed by another machine.

| Replay at 1h48 | Standing sites | Drills made | Regular inserters | Long inserters | AM1 | AM2 | Engines | Blue packs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `kw_shopflight180` | 4,697 | 30 | 347 | 63 | 27 | 6 | 70 | 44 |
| `kw_gearfront136` | 4,728 | 35 | 353 | 61 | 34 | 13 | 69 | 44 |
| `kw_directarms108` | 4,775 | 29 | 233 | 46 | 41 | 17 | 51 | 30 |
| `kw_pitfirst108` | 4,801 | 31 | 355 | 61 | 32 | 14 | 65 | 44 |

In `kw_gearfront136`, 19 western drills stood at 2h11m50s. Nineteen missing belts still interrupted the two mine lines. The mixer needed eight more belts and three long inserters, and all 32 furnaces lacked fuel. At 2h16 the run had made 63 drills and 162 engines and reached radar research. The same minute in `kw_shopflight180` had 43 drills and 127 engines, with explosives still in research. Builder counts went the other way, from 225 down to 174.

In `kw_directarms108`, all three mixer arms stood by 1h44m55s. At 1h45m50s the starter gear press, direct transfer and spare gear bin were installed. The long inserter output chest was still a ghost. The game accepted all 6,802 sites in `kw_gearfront136` and all 3,842 in `kw_directarms108`.

Keep the 61-site engine feed at 101m30s. In `kw_pitfirst108` the spider left with nine drills instead of four. By 1h48 the new timing yielded 122 more regular inserters, 15 more long inserters, 14 more engines and 14 more blue packs than `kw_directarms108`. It also cost nine AM1s, three AM2s and 46 red circuits. At 1h48 the factory had 137 builders, seven ports and 1,631 ghosts. All 3,836 submitted sites were accepted and 1,828 had direct construction evidence. The observation ended with later orders pending.

The pit pickup at 1h41m07s had only 18 of 170 requested belts and six of 19 poles. At 1h42m13s all nine drills stood without power. At 1h44m55s the southern mine row still needed 52 belts and nine poles. The mixer needed 94 belts, three poles and three long inserters. Only 12 of 61 engine feed sites stood. At 1h45m50s the starter gear and long inserter bins were still ghosts. Check these routes with `python -B kw_netwatch.py kw_pitfirst108 pit_south westmill_bridge crank clockwork`. Reserve belts and poles for the mine and mixer together so ore reaches the furnaces.

## Deploying the factory

The [mobile crew](kw_outrider.py) starts with the parked spider at (14,4). Clear its inherited trash settings, withdraw 16 builders from (−14,−23), then order five drills, 200 belts, a splitter and 38 poles. Ask for the crew last. The port supplies robots through the game's normal inventory orders. Check what actually boarded at 92m40s. The 90-minute spider has a reactor, two personal roboports, a 21.21-tile construction radius and no crew. Vehicle logistics arrives later.

The first stop is the quarry at (68,−6), then the mill at (−3,68). Return to (14,4) to request ten AM1s, twelve drills, a splitter and 170 belts. Visit the tool shop at (13,32), copper shelf at (−69,4), then the [western workshop](kw_machinefeed.fk) at (−72,37) for 22 seconds. The five workshop machines issue at 1h34. The four competing machines are outside this stop's reach. Spend 16 seconds at (−72,65) for the northern belt press, its gear maker and the [roboport shop](kw_westport.fk). Return to the dock for 118 seconds as the next drills come off the line. Load up to three AM1s for the drill shop, 19 poles and 24 inserters. Go straight to the west pit at (−143,75). Release [the southern row](kw_pit_south.fk) at 93m05s with the pole grid for both rows. Stay 48 seconds after arrival, spend 18 seconds at (−116,59), then stop for 24 seconds at the [drill shop](kw_rigshop.fk) at (−81,39). Release [the northern row](kw_pit_north.fk) after reaching (−57,17). The [two rows](kw_pitrows.py) contain 157 sites and 13 pole connections. Survey the eastern mine at (282,−53) before ordering its 349 sites. After the outer survey, return to the dock via (−32,4).

The [starter dock](kw_dock.lua) finds the parked kit-spider within six tiles of (14,4). The first reload after the outer survey returns recovered supplies and targets 225 belts, 45 poles, two splitters and five drills. It assigns distinct inventory slots, preserves pending requests and leaves at least two fuel cells aboard when returning recovered fuel. Construction robots make every transfer. Check the actual cargo before counting it toward an outpost. On each loaded eastbound trip visit (12,−24) and (48,−24) first. The two stops cover the entire 163-site circuit bank. Survey after the second stop, then visit the quarry and the nine eastern mine stops. After that circuit, check for work every 20 minutes while fewer than 21 ports stand. Dispatch when 80 belt jobs or six drill jobs remain and the network has 100 belts or two drills.

On each return trip, load for 138 seconds, work the western machine shop, belt and tunnel shops, smelters, well pipes, pit and copper intake, then return to the dock. Load for another 138 seconds and visit the eastern sites. The six western stops cover 870 sites within 18 tiles per axis. The first two stops are (−81,39) and (−73,63). This leaves six tiles between the nominal parking positions and the machine and furnace pickups. [Dock orders](kw_dock.lua) count each reachable ghost once and subtract cargo already aboard. Keep pending orders and use separate inventory slots. The [isolated spider test](kw_dock_test.py) verifies the requests. In the campaign compare the cargo before departure and after construction.

Select **West iron** or **Ore shuttle** in the [atlas](Kilnway-atlas.html) to see the original mining routes. The six additional western stops are listed in [the crew schedule](kw_outrider.py). **Construction range** shows the personal construction squares. On **West iron** the survey strip counts installed parts, active drills and furnaces, and missing belts for the pit, junction and smelters separately. It appears when the survey covers all three modules.

At 1h30, reserve the starter's first inserters for its own circuit intake and engine pickup. Close the green science branch, recover the seven spare inserters in (7,−1), order the two missing arms and deliver twelve circuits to (20,32). Start the main orders at 90m18s once the two arms stand, with a cutoff at 90m38s. The spider loads in parallel.

Keep the inherited AM2 input at (3,0) and the original gear, steel furnace and port outputs. Install the four stock caps together when the network has 12 AM2s and four inserters. Make one light-oil tank on the neighbouring machine at (8,2), then give that bench to copper cable. The AM2 assembler at (4,2) keeps its recipe and feeder.

During spider loading, send 72 plates to (−4,2) at 90m06s. The long-arm recipe takes over from 91m05s when the ninth iron chest is complete, with a cutoff at 93m05s. The request for engines starts when the chest at (−20,−18) is physically present. A request made against its ghost never reaches the electric engine assemblers.

Collect finished AM1s directly from the machine at (24,32) every 15 seconds while there are missing machines and fewer than eight in stock. The [quarry orders](kw_pitstart.py) give the four brick kilns their own placement group. Once built, each gets 24 coal. The regular belt then keeps supplying coal and stone.

At 91m40s, order the quarry, the [direct stone drill](kw_pitface.fk) and the furnace press. The drill at (70,−3) feeds the press at (70,0) directly from the north. The existing inserter supplies the same press from the south once the stone belt connects. The drill reaches 697 stone at the start, shared with the neighbouring drills. While eight or more furnaces are missing, send batches of 40 surplus stone to the quarry press every 45 seconds through 123m. Collect up to four furnaces every 15 seconds when the network needs more.

The starter supplies the construction crews. The first recovered port goes to (54,0) to connect the red-circuit pickup. A second recovered port at (−56,41) links (−7,54) to (−106,47). One newly made port covers the entire western mining district. The first eastern port at (77,58) covers the full inserter wing, including its output. Release (−81,47) once eight ports stand, including the six original ports. Waiting for the physical delivery keeps the shorter western trip from taking the arm wing’s port. In the west, 20 drill sites feed 32 iron furnaces. A local branch supplies 12 steel furnaces. A separate eight-pair mill supplies the starter steel lane. The [port workshop](kw_portworks.fk) draws steel from the starter lane. A [third press](kw_westport.fk) makes gears on site. During construction the [west feed](kw_portdrive.py) draws from up to twelve steel furnaces. Five resume exports when the third port at (−81,47) connects the shared storage bin. Reserve the starter inserter press for the labs once the western shop stands, its press has finished 48 crafts and total inserter output reaches 16 per minute.

Each bank of ten western drills feeds its own row of 16 furnaces. The [mixing junction](kw_westmill_bridge.fk) takes coal from the top and bottom of the smelter and keeps both ore belts independent. At (−117,57) the coal belt points west so it cannot feed the ore belt below. A long arm takes coal over both ore lines. The two pickups at (−78,51) and (−80,50) use the same hopper. With the documented test supply the [western works](kw_westmill_test.py) produced 5,400 plates between minutes 3 and 12.

The [western gear feed](kw_portbend.py) lifts iron from a second starter furnace to (−60,66) along the existing belt route. The [steel outlet](kw_steelexport.py) shares the engine lift and exports through (−49,63) inside the first western relay. If the network has fewer than 90 steel plates, a single order collects surplus from the entire western steel row. The starter gear assembler receives iron for 48 gears immediately. After the starter finishes its second port, request two more sets of 45 steel, 45 gears and 45 red circuits at (0,2). The belted shop at (−16,53) gets its 90 red circuits on the third port or when the gear press has completed 45 crafts and 45 circuits are available. Keep the 24-plate furnace refill and the following 48-plate upgrade batch behind the third port, with a cutoff at 124m. The last 48 plates wait for port four or 128m. The three upstream steel furnace inputs serving the port workshop stay open. The fourth furnace feeds storage downstream of the shop. The [storage shop](kw_caseflow.py) stops both inputs at six available storage chests. Start with 24 steel plates and collect finished blanks directly from both belted presses while their output arms build. Subsequent steel orders need an outstanding job, fewer than two blanks and 69 steel on hand. Of those 69 steel, 24 go to the press and 45 remain available for a port. The [field record](KILNWAY-FRONTIER.md) separates construction orders, surveyed machines and supplied tests.

Use **Build progress** in the atlas to see how much of each district was ordered and confirmed. Choose a recorded run, then **View on map** to inspect individual placements. The table counts the current site list once per position and building type. This lets the same design be checked against earlier replays.

Choose **Robot workshops first** in the [atlas](Kilnway-atlas.html) and compare it with **Construction first with three extra relays**. Both start at 1h30. Select **Campaign** and check **Compare with full release** to put the same-minute control readings below each value in amber. On complete map surveys the timeline counts how many of the first seven orders’ 3,913 sites are still standing. The site count uses the survey second. The fleet and queue use the last complete minute. In **Campaign**, use **Materials** for plate and circuit production, **Construction output** for workshop totals and **Growth in 10 minutes** for changes in the fleet, buildings, queue and workshop output. Use **Western research to 5h00** to see the earlier western breach in **West approach** from 4h16 to 4h26. Net buildings measures the change in standing structures from 1h30, excluding robots, the spider and outstanding item requests. Each view pairs the current site list with observations from the selected run. See the [field results](KILNWAY-FRONTIER.md).

Release the 503 sites of [West research](kw_westresearch.fk) after the workshop, western pit, junction and road orders. Pick up iron ore on the upper pit belt at y = 58, before the workshop tunnels. Coal comes from y = 52. Filter copper ore and coal from the mixed belt at y = 12. Fourteen iron and six copper furnaces feed the gear, belt, cable, circuit and inserter machines. Six red and seven green assemblers send finished packs to storage at (−93,24) and (−104,32). Keep 40 of each on the requester at (11,−1) as its other orders change. This block uses ordinary belts and inserters throughout. Select **West research** on the map to follow the entire route from the mine to the two storage chests.

Use **Compare openings** in the atlas to scrub through matched game minutes. The selector switches between production since 1h30, recent rates and construction coverage. Rates use the last five minutes or the available opening interval. Builders count deployed robots.

The [district compiler](kw_districts.py) handles 19,028 placements across 178 FK modules. Sixteen district files combine 73 modules. The other 105 can be ordered individually. The first seven orders supply construction and cover 3,913 sites. The remaining 15,115 wait for their own prerequisites, including 130 uranium mining sites. The [atlas](Kilnway-atlas.html) isolates each of the 45 district orders. Select one on the construction plan to see its exact release conditions. **Early supply only** also shows the independent starter and western supply lines.

| Parallel order | Release in the continuous plan |
|---|---|
| Starter mall | Preserve the drill and arm pickups at (28,34) and (20,34). Give the arm press 20 gears and 12 circuits while robots build its gear input. At (−9,43) a long arm feeds boards directly into the second [inserter line](kw_foundryarms.py). At (−10,43) a second long arm delivers both kinds of inserter across it into storage. Collect finished splitters directly whenever the field has outstanding splitter orders and fewer than eight in stock. During the first minute send 72 plates to make nine iron chests. Reserve three for reactor and copper work, four for the coal feeds and two for flight. Use the western circuit workshop’s cable spur for poles. Order the [copper crossing and five long arms](kw_firstshift.py) with the port press in the opening orders. The other three long arms take iron at (−5,46), (−5,49) and (−5,50) for the inserter and gear presses. Give the pole press its arm and supplies, stamp the furnace press with the quarry and order the belt-fed machine shop with the extra steel row. The first AM2s supply drills and robot circuits. Upgrade the gear and belt presses. Release AM1s after seven new AM2s or at 97m. Reopen the upgrade feed from 98m30s when five AM1s are available or 30 new ones have shipped, by 101m. The cable bench switches after the third lifetime tank. Keep the AM2 input at (3,0) through the first batch. Upgrade when the press arms stand and three fast arms are in stock. Reuse the spent-cell provider for plates at (13,39). Use a storage chest for steel and belts at (−73,71). |
| Iron for drills and AM1s | At 92m, tap the starter plate belt before the gear press with [one filtered arm](kw_pitlift.fk). A long arm crosses the belt pickup at (17,63). The existing tunnel supplies the same outlet independently. Both routes join the feed to the drill and AM1 splitter. |
| Belt supply | Order the six-furnace [lower row](kw_beltmill.py) as soon as the obstructing belt clears. Immediately add [seven direct coal pickups](kw_firelane.fk) from y69. Send the five extra drills at 90m40s and connect their power when the ridge pole is ordered. When two undergrounds are in stock and the lower mill stands, replace the western ore crossing. Leave the long inserters at (24,52) and (24,55) facing east to supply splitters and underground belts. The drill and AM1 inputs take the overflow. Collect finished undergrounds directly from both presses while their output chests build. [Eleven drills](kw_pressore.py) can supply 330 ore/min. At full speed the AM2 pair consumes 270 plates/min for 180 belts/min. |
| Western supply | Place the recovered western relay and the pit port from 94m15s. The order can proceed while the red pickup arm builds. Send the [paired steel mill](kw_scholar_steel.fk) and [engine lift](kw_researchdrive.fk) at 91m40s, ahead of the main inserter demand. Wire the bank at 94m25s. Order the mine and fuel mix with the relay, then the 32-furnace iron bank at 95m. The second steel row, machine shop and extra frame supplies share a release. Open them on a complete mixing junction and 38 new furnaces, or on 1,200 new belts and 260 new inserters, by 105m. The machine shop connects directly to the copper line. The western belt shops follow the second steel row. The original inserter press stays open until its replacement is built. Feed all 12 steel furnaces from one belt with iron and coal on opposite sides. Change the two iron pickups to fast inserters after the row stands. Start upgrading the eight pairs after two new ports and 17 steel furnaces. Upgrade copper alongside the early iron suppliers. Use the four-belt [pit junction](kw_steelstart.fk) and two filtered yellow arms at the west tap. Use the [coal hopper](kw_westhopper.fk) at (−78,50) to fuel both iron rows with 200 coal. From 107m send 60 every 80 seconds when 90 are free. This covers 43.2 coal/min at full load. The reserve at (54,51) collects a second local supply. The [upstream hopper](kw_ironfork.fk) at (−21,64) adds coal to the free lane ahead of the western pickups. A second copy of the western hopper at (−60,53) drops coal downstream of those pickups for 15 starter iron furnaces, eight steel pairs and four thermal shop suppliers. Keep the filter at (44,50) on a standard inserter until a fast replacement arrives. |
| Inserter wing | Research gun turrets and fast inserters with 40 red packs before starting advanced material processing. Finish the military science chain, explosives, radar and land mines. Queue concrete and uranium mining before logistic robotics. Mine research takes the first 100 red, green and military sets after explosives. This protects the iron approach from delays in the blue supply. Order the first 27 feed pieces at 96m and the other 146 at 107m. Order [six AM1s](kw_armworks.fk) on fast inserter research. Upgrade the whole wing when it stands and six AM2s are available. The shared chest at (92,77) serves all three outputs. At 100m, send [11 poles](kw_repower.fk) plus a four-pole span. This powers the first eastern port at (77,58) and the bus port at (127,88) independently of the inserter machines. After the first two ports, send two more sets of parts to the original machine while the new press builds. |
| Mining and machinery | At 90m18s, give the drill shop its [own circuit and cable pair](kw_pitboards.fk). Keep gears on the west pickup and feed boards at (28,30). Split the first 60 boards between drills (30), AM1s (18) and inserters (12). Send 48 more for 16 drills at 95m30s. Keep its gear inserter until the west mine stands and a spare inserter is available. Send both copper branches alongside the starter iron drills. Release four more iron drills when western iron is built, 40 drills have been made since 1h30, or the clock reaches 116m. Order seven coal drills at 102m and put the five plastic-feed drills in the utility order. |
| 1. Eastern ore shuttle (349) | Open the pit, pole line and return belt for mobile construction. Keep the copper branch separate. |
| 2. Construction supplies (246) | Wait for the spider to finish scouting the southern edge. Release on west quarry coverage or two new ports, by 112m after scouting. Link (77,58) to the existing port at (33,41). Both the arm line and storage chest work from one relay. Send the three acid pipes for the second battery plant with this order. Leave the long steel row for the next order. |
| 3. Milling and bus relay (725) | After the supply order, open the shop relay at (127,88), iron and copper smelters, coal and the 245-piece northern copper belt. Release on the western storage relay or a finished quarry relay with three new ports and 78 new furnaces, by 114m. Keep the belt backlog at 1,000 or less. |
| 4. Workshop and power (447) | Order once the mill order has been sent, nine ports stand and the factory has made 1,650 new belts with at most 1,050 outstanding. The 294-site workshop has eleven machines for gears, cable, circuits, belts, drills, inserters, AM1s, AM2s, splitters and undergrounds. The lab assembler and its arms stay with the lab order. |
| 5. Second iron line and construction yard (778) | After the workshop order, wait for 11 ports, 2,500 new belts and at most 1,050 outstanding belt jobs. Include the steel and mine relays. |
| 6. Northern copper and smelting (251) | After the second mill order, require advanced material processing, 13 standing ports and no more than 950 pending belts. |
| 7. Green circuits, engines and oil equipment (1,092) | After the copper order, require 28 new AM2s, at most 10 outstanding AM2 jobs and at most 850 outstanding belts. |

The first eastern expansion order sends the 114 pieces for the relay chain. It includes the northern mine relay. The next 2,537 sites have three separate releases. The 968-site copper and coal group waits for the relay at (414,−125). The 581-site ore group needs the relays at (514,−125), (464,−84) and (514,−75). The 988-site iron and casting group needs (464,−174), (514,−75) and (464,−84). Each group checks for at most 650 pending belts.

Release the starter lab line when the main workshop and western research orders are out. The industrial order brings power across the blue science bay. At 13 ports, send the five extra engine assemblers when the original engine line and return are ordered. At 14 ports, the oil, engine and power orders release the eight chemical assemblers. The [combined test](kw_blueworks.py) measures both blue science and surplus engines on the eastern bus.

Oil, boilers, stone and eastern smelting can each start independently once their inputs and construction capacity are available. Processing units, modules, low density structures, rockets, science lines and each specialised mall cell follow the relevant research and feeder orders. The uranium mine needs the acid supply order and uranium mining. Order a port at (127,18) for the acid and lubricant connections north of the smelters. The [eastern power line](kw_orebridge.fk) adds two ports at (298,56) and (340,56) when the red circuit extension brings power to the pump. The chain extends from the red circuit port at (251,42) to the existing mining plan at (381,87) and (423,78). These ports can cover the route before the main mall or northern perimeter opens. Reassign the starter chemical plant press at (−4,−42) to the first pump once the mining order is out and fluid handling is researched. The mall can supply additional pumps. Check the pump at (274,69) and its acid inventory separately from construction coverage. At 98m install six turbines, two exchangers and nine heat pipes from the opening inventory on the existing reactor. Keep the reactor manufacturing shop behind nuclear power research. The district compiler checks recipe unlocks against the opening research and the prerequisites of each order.

The [western circuit shop](kw_boardsurge.py) goes in at 92m30s. Its copper return at y19 follows the two cable pickups. The [shorter tunnel](kw_presslift.py) keeps both southern furnaces connected during construction. Retain the AM1 gear arm until four AM1s and four spare arms are available. Give the working gear press its own fast input when it starts. From 104m, after the second inserter press has completed 50 crafts or the clock reaches 114m, [a third copper row](kw_cured.fk) adds two drills and nine furnaces on the far side of the ore and coal belt. Their plate line runs north to (−55,−28) and feeds the open lane to the four northern cable machines. With fully supplied stone furnaces the row can add 168.75 plates/min. The shared drill field sets the actual rate.

The 100m, 108m and 113m copper deliveries now split the cable budget between the pole workshop and (8,31), which feeds the starter circuits. The circuit press gets 156 plates over those three deliveries. Two drill-fed furnaces at (−44,28) and (−39,33) export up to 72 more each every 150 seconds from 116m while copper is low and green science is below 20 packs per minute.

The [western copper outlet](kw_copperbin.fk) exports up to 200 available plates to the network through (−47,21). Before the first 110 military packs, a low copper reserve can also pull from four full furnaces on the upper shelf.

The [green science line](kw_labpush.py) takes belts and inserters from the starter. Top up the four machines with five arms each at most once per three minutes, from 105m to 149m. Release a batch with 64 inserters in stock, or when all four criteria hold. The mall has produced 420 arms since 1h30, 24 remain in stock, the last minute produced at least 20 arms, and green science is below eight packs per minute.

The [military science shop](kw_mineunlock.py) starts on five AM1s. After the first two packs, two spare AM2s can upgrade the pack and grenade machines. A [brick belt](kw_wallfeed.fk) runs west from the quarry, under the northbound line at (62,12) and into the wall press. The original bin at (66,0) receives the unused bricks. Send a stack of 100 bricks to start the press. Up to five further stacks can go by robot when wall production drops below six per minute. The wall press feeds the pack machine directly. A hundred military packs take 100 walls and 500 bricks. Collect up to 18 bricks per minute from each of four kilns while fewer than 110 walls have been made and the network holds fewer than 100 bricks. A pending steel furnace can also request this service when stock drops under 20. Place the empty wall press at 93m15s and the four empty adjoining machines at 93m40s. The arm order follows the construction works and the first 180 new inserters. The longer supply belt waits for military 2. Each recipe waits for the machine and technology. Two long arms cross the feed belts. The first 100 packs unlock mines. Explosives research and the military shop order release the mine presses. The [mine orders](kw_minepush.py) supply both explosive plants for a first batch of 128 mines. [North](kw_ordnance_north.fk) and [south](kw_ordnance_south.fk) each take their own recipe, 16 coal and 16 sulfur once built and researched. Either plant can start with the other still pending. After 108 military packs, copper continues past the ammunition pickup. A [two-machine cell](kw_scienceboards.fk) uses the copper and the last iron outlet at (46,19) for construction circuits. Its long arm deposits into the existing military science chest. It uses no additional storage chest or splitter. The eastern coal tap keeps its ordinary arm through pack 110. The coal drills can go in early. Their northern power connection waits until the bridge has been ordered. The [western screen](kw_pitguard.fk) orders 76 mines in three staggered rows as soon as the pit has port coverage and land mines unlock. The west face has 38 positions. The other 38 guard the north and south edges. The separate offensive orders still require their stock and robot checks.

The [engine branch](kw_blueboost.py) has five robot pickups and six science outlets across ten assemblers. Both branches can collect from (−37,15). If engines fall below 21/min, the six upstream machines can each get three plates from reserve steel. The order needs 63 free plates so that 45 remain for a port. Two robot pickups sit upstream of the original engine machines. A [dedicated pipe machine](kw_enginepipe.fk) crosses under the two poles, steel and copper on its way from the iron line at (−54,42) to the six western engine inputs. It starts without interrupting the original northbound feed. The [frame steel order](kw_botboost.py) can start at 93m05s. Each furnace receives 24 coal while solid fuel starts up. In the paired mill, robots take 50 plates from blocked iron furnaces and deliver 40 to each matching steel furnace during startup. The [three extra iron furnaces](kw_boostiron.fk) supply the western circuit corridor, and [two small steel furnaces](kw_botboost.fk) feed the original frame machines directly.

The [blue science supply](kw_bluerun.fk) splits plates upstream of the fast gear pickup for engine pipes. A [filtered return](kw_haulrun.fk) after the last blue science assembler takes only spare red circuits. [The chip orders](kw_redrun.py) use surplus green circuits from both workshops. Each four-machine bank can receive 120 circuits every two minutes with at least 240 available, fewer than 180 red circuits in stock and red production below 60 per minute. Copper and cable deliveries continue while red circuit demand exceeds local output. After the processing unit order, draw up to 36 plates from each of twenty full or active copper furnaces every two minutes when fewer than 480 plates are in stock. Sustain the four cable makers at x = 20, 32, 43 and 54 on y = −25 when red circuit supply falls short. Feed the two steel-starved port presses at (0,2) and (−56,66) from the same network. Preserve the full request list at (3,−1) when changing a single material. Each request command replaces the list.

The [water and steam orders](kw_waterfirst.py) let the swarm pick up pipe directly from the machines at (−10,12) and (−10,16). The six underground ends connect the water and steam pipes to the western turbines. The original turbine stays in service until the new connections are built.

The [robot shop](kw_hatchery.py) keeps both finishers. Its [expansion](kw_swarmdrive.py) brings the total to two battery plants, three electric motor assemblers and six frame machines. The supplied machines can make 13.5 frames/min. With logistic robotics unlocked, the southern finisher can switch to haulers after four new ports if 85 red circuits are in stock. This leaves 45 for a port. The first batch can also start after ten ports. Feed [five batches of 40 red circuits](kw_haulrun.py) for 100 haulers, using actual robot production to trigger each new batch. The starter port redeploys stored haulers in fives and returns stragglers one at a time while the active fleet is below 50. The northern finisher keeps making builders. Once the campus airframe line exceeds 24 frames/min, two [finishers](kw_hivefeed_campus.py) can send up to six builders and six haulers per minute straight into the academy port. A second arm delivers spare green circuits to the priority splitter. The [equipment shop](kw_ignition_kit.py) uses the existing pole and storage bin beside the drill assembler. It makes chemical plants, pumpjacks, tanks and refineries while the outer districts build.

FK counts production since the map started. The 1h30 opening includes 1,743 standard inserters, 3,574 belts, 47 stone furnaces, 34 drills, 27 long arms and 22 AM2s. The mill order uses 125 lifetime stone furnaces. The belt thresholds are 5,224 and 6,074, and the AM2 threshold is 50. The first three district orders have fallback times for scouting and ore infrastructure. Every subsequent district needs its own conditions to be met. An accepted order can still be under construction when another starts.

* Edit the operating schedule in [kilnway-open.plan](kilnway-open.plan). Keep the same map in [kilnway.plan](kilnway.plan), which doubles as the component placement list and reference schedule. Use `--plan kilnway.plan` for a reference replay.
* Change an individual module in its own FK source and regenerate its layout. [kw_districts.py](kw_districts.py) uses FK placement, local names and copper links to rebuild the district files. `ZONES` assigns modules to districts. `INDIVIDUAL` keeps the completion signal for actions like replacing a live belt or delivering to one building.
* Run `python -B kw_districts.py --build --orders` after changing placements or a component. Copy the marked district block into the matching region of the operating plan if it changed. Edit `SCOUT`, `FACTORY`, `LATER` and `MALL_TECH` to set the release conditions in `WAVES`. The compiler assigns external power links to the later endpoint. Running without `--build` checks the disk layouts, the deployment list and power links. Both schedules use the same surface geometry. The atlas retains the original module names.
* Use `made` for cumulative production across the force and `finished` for a specific machine. Use `have` to check inventory for a small physical change while the factory builds. FK subtracts the entire outstanding bill from `free`. Keep that reservation for mine waves so the same mines cannot fund simultaneous attacks.

The [eastern crossing](kw_basin.py) takes the two copper belts west along y = −104 and −103. Their underground segments clear the 5 × 5 footprint centred at (461,−100). The [two iron drops](kw_highiron.py) turn west at y = −109 and −108, then pass underground from −107 to −102 to avoid the worm at (456.52,−104.15). Once (464,−84) is built, dispatch 50 mines together when 50 construction robots are idle and at most eight other mine orders are pending. Give this wave 130 seconds before releasing the [casting district attack](kw_cast.py).

## Workshop supply before science

During large builds, check stock in the network against total outstanding claims. The [delivery checks](kw_workshop_test.py) reproduce the readings at three hours. Once 16 ports stand, the starter can spend 60 of 150 stored iron on battery inputs when fewer than 60 batteries remain and output is below 30 per minute. When at least 18 AM2 jobs await delivery, the western upgrade press can draw 20 steel if at least 40 steel are free and five AM1s are stored.

The starter adds a second battery plant at 94m40s, a third port workshop at 95m10s and more motors and frames at 96m. The second starter red circuit bank can start at 94m. Keep these presses supplied until the bus shops are producing. On the bus, start oil at 13 standing ports. After the service port order, 14 ports and space for the AM2 requests release the full battery, electric engine and frame lines. Send frames to the construction robot press immediately. Logistic robotics unlocks the second finisher.

Release the board banks and eastern red circuits after the oil order at 15 ports. The additional 20 red circuit machines use the same inputs and can start at 18 ports. The chemical science and lab order waits for both the robot works and the first red circuit order. See [the release conditions](kw_districts.py).

Copper crosses the north edge from the splitter at (187,8), goes under the alloy works and turns south into (236,22). This feeds the four original red circuit assemblers and their 20-machine extension. Two tunnels in the plastic line pass beneath the second iron stack's coal and ore tails. A [pair of pickups](kw_resin_stock.fk) at the plastic works keeps up to about 180 bars available to the eight starter presses. The through belt carries the rest east.

Run `python -B kw_cablefeed_test.py` to exercise the header, `python -B kw_plastic_crossing_test.py` to check the crossings, and `python -B kw_resin_stock.py --lab --only-lab` for the stock limit and refill. For combat checks use [the patrol guide](KILNWAY-PERIMETER.md) and `python -B kw_fights.py RUN`.

## Work in parallel

* Build a whole production chain in each revision. Put ore, smelting, materials, assembly and delivery on independent tracks. Order physical expansion while the research queue runs. Give each branch the prerequisites it consumes. Use `done` when the order is sufficient and `built` when an operation needs the installed equipment.
* Put construction capacity online first. Keep independent producers for belts, undergrounds, splitters, arms, AM2s, drills, poles, furnaces, ports and robots. Cap construction stock by item. When jobs pile up, read production, available stock and open orders together. Check input belts, electricity and a blocked arm before assigning another machine.
* Reserve the eastbound spine for high-volume materials. Bring new smelting lines into the spine or directly into a large consumer. Keep gears, sticks, cable, rails and other local intermediates inside the factory that uses them. Let the mall output go straight to the robot network.
* Run research, reactor supply, flight hardware, territorial expansion and bot production concurrently. Concentrate the first mines at each nest. Build the perimeter across cleared land. Use the spider to extend the resource survey in the same run.
* Judge work by what gets installed, what the machines produce and what reaches the next consumer. Deal with a systemic constraint across all consumers. Spend simulation time on answering a concrete question while the next designs compile.

### Fluids, concrete and uranium

Start the [western pipe workshop](kw_wellpipe.py) with the mine, bridge and furnace orders once production reaches 4,774 lifetime belts. Four furnaces supply two AM1s and a bin capped at 180 underground pipe ends. Send the refinery hoses with oil. The red circuit extension brings the eastern [power and pump connection](kw_ore_start.py) and [sulfur and acid](kw_eastacid.py). The iron net taps spare plates from the circuit bank. Open the uranium order after oil, frames, eastern power and uranium mining.

Send [brick and stone](kw_aggregate.fk) with the masonry district. After the mall and concrete research, send ore, paving and the ramp to the centrifuge workshop. Processing units, purple science and rocket research can progress independently. The [concrete test](kw_paving_test.py) exercises the physical feed to the centrifuge assembler.

## Item logistics in FK

Declare each material path with a net, including those inside a wrapper around a hand-built junction. Give each machine its inputs and outputs. Use a named boundary port for a belt crossing a module edge, or `@cells` for a pickup, machine or handoff on occupied tiles. State the rates when sizing a line. An unrated connection proves reachability. Check the rate separately before using it in a production budget.

* [OreHead](kw_headwater_head.fk) names one ore net from the two receiving belts to the two ore lanes. The coal net supplies both outside lanes and continues east. The [copper mill](kw_headwater_mill.fk) connects four outputs to the first pair of furnaces. [The mine](kw_headwater_copper.fk) joins all twelve drill outputs. [The combined test](kw_headwater.py) follows each mine through its upstream splitter to the correct furnace bank and checks the opposite lane carries coal.
* [The pipe shop](kw_pipe_iron.fk) shows how to add a route to a working plant. Its [build script](kw_pipe_iron.py) reads the neighbouring layouts, keeps the product belt clear, asks FK to route the iron, checks the requested 0.6 plates per second and issues only the new pieces. Change the ports, rates or reserved space and run `python -B kw_pipe_iron.py --build --lab` to regenerate and exercise it.
* [The circuit header](kw_bankfeed.fk) declares both metal feeds and all five destinations. Change its [generator](kw_bankfeed.py) alongside the wrapper. [The western workshop](kw_westbelts.fk) declares the iron, gear and belt rates. Its [builder](kw_westbelts.py) verifies the fast design, stamps ordinary arms at 95 minutes and checks all eleven upgrade orders. The two presses need six iron plates per second to make four belts per second. The supply belt also serves steel and ports.

Give each new transport wrapper named inputs, outputs and FK nets, including those with a literal layout inside. Use [the starter iron branches](kw_amspur.fk), [the western crossing shop](kw_westtunnel.fk) and [the western coal split](kw_redpower_coal.fk) as examples. The [net tests](kw_nets_test.py) remove links from the construction and science feeds and require FK to report each break.

The [western workshop](kw_machinefeed.fk) specifies eight nets for iron, copper, cable, steel, gears, circuits and the two machine outputs. Its [extra pickups](kw_linepress.fk), [output pair](kw_linepress_out.fk) and [gear hands](kw_presslift_gears.fk) have nine more. The [engine feed](kw_crank.fk) uses two [FK routing problems](kw_crankrun.fk) for the open spans and one parent plate net for the complete handoff. Check the result against the original factory with `python -B kw_enginepipe.py --lab`.

Run `python -B kw_netwatch.py kw_orefront145 scholar_steel researchdrive motorsupply blueboost` to inspect the latest survey covering each complete footprint. The [survey check](kw_netwatch.py) removes each missing planned entity, then asks FK to judge the remaining item routes. It reports ghosts and unmatched sites separately. A complete route still needs power and actual ingredients. Inventory readings show whether items are moving.

Keep tested junction shapes in local coordinates. For a new link, try the router first. Examine where the new route meets the existing belts, especially at side loads, exposed ends and underground exits. [The crossing test](kw_nets_test.py) varies a reserved tile and checks the outputs again. It also removes individual pieces to confirm the nets actually detect a broken handoff. After adding nets to a component, rebuild it and run `python -B kw_districts.py --nets` to propagate net records into existing districts. Run the physical and in-game checks for the affected line.

The [western inserter shop](kw_armshop.fk) checks the five orders together. Each order exposes its own nets. The joined design follows plates through cable, circuits and gears to the final inserter chest. Run `python -B kw_armshop.py --lab` to test those same 54 sites against the issued files and run the shop with supplied copper and iron. The output chest received 45, 52, 51 and 52 inserters in four successive minutes. That measures the shop under supply. Use `python -B kw_netwatch.py RUN armshop mineunlock_direct mineunlock_arms` for gaps in an actual construction survey.

## Edit and check

Work from C:/fk/ember with PYTHONPATH=C:/fk. For an opening test, run `python -B kw_window.py --parallel --final-only --play NEW_NAME --end 96`. Choose a fresh record name. This reads [the whole plan](kilnway-open.plan), shortens its observation horizon and uses the private parallel field. It keeps every scheduled reading and the last world snapshot. Omit `--final-only` for intermediate checkpoints. The Python builders create FK source, literal geometry and compiled layouts. Change the generator and regenerate its outputs together. Reuse the local coordinates and named connections in [the smelter](kw_eastmill_cell.fk), [the frame line](kw_air12.fk) and [the paired purple line](kw_violet12.fk).

```powershell
python -B -m fk sim play kilnway-open.plan --check
python -B kw_districts.py
python -B kw_shoploads.py
python -B kw_shopreach.py
python -B kw_waterfirst.py
python -B kw_pitcrew.py
python -B kw_westport.py --lab
python -B kw_hivefeed.py
python -B kw_hivefeed_dispatch.py
python -B kw_hivefeed_campus.py
python -B kw_blueshift.py
python -B kw_pressore.py
python -B kw_firelane.py --lab
python -B kw_researchdrive.py
python -B kw_swarmdrive.py
python -B kw_orbitpush.py
python -B kw_infill.py
python -B kw_steelstart.py
python -B kw_millrun.py
python -B kw_cured.py
python -B kw_repower.py
python -B kw_redrun.py
python -B kw_bluerun.py
python -B kw_haulrun.py
python -B kw_siegeline.py --check
python -B kw_pitguard.py
python -B kw_pitguard_test.py
python -B kw_ironfire.py
python -B kw_linepress.py
python -B kw_labpush.py --check
python -B kw_pitboards.py
python -B kw_portgears.py
python -B kw_frameflow.py
python -B kw_polewire.py --check
python -B kw_portdrive.py
python -B kw_westfuel.py --check
python -B kw_presslift.py
python -B kw_boardsurge.py
python -B kw_coppergreen.py
python -B kw_mineunlock.py --evidence
python -B kw_wallfeed.py --lab
python -B kw_westmill.py --check
python -B kw_westcoal.py
python -B kw_techfeed_check.py
python -B kw_crates.py
python -B kw_boxstart.py
python -B kw_machinefeed.py
python -B kw_bench.py --lab
python -B kw_dock_test.py
python -B kw_ironworks.py --cuts
python -B kw_rigshop.py --lab
python -B kw_clockwork.py --lab
python -B kw_armworks.py --lab
python -B kw_blueworks.py --lab
python -B kw_deepcut.py --lab
python -B kw_enginepipe.py --lab
python -B kw_redpower.py
python -B kw_turbinepair.py
python -B kw_flightready.py
python -B kw_westbelts.py
python -B kw_westbelts_test.py
python -B kw_polefeed.py
python -B kw_casefeed.py
python -B kw_redstock.py
python -B kw_lakeside.py
python -B kw_flightstores.py
python -B kw_cargo.py
python -B kw_check.py
python -B kw_stores_checks.py
python -B kw_amspur.py
python -B kw_relayworks.py --check
python -B kw_headwater.py
python -B kw_nets_test.py
python -B kw_pipe_iron.py
python -B kw_bankfeed.py --check
python -B kw_baypower.py --field
python -B kw_outrider.py kw_dockcheck94 kw_pitworks124
python -B kw_window.py kw_pitworks124 kw_mainworks150 kw_shift120 --start 90 --end 120 --fronts
python -B kw_acceptance.py --as-issued kw_pitworks124 kw_westcrew136 kw_mainworks150
python -B kw_pitface.py --lab
python -B kw_hatchery.py
python -B kw_ignition_kit.py
python -B kw_ignition.py
python -B kw_flightpath_check.py
python -B kw_approach_test.py
python -B kw_scholar_check.py
python -B kw_supplement_check.py
python -B kw_caseflow.py
python -B kw_steelexport.py
python -B kw_westmill_test.py
python -B kw_minepush.py
python -B kw_boostiron.py
python -B kw_botboost.py
python -B kw_blueboost.py
python -B kw_westresearch.py
python -B kw_westresearch.py --lab
python -B kw_scienceboards.py --lab
python -B kw_armwing.py --early
python -B kw_rim_test.py
python -B kw_dozen_test.py
python -B kw_cast_test.py
python -B kw_flightstores_test.py
python -B kw_lakeside_test.py
python -B kw_orbit_test.py
python -B kw_atlas12.py
```

The checks cover scheduling, placement, power, belt paths, research and lab feeds. The supplied tests cover the gate, perimeter, science, steel, ship stores, nuclear station and orbital flight. The final command refreshes the atlas directly from the FK stamps and spider survey. The atlas shows planned placements including replacements and temporary attacks. Use [the observation runner](kw_window.py) to change just the end time on a separate copy. The original plan stays at four hours. Use a later observation minute to keep the same orders running beyond the benchmark. For example, `python -B kw_window.py --play kw_long_trial --end 300 --fronts` observes through 5h00. The first two commands compare 20 minutes from the same start. The third starts a bounded replay and keeps a copy of the exact input beside its record. Give each new run a fresh name.

```powershell
python -B kw_window.py kw_twostream124 kw_mixedworks124 kw_milldrive150 --end 124 --supply --fronts
python -B kw_acceptance.py --as-issued kw_twostream124 kw_mixedworks124
python -B kw_window.py kw_prioritybridge112 kw_milldrive150 --end 112 --supply --fronts
python -B kw_window.py kw_beyond140 kw_milldrive150 --end 140 --supply --fronts
python -B kw_acceptance.py --as-issued kw_prioritybridge112 kw_milldrive150
python -B kw_window.py kw_directarms118 kw_forge124 kw_priority132 kw_beyond140 --end 118 --supply --fronts
python -B kw_acceptance.py --as-issued kw_directarms118 kw_forge124 kw_priority132 kw_beyond140
python -B kw_window.py kw_district136 kw_millrise132 kw_lift118 kw_bank124 kw_wing110 kw_millwing124 --end 110 --supply
python -B kw_window.py kw_district136 kw_bank124 kw_millwing124 --end 124 --fronts
python -B kw_acceptance.py --as-issued kw_bank124 kw_district136 kw_wing110 kw_millwing124
python -B kw_window.py kw_gearstart115 kw_westflow112 kw_pitbatch112 kw_hotwest112 --end 112 --supply --fronts
python -B kw_acceptance.py kw_gearstart115 kw_westflow112 kw_pitbatch112 kw_hotwest112
python -B kw_window.py kw_openworks110 kw_fullpower140 kw_direct110 kw_supplyfirst105b --end 105 --fronts
python -B kw_acceptance.py kw_fullpower140 kw_supplyfirst105b
python -B kw_window.py kw_throughput131 kw_speedway132 kw_firstmill118 --end 118 --fronts
python -B kw_acceptance.py kw_throughput131 kw_openworks110 --end 110
python -B kw_acceptance.py kw_throughput131 kw_speedway132 kw_firstmill118 --end 118
python -B kw_window.py kw_expansion132 kw_fuelmain110 kw_supplyline110 --end 110 --fronts
python -B kw_acceptance.py kw_supplyline110 kw_expansion132
python -B kw_acceptance.py kw_span124 kw_foundries124 --end 124
python -B kw_window.py kw_span124 kw_foundries124 --end 124 --fronts
python -B kw_acceptance.py kw_harvest118 kw_encore118 --end 118
python -B kw_acceptance.py kw_fuel112 --end 112
python -B kw_window.py kw_harvest118 kw_encore118 --start 90 --end 118 --fronts
python -B kw_window.py kw_fuel112 --end 112 --fronts
python -B kw_window.py --play kw_check_defense --end 108 --workshops
```

The runner preserves FK's exit status. Compare the recorded tick against the requested horizon and inspect errors in the log. FK also lists unfinished later orders when it reaches a short observation horizon.

## Reading the field

```powershell
python -B kw_window.py kw_orebridge300 kw_copperlink300 kw_reach300 kw_ironshield300 --start 90 --end 300
python -B kw_acceptance.py --as-issued kw_orebridge300 kw_copperlink300 kw_reach300 kw_ironshield300
```


In the [atlas](Kilnway-atlas.html), select **Quarry, west bank and bus** for the 2h30 deployment or **Original AM2 feeder and early arms** for the revised opening. Use **Latest survey** and the slider to step through the build. Choose **West iron**, **Arm wing** or **Ore shuttle** once. Stepping through the surveys keeps the view fixed. The dashed line bounds each survey. Totals use the last whole-minute reading available at that point. The map shows the current plan, so the revised copper crossing differs from the field order at 2h15.

Use **View** in the [atlas](Kilnway-atlas.html) to compare the construction plan with timestamped campaign surveys. In **All districts**, blue shows accepted orders and mint shows sites confirmed built at least once. In a single survey, mint marks standing equipment, amber marks ghosts and dim shapes have no confirmation. [kw_acceptance.py](kw_acceptance.py) compares distinct new sites by position and entity type. Use `--as-issued` for the orders in each replay. The default compares them with the plan on disk, so a press that changed tiers drops out of that comparison. An accepted stamp can contain structures still waiting for their first builder. A completed FK stamp or a matching survey confirms construction.

1. Run `python -B kw_window.py RECORD --supply --starter --fronts` for the latest complete survey of each construction order. The report names unreleased supply orders and gives the order minute of every surveyed stamp. Each row compares standing buildings with the exact items ordered in that replay. A partial map read never replaces a larger survey. Check the timestamps before comparing distant sites.
2. The supply report checks ten transfers on the current design, including the direct board handoff and the inserter return. It also reports each bin’s coal stock and arm state, then compares working, installed and planned machines for west iron, steel, mining and the third copper row. The totals column gives the game minute of the latest production reading at or before the survey. Counts start at 1h30, except builders, which shows the current fleet. The starter report lists the core stamps and inspects the original lab belt for stray construction parts. Check the two copper junctions, the underground crossing and the western inserter line together. Read the production differences over the window and the installed count at both ends. Check the main grid's `met` ratio and the number of idle builders. FK counts jobs beyond construction range separately from jobs in range waiting for robots. Material shortages can overlap both.
3. Use `--workshops` to locate full machine outputs and outstanding ingredient deliveries. The report uses the most recent survey that covered each site. A requested delivery is an order, so check the inventory in the atlas before counting any of it as on hand.
4. Pair the fix with additional consumers, territory and supply. Check the changed modules together and commit the plan, generators, compiled layouts and concise observations locally.

The construction range overlay uses planned ports on the plan and only observed ports on an individual survey. A weakly powered port has an orange outline. Use the cumulative orders view for the actual range alert count at the end of a replay. The private player gives large surveys 60 seconds for their server response. It reuses construction geometry across deliveries on a single paused tick and resamples inventory after each order. Run `python -B kw_look_test.py` for paused-tick, heading, multi-surface and failed-command parity checks against FK.

The earlier opening plans through kilnway_o are preserved at `a2cd3d6`. The earlier field record with three pack machines per colour is reproducible from `3a4d285`. The current design uses twelve per colour. Use the current generators for capacity decisions.
