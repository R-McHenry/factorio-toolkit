# Kilnway | science, expansion and flight

[Interactive factory atlas](Kilnway-atlas.html) · [Continuous plan](kilnway-open.plan) · [Working method](KILNWAY.md) · [Eastern survey](kw_prospect.json) · [Production tests](KILNWAY-LAB.md) · [Flight arithmetic](FOUNDRY-SCOUT.md)

## Bringing the construction shops online

The [campaign](kilnway-open.plan) starts at `steady50_ninety`. Each run below replays its own plan. Counts of plates, buildings made, and science packs start at minute 90. Standing structures include the original factory.

### Delivering the western workshops at 1h38

In `kw_tenshop100`, the revised [first reload](kw_dock.lua) targeted ten AM1s. The spider had one, so the dock requested nine. It left the dock with five at 1h36m26s and had nine on board at the end of the tool stop. At 1h38m07s it still had nine. The first western stop moved north to (−72,37), outside the construction radius of the belt and roboport shops.

| Game reading | AM1s aboard | Standing in five-machine workshop | Standing in northern belt and roboport shops |
|---|---:|---:|---:|
| 1h35m55s, before the visit | — | 0/5 | 0/4 |
| 1h38m37s, after 22 seconds at the first stop | 4 | 5/5 | 1/4 |
| 1h38m56s, after 16 seconds at (−72,65) | 0 | 5/5 | 4/4 |

The last survey also showed the southern belt press at (−70,71). Its gear maker and the underground assembler were still ghosts. These are construction readings. Power, metal supply and production are separate checks.

The [western roboport shop](kw_westport.fk) has four physical nets. Iron feeds the gear maker, which hands gears straight to the press. The steel return draws from seven furnace outlets. A long arm loads the finished ports into the bin. Robots deliver red circuits directly to the press. With iron, steel and 180 red circuits supplied, the [isolated test](kw_westport.py) stored four roboports in nine minutes. The extra pickups and steel routing were checked against both campaigns.

### Construction at 2h17 and 2h40

These two runs start at 1h30. `kw_crosswind160` used 9dc236e. `kw_seam137` used c11d5b0. Counts of products start at the opening tick. The last column is a later reading from the first run.

| Field measurement | Crosswind 2h17 | Seam 2h17 | Crosswind 2h40 |
|---|---:|---:|---:|
| Standing structures | 7,564 | 8,383 | 10,353 |
| Roboports | 13 | 13 | 18 |
| Construction robots in the network | 171 | 230 | 230 |
| Remaining ghosts | 1,777 | 2,568 | 4,043 |
| Iron / copper plates | 24,837 / 8,962 | 23,795 / 10,550 | 40,938 / 16,423 |
| Steel / red circuits | 1,451 / 398 | 1,514 / 403 | 2,730 / 708 |
| Belts / underground ends | 4,010 / 52 | 3,880 / 118 | 6,058 / 262 |
| Inserters / electric drills | 1,095 / 40 | 852 / 58 | 1,315 / 57 |
| AM1 / AM2 | 59 / 49 | 53 / 34 | 78 / 63 |
| Engines / electric engines | 173 / 102 | 140 / 132 | 195 / 147 |
| New construction robots | 67 | 128 | 127 |
| Coal owed | 545 | 45 | 319 |
| Red / green / blue / military packs | 482 / 284 / 56 / 32 | 437 / 100 / 44 / 8 | 519 / 328 / 60 / 60 |
| Current research | Land mines 28% | Explosives 27% | Land mines 60% |

At 2h17 Seam had 819 more standing structures and 61 more builders. It issued the second iron line at 2h08m08s and the engines and oil equipment at 2h13m44s, ahead of Crosswind by 5m13s and 8m09s respectively. It also left 791 more ghosts, produced 243 fewer inserters and lost ground on research. At 2h40 Crosswind had issued the refinery order at 2h30m43s and the chemical science bay and engine extension at 2h38m05s. All 86 sites of the extension were still ghosts at 2h39m50s. The four steel crossing nets were complete. Neither run reported losses. Neither had made mines, advanced science packs or nuclear fuel cells.

[FK acceptance](kw_acceptance.py) counted 8,290 new sites submitted and accepted in Seam, with 5,204 confirmed. Crosswind had 11,747 accepted of 11,747 and 7,681 confirmed. Both had zero paste or wire findings. Confirmation requires a matching construction reading or a completed order. Counts of standing buildings also include the initial factory. Both previews ended at their intended tick with later orders pending. Both rejected the same electric engine pickup at 1h43m15s because it selected the passing spider. The plan now specifies the AM2 at (−17,−18).

### Closing the construction gaps

In Crosswind the five basic assemblers were the only five unbuilt sites in the 146-site [western machine shop](kw_machinefeed.fk) at 2h39m50s. The [underground shop](kw_westtunnel.fk) also lacked its assembler. In Seam the first 31 AM1s were made by 1h38 and that count held through 1h44. The old western shop order went out at 1h42m30s. The plan now issues it at 1h34. In `kw_shopflight180` the spider left the dock at 1h36m26s with all five requested AM1s aboard. One left at the tool shop. At 1h38m53s all four machines in the belt and roboport shops stood, but all five workshop machines were ghosts. The stop at (−72,46) covered both sets.

The same run issued the six-drill mine at 1h46m15s and the coal crossing three seconds later. At 1h50 it had made 507 steel, 52 underground ends, 81 engines, 49 electric engines and 39 robots. The corresponding Seam counts were 396, 24, 58, 36 and 32. Standing structures were close at 4,892 and 4,911. The new run was behind on AM1s at 31 against 35.

In Seam the ore tunnel order went out at 1h43m38s. The [coal crossing](kw_pitcross.fk) waited until 2h08m12s. At 2h11m50s the ore connection passed and the two coal belts were ghosts. The [six-drill mine](kw_deepcut.fk) never issued. The campaign now opens the mine work at 1h45 with two new ports and the starter orders in place. The coal and ore crossings can build concurrently. In the [supplied test](kw_deepcut.py), 1,497 ore and 514 coal crossed without mixing. The steel bank made 202 steel and delivered 99 to each destination. The separate western hopper can order 45 coal per minute against the 32 furnaces' 43.2 at full load.

### Western workshops and the eastern research feed

[The western shop](kw_machinefeed.fk) turns 85.5 iron, 20.25 copper and 3 steel per minute into three basic assemblers at the design rate. It spends half of those on upgrades, leaving 1.5 AM1 and 1.5 AM2 per minute for construction. The [crossing and cable pickups](kw_linepress.fk), [two outputs](kw_linepress_out.fk) and [gear pickups](kw_presslift_gears.fk) give each construction order named FK nets. The [shop test](kw_bench.py) checked 17 nets and detected 21 broken connections. A supplied shop without logistics coverage stopped after making six AM1s and three AM2s. Its two output arms require the logistics network around (−81,47). With that roboport, the shop delivered 20 AM1s and 19 AM2s in 12 minutes. With five pieces removed, including both underground ends, the parallel feeds delivered 12 of each. The lab uses a steel chest at the exit and measures production before the campaign stock limits apply.

The [mobile crew](kw_outrider.py) now docks between its western and eastern circuits. Six western stops cover 785 locations, including the five-machine workshop, both belt presses, the underground assembler, the steel and iron banks, the supply for the wells and the pit. The [dock test](kw_dock_test.py) counted each ghost once across overlapping stops, kept its existing belt, capped eleven missing drills at nine, and preserved the western orders when eastern orders arrived. These are inventory requests. The field records actual materials aboard at departure.

[The western engine branch](kw_crank.fk) brings iron to the pipe assembler and gear press with four long arms. FK routed 26 belts through [two open spans](kw_crankrun.fk). The combined design needs zero underground belts. In 12 minutes with iron and steel supplied, the ten engine machines made 111 engines and delivered 110. The line also passed 625 iron plates north. All 228 test sites had power.

The [eastern engine and science test](kw_blueworks.py) joins the original ten machines to the [five-machine extension](kw_scholar_east.fk) and the [actual splitter](kw_enginespan.fk). The workshop made its own gears, pipes and red circuits from supplied iron, copper, steel, green circuits, sulfur and plastic. In 15 minutes the eight chemical assemblers delivered 355 blue packs and the bus carried 453 spare engines east. After warmup the workshop made 67.5 engines/min and 45 red circuits/min. The output reached 30 blue packs/min and 33.75 engines/min east. All 659 test sites had power. In the campaign the engine extension can start at 13 ports and chemical assembly at 14 once the respective feeds have been ordered. The lab supply and power orders can proceed independently.

### Building out to 2h12

The `kw_springline132` field run began at `steady50_ninety`. FK accepted 6,655 new sites, confirmed 4,691 and reported zero paste or wire findings. At 2h12 there were 7,373 standing structures, 12 roboports and 1,936 outstanding ghosts. The construction fleet had 181 busy and 16 idle. The field recorded no losses.

| Since 1h30 | Made |
|---|---:|
| Iron / copper plates | 21,837 / 8,876 |
| Steel / stone bricks | 933 / 1,434 |
| Advanced circuits / batteries | 536 / 170 |
| Construction robots / roboports | 95 / 8 |
| Belts / inserters | 3,720 / 901 |
| AM1 / AM2 | 51 / 34 |
| Engines / electric engines | 116 / 102 |
| Red / green / blue / military packs | 274 / 87 / 44 / 0 |

At 131m50s all ten copper yard nets, all 19 steel bank nets and both brick transfers passed. The engine line still needed the belt at (−39,19), the robot output needed (−39,11), and the west steel connection lacked four underground pieces. Explosives reached 14%. Research and metal supply determine when the later districts can run.

### Protecting the first delivery

The `kw_twinstream107` trial issued the steel lift and the second ore feed at 90m02s. Its engine route reached 47/47 at 99m45s. The spider left the depot with two builders and 55 belts, compared with 14 builders and 98 belts on the first reading in `kw_springline132`. Two more builders joined the earlier crew at the quarry. By 104m55s the new feed still lacked its two underground pieces. All three turns stayed off and the old ore path continued working.

| At 107m | `kw_springline132` | `kw_twinstream107` |
|---|---:|---:|
| Standing structures | 4,607 | 4,862 |
| Steel | 320 | 357 |
| Engines | 44 | 76 |
| Green packs | 18 | 45 |
| Blue packs | 42 | 34 |
| Advanced circuits | 208 | 52 |
| New roboports | 2 | 0 |
| Bricks | 656 | 0 |

The current order lets the mobile crew finish the quarry and mill stops before releasing the eight new sites. The engine lift issues with the steel bank at 91m40s and the five robot pickups at 95m. The original steel requester stays in service until a furnace in the bank has made steel and the lift stands.

In `kw_firstload98`, all 105 quarry sites matched at 95m55s, including all three nets. The spider used five drills and 57 belts at the quarry and 41 belts at the mill. The second ore feed issued at 94m43s. Both underground ends were installed at 95m55s. Five ordinary belts and the splitter remained ghosts. The three old belts continued in their original directions through 98m.

| At 98m | `kw_springline132` | `kw_firstload98` |
|---|---:|---:|
| Standing structures | 3,673 | 3,598 |
| Bricks / advanced circuits | 324 / 102 | 324 / 102 |
| Roboports made | 0 | 1 |
| Iron plates / belts / inserters | 3,641 / 838 / 242 | 3,629 / 834 / 200 |
| Green / blue packs | 7 / 42 | 4 / 24 |

FK accepted all 2,546 sites issued through minute 98. It confirmed 682 in survey coverage, with zero paste or wire findings. The first new port was made by 97m. Six were standing at 98m. Later science, military, fuel and flight progress still require field evidence.

### Independent supply tests

* [Steel branch](kw_steelcut.fk) splits ore and coal upstream of the original furnaces. One underground pair crosses under the plate belt. Three turns switch the feed after all eight new sites stand. [The lab](kw_steelcut.py) included the eight paired furnaces and four competing iron furnaces. It made 200 steel in ten minutes. During minutes seven through ten it sustained 30 per minute. The two output bins held 98 and 96 plates.
* [West research](kw_westresearch.fk) uses 14 nets for the ore, coal, plates, local intermediates and two science outputs. All 503 sites match the issued layout. Seven deliberate cuts were detected. With the four external supply lines fed, the [lab](kw_westresearch.py) collected 442 red and 333 green in 14 minutes. From minutes five to ten it delivered 36 red and 31.4 green per minute.
* [Fuel works](kw_fuelworks.fk) joins four independent orders across 244 sites. Storage for both isotopes ships with the centrifuges. The [lab](kw_fuelworks.py) used surveyed uranium, sulfuric acid at the inlet and a stack of iron at the press. After six minutes with the fuel recipe held back, all 20 drills and all six centrifuges ran. The box held one U-235 and 149 U-238. The press produced 20 fuel cells by minute ten and 30 by minute fourteen. Isotope yield varies by run.

### Reusing the FK sources

Use [OreHead](kw_headwater_head.fk) for an ore and coal split. Its two nets include both strips of the mill and the continuing coal line. [MotorRow](kw_scholar_motors.fk) has separate ports where existing belts feed arms directly. [PurpleFeed](kw_productivity.fk) checks the six new productivity presses with 13 existing belts in place. [The builder](kw_productivity.py) matches those belts against the purple feed stamp and issues just the 65 additional sites. FK estimates 18 modules per minute from the six under supplied inputs. The complete plan connects all nine productivity presses to the 12 purple benches.

Run `python -B kw_netwatch.py kw_twinstream107 steelcut researchdrive` to compare two routes with their field readings. For the new branch the checker reports two missing underground ends and three belts awaiting turns. The engine lift has 47 matches. A missing or misaligned belt is removed for the FK check. Check the interval production counts separately.

### The first ten minutes

| At 1h40 | `kw_copperhead112` | `kw_toolrush100` | `kw_liftworks100` |
|---|---:|---:|---:|
| Standing structures | 3,926 | 3,888 | 3,904 |
| Stone bricks made | 0 | 453 | 474 |
| Iron plate | 3,976 | 4,565 | 4,671 |
| Copper plate | 1,871 | 1,864 | 1,875 |
| Belts | 810 | 946 | 1,088 |
| Drills | 14 | 19 | 23 |
| Ordinary inserters | 310 | 282 | 285 |
| Advanced circuits | 169 | 114 | 124 |

At 99m45s in `kw_liftworks100`, the entire quarry (105/105), iron mill (54/54), roboport workshop (20/20) and drill circuit shop (13/13) stood. All 22 nets across those four modules passed. The brick bin reached its 160 target by 98m. FK accepted 2,656 new sites and confirmed 1,201 by 100m. The field record has no paste or wire findings.

The mobile crew reached 16 builders. On the refill trip at 94m54s it requested 170 belts and left with two. Vehicle logistics was still locked. At 99m45s the chests at (17,62) and (20,64) held 410 and 145 belts respectively. The network reported 550 belts at 100m. The western copper yard had 88 of 142 sites in place and needed 41 belts, ten hands and three poles. The drill press was running with 11 green circuits in its input. The roboport press held 87 steel, 90 gears and 39 of the first 45 advanced circuits. The missing belt at (36,47) interrupted the iron export to the magazine press.

In `kw_toolrush100`, the spider spent five drills and 57 belts at the quarry. Its remaining 41 belts went to the southern mill. By 99m45s both mixed iron feeds, all five roboport press nets and all four nets in the drill circuit shop passed FK. The copper delivery outside the drill shop still had a gap at (31,28). The iron mill needed two long output arms. The quarry had 103 of 105 sites, with both undergrounds missing at (64,3) and (64,6). Brick production reached 453 and network stock stayed at zero.

### Copper and roboports at 1h52

| At 112m | `kw_pressure125` | `kw_copperhead112` |
|---|---:|---:|
| Standing structures | 5,075 | 5,238 |
| Roboports standing / made | 9 / 3 | 9 / 5 |
| Iron plate | 8,803 | 9,297 |
| Copper plate | 3,286 | 3,984 |
| Belts made / awaiting placement | 1,644 / 1,775 | 1,392 / 1,086 |
| Drills | 16 | 26 |
| Advanced circuits | 287 | 383 |
| Red / green / blue packs | 137 / 89 / 72 | 195 / 77 / 46 |

The [copper yard](kw_copperyard.fk) joins the first five furnaces, nine more along the north side, a plate line to the circuit shops, and two drill connections. The supplied [lab](kw_copperyard.py) collected 169 northbound and 95 southbound plates in minute four. All fourteen furnaces produced. The field survey at 111m55s had 120 of the yard’s 142 sites standing. The [roboport shop](kw_portworks.fk) had all 20 sites and its steel, gears, iron, advanced circuit and output nets passed.

### Editing the branches

Use `python -B kw_netwatch.py RUN toolfeed pitboards portworks copperyard stoneworks returnlift pressline armshop walllift wallfeed` to check the latest survey that covers each module. A complete result checks connections with missing pieces removed. Use the interval records for actual production and deliveries.

* [Drill shop](kw_toolfeed.fk) imports the [circuit pair](kw_pitboards.fk). FK checks both the filtered copper export and the iron crossing. [The test](kw_pitboards.py) cuts ten connections and tests all three pairs of wire inserters.
* [Belt shop](kw_beltshop.fk) checks the original paired machines, a second set of hands and the drill takeoff as one factory. The [design test](kw_beltshop.py) asks for 90 belts/min and two outlets of 18 iron plates/min.
* [Brick return](kw_returnlift.fk) gives FK a pole, the crossing coal belt, and two belt cells for pickup and delivery. [The build](kw_pitstart.py) routes the transfer, incorporates it in the 84-site quarry order, then checks the changed cells against the starter layout. The [combined quarry](kw_stoneworks.fk) covers 105 sites across six orders.
* The [wall line](kw_wallfeed.fk) uses [the same module turned west](kw_walllift.fk). The northbound coal belt stays in place. With supplied inputs, the basic military shop had 98 packs at minute 18 and 100 at minute 21. With the upgraded pair it had 98 at minute 14 and 100 at minute 18. The field replay ended before the wall order. Run `python -B kw_pitstart.py --build` and `python -B kw_wallfeed.py --build --lab` after changing the crossing. Run `python -B kw_nets_test.py` for the shared route checks.

## Earlier field tests of the mill, quarry and uranium tools

Each preview starts from `steady50_ninety`. [The plan](kilnway-open.plan) continues to 240 minutes. The shorter records below capture different revisions.

### Construction and research at 2h05

In `kw_pressure125`, FK accepted 5,854 of 5,854 new sites and confirmed 3,654 by 125 minutes. The record had no paste or wire findings. At 124m50s, all 54 sites in the western inserter shop and all 15 in the two military transfer orders stood. Their nine and eight nets passed FK’s route check. At 125 minutes the lab was 49% through explosives. The factory had produced no bricks or military science packs since 90m.

| Measure | Earlier `kw_orefront145` at 125m | `kw_pressure125` at 125m |
|---|---:|---:|
| Standing structures | 6,610 | 6,353 |
| Roboports | 12 | 10 |
| Ordinary inserters made since 90m | 426 | 878 |
| Underground belts made | 6 | 60 |
| Copper plates made | 7,072 | 4,817 |
| Advanced circuits made | 512 | 363 |
| Red / green / blue packs made | 432 / 138 / 46 | 200 / 124 / 84 |

### What the spider can finish

The [mill wrapper](kw_pressline.fk) checks ten nets across the existing mixed ore belt and the lower smelters. At 124m50s in `kw_pressure125`, belts at (1,76), (4,63), (5,63) and (7,63) were still ghosts. All six lower furnaces had coal and lacked ore at 111m55s. The plan retained the five original belts at y = 63. The first mill test stopped at (9,76). The current route serves the mill and roboport press from (−3,68).

In `kw_fullfeed96`, all four problem sites stood by 93m43s. At 95m55s the upper ore and coal nets passed and the mill had 45 of 54 pieces. The lower row still needed four belts, three furnaces and two long arms. The six-minute preview reached 3,370 structures and accepted all 2,318 new sites. The factory made 2,424 iron plates, 384 belts, 200 ordinary inserters, 31 long arms and 90 advanced circuits during those minutes. The plan ends rapid arm pickups at minute 96. Only 16 of 287 attempts found anything to collect in the first 28 minutes of the longer record.

The [quarry wrapper](kw_stoneworks.fk) checks the stone, coal and brick paths across six build orders. At 124m50s in the longer record, 88 of 105 sites stood. Eleven belts, two underground belts, three drills and a chest were missing. Four kilns had fuel and no stone. The first trip serves (68,−6) with the starter stock of five drills. Later trips revisit the quarry before heading to eastern iron. [The route check](kw_outrider.py) verifies that all 105 sites are in range with three tiles of parking tolerance. The 1h40 survey above confirms the return to (66,0).

### Six centrifuges before the large mall

[The local shop](kw_die.fk) has six FK nets. The router chooses all five hands. The shop borrows three existing belt tiles and connects to the starter water pipe. Fifteen new sites provide the gear maker, mixer, concrete buffer, output chest and press. Concrete research opens the shop. Mining uranium unlocks the press recipe. The plan orders up to six batches and leaves the main mall available for later production.

In the supplied game test the mixer ran for three minutes before the press received its recipe. The inputs were water, iron plates at the branch entrance, 60 iron ore, 300 stone bricks, 300 steel and 600 red circuits. The shop made 600 concrete and 626 gears. Six centrifuges reached the chest by minute 21 and 1,435 plates reached the downstream circuit outlet. The test supplies the branch directly. Field production depends on the upstream furnaces, research and deliveries.

The [crossing module](kw_hotline.fk) replaces four long arms and their eight belt endpoints once the line stands, 20 steel furnaces have been made and eight underground belts are spare. FK judges [the entire supply](kw_hotline_path.fk) at 1.297 plates/s before replacement and 2.5 plates/s afterward. This is transport capacity. The quarry, copper drills and red circuit iron feed retain their own named nets across separate construction orders.

Run `python -B kw_outrider.py`, `python -B kw_redstock.py`, `python -B kw_hotline.py` and `python -B kw_die.py --lab`. Compare `python -B kw_netwatch.py kw_pressure125 stoneworks pressline armshop mineunlock_direct mineunlock_arms` with `python -B kw_netwatch.py kw_fullfeed96 pressline`. A passing route means that the matching sites stand and FK can connect them. Inspect machine contents and actual production to check utilization.

## District deployment from 1h30

The [operating plan](kilnway-open.plan) gives the construction supply chain the first orders. The [district compiler](kw_districts.py) groups 178 FK modules by what they supply. A western iron and steel works runs alongside the starter and its own eight-pair steel mill. Two recovery paths keep work going. The starter keeps making inserters until the western press and circuit supply are complete. The first recovered port connects the red-circuit bin at (35,−19) to supply the three port presses. The first three new ports cover western iron, the inserter workshop and the common steel and belt bin. The fourth opens the workshop at (127,88). The next three extend the network along the ore line at (148,40), (198,3) and (248,−23).

### Opening orders and the first industrial build

In `kw_orefront145`, 44 missing AM1s held back all 28 AM2s for circuits, oil equipment and engines. Eight AM2s were available and none were waiting to be installed. [The district compiler](kw_districts.py) now checks that this order uses 28 AM2s and zero AM1s. It admits the order with ten AM2s pending, leaving the 38-machine limit for the robot workshop intact. The 24-machine red expansion and uranium service use the actual belt backlog and the 18-port reach requirement.

The same survey had two of six arms in [the military transfers](kw_mineunlock_direct.fk). The iron tap for magazines and the piercing-round transfer stood. FK found gaps in the grenade iron supply and the magazine, wall and grenade transfers. The output chest and one iron pickup on the supply run were missing too. The live orders put these transfers at 1h30m50s after the western press. If pack flow slows below three per minute the swarm can carry finished ingredients from shop outputs into the matching recipe slots. The [recipe check](kw_mineunlock.py) verifies the slots and the 25 steel, 50 copper, 450 iron, 500 coal and 500 brick needed for 100 packs.

The [western shop](kw_armshop.fk) combines five separately issued orders using nine FK nets. In a four-minute supplied game test, copper and iron plates were the only ingredients loaded. The press made 204 inserters. The chest received 200, including 155 during the last three minutes. The campaign also has to build, power and supply each pickup.

The `kw_armrush110` campaign installed the shared chest and both long arms at (−10,43) and (−9,43) by 1h35m55s. Iron filled both lanes at x = −3, but the three long pickups were still ghosts ten minutes later. At 1h50 the game had accepted all 3,884 new sites, confirmed 2,251 and recorded no placement or wiring findings. Relative to `kw_orefront145` at the same tick, belt production rose from 1,558 to 1,686, drills from 21 to 42 and AM2s from 20 to 27. Inserters fell from 223 to 150, with only eight new green packs. The older plan had 5,077 structures to this run’s 4,923.

The [current split](kw_firstshift.py) places the three iron pickups and copper crossing at 1h30 alongside the exchange. Six individual deconstruction orders free the eastern half of the starter sulfur pickups. The remaining six can supply blue science during the opening. The [return order](kw_borrow.fk) uses six instances of a one-cell module and checks for both clear sites and 30 newly manufactured long arms. The belt mill and its coal line draw ten more long arms once the first order is installed or the first 70 seconds have passed.

#### Reclaimed arms in the field

Both records start at 1h30. Counts below cover the first six game minutes. Buildings and open arm orders are the totals at 1h36.

| Measure | First exchange · `kw_armrush110` | Reclaimed sulfur taps · `kw_tapshift96` |
|---|---:|---:|
| Buildings | 3,331 | 3,356 |
| Ordinary inserters made | 111 | 205 |
| Long inserters made | 24 | 39 |
| Open ordinary inserter orders | 216 | 204 |
| Belts made | 314 | 358 |
| Drills made | 10 | 15 |
| AM2s made | 6 | 7 |
| Iron plates made | 2,233 | 2,340 |
| Red circuits made | 76 | 82 |
| Red / green / blue science made | 42 / 0 / 40 | 41 / 1 / 24 |

The west press finished at least three crafts by 1h32m38s and 24 by 1h33m08s. This triggered the fast arm order. The backup plate request at 1h33m10s never fired. All 2,388 new sites were accepted. The last area survey at 1h35m55s showed all three iron pickups installed and 16 ordinary arms in the shared bin. Both military transfer stamps stood in full, with all eight FK nets connected. The five machines were waiting on recipe research.

Run `python -B kw_netwatch.py kw_tapshift96 armshop mineunlock_direct mineunlock_arms foundryarms_boost` to reproduce the survey. The western shop had 50 of 54 pieces, with the copper exit at (−43,23), two iron reserve belts and the reserve long arm still open. The fast line had two of six pieces. The six sulfur taps were reordered at 1h35m30s and still ghosts 25 seconds later. Verify their return and the copper exit on the next longer view. The campaign now also sends a circuit batch to the starter press when both inserter and green science production slow. That extension was added after this replay.

### Two-hour opening tests

These are observations of different plans starting from **steady50_ninety**. Production covers minutes 90 to 120. Structure, port and fleet counts are the totals at 120 minutes.

| Plan | Buildings | Builders | Ports | Iron | Copper | Red circuits | Inserters | AM2s | Belts | Green packs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Early research and uranium service · `kw_orefront145` | 6,208 | 171 | 11 | 13,163 | 6,131 | 436 | 349 | 29 | 2,278 | 90 |
| Construction first · `kw_orebridge300` | 6,040 | 151 | 10 | 13,674 | 5,188 | 432 | 486 | 25 | 2,298 | 124 |
| Robot workshops · `kw_swarmworks240` | 5,862 | 181 | 10 | 12,364 | 4,158 | 325 | 245 | 35 | 2,172 | 32 |
| Western iron pickups · `kw_ironhands120` | 5,975 | 142 | 12 | 13,147 | 4,512 | 471 | 644 | 17 | 2,070 | 42 |
| Copper stop · `kw_coppercrew120` | 6,069 | 163 | 10 | 14,001 | 6,640 | 436 | 352 | 35 | 2,648 | 86 |

In the iron pickup test the wall machine stood at 1h33m40s and the other four by 1h34m. The direct transfers finished by 1h45m35s. At two hours all three long iron arms were working. The wall and science machines were still waiting for technology. The factory had 5,222 accepted new sites and 3,308 confirmed, with no placement or wiring findings.

In the copper test the spider reached (−59.48,17.39) with ten builders. It arrived at the western iron pit with 20 belts and one drill left. At two hours the western ore and fuel belt was complete. Three of the first five long arms were still waiting for construction. Copper and green science rose while inserter volume fell.

The extra western stop exposed an error in the eastern order. A generic arrival check fired before the spider had charted the eastern patch. The copper test accepted 4,930 of 5,279 ordered sites and recorded two rejected pastes and thirteen failed wires. The corrected `kw_arrival100` order waits for the spider to reach (282,−53). It fired at 1h36m35s. All 349 sites on that route were accepted. At 1h40m the game had accepted all 2,885 ordered sites and confirmed 1,241 with no paste or wire findings. This ten-minute test verifies the change in timing. The two-hour table retains the original observations.

The paused surveys include orders made on the sample tick after the minute counters. At two hours this added 22 ghosts for the pole feed. At 1h40m it added 63. [The survey tool](kw_census.py) checks every added entity against its name, position and the count on the paused surface.

### Western iron and the construction network

At 2h10, `kw_orefront145` had 7,062 structures, 13 ports and 185 builders. Its predecessor `kw_swarmworks240` had 6,272, ten and 231. Since 1h30 the new run had made 586 red circuits, 463 inserters, 35 drills and 3,160 belts. The predecessor made 393, 259, 29 and 2,546. Both made 46 chemical packs. The new run reached 81% of explosives with 156 green packs made. The prior run reached 75% of military 2 with 38. The new run still had 2,186 outstanding ghosts against 1,576.

By 2h20 the run had 8,119 standing structures, 16 ports and 1,407 ghosts, against 6,751, 13 and 2,004. It produced 4,114 belts and 70 underground belts against 2,792 and 60. Engines were down to 153 against 195. Both runs were still at 46 chemical packs. Land mines were the active research, with no military packs produced yet.

The comparison below uses the same 1h30 start and the same 2h25 stop. The full replay used the initial uranium service and early research orders. The independent steel test below includes the later oil, acid, pipe, pit and crossing-shop changes.

| At 2h25 | Early research | Robot workshops |
|---|---:|---:|
| Structures standing | 8,565 | 7,119 |
| Unbuilt ghosts | 963 | 1,889 |
| Roboports | 18 | 14 |
| Construction robots | 197 | 263 |
| Belts made | 4,538 | 2,916 |
| Underground belts made | 94 | 62 |
| Splitters made | 7 | 17 |
| Drills made | 39 | 84 |
| Inserters made | 702 | 560 |
| Red circuits made | 812 | 560 |
| Steel plates made | 1,112 | 1,181 |
| Engines made | 155 | 208 |
| Green science made | 272 | 48 |
| Chemical science made | 46 | 46 |

All 6,866 submitted sites were accepted without a placement or wiring finding. The 2h25 reading showed 57 idle builders, no in-range jobs waiting for a builder and 15 poles out of range. Missing items held up 768 jobs, including 416 inserters, 139 underground belts, 50 steel furnaces and 44 AM1s. The seventh construction order still needed the AM1 backlog to fall to 18. No military packs had been made and land-mine research had just reached the front of the queue. No enemy kills or losses were recorded.

* The spider reached western iron with 20 belts after helping copper. The [new split](kw_pitrows.py) sends it directly to the southern row. In the independent eight-minute `kw_southlead98` replay it boarded 97 of 200 requested belts and ten of 16 builders. At 1h36m06s it had installed all 64 southern belts, all 14 poles and five drills. The remaining 33 carried belts went to nearby jobs. On the bridge, 61 visible belts were still ghosts. The spider reached the copper stop without belts or drills. The northern row has its own [ore net](kw_pit_north.fk) and waits for the copper arrival signal.
* The underground-belt presses made eight by 2h10 against 48. At 1h56m45s the plan turned the two iron arms away from the crossing shops. The arms waited for the same science build in both runs. They returned at 2h11m15s in the robot workshops replay and 2h13m30s in the new run. Keep (24,55) and (24,52) facing east. Once the lower mill stands, use two undergrounds in stock for the [ore crossing](kw_pressore_cross.fk). Waiting for two in excess of every construction request had delayed this pair until 3h34 in the earlier run.
* At 2h11m50s, eleven of twelve starter blue science machines held fewer than two engines. The [engine lift](kw_researchdrive.fk) and [robot pickups](kw_blueboost.fk) stood complete. The [steel bank](kw_scholar_steel.fk) had all 16 furnaces but only eight of its 32 paired furnace inserters and no splitter. At 1h32 the network held six splitters. At 1h36 it held none and owed two splitter builds. The separate coal pickup stood. The revised plan sends the steel bank and lift at 1h31m40s. Power connections stay at 1h34m25s.

At 1h38, the `kw_earlysteel98` replay had 3,626 standing structures, up from 3,602 in `kw_southlead98`. Both had 127 builders, six ports and 69% of advanced material processing. Both completed all 64 southern belts, all 14 poles and five drills. Moving steel earlier raised its standing count from 39 to 53 of 127. The splitter and five furnaces stood, compared with no splitter and one furnace in the earlier run. Both had seven of 33 inserters. The later run accepted all 2,805 submitted sites and confirmed 956 new builds without a placement or wiring finding. The paused survey included 90 additional ghosts submitted on the final tick.

The original 17 feeds in the [FK cut tests](kw_nets_test.py) cover both pit rows, both drill and machine feeds, the coal split, the underground workshop, the starter ore mine and its crossing, and the steel, engine and red circuit branches. The test removes critical pieces from each layout and requires FK to reject each cut. Their combined 607 entities and 31 wire links match the geometry and settings in `9146162`.

[Survey checks](kw_netwatch.py) at 2h19m50s found the 47-piece engine lift complete and the 30-piece robot branch complete. Four missing undergrounds broke the auxiliary steel supply. In the main bank, 23 inserters and the splitter were missing, affecting 15 of its 19 nets. A single missing inserter interrupted the iron feed in the western underground-belt shop. Reproduce the comparison with `python -B kw_netwatch.py kw_orefront145 --minute 140`.

### Oil, concrete and the first fuel cells

In the 4h robot workshops survey, all seven wells backed up at missing underground ends (159,198) and (159,199). The revised plan orders a pit-side pipe workshop after 1,200 new belts, routes refinery water alongside the oil build, and starts the eastern acid works and pump power with the second red circuit bank. The first 100 chemical science packs can fund uranium mining before logistic robotics. The uranium order is independent of processor construction.

These are separate supplied lab tests. The campaign has yet to demonstrate fuel production.

| Test | Inputs and observation |
|---|---|
| [Pump connection](kw_ore_start_test.py) | A 656-piece early layout on the uranium field with acid, power, iron and research. No mining in 90 seconds without the pipe at (273,69). After restoring it, 4,480 ore, 423 centrifuge cycles and 20 stored cells in 15 minutes. |
| [Pipe workshop](kw_wellpipe.py) | Twenty western drills, two furnace rows and a replenished coal hopper. The shop reached 180 underground pipe ends at minute 20 and held the cap through minute 25 alongside 12,473 iron plates. |
| [Concrete and machines](kw_paving_test.py) | A 783-piece line with power, water, iron ore, bricks, gears, steel and red circuits. It made 1,650 concrete and stored eight centrifuges in 15 minutes. Six serve the planned line. |
| [Seven wells to fuel](kw_eastacid.py) | A 1,651-piece line with surveyed total oil yield shared across seven wells, the uranium field, supplied water, iron, research and power. In 15 minutes it completed 780 refinery cycles, 346 acid batches, 4,341 mined ore and 397 centrifuge cycles. It stored 40 fuel cells. All gas and acid came from the line. The isotope yield varies. |

### Robot supply and contact cleanup

[The current plan](kilnway-open.plan) has 31,222 surface placements. This counts the six sulfur arms returned to the starter. The first seven construction orders account for 3,913 of the 19,028 district sites. The next orders build oil, a battery and frame factory and red circuit banks. Construction robots can use the frames before logistic robotics. The lab order waits for the new frame and circuit orders.

The five-hour split showed why those factories need physical supply tests. Three plastic plants had full outputs, yet 30 eastern red assemblers lacked plastic. The second iron stack dropped coal and ore onto the plastic lane at (128,58) and (138,58). In the [crossing test](kw_plastic_crossing_test.py), the original lane delivered two plastic, two coal and two ore. The two new tunnels passed both plastic bars and neither contaminant. The [stock test](kw_resin_stock.py) held 181 bars with a 180 target and refilled after withdrawing 100.

All five cable makers for the 24-machine red circuit line lacked copper at 5h. The feed ended at (236,22) without an upstream connection. The [new header](kw_bankfeed.py) branches at (187,8) and turns south at x236. In a [supplied eight-minute test](kw_cablefeed_test.py) both green circuit bank tails and the southern through lane filled with copper. All five cable makers and 24 red assemblers ran. They completed 1,893 cable crafts and 799 red circuits. The test lets the three other outlets back up.

The wall assembler in `kw_orebridge300` was ordered at 1h49m20s and built at 3h14m50s. Land-mine research was already at the front of the queue by 2h23. The empty machines now have a claim on the AM1 surplus at 1h33. In `kw_swarmworks240` the 1h53 survey found gears and circuits in (−8,46) with the iron arm at (−5,46) missing. The opening stamp now includes that arm and both gear-press iron pickups.

The [fight report](kw_fights.py) checks every patrol against later sweeps. It found surviving worms beside fallen nests at (92,−257) in the full release and (−180,−277) in the split. The [contact test](kw_contact_test.py) reproduces these two approaches and the eastern pair. See the [perimeter results](KILNWAY-PERIMETER.md).

### Three-hour workshop survey

At 3h in `kw_swarmworks240`, 404 builders and 30 ports supported 11,869 buildings. The prior split had 242 builders, 27 ports and 12,694 buildings. Robot production after 1h30 rose from 138 to 300, batteries from 177 to 502 and red circuits from 1,176 to 1,488. The new opening had made 100 military packs and completed 51% of land-mine research. The earlier split had made none. Belt production was 7,312 against 8,640.

The copper header, industry and second iron orders were all out by 2h38m15s. The 934-site robot and battery district, frame output and builder press followed the oil order at 2h47m20s. The two board banks, red circuits and 20 extra machines were ordered by 2h53m15s. At the three-hour survey two of four campus battery plants and seven of twelve frame machines stood. All 24 red circuit machines on the upper line were still ghosts.

At 3h both starter battery plants held acid and copper but no iron. Network stock held 322 iron while outstanding orders claimed 1,239. The newer plan releases 30 plates to each plant under those conditions. The western AM2 press had every ingredient except steel while 77 AM2 jobs were open. The new transfer sends 20 steel from a reserve of at least 40 unclaimed plates. Both [delivery conditions](kw_workshop_test.py) have passed the three-hour snapshot checks.

### Four hours with the robot workshops first

Choose **Robot workshops first** in the [atlas](Kilnway-atlas.html) for `kw_swarmworks240`. The control is **Construction first with three extra relays** at the same minute in `kw_orebridge300`. Both start from the same 1h30 base. Production is cumulative from 1h30. Building and fleet counts are the totals standing at 4h.

| At 4h | Robot workshops first | Prior split |
|---|---:|---:|
| Standing structures | 17,526 | 16,684 |
| Builders / logistic robots | 530 / 97 | 483 / 122 |
| Roboports / drills | 42 / 222 | 40 / 199 |
| Labs / AM2s standing | 44 / 200 | 22 / 221 |
| Pending construction / outside coverage | 250 / 93 | 531 / 374 |
| Construction robots lost, all causes | 5 | 11 |
| Iron / copper plates | 149,178 / 57,912 | 158,261 / 54,832 |
| Advanced circuits / batteries | 3,322 / 1,031 | 3,328 / 841 |
| AM2s / inserters made | 178 / 3,878 | 228 / 5,193 |
| Belts / underground pipes made | 15,054 / 318 | 16,050 / 432 |
| Green / chemical packs | 1,714 / 414 | 2,834 / 826 |
| Research | Concrete 47.7% | Processing unit 73.7% |

The first 150 minutes of expansion put 842 more structures and 47 more builders on the map than the control. The two research supplies fell behind. In the last ten minutes production reached 22,131 iron plates, 603 green packs and 184 chemical packs. The control produced 20,180, 721 and 204. At 4h the network had 335 idle builders. It reported 163 jobs short of materials and 93 beyond reach. These alerts overlap. The electrical grid met only 58.6% of demand at 3h55.

FK reached tick 864000 with unfinished orders. The survey found **14,760 sites confirmed** at least once out of 15,012 distinct new sites accepted. The edited plan contains 31,059 distinct new sites. The refinery, industry and robot campus orders had 683, 1,541 and 1,514 confirmed placements. The advanced district had 642, the midgame mall and flight district had zero. The power link was up by 4h and the eastern ports were working. Copper occupied the new cable input at (236,22). The four campus battery plants and six electric engine machines were short of fluid. Research had not reached production, utility or space science. Uranium mining, nuclear fuel production and launches remained ahead.

Six offensive mine positions were occupied by worms during two attacks. Both sites were clear at the final survey. A separate 47 copper withdrawals tried to collect from ghost furnaces. The eight steel furnaces stood by 3h30. The plan now checks their own completion before collecting from them, independently of the twelve early furnaces.

This run used the earlier 90-second patrol, the revised plastic lane and cable feed and the workshop-first order. The shorter patrol, earlier western pickups, revised spider stops, stock rules, power split, new underground-pipe supply and expanded arm upgrades were developed after their respective decisions in this run. Use their separate checks below when comparing changes.

### What the new FK nets exposed

In the 3h30 survey, one iron belt ended at (179,81) with spare plates. The underground-pipe machine at (189,93) held 30 pipes and two plates. Production had stayed at 84 underground pipes from 3h00 to 3h36, with 288 missing from the build. The [new feed](kw_pipe_iron.fk) takes the surplus south and east. FK places 24 belts and one inserter alongside the original machine. With only the western iron input supplied, the [eight-minute Oracle test](kw_pipe_iron.py) delivered 109 plain pipes and zero underground pipes from the old shop. The new shop delivered 110 plain pipes and 32 underground pipes, hitting the stock target. Six more underground pipes were in the machine or on the way to storage.

The [western belt presses](kw_westbelts.fk) need two gear transfers at one gear per second each and two output transfers at two belts per second each. An ordinary inserter can move 0.857 per second on those routes. The old upgrades covered both outputs and missed both gears. The plan keeps the first 11 ordinary inserters and upgrades all 11 in three independent orders. The [supplied comparison](kw_westbelts_test.py) used three copies on separate logistic networks, identical iron input and a 30-second warmup. No chest reached its 600-belt production limit during measurement.

| Western belt shop | North in 90 s | South in 90 s | Belts per minute |
|---|---:|---:|---:|
| Ordinary arms | 77 | 76 | 102 |
| Previous five shop upgrades | 159 | 120 | 186 |
| All eleven shop upgrades | 180 | 180 | 240 |

At 3h both presses had been waiting for iron. Keep the six plates per second in the budget before assigning the remaining western iron to other uses.

At 3h30 the eastern ports at (251,42) and (251,89) had no power. The two poles at (212,67) and (232,71) belonged to different grids. Their connection was part of the delayed chemical science order, which went out at 3h41m50s. The [power split](kw_baypower.py) sends all 34 poles with the red circuit banks and leaves 249 other pieces with the science order. Every pole in this link was within 21 tiles per axis of a working port at the survey. The map and internal wires are unchanged.

### Construction first

In the earlier five-hour comparison, each construction order had its own stock, research and workload checks. That revision contained 31,038 planned placements on Nauvis. The first seven groups use recipes available at 1h30. They cover 3,888 of the 19,008 district placements. The other 15,120 wait, including the separate uranium mine. The lab assembler and its three arms have a separate order with their own ingredient deliveries. Military science opens on the defence branch. The western red and green workshop waits for the western pit, construction workshop, port coverage and room in the construction queue.

All six recordings start from **steady50_ninety**. The full release (`kw_ironshield300`, `560c4ff`) includes the earlier western mine screen. At 2h15 it had 3,123 ghosts. One minute later it had 18,417, including 12,602 outside construction range. The first split trial (`kw_supply300`, `80f22f0`) had 1,633 ghosts at 2h16, with 102 outside reach.

The first split trial waited for nuclear power research before fitting the starter reactor with a larger steam bank. At 2h20 the three turbines had steam and the power network met only 34.5% of demand. The network held enough parts to install six additional turbines, two exchangers and nine heat pipes. The trial ended just after 2h30. The revised split (`kw_gridworks300`, `c6aac33`) orders this equipment at 1h38 and keeps new nuclear manufacturing behind its research. The [power test](kw_turbinepair.py) checks a 35.82 MW arrangement during construction and the 40 MW common header.

The first split run with the larger turbine bank reached 168 installed drills at 3h00, compared with 84 in the full release. It had 30 ports to 21 and 289 construction robots to 239. Both had about 12,850 standing structures. The early biter attack destroyed 77 entities by 3h00. The western pit needed protection before the first mines arrived at 3h10.

### What changed after the turbine run

At 2h39 the four brick furnaces had 100 bricks each. The transfer belt was missing at (56,12), the scheduled pickups had ended at 2h20, and the wall assembler had four bricks. In the 3h30 survey, several red circuit machines lacked green circuits while 1,850 were in network storage. Meanwhile 2,411 pending sites were outside robot range, mostly east of the base.

The [eastern relay run](kilnway-open.plan) (`kw_reach300`, `b7e4f56`) uses demand to collect bricks, offers green circuits to all eight starter red circuit machines, and separates the eastern expansion into a 114-site relay order and three factory groups. Each group waits for the necessary ports to stand. The 5h00 survey showed 20 copper furnaces holding 100 plates each while four cable presses sat empty.

The copper delivery trial (`kw_copperlink300`, `a66c286`) added those furnaces to network supply and sent steel to the port presses. All 151 readings from 1h30 through 4h00 match the eastern relay run. In the fifth hour the copper trial made 28 roboports against 10, 1,260 red circuits against 389 and 238 blue packs against 134. At 5h00 the 19 processor machines were standing. No processing units had been produced. Twelve missing connections cut off the chemical feeds, and the mine depended on roboports tied to the unopened mall.

### The split and the full release at equal game times

Choose **Construction first with three extra relays** in the [atlas](Kilnway-atlas.html). Open **Campaign** and check **Compare with full release**. The amber line gives the full release at the same minute. Select **Growth in 10 minutes** to see what the workshops made and how the queue changed during each interval. Select **Materials** or **Construction output** for production since 1h30.

The split (`kw_orebridge300`, `1823196`) shares all 141 minute readings through 3h50 with `kw_reach300`. The west mine, steel supply, inserter wing, spider and steam expansion run alongside the seven orders. The plan ordered the eastern mine at 1h35m50s, the belt and machine workshop at 1h51m15s, the second mill at 2h02m45s, and the last of the seven orders at 2h21m30s. At 3h00 a full map survey found **3,712 of 3,888 supply sites standing** in the split, versus **2,877** in the full release. At 3h30 the counts were 3,845 and 3,402. The comparisons use the same coordinates and machine types in both runs.

The 3h51m50s orders sent the uranium mine and a port at (127,18) to extend coverage over the fluid lines. At 4h02m50s the processor district and [two additional relays](kw_orebridge.fk) went out together. The map at 4h00m05s is five seconds later than the 4h00 minute row. At 4h20m05s the first two new ports were working. All 934 campus placements were standing, lubricant had reached the pipe at (113,−31), and all 130 mine sites were still ghosts.

**Construction output and installed capacity.** Standing counts start at 2,711 structures. They exclude robots, the spider and item requests. Production counts start at 1h30 and include items that were used or destroyed. Unreachable jobs are part of the ghost total. Earlier historical notes used a broader net entity count that included mobile units and request proxies. The atlas now uses standing structures for every run.

| Order | Time | Standing | Ghosts | Unreachable | Builders | Haulers | Ports | Drills | Iron plates made | AM2s made | Blue packs made |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Full | 2h16 | 7,907 | 18,417 | 12,602 | 187 | 50 | 15 | 67 | 22,300 | 17 | 44 |
| Split | 2h16 | 7,573 | 1,438 | 260 | 178 | 50 | 15 | 59 | 23,204 | 40 | 52 |
| Full | 3h00 | 12,869 | 13,471 | 8,442 | 239 | 50 | 21 | 84 | 40,418 | 35 | 46 |
| Split | 3h00 | 12,694 | 1,955 | 285 | 242 | 50 | 27 | 96 | 60,298 | 86 | 74 |
| Full | 3h30 | 16,122 | 10,214 | 5,180 | 239 | 50 | 26 | 114 | 56,861 | 35 | 46 |
| Split | 3h30 | 14,450 | 308 | 66 | 364 | 50 | 31 | 193 | 100,805 | 169 | 322 |
| Full | 4h00 | 18,553 | 7,813 | 3,861 | 271 | 50 | 37 | 192 | 84,341 | 77 | 46 |
| Split | 4h00 | 16,684 | 531 | 374 | 483 | 122 | 40 | 199 | 158,261 | 228 | 826 |
| Full | 5h00 | 23,900 | 3,130 | 2,448 | 473 | 103 | 43 | 209 | 178,980 | 214 | 260 |
| Split | 5h00 | 18,828 | 335 | 272 | 371 | 150 | 58 | 222 | 247,576 | 428 | 956 |

At 3h00 the full release had 175 more structures but less than half as many AM2s produced. During the next half hour the full release made zero AM2s and kept 239 builders. The split made 83 AM2s and grew from 242 to 364 builders. By 4h00 the split made 73,920 more iron plates, had 212 more builders and had 7,282 fewer jobs waiting for construction. The full release was growing in site count even during the stall in reinvestment. These are comparisons of complete plans. The steam, material delivery and defence changes also affect the result.

### Where the fifth hour went

At 4h30m05s the split had 17 processor machines without power and two ghosts. Three pole sites were ghosts on x = 272 at y = 16, 19 and 22. Biters occupied the approach to the west of these poles. All 20 blue science machines were waiting for items. All had sulfur, 17 had engines and only six had red circuits. At 4h40m05s the machine at (270,14) held 40 green circuits and 20 sulfuric acid but had no power. Nearby, 24 red circuit machines had no power. The main grid’s power reading alone misses disconnected branches.

The main grid met all demand through the four-hour reading. It dipped to 67.3% at 4h36 and recovered to 100% by 5h00. The full release reached a minimum of 70.9% at 4h33. At 5h00 the split had all 19 processor machines powered, each holding green circuits and sulfuric acid. None held any red circuits. Only three of 38 red circuit machines held plastic while three plastic plants reported full output. The network had 2,375 green circuits, zero plastic and zero red circuits. Restoring the plastic and cable deliveries serves both processors and blue science. The last blue packs appeared by 4h10. Advanced material processing 2 stopped at 96%, holding up railway and the main mall.

The copper trial produced more blue packs than the three-relay plan, 1,066 versus 956. The relays got acid into the processors. The mine still needed the port at (340,56), the downstream ports and the pump at (274,69). The [plan](kilnway-open.plan) sends the pump ingredients to (364,176) only after the fluid handling shop is built. That shop waits for railway with the main mall. The split made zero pumps, and all 130 mine sites were ghosts at 5h00. Move a single pump craft to the powered starter and give the mine relays their own allocation of roboports. The 16 remaining reactor cells came from existing stock. Neither run mined uranium, made new fuel cells, produced purple, yellow or space science, or built rocket parts.

### Repairs, patrol and remaining orders

The split first produced mines at 3h30 and logistics robots at 3h38. The full release reached those milestones at 4h14 and 4h38. The split produced 4,128 mines, killed 1,484 enemies and recorded 6,352 losses including 1,394 mines and 2,774 belts. The full release recorded 2,675 losses including 811 mines. Both runs peaked at 497 builders. The split reached that peak by 4h16, then fell to 371 by 5h00. The full release ended with 473. The split retained 3,852 of the first 3,888 sites against 3,839 by 5h00, while the full release had 5,072 more structures overall.

At 5h00 the split had **212 idle builders**, 36 spare AM2s and 24 spare drills. Of 335 ghost jobs, 272 were outside construction range. The full release had 11 idle builders, no spare AM2s and 178 outstanding AM2 jobs. Keep the early orders separate. Once the first seven groups are nearly complete, use the available builders for local plastic distribution, red circuit delivery and power repairs, with the pump and eastern ports independent of railway.

The [patrol](kw_patrol.lua) sent its last recorded volley at 4h16m20s. The version in this campaign waited whenever more than ten land-mine ghosts existed anywhere on Nauvis. Every minute reading from 4h20 through 5h00 had at least 17. At 4h59m50s the patrol counted 556 of 3,887 perimeter mines, 19 nests and 26 worms inside the loop. At 5h00 there were still 1,200 mines in storage. The new patrol counts incoming mines around its target and gives priority to worms near robot traffic. Check the eastern approaches and the nest cluster around (413,56) before sending crews past it.

The [order audit](kw_acceptance.py) counts each newly requested position and prototype once. At 5h00 the split had submitted 16,302 new sites, accepted 16,301 and confirmed construction of 16,001 at least once. The pole at (−184,−282) never received an accepted placement. The full release submitted 24,388, accepted 24,386 and confirmed 21,615. Its two unaccepted sites were at (461,−108) and (470,−104). Historical confirmations survive damage and removal. The surveyed standing counts in the table show what remained.

### Five hours with the same orders

Choose **Western research to 5h00** in the [atlas](Kilnway-atlas.html). Select **West approach** and use the time controls to follow the western attack. Turn on **Surveyed enemies** to see individual units in pink. Select **West research** at 4h16 for the completed production lines. The campaign table has 211 minute readings, including the power failure and subsequent losses.

The [observation runner](kw_window.py) extended `kw_westscience240` to `kw_westscience300`. The archived plans differ only in their end time. Both start from **steady50_ninety**. FK recognized the matching orders through tick 864,000. All 151 observations through 4h00 agree. The longer run reached tick 1,080,000 with unfinished goals. The 4h00 and 5h00 results both describe the factory at `a705b51`, before the revised mine order below.

| Time | Net additions | Ports | Builders | Green packs | Military packs | Losses | Power met |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4h00 | 16,614 | 31 | 293 | 265 | 90 | 0 | 100% |
| 4h10 | 17,661 | 36 | 323 | 395 | 90 | 0 | 100% |
| 4h16 | 18,364 | 38 | 343 | 778 | 94 | 0 | 100% |
| 4h18 | 18,562 | 39 | 358 | 907 | 104 | 1 | 100% |
| 4h20 | 18,207 | 39 | 369 | 1,013 | 110 | 695 | 100% |
| 4h26 | 16,635 | 34 | 245 | 1,139 | 110 | 2,989 | 100% |
| 4h28 | 15,990 | 30 | 163 | 1,139 | 110 | 3,698 | 0% |
| 5h00 | 13,397 | 27 | 22 | 1,139 | 110 | 6,408 | 0% |

**The extra hour showed the workshop coming online.** By 4h16 all 503 sites stood. All seven green assemblers were working. Their output chest held 236 packs, the red chest held 400, and the lab requester had 41 of each. Factory-wide green output was 618 packs over 4h10–4h20. This includes the starter. The extra production raised the supply of green packs well beyond consumption. Blue production reached just 86 packs for the entire run. Logistic robotics stopped at 48%. The factory never unlocked mines or produced purple, yellow or space packs, uranium ore, fuel cells or rocket parts.

**Breach.** The 4h18 survey saw 171 small biters at the western pit. They crossed the smelter rows at 4h19 and 4h20, then entered the starter. The first reading with zero power was 4h28. By 5h00, the game had counted 359 kills and 6,408 losses, including robots. It still counted 27 standing ports, 12 labs and 108 electric drills. The network had 22 builders and 45 haulers. The final snapshot confirmed 10,172 ghosts. Over the entire run 18,815 of the 23,695 accepted sites were confirmed built at least once. This cumulative count includes destroyed buildings. After the breach 43 steel pickup actions were rejected.

**Changes after the run.** The revised [plan](kilnway-open.plan) puts land mines ahead of logistic robotics. The first tech needs 100 red, green and military sets. The second needs 250 red, green and blue sets. At 4h00 the grenade machine held 50 coal but only four iron plates. Military output stayed at 90 until 4h16. Both plans now use total grenades made for the first two iron replenishments and request 75 plates for the final fourteen grenade crafts. The [western screen](kw_pitguard.fk) is ordered immediately on unlock once the port stands and the pit order is in. The attack waves still require their own mine and robot reserves.

In the [attack test](kw_pitguard_test.py), all 20 drills survived the 171-unit formation behind the new 76-mine screen. The same pit lost every drill without it. See [the field positions and challenge setup](KILNWAY-PERIMETER.md). This is a supplied test of an armed screen. A fresh campaign must still demonstrate on-time installation, offensive clearance and the full perimeter.

### Four hours with western research

The [operating plan](kilnway-open.plan) at `a705b51` ran from **steady50_ninety** through tick 864,000 as `kw_westscience240`. Its archived orders match the source byte for byte. The new workshop, engine deliveries and independent explosives plants ran together. This comparison measures the whole plan. It does not isolate the cost of a single change.

| Through 4h00 | Full districts | Western research |
|---|---:|---:|
| Net buildings added since 1h30 | 18,217 | 16,614 |
| Standing roboports | 29 | 31 |
| Construction / logistics robots | 448 / 84 | 293 / 50 |
| Open ghosts / outside reach | 5,403 / 3,308 | 7,315 / 3,962 |
| AM1s / AM2s made | 268 / 191 | 146 / 71 |
| Steel furnaces made | 148 | 14 |
| Engine units made | 1,203 | 289 |
| Red / green science made | 895 / 955 | 678 / 265 |
| Blue / military science made | 278 / 128 | 62 / 90 |
| Explosives / mines made | 0 / 0 | 32 / 0 |
| Recorded building losses | 55 | 0 |

The western run built more roboports and made explosives. The earlier run delivered more machines, science and research. The new run ended 28.3% through logistic robotics. Neither reached purple, yellow or space science, fuel cells or launches. Both drew full power at all 151 minute samples.

| Game time | Net buildings | Ports | Builders | AM1s made | Green packs made |
|---|---:|---:|---:|---:|---:|
| 2h30 | 6,848 | 18 | 198 | 50 | 94 |
| 2h40 | 8,004 | 18 | 214 | 50 | 107 |
| 3h00 | 10,464 | 21 | 239 | 50 | 159 |
| 3h30 | 13,506 | 25 | 239 | 50 | 159 |
| 3h40 | 14,517 | 25 | 239 | 50 | 159 |
| 3h50 | 15,586 | 26 | 261 | 80 | 214 |
| 4h00 | 16,614 | 31 | 293 | 146 | 265 |

**The production gap.** The factory made no AM1s in the 75 whole minutes after 2h30. AM2 output stopped at 35 from 2h38 through 3h45. At 2h39m50s the starter AM1 machine at (24,32) held 39 iron plates and 15 gears but only two circuits. The belt at (23,29) had gears and no circuits. The western AM1 machine was still a ghost. By 3h45 network stock reached 3,347 green circuits. Inventory in storage and delivery to an assembler are separate measurements. Production resumed by 3h46. The last 15 minutes added 96 AM1s, 36 AM2s and all 90 military packs.

**West research.** All 503 positions were accepted at 1h40. The surveys showed 200 standing at 1h49m55s, 281 at 1h57m55s, 418 at 2h19m50s, 441 at 2h39m50s and **494 at 4h00**. Four red machines were running with 88 red packs in the output chest. The missing nine were two red machines, four green machines, the cable machine at (−116,22), the inserter machine at (−108,22) and the belt machine at (−100,22). Three green machines stood empty with no green packs in the output chest.

**Explosives and defence.** The southern plant at (4,−39) received its recipe, sulfur and coal orders at 3h48m30s. It held 32 finished explosives by 4h00 while the northern plant was a ghost. The factory had made 90 of the first 100 military packs. No mines were made and the perimeter remained unbuilt. No kills or losses were reported.

**End survey.** Of 23,697 distinct new sites, 23,695 were accepted and 16,356 individually confirmed. The two refusals were the same small worms on the northern iron line. The paused layout reader saw 19,014 standing entities. The broader game counters measured 19,384 total, up from 2,770. Both counted 7,315 ghosts. Fields with many standing sites could still lack the machines that run them. The advanced district had 2,469 confirmed placements out of 3,237. One yellow assembler was installed with its recipe locked. The other eleven and all twelve purple assemblers remained ghosts. The oil district had 101 of 685 sites confirmed, flight had 411 of 949 and nuclear had six of 459.

### Western workshop test

[WestResearch](kw_westresearch.fk) uses the upper iron belt before the workshop tunnels, along with coal and the mixed copper and coal belt. Its 503 placements include 20 stone furnaces, 19 AM1s, 98 inserters, 319 belts, 45 poles and two storage chests. All internal transport uses ordinary belts and inserters. The only robot deliveries after construction are finished packs to the lab requester at (11,−1). The module has six red and seven green machines with local cable, circuit, gear, belt and inserter production.

The [supplied test](kw_westresearch.py) replaces the upstream mines and the electricity supply. It gives the workshop only iron ore, copper ore and coal on its three input belts. No robot removes packs in this test.

| Minutes from empty | Red in storage | Green in storage |
|---|---:|---:|
| 2 | 10 | 0 |
| 5 | 118 | 53 |
| 10 | 298 | 210 |
| 14 | 442 | 333 |

Between minutes five and ten this gives **36 red and 31.4 green per minute**. These are supplied rates. Field performance also requires the upstream belts, the actual machines and deliveries to the labs.

### Verifying the field results

Run from `C:/fk/ember` with `C:/fk` on `PYTHONPATH`. The [census tool](kw_census.py) checks the archived order and checkpoint key, loads the matching final tick in a private paused game and checks the ghost total before writing a companion survey. It leaves the source record unchanged. The full-run archive already includes a companion survey locally. Use the census command once for a newly completed run.

```text
python -B kw_westresearch.py --lab
python -B kw_census.py kw_westscience240
python -B kw_acceptance.py --as-issued kw_westscience240 kw_forward240
python -B kw_acceptance.py kw_westscience240
python -B kw_atlas12.py
```

For the extended run, use `python -B kw_census.py kw_westscience300 --minute 258` to capture the attack if the matching checkpoint is available. The atlas includes separately verified views for minutes 256, 258, 259, 260 and 266 and a final view at minute 300. Use **Campaign** to switch between runs. Use **Build progress** for accepted and confirmed placements. A site counts as confirmed if the matching building appeared in a survey or the whole order finished. A lost building can count here. A net production counter also includes inherited equipment and removals. Use **West research** on the map and select the 4h00 and 4h16 surveys to inspect individual machines.

### Four hours with the full district order

Run `kw_forward240` used [the operating plan](kilnway-open.plan) at `7739d5d`. FK reused its matching prefix to 1h40. The archived orders match the full 1h30 to 4h00 source byte for byte. The run reached tick 864,000. FK returned status 1 because objectives remained unfinished.

Choose **Full district deployment** under **Campaign** in the [atlas](Kilnway-atlas.html) for all 151 minute readings. **Build progress** shows cumulative confirmations. **View on map** shows specific observed sites. The last in-plan broad survey was at 2h39m50s. The separate 4h00 survey shows the completed run at tick 864,000.

| Game time | Net buildings | Ghosts | Outside reach | Ports | Builders | Haulers | Green packs | Blue packs | Military packs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1h30 | 0 | 0 | 0 | 6 | 104 | 50 | 0 | 0 | 0 |
| 2h00 | 3,708 | 1,270 | 229 | 11 | 165 | 50 | 66 | 44 | 0 |
| 2h20 | 6,167 | 17,175 | 10,204 | 14 | 206 | 50 | 85 | 58 | 0 |
| 2h40 | 8,725 | 14,661 | 10,088 | 18 | 241 | 50 | 106 | 62 | 20 |
| 3h00 | 10,995 | 12,377 | 9,933 | 20 | 241 | 50 | 106 | 74 | 80 |
| 3h30 | 14,087 | 9,316 | 7,114 | 23 | 261 | 50 | 533 | 128 | 80 |
| 3h50 | 16,660 | 6,878 | 4,564 | 26 | 404 | 50 | 755 | 228 | 82 |
| 4h00 | 18,217 | 5,403 | 3,308 | 29 | 448 | 84 | 955 | 278 | 128 |

Net growth and production are measured from 1h30. FK counted 2,770 standing entities at the start and 20,987 at the end. The factory had 168 drills, 148 steel furnaces, 209 AM2s, 13,019 regular belts and 1,098 underground belts installed. Power demand was met at every reading. The swarm added 7,222 net entities during the last hour alone.

Of 23,203 distinct new sites submitted, 23,201 were accepted. Small worms blocked (470,−104) and (461,−108) on the northern iron line. The in-plan surveys and completed orders confirmed 8,916 specific addresses. Including the final survey raises that count to **17,796**. The 4h00 map shows 20,446 standing entities and 5,403 ghosts in FK’s layout reader. The production counters above include a wider set of entities. Three purple and five yellow science machines stood in their intended positions. Nine purple and seven yellow machines remained ghosts. Neither recipe was unlocked.

**Research and production.** The first two military packs appeared by 2h37. At 2h39m50s ten labs held 18 packs between them. All 18 labs lacked green packs. Four green assemblers had belts and no inserters. Green production stood at 106 through 3h00, then reached 955 by 4h00. Logistic robotics finished by 3h49 and the first new logistic robots appeared by 3h51. Land mines unlocked at 3h55m45s. Research ended 49.4% through worker robot speed 2. Processing units and bulk inserters remained locked. Purple, yellow and space science, uranium ore and fuel cells, rocket parts and launches all remained at zero.

**Defence.** The first losses arrived by 3h46. In total the base lost 37 belts, eight drills, six poles, three inserters and one AM1. No kills were recorded. The 3h58m45s patrol found 28 nests and 22 worms inside the patrol area. All 3,887 perimeter positions remained empty. The first two mine assemblers received their recipes, but no explosives or mines were produced.

The northern chemical plant at (4,−45) was standing with water at (3,−47) by 2h39m50s. Research unlocked explosives by 3h13. The single completion condition for both plants kept the northern recipe off until the cutoff because (4,−39) was still a ghost. The requester was ready at 3h16m15s and the west wing got its mine recipes and ten steel per assembler at 3h55m45s.

### Independent explosives production after the run

The current plan gives each plant its own construction check, recipe and coal and sulfur delivery. The northern machine no longer waits for the southern machine. This change preserves the site list and the four-hour field evidence above.

Run `python -B kw_ordnance_test.py` for the [supplied workshop test](kw_ordnance_test.py). The fixture supplies 300 each of coal, sulfur and steel at the requester and fills the water pipes. The first case omits the southern plant and the entire east wing. The second has both plants and both wings.

| Mine production | First minute | Two minutes | Seven minutes | Rate over final five minutes |
|---|---:|---:|---:|---:|
| Northern plant and west wing | 28 | 64 | 244 | 36/min |
| Both plants and both wings | 84 | 208 | 804 | 119.2/min |

The supplied west wing crossed the first 50-mine threshold during minute two. In the earlier full district campaign the first losses preceded mine research by about nine minutes. The longer western campaign established a second deadline at the iron pit. See the five-hour field results above.

### Direct machine collection and military science

In the [atlas](Kilnway-atlas.html), select **Compare openings** and **Workshop and mine supplies**. Compare `kw_fastarms132` (**Fast inserters before steel furnaces**) with `kw_presscrew124` (**Direct machine collection**) at 1h35, 1h48 and 2h04. Both started at 1h30 with the red-only fast inserter opening. The second run also changed kiln fuel orders, basic machine pickup, chest and wall shop timing, and when AM2 assembly can draw on the first AM1s.

| Field measurement since 1h30 | Fast inserters first | Direct machine collection |
|---|---:|---:|
| AM1s made by 1h35 | 4 | 19 |
| Stone furnaces made by 1h48 | 10 | 144 |
| AM1s made by 2h04 | 7 | 41 |
| AM2s made by 2h04 | 2 | 27 |
| Steel furnaces made by 2h04 | 4 | 18 |
| New ports made by 2h04 | 4 | 4 |
| Inserters made by 2h04 | 562 | 650 |
| Construction robots at 2h04 | 157 | 180 |
| Drills made by 2h04 | 82 | 38 |
| Green packs made by 2h04 | 205 | 84 |
| Blue packs made by 2h04 | 152 | 84 |
| Net buildings added by 2h04 | 4,095 | 3,844 |

The first run found seven finished AM1s at (24,32) with the output chest still a ghost at 1h35m55s. Ten finished machines were still sitting there at 1h44m55s and 2h03m50s. By 2h12 all 7,699 new sites had been accepted, 4,695 confirmed and 4,805 added on net. The factory produced 302 green and 232 blue packs and reached land mines with no military packs. Thirteen scheduled pickups at two unbuilt gun and ammunition machines were refused. The current plan collects both products only after the corresponding machine completes a craft.

In the second run, at 1h39m45s the quarry press, steel chest machine, long and fast inserter benches, wall press and both magazine machines stood. At 2h04 all 5,653 sites had been accepted, 3,674 confirmed, and 201 of 1,970 ghosts were outside construction range. Both runs met electrical demand at every interval and reported no combat losses. The second run supplied more machinery at a cost to drill production and research. The earlier western mine run still leads these trials on net construction at the same minute.

### A working route from stone to military packs

The 2h03m50s survey of `kw_presscrew124` found 88 walls in the wall assembler and both AM2s missing. No military packs had been produced. The new [five-machine shop](kw_mineunlock.py) starts entirely on AM1s. Logistics research now comes before land mines, so that labs can use red, green and blue packs while the military ingredients arrive. The [hauler orders](kw_haulrun.py) use production counts. A field with 41 active haulers and nine in storage can now recover all nine and proceed through every batch of new haulers.

The 1h39m45s survey in `kw_basicshop100` showed all five AM1s in place, alongside the furnace press, steel chest assembler, and fast and long inserter assemblers. At 1h40, 129 construction robots and 50 haulers served seven ports. All 2,528 new sites had been accepted, 1,151 were confirmed and the net building count had risen by 1,283. Power held at 100% and there were no combat losses. The labs were still researching advanced material processing. The survey proves the machines were installed. Military pack production depends on the subsequent recipe unlocks and feeds.

Run `python -B kw_wallfeed.py --lab` to measure the [new brick route](kw_wallfeed.fk) in a private Factorio fixture. The original four quarry kilns get 24 coal each. Stone, iron, copper, and grenade coal arrive from supply chests. The piercing magazine press receives 25 steel. All subsequent transfers use the installed belts and inserters. A separate chest collects excess bricks that continue toward the original storage outlet.

| Supplied fixture | At 2 min | At 8 min | At 14 min | At 18 min | At 21 min | Bricks past the tap at the last reading |
|---|---:|---:|---:|---:|---:|---:|
| Five AM1s | 2 | 38 | 74 | 98 | 100 | 572 |
| AM2s for grenades and packs | 4 | 54 | 98 | 100 | — | 551 |

Both fixtures delivered 100 military packs into the output chest. The field must supply 1,000 stone, 450 iron plates, 50 copper plates, 25 steel and 500 coal for the grenade recipe, plus kiln fuel. Verify the operating factory by checking pack delivery to the labs, completion of land mines, and the first live mine orders. The first four ports can now open the hauler line when at least 85 advanced circuits are available.

### Western mine first

Use **Western mine first** in the [atlas](Kilnway-atlas.html) for `kw_pitworks124`, revision `f5521de`. The same orders run from 1h30 through 2h04. **West iron** shows the drill count, the two ore feeds and working furnaces at each survey. Select **Construction range** to see both spider stops.

| At 2h, counting from the 1h30 start | Earlier starter | Coal pickups first | Early drill shop | Western mine first |
|---|---:|---:|---:|---:|
| Net buildings added | 2,972 | 3,857 | 3,445 | 3,982 |
| Builders deployed | 160 | 149 | 150 | 198 |
| Belts made | 1,510 | 2,874 | 2,594 | 2,878 |
| Inserters made | 556 | 713 | 615 | 637 |
| Drills made | 24 | 11 | 44 | 37 |
| AM2s made | 23 | 20 | 28 | 31 |
| New roboports made | 5 | 6 | 3 | 2 |
| Iron plates made | 11,031 | 14,307 | 14,201 | 16,536 |
| Copper plates made | 4,160 | 4,542 | 4,290 | 6,157 |

These columns use `kw_shift120`, `kw_firelane128`, `kw_drillshop122` and `kw_pitworks124`. Production counts include material still in stock or in flight. Net building counts include removals. The [coal fixture](kw_firelane.py) delivered 187.5 plates per minute from ten furnaces and 131.25 with the central pickup missing. In the field the dedicated circuit pair for drills now takes two of the starting AM2s.

The spider left with six builders, five drills, 87 belts, one splitter and 36 poles. The 1h35m10s western survey found 79 belts, eight poles and all five drills standing. At 1h39m45s eight drills were working. After scouting, the [dock](kw_dock.lua) located the spider at (15.68,3.99). By the second departure it had five drills, 31 belts, a splitter and 45 poles. At 2h03m50s the eastern ore line had 163 of 349 sites built. The isolated [dock test](kw_dockcheck.plan) received 225 belts within 68 seconds, and an immediate duplicate order added zero requests.

| Western survey | Pit | Junction | Furnace bank | Drills working | Furnaces working | Missing belts across the three stamps |
|---|---:|---:|---:|---:|---:|---:|
| 1h49m55s | 137/157 | 97/110 | 191/228 | 0 | 0 | 38 |
| 1h57m55s | 145/157 | 110/110 | 228/228 | 7 | 16 | 1 |
| 2h03m50s | 147/157 | 110/110 | 228/228 | 10 | 16 | 0 |

At the last survey, the two rows had ten and six furnaces working. Only ten drill positions remained unbuilt. Between 1h57 and 2h04 the factory made 6,469 iron plates, an average of 924 per minute across the base. At 2h04 the run had accepted all 5,638 submitted sites, confirmed 4,158 through orders and surveys, and gained 4,187 standing structures. Of 228 builders, 160 were idle. Of 1,478 ghosts, 1,103 lay outside construction range. The starter press held 50 gears. Its next red circuits and steel were waiting for port number three, and both other port presses were still ghosts.

### Which port the bots built

In `kw_pitworks124` the second new port was made by 1h42. Seven ports stood at that instant. At 1h43 the eighth was up. The survey showed it at (−81,47), the steel bin, with (77,58) still a ghost. The west order had been released while the new port was in transit.

**Early starter port orders** in the atlas shows `kw_portpair118`. Both extra sets of circuits reached the original press. At 1h57m55s it had 90 circuits, 110 gears, 22 steel and 68 steel on order. The furnace assembler had another 62 steel on order. At 1h58 the factory had made two new ports, the same count as the western run. Net construction was 3,850 compared with 3,932 in that run. All 4,794 sites were accepted and 3,677 confirmed. Power met demand and the run recorded no losses. All 96 sites in the eastern inserter wing were still ghosts.

Give the western storage port an order when eight ports **stand**. That leaves the arm wing as the only new port in the first construction district. Hold 72 plates of furnace upgrades for port three or 124m, then another 48 for port four or 128m. These [steel checks](kw_steelexport.py) exercise the production and time thresholds on both plans.

The delivery test `kw_eastport105` ran from 1h30 to 1h45 with the previous research queue. At 1h42 the second new port was ready and seven stood. The eastern district went out at 1h43, then the storage port order at 1h43m35s. At 1h44m55s the port at (77,58) was standing and working, the pit at (−106,47) had power and (−81,47) was a ghost. This verifies the eastern connection before the wing goes up. Run `python -B kw_window.py kw_portpair118 kw_eastport105 --supply --end 105` to compare the port sites and installed wing pieces. The new 124m and 128m limits still need a field observation.

The 1h58 trial waited until 1h51m10s to place the wing. Its red-only technology sat behind advanced material processing, which stayed at 69% through 1h42. The current plan spends ten red packs on gun turrets and 30 on fast inserters before asking for green packs. Radar now refills the second queue slot and land mines the third, preserving the later research order. The seven-slot queue check passes for both plans. The earlier run consumed 49 red packs by 1h32. The new research order has yet to run in the field. The first wing order is scheduled for 96m as soon as the technology is ready.

### Full order with the later western visit

`kw_westcrew136` sent the spider west after the perimeter survey. It left the western pit with its five drills and 50 belts still aboard. At 2h15 all seven district orders had gone out. At 2h16 there were 23,129 distinct submissions, 23,128 accepted and 4,093 confirmed by a survey or completion event. The net gain was 4,477 buildings with 179 builders and 11 standing ports. Of 18,810 ghosts, 12,991 were beyond construction range. The grid met demand at every interval. The run recorded no combat losses. Research reached 59% of explosives. Military, purple, yellow and space science, uranium mining and flight still had zero output.

A small worm at (456.52,−104.15) blocked the northern iron tunnel at (455,−105). The [revised crossing](kw_highiron.py) uses two southbound tunnels from y = −107 to −102. Run `python -B kw_highiron.py --lab` to reproduce the old obstruction and check all 49 belt sites with both the worm and the spawner in place. Both rows of copper still pass west. The new route adds two surface belts to the heavy district.

### Full deployment at 2h30

Select **Quarry, west bank and bus** in the [atlas](Kilnway-atlas.html) for `kw_mainworks150`, the run of `d100860`. It starts at 1h30, orders all seven district groups and runs to 2h30. The 13th port was standing at 2h10m30s. The full order went out at 2h15. All 2,973 sites in the advanced production stamp and 821 in the flight stamp were accepted. The two twelve-machine science lines remained ghosts.

| Field reading | Result |
| --- | ---: |
| Distinct new sites ordered | 23,102 |
| Accepted | 23,099 |
| Confirmed built by a survey or completion event | 5,972 |
| Net gain in standing buildings across the map | 6,038 |
| Outstanding ghosts | 17,111 |
| Outside construction range | 11,811 |
| Construction robots / logistics robots | 185 / 50 |
| Standing ports | 13 |

The counts use each stamp's actual orders. The [site check](kw_acceptance.py) matches rotated furnaces to their accepted positions within the same paste. This removes 88 duplicate position labels. Net growth includes construction and removal outside the set of new sites. Electricity demand was met at every interval. The run recorded no combat losses. Research reached explosives, still in progress. No military science, land mines, uranium ore or advanced science packs came off the lines.

| Survey | Western pit | Ore and coal junction | Iron bank | Inserter wing | Eastern ore line |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1h49m55s | 94 | 90 | 185 | 0 | 195 |
| 1h57m55s | 124 | 101 | 189 | 40 | 202 |
| 2h11m50s | 147 | 108 | 191 | 65 | 335 |
| 2h19m50s | 149 | 108 | 191 | 71 | 339 |
| 2h29m50s | 152 | 108 | 191 | 73 | 346 |
| Planned | 157 | 110 | 228 | 96 | 349 |

The last eastern survey found 280 belts, 56 poles, both splitters, all three relays and five operating drills. The remaining three jobs were drills. The western bank had all 32 furnaces but lacked 37 inserters. Neither new belts nor power could move plates through that gap. The original AM2 input never returned after being removed to install a cap. The long run made 4,652 belts, 154 stone furnaces, 1,092 red circuits and zero AM2s.

The spitter spawner at (461.5,−99.5) blocked three underground belts. The revised [copper lanes](kw_basin.py) pass two tiles north of their old route. The checker follows all 60 drills to their outlets, avoids the nest footprint and checks 50 attack positions within range of the relay at (464,−84). A single wave precedes the casting attack. The new route and combat order have passed layout and plan checks. The 2h30 record shows the earlier crossing. The only other rejection was a pipe shop upgrade before the inserter stood. The upgrade now waits for the shop and a spare fast arm.

### Revised construction supply from 1h30

Select **Original AM2 feeder and early arms** for `kw_shift120`. The [continuous plan](kilnway-open.plan) recovers seven inserters from (7,−1) during spider loading. Both the circuit input and engine pickup were installed at 1h30m28s. The light-oil tank came from the cable bench. The original AM2 assembler kept its feeder. The western booster was standing at 1h44m03s and the bus workshop port at 1h48m53s. That workshop came online for construction 6m52s earlier than in the 2h30 run.

| First 30 minutes after robotics | Full deployment at 2h | Revised starter at 2h |
| --- | ---: | ---: |
| Net buildings added | 3,471 | 2,972 |
| Construction robots | 161 | 160 |
| Ports built since 1h30 | 5 | 5 |
| Standard inserters made | 267 | 556 |
| AM2s made | 0 | 23 |
| Drills made | 50 | 24 |
| Belts made | 2,380 | 1,510 |
| Steel plates made | 624 | 645 |
| Green science made | 50 | 70 |

All 4,813 orders for distinct new sites in the revised run were accepted. FK confirmed 2,808 of these by 2h. The revised starter keeps the AM2 feeder and more than doubles arm production. It also makes 870 fewer belts and 26 fewer drills. At 1h57m55s its western iron bank had 203 of 228 buildings, up from 189 at the same time. The western pit had 95 of 157, down from 124. The starter and western iron supply lines still have gaps. Four missing belts still interrupted the starter arm feed. The belt mill lacked three belts and one arm. The western pit lacked 47 belts and 15 drills. Open **West iron** and **First builds** at this survey to see those positions.

The [plan](kilnway-open.plan) carries the revised starter forward. The two histories share the 1h30 starting state. Each records a different opening. The revised run ends at 2h. The full deployment records what the preceding opening reached at 2h30.

```
python -B kw_window.py kw_mainworks150 kw_shift120 --start 90 --end 120 --fronts
python -B kw_acceptance.py --as-issued kw_mainworks150 kw_shift120
python -B kw_outrider.py kw_mainworks150 kw_shift120
```

### Mobile construction reaches eastern iron before the fixed relays

Run `python -B kw_outrider.py kw_shuttle113` from this directory with FK on the Python path. In the [atlas](Kilnway-atlas.html), choose **Ore shuttle** and **Construction range**. The numbered sites are the return route from the mine. Choose **Mobile mine and reload** in the view menu to compare it to construction. The field surveys and the lab fixture measure different things.

The spider started with ten coal, no robots and vehicle logistics locked. In the two-minute [spur test](kw_spider_trial.plan), the home network loaded 12 robots, 40 belts and four drills using ordinary inventory orders. All 40 belts left the trunk. All 31 positions in the inspected part of the spur stood. The exact surveyed area matters because the spur continues west beyond it.

The opening now separates northern copper from eastern iron. This removes three unexplored chunks from the first paste's bounding box. The [priority order](kw_firstshift.py) sets aside the first two long arms and the copper crossing for construction supply. During the main run eight of the 16 requested builders boarded by 92m40s. The first cargo held 87 belts, 38 poles, one splitter and five drills. At the first return, network robots reclaimed 28 fuel cells, six heat pipes, a pump and a storage chest picked up during teardown. At 103m03s the spider left again with 31 belts, 54 poles and the remaining drill. The belt order had asked for 225.

| Survey in `kw_shuttle113` | Confirmed ore line | Drills | Belts | Poles | Splitters | Eastern relays |
|---|---:|---:|---:|---:|---:|---:|
| 1h36m40s | 91 / 349 | 4 | 57 | 29 | 1 | 0 |
| 1h50m29s | 177 / 349 | 5 | 118 | 53 | 1 | 0 |

At 1h50m29s the output belt held 58 iron ore. All five drills were waiting for belt space. These counts combine the spider and any work in range of permanent robots. The mine needs a continuous belt to the mill. The next load asks for 170 belts, one splitter and three drills to cover the measured gaps. The new repeat order checks for 120 stocked belts, 80 outstanding belt sites and fewer than 13 ports at 15-minute intervals after docking. That repeat was added after the measurement. The [route check](kw_outrider.py) puts every mine, ore belt, splitter and trunk power pole within 18 tiles per axis of a stop. The three future ports and their five spur poles are separate.

At 1h53 the field record showed 4,659 accepted sites, 2,317 confirmed sites and 2,408 net additions. No paste or wire errors occurred. The 20-piece port workshop stood. The western pit survey at 1h51m50s showed nine of 20 drills, all waiting for output space. The standard inserter at (3,0) was working and the AM2 count reached 15.

| Production since 1h30 through 1h53 | `kw_mainline128` | `kw_workshop140` | `kw_shuttle113` |
|---|---:|---:|---:|
| Drills | 25 | 12 | 35 |
| Roboports | 2 | 2 | 3 |
| AM2s | 31 | 31 | 15 |
| Iron plates | 11,871 | 11,359 | 8,512 |
| Belts | 2,222 | 2,280 | 1,286 |
| Net buildings | 3,459 | 3,039 | 2,408 |

The mobile run gained mining reach and lost early iron and construction throughput. Finish the western ore and fuel connections in parallel with the shuttle. At 1h51m50s the starter belt press at (17,65) held gears but lacked plates. The [integrated arm test](KILNWAY-LAB.md) measures what the connected iron and copper feeds deliver.

The earlier `kw_workshop140` preview of the plate feeds reached 2h20 with 5,497 net buildings, 203 construction robots, six new ports, 53 drills and 1,414 steel. It made 155 green, 94 military and 156 blue packs. Of 7,602 accepted positions it had confirmed 5,295. At 2h04 two missing underground ends at (−48,23) and (−43,23) still blocked the copper route. Both stood by 1h39m45s in the mobile run.

### The bus workshop comes within reach at 2h08

Select **Bus workshop and eastern iron first** in the [atlas](Kilnway-atlas.html). The `kw_mainline128` field replay started at 1h30. At 2h07m50s the (127,88) port was working. The survey counted **262 of 298 workshop positions**, **88 of 94 metal lane connections**, and **90 of 96 inserter wing positions**. This measures construction. Only the cable assembler stood in the 12-machine workshop. Three of the six arm machines were missing. No plates were on the surveyed bus section. The gaps there were three splitters and three underground ends. The progress table removes inherited sites and matches exact entity types. That gives 348 of 390 new sites across the bus, shop and port.

The comparison uses the same elapsed time. Both replays use the 94-link metal extension in the utilities order. In `kw_ironflight141`, the main orders were from `3340c9b`, with the updated utilities and bulk stamps loaded during play. Its engine split still had 16 pieces. In `kw_mainline128` the upgraded split had 30 pieces and the 45-piece pipe supply was ordered.

| Since 1h30, through 2h08 | Engine lift and science circuits | Bus workshop and eastern iron first |
|---|---:|---:|
| Net buildings added | 4,225 | 5,161 |
| Construction robots | 225 | 180 |
| First port seen in minute samples | 1h55 | 1h39 |
| Ports manufactured | 3 | 4 |
| Iron / steel | 21,325 / 946 | 22,270 / 1,214 |
| Belts / undergrounds | 3,066 / 48 | 4,078 / 54 |
| Ordinary / long inserters | 1,082 / 96 | 1,126 / 61 |
| Drills / AM2s | 42 / 50 | 30 / 45 |
| Red circuits | 724 | 280 |
| Green / military / blue packs | 262 / 28 / 40 | 315 / 0 / 38 |

At 2h08 the new run had accepted all 7,566 submitted sites and confirmed 4,976 of them. Of 2,576 ghosts, 1,251 lay outside reach. There were no paste or wire findings and no enemy losses. The power network met 86% of demand in the weakest minute sample and 100% at the cutoff. Two steel withdrawals found a ghost at (−24,59).

The longer comparison reached 2h21 with 292 construction robots, six new ports and 5,781 net additions. Of 23,076 issued and accepted sites, 5,472 had been confirmed. 16,686 of the 17,542 ghosts were out of reach. Three distant ports had taken slots while (127,88) was absent at 2h19m50s. Both 12-machine science lines remained ghosts. One ammunition delivery preceded the northern gun. The current orders put that refill after its gun is ordered.

**Resource shortages.** At 2h07m50s the drill machine held 47 gears, 19 circuits and six plates. The port press had 90 steel, 90 gears and 28 red circuits. All four red circuit suppliers were waiting for iron. The piercing magazine machine held 16 steel and four magazines while waiting for 50 copper plates. At least 12 western furnaces each held 100 copper plates. Land mine research was queued at 0%. Five underground ends on the engine pipe branch and three long arms on the engine split were missing.

**Edits after the field run.** Removed the two timed steel withdrawals. Restored the independent western fuel reserve to 45 coal/min for 43.2 coal/min at full load. The two starter reserves can order another 52.4 coal/min combined. Added an iron branch for the drill and AM1 splitter, a filtered copper outlet and a direct pickup from the upper copper row. The two new branches and revised coal orders still need a field replay together.

| Factorio test with supplied inputs | Result |
|---|---|
| [Engine pipes](kw_enginepipe.py) in six minutes | 300 pipes and 300 gears collected together. 312 plates continued north. |
| [Drill priority](kw_pitlift.py) in three minutes | 151 plates reached the machine line with only the long arm, 149 with only the tunnel. Both trials delivered 155 to the belt side. |
| [Copper outlet](kw_copperbin.py) | All 40 test iron plates continued through. With copper supplied for six minutes the network bin stopped at 200 and 312 went downstream. |

Run each test with `python -B <script> --lab` from the Ember folder. For the next field view, inspect the plate feeds at (28,32) and (16,−27), compare drill and chip output, and follow the actual ports east through the ore field.

### Independent western ore lines at 2h04

Select **Independent ore lines and steel exports** and **Mixed inserter workshop** in the [atlas](Kilnway-atlas.html). Both replays started at 1h30. These are production totals for the following 34 minutes, except for the building and robot counts. The [acceptance report](kw_acceptance.py) with `--as-issued` compares each run with the orders issued in that run. The atlas compares both with the current plan's distinct surface sites.

| At 2h04 | Mixed workshop · `f2a7b4d` | Independent ore lines · `9eaa0c1` |
|---|---:|---:|
| Accepted sites | 5,434 | 5,637 |
| Confirmed built from those orders | 4,055 | 4,316 |
| Net buildings added | 4,207 | 4,497 |
| Construction robots deployed | 147 | 173 |
| Iron / copper plates | 19,188 / 6,820 | 21,183 / 8,825 |
| Steel / new roboports | 643 / 2 | 819 / 3 |
| Storage chests / splitters | 0 / 2 | 22 / 25 |
| Basic / long / fast inserters | 621 / 76 / 0 | 856 / 81 / 22 |
| AM2s / belts | 32 / 3,424 | 50 / 3,480 |
| Red circuits / robot frames | 431 / 44 | 517 / 70 |
| Engines / chemical packs | 132 / 102 | 89 / 40 |
| Logistic / military packs | 165 / 6 | 126 / 22 |

**What came online.** Three unbuilt splitters had left all 20 drills and both western furnace banks idle in the first replay. Each group of ten drills now feeds 16 iron furnaces directly. With ore and coal supplied, the [mill test](kw_westmill_test.py) sustained 600 plates per minute for nine minutes after warm-up. The field replay at 2h03m50s showed all 20 drills, 32 iron furnaces and 12 steel furnaces installed. Ten drills, 16 iron furnaces and eight steel furnaces were working. The missing pit belt at (−142,84) held up the second row. The new steel outlet at (−49,63) was in place.

**What the three ports reached.** All three were operating at (−106,47), (77,58) and (−81,47). The inserter wing rose from 82 to 89 of 96 sites. It needed a gear assembler, four belts and two underground ends. The belted port shop had all 20 sites, 90 gears, 90 red circuits and 42 of the 45 steel for another port. Of 1,306 remaining ghosts, 672 were outside construction range. The first districts were close to complete while the remainder of the bus still needed coverage.

**Recovering science and materials.** Explosives research reached 49.8%, down from 85.1%. The new engine split was built, but 35 steel plates sat behind missing belts at (−42,22) and (−39,19). The north copper row held 500 plates in five furnaces and 186 on belts with gaps at (−50,−28), (−62,2) and (−59,2). One copper upgrade targeted a furnace before construction. All paste and wire orders passed.

**Changes after this comparison.** Order the engine steel lift as soon as the paired bank is ordered, about 12 minutes earlier in this opening. Require both copper furnaces to stand before upgrading. Supply long inserters in batches against outstanding demand. A [two-assembler circuit cell](kw_scienceboards.py) takes plates after the military and ammunition pickups. In its supplied lab test it delivered 77 circuits in two minutes and filled the 120-circuit buffer by minute four. Measure the effect on chemical packs, the fourth port and the wing in the next replay.

### Western works in production at 2h30

Select **Coal reserve and military supply** in the [atlas](Kilnway-atlas.html). The continuous `kw_milldrive150` replay of `70bd910` began at 1h30. FK accepted all 22,850 distinct sites submitted. It confirmed 6,592 of those built. The base gained 6,759 buildings overall. The two counts cover different sets of placements and removals. Of 16,244 remaining ghosts, 15,879 lay outside construction range. Six ammo refills targeted turrets before their ghosts existed. All paste and wire orders passed.

The atlas matches historical records to the editable plan by position and prototype. The 30,142 sites in revision `f2a7b4d` included the replacement iron feed and the three cheaper machines in the wing. Use `kw_acceptance.py --as-issued` to measure an older plan against its own orders.

| Group | Evidence from the replay |
|---|---|
| West iron | All 488 placements stood. At 2h29m50s, 20 of 20 drills and 30 of 32 iron furnaces were working. |
| Construction steel | All 265 placements stood. All 12 west steel furnaces were working at both 2h19m50s and 2h29m50s. |
| Northern copper | All nine additional furnaces were working at 2h19m50s. |
| Inserter wing | 93 of 96 placements stood. The gear, cable and ordinary inserter AM2s were missing. The three installed assemblers lacked inputs. |
| Reach and robots | 12 ports, 188 builders and 50 haulers. The extra port at (88,97) was working. The bus port at (127,88) was a ghost, leaving the shop transfer at (136,90) disabled. |
| Expansion | Land mines unlocked by 2h13. The factory produced 64 explosives and 64 mines. All 64 mines remained in stock. No kills or losses were recorded. |
| Science and flight | 110 military packs and 42 chemical packs made. Logistic robotics reached 30.4%. Both 12-machine science rows were ghosts. Uranium processing, space science and the ship still need construction. |

From 1h30 through 2h30 the factory made 6,294 belts, 1,749 inserters, 106 drills, 55 AM2s, 2,391 steel, 1,068 red circuits and six ports. At equal times the opening gained red circuits and military research but lost construction speed.

| At 2h20 | Earlier `kw_beyond140` | `kw_milldrive150` |
|---|---:|---:|
| Net buildings added | 6,585 | 5,822 |
| Builders deployed | 262 | 175 |
| New ports | 7 | 6 |
| AM2s made | 142 | 46 |
| Red circuits made | 469 | 936 |
| Military packs made | 42 | 110 |
| Chemical packs made | 44 | 42 |

### Earlier pickup and simpler construction orders

The 22-minute `kw_prioritybridge112` replay of `2b4467c` used the same 1h30 start. The red pickup finished at 1h34m10s, up from 1h43m45s. All 3,326 submitted sites were accepted, 2,619 were confirmed and no actions were rejected. Against `kw_milldrive150` at 1h52, new ports rose from one to two, belts from 2,218 to 2,348 and chemical packs from 38 to 48. Builders fell from 152 to 131, inserters from 495 to 362 and AM2s from 29 to 17. Prioritize feeds that keep these machines working.

The first order covers the pit, steel and inserter workshop. Construction supplies can follow on quarry completion, two new ports or 1h52. The bus port precedes the extra workshop port. A shared anchor at (−156,7) brings western construction and the mine loop into one network. The supplied [perimeter test](KILNWAY-PERIMETER.md) covered all 3,887 mines on four rows and restored the mine lost to a western attack.

The following changes first ran together in `kw_mixedworks124`.

* At 2h19m50s the western port press held 90 steel and 220 red circuits with no gears. The [second iron feed](kw_portbend.py) supplies its gear maker from the starter furnace at (−59,60). FK checks the return and the ore path after the turn.
* The 51 idle storage chests at 2h30 cost 408 steel. Stop both inputs at six available boxes and supply blanks against outstanding demand. The difference of 45 chests represents 360 steel, enough for the steel portion of eight ports. This measures the opportunity before in-flight crafts and deliveries.
* Use AM1s for the three missing presses and upgrade from surplus. In `python -B kw_armwing.py --early` the mixed wing used the first eastern port and one shared chest. With iron and copper supplied it stocked 120 ordinary, 60 long-handed and 120 fast inserters in 21 minutes. The iron belt still reached the extension.
* Bundle the four guards’ ammo with their own placement orders. This removes the six early delivery attempts while keeping total magazines unchanged.

### Direct inserter supply at 1h58

The earlier plan was `a6140e2`. Select **Direct inserter supply** in the [atlas](Kilnway-atlas.html). The 28-minute replay from 1h30 is `kw_directarms118`. The map covers **30,049 distinct new Nauvis sites**. Of those, 5,307 were submitted, all were accepted and 3,752 were confirmed built. There were no paste or wire findings.

| From 1h30 to 1h58 | Shared steel and fuel | Three coal bins | Direct inserter supply |
|---|---:|---:|---:|
| Net additional buildings | 3,598 | 3,628 | 3,900 |
| Inserters produced | 616 | 400 | 714 |
| Drills | 44 | 34 | 47 |
| AM2s | 25 | 22 | 39 |
| Red circuits | 410 | 466 | 495 |
| Blue science | 40 | 72 | 56 |
| Steel | 742 | 554 | 645 |
| Roboports | 6 | 4 | 4 |
| Construction robots deployed at 1h58 | 174 | 133 | 145 |

At 1h39m45s the second arm maker held two circuits and four finished arms while its shared output chest was still a ghost. A long arm at (−9,43) now connects the machines directly. The coal drill wire waited for the eastern bridge, succeeded at 1h44m45s and powered the previously stranded drill. The first two military science packs were made by 1h58.

**Supply check at 1h57m55s.** The western bridge had all 103 pieces, the iron bank had 222 of 228 and the inserter wing had 74 of 96. All 13 installed western drills were working. All 32 western iron furnaces were present and 23 were working. Six of nine new copper furnaces were working. All ten installed roboports were working, including (77,58).

**Fuel and steel.** All three hopper chests and pickup arms were installed. Only the row hopper had coal left. The western steel line had 12 furnaces installed, one working and 11 waiting for fuel. The port press at (−16,53) held 90 gears, 90 red circuits and only 40 of the 45 steel plates required. At (54,51) the storage chest for coal was still a ghost. At (−23,53) three finished steel chests filled the output. Clear the steel-chest route into the storage chest assembler and use the pit’s output for the western hopper. The supplier report shows the coal in each bin and working machines at each survey.

### What the large order delivered by 2h20

The [atlas](Kilnway-atlas.html) opens a **Build progress** table for every recorded run. Select **Shared steel and fuel** at 2h20 to see the farthest complete field survey in this comparison. Use **View on map** to check the individual sites.

In `kw_beyond140` the west pit was ordered at 1h34m15s, the iron and steel rows at 1h35 and the arm wing at 1h41m15s. The five district orders followed at 1h42m25s, 1h46m55s, 2h01, 2h01 and 2h15. The pit completed at 2h00m05s. Western steel completed at 2h04. All 96 sites in the inserter wing stood by 2h08m40s. At 2h11m50s **all 20 western drills, 32 iron furnaces and 12 steel furnaces were working**. At 2h19m50s all 13 installed ports and ten steam engines were working.

| At 2h20 in `kw_beyond140` | Measured result |
|---|---:|
| New sites submitted and accepted | 22,702 |
| New sites confirmed built at least once | 6,313 |
| Net additional buildings, including other build operations | 6,585 |
| Builders deployed | 262 |
| Iron plates produced since 1h30 | 48,006 |
| Steel plates | 2,347 |
| Inserters | 1,768 |
| AM2s | 142 |
| Red circuits | 469 |
| Blue science | 44 |
| Remaining ghosts | 16,360 |
| Orders outside construction range | 14,732 |

No pastes or wires were rejected in that run. The accepted count follows the stamp files used for that replay. The progress table matches those records to positions and prototypes in the latest plan. Changed buildings can drop out of the comparison. Blue science ran out and logistic robotics stopped at 31.2%. The 24 advanced science assemblers were ghosts. The field had lost five drills, three belts and one pole. One western pit drill had a replacement ghost. The new three-row screen protects the three exposed sides of that pit once mine supply is available.

### Why the opening changed

**Construction priority** (`kw_priority132`, `393af3d`) made 503 red circuits, 46 AM2s and 678 poles by 2h04. A fifth plain chest request competed with an opening supply of four. The row hopper won the chest and the western hopper waited. At 1h57m55s all 32 western iron furnaces reported no fuel. The coal drill wire was also sent before the bridge pole existed. The plan now waits for the bridge order before connecting the drills.

**Three coal bins** (`kw_forge124`, `3310057`) made eight chests by 1h31. All three hoppers were present at 1h44m55s. At 1h49m55s two were still waiting for pickup arms. The green circuit press had boards, but the shared storage chest was missing between it and the inserter assembler. The four standard arms for military science were installed, and a missing copper supply kept the piercing magazine machine idle.

### Earlier comparisons at 2h04

Use **Compare openings** in the [atlas](Kilnway-atlas.html). The first table compares the same 34 minutes after `steady50_ninety`. Totals for production start at zero. Builders include the 104 already deployed at 1h30.

| At 2h04 | District release | Shared steel and fuel |
|---|---:|---:|
| Construction robots | 159 | 208 |
| Electric drills made | 25 | 72 |
| Standard inserters made | 566 | 876 |
| Underground pieces made | 62 | 120 |
| Yellow belt pieces made | 3,930 | 3,800 |
| AM2s made | 34 | 33 |
| Steel plates made | 1,280 | 1,063 |
| Advanced circuits made | 442 | 424 |
| Roboports made | 5 | 7 |
| Green science packs made | 71 | 181 |
| Military packs made | 0 | 18 |
| Net buildings added | 4,503 | 4,363 |
| Ghosts beyond construction range | 1,382 | 2,347 |

The last five minutes show what is feeding the next wave. During 1h59 to 2h04, **Shared steel and fuel** made 6,497 iron plates, 1,498 copper plates, 718 green circuits, 22 drills and 26 construction robots. **District release** made 2,934, 346, 119, zero and eight respectively. Only 14 red circuits came off the newer line in that interval. Inspect supply at the northern circuit makers and the red circuit pickups for the next port batch.

**Shared steel at 2h04** is `kw_bank124`, revision `7f85fc8`. The first district went out at 1h42m25s, the ore districts at 1h46m55s and both the main shop and industrial orders at 2h01. At 2h03m50s all 20 western drills, 31 of 32 iron furnaces and nine of 12 western steel furnaces were working. The belt junction was complete. The western steel bin had coverage and held both steel and undergrounds. The second hopper had 56 coal, with another piece in the arm. The main power grid met demand throughout the measured intervals.

The run accepted 7,146 of 7,146 distinct new sites. Surveys and completed stamps confirmed 4,153. The 96-piece inserter wing had 86 pieces standing, including just two of six AM2s. The four power poles in its separate span were still ghosts. The starter steel bank had four furnaces waiting for fuel. Explosives research reached 88%. The open orders included 391 small poles and 60 AM2s.

**District release** is `kw_district136`. Letting the full order go at 2h15 raised the total accepted to 22,467 by 2h16. The last confirmed count was 4,690. Of 17,679 outstanding ghosts, 15,009 were beyond reach. Oil, both advanced science lines and flight orders reached the queue. No survey in this trial confirmed construction of those four groups. The extra ports are most useful when they connect working suppliers first.

The [acceptance report](kw_acceptance.py) counts each distinct new position and prototype with `--as-issued`. Short tests use the same plan with an earlier observation time. FK reports incomplete future orders at those endpoints. The two earlier runs in the table completed their 2h04 observations with no rejected actions. The earlier `kw_lift118` trial had seven refused magazine deliveries. It supplied the comparison for the cable and steel routes.

### Testing an earlier inserter wing

That opening used six AM2s. The two trials with early AM1s remain in Git. Their other changes included steel pickup position, circuit dispatch and release timing, so this comparison measures whole openings.

**Early inserter wing** (`09fe4a6`) put the auxiliary iron and circuit feeds into the first few minutes. At 1h45 the network had 122 unused inserters and the factory had made only 11 drills. At 1h50 the result was 725 inserters, 17 drills, two ports and 188 green science packs.

**Mine and wing** (`cff880d`) kept the mining start. Either 20 newly manufactured drills or 30 AM1s released the six AM1 presses after the pit and shop orders. The full wing could then upgrade when six AM2s were available. The second steel pickup at (−40,44) reached two more furnaces. At 1h50 this version had made 455 inserters, 29 drills, four ports and 67 green science packs. Both splitters in the western junction were still ghosts at 1h49m55s. At 1h51m50s the junction was complete and 22 western iron furnaces were working.

At 2h04 **Mine and wing** had 201 builders, 45 drills made, 14 AM2s, 877 inserters, 72 undergrounds and six new ports. Its 203 green science packs brought logistic robotics to 4%. The last field survey showed 12 western drills working, 23 active iron furnaces and 11 active steel furnaces. Four arm-wing machines stood without power. The lowest grid reading was 94.2% at 1h52. **Shared steel and fuel** kept the larger mining force, made 19 more AM2s and produced seven new ports. It supplies the next expansion.

### Working western iron and steel at 1h52

[Open the field atlas](Kilnway-atlas.html) and choose **Western coal feed**. The `kw_hotwest112` play began at `steady50_ninety`. The western mine received its order at 1h34m15s, both furnace rows at 1h35, the coal hopper at 1h40 and the arm wing at 1h40m30s. The western port released the first district at 1h42m40s. Coal deliveries started at 1h43m20s. The bus ore and main workshop orders followed at 1h49.

| At 1h51m50s | Parts standing | What was running |
|---|---:|---|
| Western pit | 102/114 | All eight installed drills working. Twelve still to place. |
| Coal and ore junctions | 103/103 | Both materials present. |
| Western iron | 223/228 | 16 working, 11 waiting on ore, five on fuel. The belts held 80 iron plates. |
| Western steel | 125/127 | Five working, seven waiting on iron. The belts held 29 steel plates. |
| Starter steel bank | 124/127 | All 16 furnaces working. |
| First port workshop | 20/20 | Gear press full. The port assembler had 40 steel and 90 gears. |
| Western port workshop | 64/67 | The gear maker and port assembler were both ghosts. |
| Arm wing | 72/96 | Four assemblers installed. Cable and long-arm assemblers missing. |

At **1h52**, FK had accepted 4,954 out of 4,954 submitted new sites. Surveys and completed stamps confirmed 2,874 of the 29,811 distinct sites in the whole campaign. There were no rejected orders. The factory deployed 147 builders and made 488 standard inserters, 43 long arms, 25 drills, 29 AM2s, 2,506 belts, 641 steel, 409 red circuits, three roboports and 56 chemical packs since 1h30. Ten lab belt surveys found no misplaced construction items. Military science pack research reached 70%. Later sciences, nuclear processing and orbital construction still have no field confirmation in this run.

The [supply report](kw_window.py) separates cumulative output from installed hardware. In particular, 25 drills made across the factory gave the western pit eight of its twenty. Finish the pit and the cable feed to convert more of those installed machines into production. At the cutoff, the fourth district needed two more roboports or the 2h06 deadline. Its belt threshold was already met.

### Construction supply first

The first recovered port serves red circuits. The second moves from (−33,34) to (−56,41). The first new port at (−106,47) covers the west pit. The [first eastern port](kw_shopreach.py) at (77,58) reaches the starter at (33,41) and covers all arm shop logistics. The bus port at (127,88) goes with the next ore order. It links the mine through (148,40). The workshop port at (88,97) follows with the main workshop. The [orders](kilnway-open.plan) let the western mine and paired mill start while the red pickup is being installed. Both western machine shop power feeds go in at 95m.

### Keeping the starting mall in service

The [gear-first opening](kilnway-open.plan) leaves the original pickups on (20,34) and (28,34). They cap stocks at eight inserters and seven drills. The first 20 gears cover the missing inserter intake at (20,30). The 60-board order is split between the arms, drills and AM1s. The first [western circuit press](kw_boardsurge.py) goes down after the two local arm lines have their orders. [Copper](kw_coppergreen.py) passes both cable pickups before the return to red circuits. The [two southern smelters](kw_presslift.py) keep their original belt through the copper crossing.

| New production at 1h45 | Builders deployed | Inserters | Drills | AM2s | Belts | Steel | Red circuits | Ports |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Arm collection | 135 | 403 | 21 | 12 | 1,526 | 175 | 136 | 1 |
| Robot circuits first | 143 | 76 | 3 | 7 | 1,262 | 281 | 254 | 0 |
| Preserved outputs, missing gear intake | 169 | 6 | 2 | 12 | 1,282 | 281 | 129 | 0 |
| Gears first | 139 | 415 | 23 | 24 | 1,602 | 332 | 230 | 2 |
| Western ore junctions | 149 | 469 | 14 | 20 | 1,706 | 365 | 166 | 1 |
| Western drill batch | 143 | 436 | 25 | 25 | 1,632 | 317 | 222 | 2 |
| Western coal feed | 143 | 432 | 25 | 26 | 1,598 | 327 | 224 | 2 |

**What the robots built.** In `kw_gearstart115`, all eight critical transfers were installed by 1h35m55s. The first press supplied both priority ports by 1h45. The western port was charging and the eastern port was powered at 1h44m55s. The [bus ore order](kw_headwater.py) went down at **1h48m45s**. At 1h49m55s the western iron row stood at 226/228, steel at 124/127, ore field at 97/114, arm wing at 78/96 and first port workshop at 20/20. The ore field had four drills. The six wing assembler bodies were still ghosts.

At 1h55 the play had made 495 inserters, 41 long arms, 28 AM2s, 2,890 belts, 641 steel, 437 red circuits and four roboports. It deployed 157 builders. Of 29,809 distinct new sites, 4,955 matched orders and all were accepted. Completed stamps and field reads confirmed 3,125. No action failures were recorded. The first military packs, advanced packs, uranium and launch chain were still outstanding.

**What held the western mine.** At 1h51m50s two splitters sat in the full output of (22,53). The arm at (24,53) had no chest at (25,53). The mine and mixing junctions at (−140,77), (−116,60) and (−113,53) were all ghosts. The operating plan now collects finished splitters with robots.

**Western ore trial.** In `kw_westflow112`, the three splitters were all working by 1h49m55s, while the output chest was still a ghost. At 1h51m50s both priority ports worked, all 228 western iron placements stood, 126/127 western steel positions stood and the mixing line had all 103. Both the port workshop and paired steel bank were complete. The western field had 87/114 parts and zero of twenty drills. Its drill maker carried 88 iron plates, 50 gears and only two boards. Both rows were idle. By 1h52 FK had accepted 4,953 matching sites and confirmed 3,000. No rejected actions.

The [comparison](Kilnway-atlas.html) tracks nine openings by game minute. In the western ore trial the earlier gear feed kept the two presses stocked, while red circuits and drills trailed the gear-first build. The current plan keeps robot collection of splitters and returns the gear feed to 1h34m35s. A batch of 48 circuits goes to drill production at 1h35m30s, enough for 16 drills. Two smaller requester buffers leave more circuits for the build. The first district can go out immediately after western coverage or the second port, with the deadline at 1h48 to protect the pit if the first port ships late.

**Drill batch.** In `kw_pitbatch112`, the first district released at 1h43, the two ore feeds at 1h49. At 1h44m55s the pit had eight drills. The 1h51m50s read showed nine drills, all 103 mixing parts and 582 ore on the pit belts. The main ore belt was full. The steel bank feeding the starter had 15 working furnaces. In the western iron row all 32 furnaces lacked fuel. The pickup at (−62,56) had no coal because its source at (−61,56) held only iron ore.

**Independent fuel.** The [coal hopper](kw_westhopper.fk) uses one of the starter's spare iron chests. At (−78,50) it stays in the logistics area of (−56,41). A single arm powered by (−78,49) loads the existing westbound belt at (−78,52). The two furnace rows use 32 × 90 kW × 60 seconds ÷ 4 MJ = **43.2 coal/min**. [Orders](kw_westhopper.plan) send 100 coal every two minutes while at least 350 are available. The four-slot cap holds 200. The original coal pickup remains.

### Prior checks through 1h45

**Short check from 1h30.** The `kw_supplyfirst105b` play reached **1h45**. All 2,656 submitted sites matching the current plan were accepted. FK confirmed 2,013 by stamp completion or a survey. No placement, wiring or other actions were refused. The main grid sampled 100% at the end. Totals below count production since 1h30. The builder column counts deployed robots at the end.

| At 1h45 | Builders | AM2s | Drills | Belts | Inserters | Steel | Roboports |
|---|---:|---:|---:|---:|---:|---:|---:|
| Earlier parallel foundries | 127 | 8 | 13 | 1,408 | 513 | 286 | 2 |
| Western quarry and robot supply | 132 | 8 | 28 | 1,546 | 347 | 280 | 2 |
| Direct workshop supply | 126 | 0 | 21 | 1,342 | 328 | 188 | 1 |
| Fast inserter allocation | 139 | 20 | 21 | 1,392 | 237 | 175 | 1 |

At 1h44m55s the new western port was powered, six of twenty drills were installed, and the paired mill had 86 of 127 parts. Western iron had 144 of 228, western steel 91 of 127 and the first port shop 14 of 20. The eastern wing order went out at 1h38m10s. Its relay was a ghost and all 96 sites still awaited construction. The AM2 loader at (3,0) and the cable transfer at (−10,41) had both arrived. The starter arm press held four finished inserters. Its belt was full, with the final pickup at (−9,43) missing.

**Full deployment check.** The earlier `kw_fullpower140` play released the outer districts at 2h10. Its last complete interval at **2h13** recorded 200 builders, 4,436 new belts, 1,319 inserters, 56 drills, 17 AM2s, 204 electric motors, 158 frames, six roboports and 142 blue packs. The connection timed out at 2h13m45s. Through the last interval, 22,606 current sites had been accepted and 4,524 confirmed. The run had 17,954 open ghosts, including 14,103 jobs outside construction range. All 12 purple and all 12 yellow assemblers appeared as ghosts.

At 2h11m50s all 228 parts of western iron and 126 of 127 parts of western steel stood. Twenty-three iron and six steel furnaces were working. Fifteen drills were installed. Both the first port shop and the eight-pair mill stood complete. The third port shop lacked one storage chest. The eastern arm wing had 89 of 96 parts, missing six AM2s and one chest. Six dry turbines and two dry heat exchangers coincided with 18 underground pipes waiting in the assembler. The last sampled main-grid satisfaction was 100% after a drop to 30% at 2h12.

**Changes after the measurements.** The [last supply order](kw_districts.py) now gives circuits, engines, the second mill and blue science their own 1,855 placements ahead of the other 14,848. The revised release conditions passed FK checks. Thirteen rejected iron pickups from the earlier play belonged to a bank that had yet to be ordered. The new schedule uses the independent bank and shared stock. The [pipe order](kw_waterfirst.py) now delivers 30 pipes and 15 plates to the underground press. Robots can also collect finished inserters directly during the shortage. The next arm collection trial reached 403 new inserters at 1h45.

### Earlier parallel foundries at 1h50

The `kw_openworks110` play began at **steady50_ninety**. It released the port shop at 1h33, west mine at 1h34m40s, both western rows at 1h35 and the inserter wing at 1h37m55s. The last complete survey at 1h49m55s showed 221/228 west iron parts, 125/127 west steel parts, 17/20 port workshop parts and 88/96 inserter wing parts. The western belt, underground, machine and fuel shops and the steel feed to the engines were fully placed. All six inserter wing assemblers were still ghosts. Both (−81,47) and (98,40) had power. The port at (−130,54) was a ghost and the west mine still needed all 20 drills.

| At 1h50 from the same start | Earlier `kw_throughput131` | `kw_openworks110` |
|---|---:|---:|
| New sites accepted | 4,211 | 5,013 |
| New sites confirmed | 2,573 | 2,796 |
| Belts made | 1,510 | 1,922 |
| AM2s made | 5 | 8 |
| Blue packs made | 36 | 60 |
| Steel made | 565 | 443 |
| Drills made | 27 | 13 |
| Ports made | 3 | 2 |
| Lowest sampled power satisfaction | 46% | 100% |

Production counts cover the 20 minutes since 1h30. All 127 builders were busy at 1h50. The game accepted every paste and wire order. Two upgrade attempts reached ghosts. The plan now waits for the furnace at (−24,59) and the loading arms for the drill press before upgrading them. These two corrections passed offline checks after the play.

### Construction supply and ship hardware

That version of the [first order](kw_districts.py) included the bridge port at (127,88) and connected the arm shop through (98,47). Western iron, the inserter wing, the paired steel mill and the western steel row can build together. The [engine feed](kw_researchdrive.py) uses a long arm and 45 ordinary belts to supply ten engine assemblers. The previous route waited on four undergrounds.

The [robot expansion](kw_swarmdrive.py) adds one battery plant, one electric motor assembler and two frame machines. Given the inputs, the line can make 13.5 frames per minute, up from 7.5. The [eastern foundation shop](kw_orbitpush.py) adds four presses and two local cable machines. Seven presses can manufacture the 668 foundations for the starter pack and ship in 21.2 minutes. The four new presses alone need up to 360 steel and 180 copper per minute. These are supplied-machine calculations.

* In `kw_throughput131` all 32 western iron furnaces were working at 2h03m50s. Five of the 12 steel furnaces were working and the two feed arms were both busy. By 2h09m55s the inserter wing had 93 of 96 pieces. At 2h11 the game had accepted 22,462 positions on the current map and confirmed 4,547. This includes orders outside the current construction radius.
* In `kw_speedway132` the upper ore crossing was dismantled before its replacement arrived. At 1h44m55s both undergrounds and four belts in the lower furnace feed were ghosts. The starter made just 826 belts between 1h30 and 1h48. The next revision places the lower mill at the opening, keeps the upper feed until two undergrounds are free, and gives the steam connection its pipes before building the western wall.
* In `kw_firstmill118` all 49 parts of the lower mill were complete at 1h36. Both undergrounds were present at 1h44m55s. By 1h58 the factory had made 3,252 belts, 178 undergrounds and 92 blue packs since 1h30. At the same minute `kw_throughput131` had made 2,220 belts, 72 undergrounds and 44 blue packs. The newer order still lacked 26 inserters on the west iron bank and four at the port workshop. The western machine shop had all 146 pieces and the steel line to the engines had all 47.
* In `kw_drillarm110` the original gear pickup stayed in service. The starter made 20 drills by 1h38 compared with two in `kw_firstmill118`. Three missing long arms in a different workshop held back the western bank, its two belt shops, port workshop and steel row. The operating plan releases those stamps independently. Run `kw_window.py RECORD --fronts` to identify any supply order still waiting for release.
* The [shop delivery](kw_shoploads.py) now has 26 distinct slots across the 12 main mall machines. The new batch waits for the shop placement before requesting anything. Previously 11 orders in `kw_speedway132` reached empty sites at 1h56m45s and 1h59m01s. The game accepted the shop at 2h01.

### Measuring the full order

The `kw_expansion132` replay from **steady50_ninety** submitted both 12-machine science rows. At 2h11m50s all 24 were still ghosts. The first 32 western iron furnaces were already standing by 1h49m55s, with 25 working. At 2h12 the factory had made 3,964 belts, 1,385 inserters, 42 drills, 1,909 steel plates and eight ports since the start. All 252 builders were active. FK reported 17,374 ghosts and 12,267 jobs outside construction range. No combat losses were recorded.

[Campaign accounting](kw_acceptance.py) matches the older run to the current map by tile and prototype. The comparison gives **21,947 accepted sites, 4,571 confirmed built** and 4,859 net additional buildings. A building can be outside a survey, replaced, or absent from the revised map. The net count comes from the game independently of the match. The 5,716 planned defence sites had no accepted orders in that run.

### Construction supply before the main bus

* In `kw_headwater118` the new workshops competed with the replacement pole arm from the first tick. The [current opening](kilnway-open.plan) supplies the pole maker directly and orders the machine shop at 1h35. In `kw_forgefirst118` the western mine went out at 1h34 and the steel works at 1h35.
* In `kw_crossing112` the AM2 requester released AM1s at 1h32m30s. All five military science machines stood by 1h44m55s. The port workshop still lacked two assemblers. The construction district went out at 1h40m45s and both ore districts at 1h41m30s. At 1h51m50s the western bank had 220 of 228 sites installed. The steel row was missing 11 long inserters.
* The [new steel bank](kw_relayworks.py) replaces all 12 long pickups with one filtered coal arm and a two-lane input. FK traces the opposite side loads and checks arm coverage. The [fuel supply](kw_coalspur.fk) now crosses the future westbound iron line on the surface, so early coal can reach the works without waiting for underground belts. Two filtered inserters tap this supply at the west edge.
* The [starter iron pickup](kw_boxstart_plate.fk) puts surplus plate in the recovered passive provider. The [science feed](kw_scholar_check.py) leaves the gear lane intact. One long arm feeds the AM1 and drill branch across the green science belt. The western belt and steel bin uses a red wire to control the underground-belt arm beyond logistics range.

In `kw_fuelmain110` the iron pickup held 46 plates at 1h39m45s. At 1h49m55s all 55 parts of the starter robot circuit feed and all five military science machines stood. Two belts were missing from the coal line. The early ore release had put the western bank, quarry and arm wing in competition for construction parts. The original press had also finished its two orders before the new press was standing.

The next opening, `kw_supplyline110`, assigns four ports to the original assembler in two single charges and one double charge. The quarry press goes in with the quarry and the backup press stays on furnaces until the quarry press is installed, production reaches 125 lifetime furnaces or time reaches 1h46. The ore districts follow the third port, 78 new furnaces and quarry coverage, with a time limit of 1h49.

At 1h49m55s in `kw_supplyline110` the 20 western drills, both western relays, all 32 iron and 12 steel furnaces, both coal pickups and the complete underground-belt workshop were standing. The new port workshop had 19 of 19 sites, including the fast inserter upgrade at (−14,60). The starter equipment shop exported its first chemical plant to the existing chest. The [field report](kw_window.py) now recognises observed upgrades and gives coordinates for the last one to three missing parts of a stamp.

| At 1h50, measured from 1h30 | Full release trial | Early ore trial | Western supply first |
|---|---:|---:|---:|
| Record | `kw_expansion132` | `kw_fuelmain110` | `kw_supplyline110` |
| Stone furnaces produced | 87 | 15 | 85 |
| Steel plates produced | 543 | 318 | 562 |
| Underground belts produced | 72 | 32 | 70 |
| Drills produced | 27 | 26 | 36 |
| AM1s produced | 29 | 20 | 30 |
| Roboports produced | 5 | 2 | 2 |
| Net additional buildings | 2,853 | 2,506 | 2,756 |

At the cutoff 151 builders were busy and 940 jobs were outside construction range. FK accepted 4,214 distinct new sites and confirmed 2,611 built with zero paste or wire findings. Two missing coal belts at (−117,54) and (−117,64) broke the lower fuel line. The pit still had 17 belts and a splitter to install. The western iron row reported 16 furnaces without fuel and 16 without ore. All 12 steel furnaces lacked fuel. The two port assemblers had gears and red circuits but needed four and nine more steel plates respectively. The port at (98,40) and all 96 inserter wing sites remained ghosts. The ore districts opened at the 1h49 deadline.

That replay also found iron plates on the lab conveyor in seven of eight surveys. The end belt at (27,36) now faces north into empty space. The long arm can lift plates while the crossing at (26,36) stays dedicated to science. In the corrected `kw_cleanfeed101` observation, all three lab-belt surveys were clean. At 1h39m45s the corner held five plates and the science tunnel held a green pack. At 1h41 military science pack research was at 95.7%, compared with Military 2 stalled at 20% in the previous version. The 1h50 measurements above precede this correction.

### Earlier western supply observations

| In-game observation | Evidence from the replay |
|---|---|
| 1h33m10s | The recovered port and the red-circuit pickup finished. |
| 1h34m | Both starter replacements were standing. The 20-drill mine and its coal and ore belts were ordered. |
| 1h37m | All 18 pieces of [PortWorks](kw_portworks.fk) were installed. The requester takes red circuits. A short steel tap and local gear press provide the other 90 inputs per port. |
| 1h37m50s | The six-machine belted inserter wing was ordered. |
| 1h38m05s | The western relay at (−81,47) was complete. |
| 1h41m55s | The quarry relay at (−130,54) connected every drill position. |
| 1h42m05s | Both machines, the store and all transfers at the [western copper crossing](kw_westbuffer.fk) were installed. |

**Why the order matters.** In `kw_port106`, the original press switched to the science line while the crucial circuit transfer at (−8,42) was still a ghost. In `kw_works110`, sending the recovered port to the western mill first disabled the red pickup. The starter port maker held 90 gears, 90 steel and only 12 red circuits. In `kw_supplyfirst110`, the pickup stayed in range. All 44 western furnaces were standing by 1h50 but 63 belt sites were still missing across the mine, mixed feed, iron rows and steel rows. The third port went to northern copper. The next revision leaves just the 482-piece construction district in the first large order, with the inserter wing and its plate feeds placed independently.

**Western supply at 1h50.** In `kw_link110`, 2,751 distinct new sites were accepted and 2,336 were confirmed built. The survey at 1h49m55s found both western relays and the first eastern relay working. FK reported 84 jobs beyond construction range. There were no paste or wire findings. The 20-minute window produced 11,314 iron, 818 steel, 1,348 yellow belts and 632 ordinary inserters. Explosives research was at 47.2%. All eight lab-feed surveys were clean.

| Last survey | Installed | Material flow |
|---|---:|---|
| Western mine | 98 / 114 | Six drills installed. Four working and two blocked. The belts held 50 ore. |
| Western mixed feed | 92 / 93 | One belt missing at (−111,66). |
| Western iron | 227 / 228 | Two furnaces working and 30 waiting for fuel. The belts held 101 ore and eight coal. One belt missing at (−103,60). |
| Western steel | 128 / 130 | All 12 furnaces placed, waiting for fuel. Two belt gaps. |
| Starter steel | 127 / 127 | Six furnaces working and ten waiting for materials. |
| Feeds to the inserter wing | 167 / 173 | Four belt tiles and two underground ends missing. |
| Inserter wing | 48 / 96 | The six assembly machines still need placement. |

The [four-pole connection](kw_armspan.fk) from (97,82) to (127,85) was added after this replay. The district checker traces all three eastern ports without using the later mall. The current plan checks the western feed and the power span before ordering bulk ore. The four tiles of a rotated furnace match the survey even when FK reports a different origin. The district check accounts for all 29,157 ground placements including late construction and replacements.

Use **Early supply only** in the [atlas](Kilnway-atlas.html). Select **First builds**, **West iron**, **Port press** or **Arm wing**, then compare surveys with the view held fixed. The site counter matches a rotated furnace to the survey using all four occupied tiles. This recovered 32 missed furnaces in the west. Counts in older tables describe their original map revisions. Current overlays match the recorded sites against today's component list.

### Construction supply first

Both 28-minute observations run from `steady50_ninety`. The first released bulk construction at 111m and the rest at 114m. The second kept the six-machine inserter wing, both new western mills and their supply routes ahead of the eastern steel row. The second run also changed starter smelting, copper mining, iron feeds and the western belt workshop. The comparison measures those changes together.

| At 1h58 | Mass deployment, kw_harvest118 | Construction supply, kw_encore118 |
|---|---:|---:|
| New sites accepted | 21,443 | 4,922 |
| New sites confirmed built | 2,799 | 2,960 |
| Iron plates produced | 15,407 | 18,731 |
| Steel plates produced | 1,204 | 1,174 |
| Yellow belts produced | 1,588 | 2,774 |
| Underground belts produced | 60 | 80 |
| Splitters produced | 7 | 22 |
| Small poles produced | 276 | 720 |
| Mining drills produced | 23 | 39 |
| AM2s produced | 28 | 22 |
| Roboports produced | 6 | 4 |
| Builders idle / total | 118 / 167 | 0 / 169 |

The construction order released bulk mining, steam and labs at 114m50s. The survey at 117m55s showed 13 western drills and 16 western iron furnaces working. All 35 pieces of the [belt workshop](kw_westbelts.fk) stood. Its lower bin held 130 belts. The eastern bus port was powered. The other iron row and all 12 western steel furnaces were waiting for fuel. The local roboport assembler held 90 gears, 90 steel and 21 of 45 red circuits.

**Direct fuel and circuit supply.** In `kw_fuel112` the second coal pickup started at 94m. The [five-belt link](kw_westcoal.fk) draws coal from the mixed starter belt. The [iron branch](kw_redstock_iron.fk) continues after the steam works to the circuit line. The [steel chest press](kw_casefeed.fk) works directly from a furnace bin. The starter can supply additional chests while keeping 45 steel for a port. FK's `finished` counter records lifetime crafts, so the refill now follows pending chests and steel stock.

At 112m the run had 2,574 confirmed out of 2,729 accepted new sites. The 111m55s readings showed 173/173 pieces of the plate feeds, 91/96 on the arm wing, 29/29 on the iron branch and 6/6 on the coal tap. Four AM2s and one bin remained on the wing. Three undergrounds still interrupted the western fuel crossing. The run made 92 undergrounds, 2,012 belts, 14 splitters, four ports and 16 military packs. Land mine research reached 6.9%. All three runs had zero paste or wire findings.

### Western workshops at 2h04

Both replays start at 1h30. The [atlas](Kilnway-atlas.html) matches their records to the current map by prototype and location. Changes to the plan can therefore change the historical site counts. The production figures are the differences between the two game ticks.

| Measure | Arm wing · kw_span124 | Western workshops · kw_foundries124 |
|---|---:|---:|
| Accepted new sites on this map | 4,916 | 5,136 |
| Confirmed built on this map | 3,024 | 4,034 |
| Net building count added in the game | 3,276 | 4,034 |
| Open ghosts | 1,886 | 1,111 |
| Construction robots / idle | 200 / 0 | 165 / 140 |
| Iron / steel plates made | 21,424 / 1,444 | 16,132 / 1,127 |
| Belts / undergrounds made | 2,518 / 88 | 3,104 / 100 |
| Drills / ports made | 33 / 5 | 25 / 3 |
| Military packs made | 4 | 72 |
| Land mine research | 4.0% | 10.1% |

Both replays recorded zero paste and wire findings and zero enemy losses. The first completed all 96 pieces of the inserter wing, but its copper supply fell short. The second had both local belt shops standing by 1h51m55s. By 2h03m50s it had installed 88/96 inserter wing pieces, 173/173 input pieces, 146/146 machine shop pieces and 129/130 western steel pieces. The missing steel piece was a storage chest. The second run produced no storage chests or fast inserters. Only two of 20 western drills were installed. Thirty of 32 iron furnaces at the west mill were waiting on ore. The port assembler held 90 steel, 90 reds and 27 gears.

**Changes after the two runs**

* The [mine split](kw_infill.py) reserves 12 drill positions for later. All mine transport and electrical connections remain in their original groups. The [fuel bridge](kw_westmill_bridge.fk) moves coal over the ore belt with one long arm, saving four underground ends.
* [Four belts](kw_steelstart.fk) take pit coal directly through the starter. The east branch retains its pickup. The west tap keeps its yellow arm so the starter steel and gear feeds keep receiving fuel.
* The [chest press](kw_boxstart_cases.fk) takes steel from the furnace lane while fewer than three chest blanks are available. The [western pickup](kw_boxstart_west.fk) feeds iron into the machine shop, which makes its own wire, boards and gears and exports both machine tiers through the existing bin. The spent-cell provider now collects iron next to the starter workshop.
* Both bus ore lines follow the third port, western quarry coverage and 78 new furnaces, by 109m. Power, the main shop and lab feed follow 1,650 additional belts and a built arm span and western mix, by 121m. The next order releases circuits, engines and the second mill by 126m. The remaining bus follows 3,000 additional belts and ten roboports or 135m. The [operating notes](KILNWAY.md) give the opening production totals and prerequisites.

### Drill priority at 1h45

The 15-minute `kw_drillfirst105` replay installed the new coal junction at 1h31m30s, the port workshop at 1h39, the first western relay at 1h39m10s, the belt shop at 1h41m30s and the quarry relay at 1h44m20s. All 150 construction robots were working at the end. Of 2,641 accepted sites, 1,841 had been seen standing. The equivalent count for `kw_foundries124` at 1h45 was 1,844. Both are measured against the current plan.

| New production from 1h30 to 1h45 | Western workshops | Drill priority |
|---|---:|---:|
| Drills / roboports | 23 / 3 | 26 / 2 |
| Underground belts / splitters | 14 / 3 | 40 / 9 |
| Ordinary / long / fast inserters | 559 / 20 / 0 | 601 / 49 / 2 |
| Storage chests | 0 | 5 |
| Iron / steel | 7,194 / 378 | 7,315 / 333 |
| Yellow belts / AM2s | 1,224 / 12 | 1,192 / 9 |

At 1h44m55s the port shop held 90 gears, 12 steel and 25 red circuits. The chest machine, provider pickup, initial plate and science feed, and new coal junction were all installed. None of the surveyed starter furnaces between x = −60 and −30 and y = 46 and 59 reported no fuel. The inserter wing had 96 orders and no confirmed pieces yet. Only the 1h39m45s survey covered the quarry. Net drill installations across the whole map rose by 17. The 26 drills made include stock and deliveries still in transit.

After this observation the schedule moved the 24-plate furnace delivery behind the second port, with a 104m time limit. The 1h44m55s survey now includes the full western mine. Use that reading and the 1h49m55s full map to count installed drills and see whether ore reaches both furnace rows.

### Earlier mass deployment

| From the 90-minute start | Earlier districts at 110m | Twin inserter lines at 110m | Twin inserter lines at 115m |
|---|---:|---:|---:|
| Distinct new sites accepted | 20,723 | 20,942 | 21,001 |
| New sites confirmed built | 2,270 | 2,472 | 2,771 |
| Net increase in standing buildings | 2,380 | 2,610 | 3,254 |
| Iron plates made | 9,479 | 10,530 | 13,776 |
| Green circuits made | 1,262 | 1,985 | 2,243 |
| Inserters made | 148 | 630 | 811 |
| Net increase in standing basic inserters | 66 | 434 | 536 |
| AM2s made | 16 | 22 | 22 |
| Belts made | 1,820 | 1,700 | 2,100 |
| Underground belts made | 108 | 120 | 148 |
| Splitters made | 56 | 2 | 2 |
| Roboports made | 3 | 3 | 4 |
| Builders in the network | 128 | 144 | 149 |

Compare `kw_reach110` with `kw_drive115` using the [site counter](kw_acceptance.py) and [window report](kw_window.py). Pass `--end 110` to both for equal elapsed time. The site counter excludes inherited equipment and counts each prototype at each location once. A completed stamp or a matching survey establishes construction. The net building count includes replacements and removals. The [atlas](Kilnway-atlas.html) shows both cumulative evidence and individual surveys.

At 1h55 the game had accepted 73.2% of 28,675 new sites. The evidence confirmed 9.7% built. The 149 builders were all busy. FK reported 13,422 jobs outside the construction area and 4,460 waiting for robots inside it. The grid met demand at that reading after a dip to 24% at 94m. No enemy losses were recorded. The military pack recipe was unlocked and explosives research was at 17.8%. Both advanced science rows showed 12 ghosts each. The flight and nuclear districts had accepted orders. Their supplied production tests are separate from this campaign.

### Open the starter connections together

* Keep the electric-engine output at (−26,−18). Removing both outlets in `kw_wing106` left full engine assemblers, empty frame inputs and no new builders. The western inserter workshop, its circuit press and the robot loader finished before minute 93 in `kw_drive115`.
* Make the replacement fuel bins while the initial plate stock is available. A later iron shortage blocked both requester transfers in `kw_drive115`. In `kw_heat105` the reactor bin was installed at 93m20s with 72 cells observed by 95m55s. Both starter requesters and the coal-bin swap were complete by 102m10s.
* Connect the western copper and iron splitters before the district order. The previous combined branch condition waited for six underground ends, then found no spare splitter. The two taps were in place by 92m20s in `kw_heat105`.
* Remove the two output arms before converting the lower green machines. The early conversion in `kw_heat105` sent eight underground belts down the lab lane. The corrected plan uses named deconstruction completions. The starter report inspects the lab feed on every survey that reaches it.

### Direct copper feed

The corrected opening, `kw_flows101`, cleared the underground output at 90m20s. The iron and copper bypass belts finished by 91m50s and both splitters by 92m10s. All three lab belt surveys were clean. The 99m45s survey showed copper moving through (−48,23), (−43,23) and (−37,37) to the starter, ten coils of wire at (8,31) and three green science machines working.

| Made between 90m and 101m | Twin inserter lines | Early copper |
|---|---:|---:|
| Inserters | 278 | 415 |
| Green packs | 7 | 71 |
| AM2s | 14 | 23 |
| Transport belts | 936 | 898 |
| Underground belts | 48 | 36 |
| Splitters | 1 | 4 |

At 101m the run had 131 builders and 19,794 accepted new sites with no paste or wire findings. Military science pack research reached 90%. The new arm at (11,36) was still a ghost when the circuit press at (12,31) ran low on iron. Basic assembler demand reached 21 ghosts while the AM2 maker drew from the same supply.

At `ab3e09b`, `kw_supply110` released basic machines for direct construction when the workshop requesters finished at 103m. The fast inserter assembler was standing at 109m55s. Three military assemblers were still ghosts. By 110m the factory had made 638 basic inserters, 25 AM2s, 60 construction robots and 131 green packs. All 163 builders were in use. Explosives research was 54.8% complete. FK counted 20,944 accepted orders at distinct new sites, 2,484 confirmed builds, a net gain of 2,647 buildings and zero paste or wire findings. The two new ports left 14,977 jobs beyond construction range. All eight lab belt surveys were clean.

### Keep iron moving through the workshops

The shared iron branch was full up to (11,36) while the long-handed inserter there was still missing at 109m55s. The [current schedule](kilnway-open.plan) claims a starter long arm for the branch as soon as its splitter site clears. A second outlet in the [AM1 and drill branch](kw_amspur.ent) turns unused plate west after the AM1 pickup. One belt and one inserter feed the existing storage chest at (20,35) up to a network stock of 120. At that revision, the plan had 28,708 ground placements and 28,677 new sites.

In `kw_iron96`, the bridge to the circuit press finished at 91m40s, the AM1 and drill branch at 94m30s and the copper crossing at 95m35s. At 95m55s the bridge held a plate, the circuit press had four iron plates, the new outlet was working, the shared chest held five plates and the AM1 maker had 32 plates. Two green pack machines, the western inserter press and the frame press were working during that survey.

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
* [Starter arm line](kw_foundryarms.py) takes iron from the paired return and boards from the swarm buffer. Its normal and fast arms flow back to that same chest. The [robot line](kw_hatchery.py) keeps four frame machines and two finishers in service with a dedicated circuit feed.
* [Twin iron pickup](kw_twintap.py) retains the original circuit feed at x−3 and takes plates at x−2 through a second long inserter. Four local belts and one ordinary inserter bring them to the same circuit AM2. The second arm provides up to 50.4 plates/min. The first 24 finished inserters go toward construction before the fast inserter press joins the output belt.
* [Quarry opening](kw_pitstart.py) reserves three of five stocked drills at 1h30. At 1h32m20s the other 81 placements follow. [Two extra drills](kw_nearstone.py) and the seven-piece [quarry head](kw_firebox.py) raise nominal capacity to 210 stone/min. Four kilns consume 150 stone/min at full output, producing 75 bricks/min. The 60 stone/min left over can supply 12 furnaces/min if all of it reaches the [quarry press](kw_stonepress.py). The press also needs frequent robot pickups. The 81-piece brick export waits for the shop port.
* [Logistic robot press](kw_airlift.py) shares the frame belt and the live roboport at (−14,−23). One finisher switches to haulers at logistic robotics. The starter and mall orders target 500 haulers and 800 builders. The battery supply supports 7.5 robots per minute before expansion.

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

The [launch service lines](kw_flightpath.py) bring iron ore and bricks to three concrete assemblers, return concrete and brick to the mall, and deliver steel and local copper wire to the platform equipment. The [starter equipment shop](kw_ignition_kit.py) orders two initial chemical plants, five pumpjacks, four tanks, nine refineries and another 13 chemical plants. The [refinery district](kw_ignition.py) gives lubricant priority for six motor machines, then feeds light oil to rocket fuel and cracks surplus. The layout is sized for 24 rocket fuel per minute at the surveyed initial oil yield with water, power and a petroleum outlet. The [static checks](kw_flightpath_check.py) cover six fluid networks and 288 research trigger sequences within seven queue slots. The white science deck stays in place through the logistics unlock and Vulcanus discovery. The thruster refit then takes its space.

The [launch workshop](kw_flightready.py) has four independent orders for the silo, starter, landing pad and extra foundations. The silo gets two batches of 200 processors, 200 electric engines and 100 pipes. The mixed belt stops at the silo pickup until both crafts finish. The starter and pad have separate processor deliveries. The pumpjack press changes recipes on its fifth finished unit even if robots install every pumpjack immediately.

The [reactor extension](kw_turbinepair.py) provides a fourth exchanger. The south tie replaces an isolated turbine with four pipes once the new bank is built. Static heat and steam capacity reaches 40 MW with the tie in service.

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
