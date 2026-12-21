# Kilnway • continuous planning

Edit [kilnway.plan](kilnway.plan) for the next experiment. It starts once from **steady50_ninety**. All work runs on one game clock. Keep changes in the local C:/fk Git repository. The historical plans kilnway_a.plan through kilnway_o.plan and their build inputs are preserved at a2cd3d6.

## Expansion from steady50_ninety

[Expansion survey](Kilnway-expansion.png) · [Metals and circuits](Kilnway-ridge.png) · [Field results and follow-up](KILNWAY-FRONTIER.md#three-northern-sorties)

The tested plan is local commit `3a4d285` and the field record is `kw_wave187`. Its two eastern iron lines have 59 drills and 48 furnaces. The northern copper mine has 24 drills and a 20-furnace stack. Three 50-mine attacks cleared the nine spawners and four worms at the northern targets. The field report distinguishes placed machines from actual output.

The working plan moves the mine bench and extra iron feed forward, separates the green pack line from the iron return before the crossing is built, and brings coal directly to the northbound belt. The uranium block has a direct acid pipe and pump. These follow-up changes have layout checks only. Use `python -B kw_check.py` for geometry and `python -B -m fk sim play kilnway.plan --check` for the plan. See the field results for the short replay process.

## Ore supply and the second iron line

[Material routes](Kilnway-materials.png) · [Matched field runs and costs](KILNWAY-FRONTIER.md#ore-supply-and-the-second-iron-line) · [Field report](kw_materials.py)

The eight lead drills and their junctions were in place at 2h11m30s in `kw_supply141`. The first iron stack produced 1,616 plates by 2h20m45s and fed the bus past both workshops. Production reached 60 AM2s and 60 drills since the 1h30 start. At 2h21 the network still held 638 yellow belts with all 145 construction robots busy. The next work is finishing the collectors, the second iron line and northern copper. The final change to delay the northern iron junction passed the layout and plan checks and awaits a field run.

## Inserter supply and workshop commissioning

[Workshop map](Kilnway-workshop.png) · [Field notes and supplied tests](KILNWAY-FRONTIER.md#inserter-supply-and-workshop-commissioning) · [Inserter cells](kw_armwing.py) · [Belt upgrades](kw_speed.py)

In `kw_mall141` the swarm installed all 375 parts of the main and inserter workshops by 2h03m50s. By 1h59 the factory had made 611 basic, 80 long and 12 fast inserters since the 1h30 start, up from 255, 27 and zero in `kw_rush119`. All 18 assemblers had finished a craft by 2h18m45s, although the iron bypass was still missing one belt at the last inspection and the expansion queue still needed 92 AM2s at 2h21.

## Earlier construction mall trial

[Matched field runs](Kilnway-mall-output.png) · [Starter and bus changes](KILNWAY-FRONTIER.md#early-construction-mall) · [Bus module](kw_shopline.py)

The earlier plan at 5dbd1b5 starts the AM1 feed at 1h31m20s and converts two green science machines to underground belts and splitters at 1h33. The new six-furnace row was working by 1h39m45s. In `kw_rush119` the factory made **34 AM2s, 2,830 belts, 214 underground ends and 45 splitters** between 1h30 and 1h59. Ordinary inserters lagged the earlier run by 43. At the last survey the bus workshop had 130 of 285 parts installed. That comparison ended at 1h59. The 3h07 results below belong to the earlier plan.

## Earlier frontier and flight run

[Bus at 3h06m50s](Kilnway-bus-live.png) · [Frontier map](Kilnway-frontier.svg) · [Science layout comparison](Kilnway-columns.svg) · [Belted purple and yellow](Kilnway-science.svg) · [Science platform and propulsion refit](Kilnway-orbit.svg) · [Tests and open connections](KILNWAY-FRONTIER.md)

The private FK replay **kw_tap187** reached **3h07** from steady50_ninety. The new stacks made 12,439 iron, 2,813 copper and 1,195 steel plates by the last site inspection. All three crossed x142. The network grew from 104 to 169 construction robots, and 25 roboports were active. All six new turbines were working. Logistic robotics finished and concrete reached 11.7%. The first mine wave eliminated two spawners and one worm. All 72 positions on the three-row circuit screen were occupied. The aligned frame and supply blocks have 395 of 432 parts installed, with all five assemblers still missing. The advanced packs, fuel cycle and flight remain open. See [field evidence and outstanding work](KILNWAY-FRONTIER.md).

## Earlier construction trials from steady50_ninety

[Field inspection at 1h51m55s](Kilnway-build.svg) · [Bus](Kilnway-spine.svg) · [South mall](Kilnway-mall.svg)

The continuous plan issues the mill, trunk, circuit banks, launch spine and common mall at 1h39m45s in **kw_priority112**. Ghosts for later recipes still depend on research. The south hall avoids the eastern cliff through the initial mall design. The private replay reached 112 minutes with no placement refusals and no reported losses. It ended with future actions and open delivery requests.

* At 1h51m55s the metal district had 530 of 593 observed entities, including 23 steel furnaces. Coal was on the belts. The trunk had 99 of 989 and the first shops 132 of 727. The circuits, science, launch, midgame mall and eastern mine rectangles were still ghosts. Run `python -B sb_workfront.py kw_priority112 --map` to reproduce the inspection. The denominators count only standing entities and ghosts within each rectangle.
* The earlier **kw_ground112** read at the same time saw 17 steel furnaces, 50 trunk and 70 shop entities. That experiment allocated ports to the northern copper mine immediately. The latest plan reserves the first four new ports for the bus, sends 200 coal to the west bank, and taps copper and iron for the starter. Several changes were tested together.
* The south port at (87,86) was online and (127,88) was standing with low power. The cable bin held 94 cable and 63 plates. The port machine had 90 steel, 90 red circuits and one gear. The new gear machine had five finished gears but no output chest. A second arm is now ordered just after 112 minutes to share the working ammunition bin. Five northern guns had ammunition. This inspection precedes the earlier heavy attack.
* The fourth port also releases the new plate feeders. The 112-minute read precedes that order and the backup arm. The feeder has passed the terrain survey and the combined lab test. Confirm both additions in the next field inspection. Check port charging, power, fresh gear delivery and the northern approach before extending the horizon.

## Midgame mall

[Seven-row layout and stock targets](Kilnway-mall.svg) · [Build order, inputs and lab results](KILNWAY-MALL.md)

The mall draws steel and both circuit types from the bus. Its 49 machines cover 47 products across power, production, logistics, machine upgrades, steam, transport and space. The isolated stock test filled every output bin. The field plan still needs 15 additional feed connections and enough material supply to build the common layout.

## Green circuit capacity

[Compiled district](Kilnway-spine.svg) · [Repeatable bank](sb_bank.fk) · [Load test](KILNWAY-LAB.md)

Two mirrored production blocks sit north of the main bus. Each has ten cable machines feeding ten circuit assemblers directly. The plate inputs are at y13. Feed iron at x153 and x188, copper at x154 and x189. Each block takes up to 600 iron and 900 copper plates/min. Full production would need 1,200 iron and 1,800 copper/min in addition to earlier users. Budget two dedicated copper smelting stacks and two iron stacks of 24 steel furnaces each. The two iron belts can share 600/min of unused smelting capacity with other users at this load. Ore patches, coal, power and delivery to those four mouths remain open.

Both blocks join y55 through splitters at x155 and x190. The second output follows y54 and then y52 to (263,52). At 900/min that belt leaves 324/min for unplanned demand after 480/min for processors and 96/min for the additional 48 advanced circuits they require. The latter need their own production machines. Keep the southern board shops for local stock. The stress run did not rely on them. Current production orders include 80 extra fast inserters and 20 long arms.

Run `python -B bank_build.py` after the east and launch generators to refresh the two banks, their splitters and lab fixtures. The load test supplies plates and other inputs externally. The revised construction orders have not been replayed in the field.

## Launch expansion

[Updated layout and reserved sites](Kilnway-spine.svg) · [Native module generator](launch_build.py) · [Connected factory test](lab_sb_upgrade.fk)

The bus now reaches x263. Plastic runs north at x110, crosses beneath the steel and optional second iron outlets, then heads east along y46. The southern tips of the production rows are clear of the plastic belt. A split at x200 feeds chemical science. At x233 a second split supplies the northern red-circuit row. The remaining plastic turns south to the structure presses. The three chemical plants feed the belt directly.

Supply **540 copper/min** from the north at (236,22) on both lanes. The local cable assembler draws 60/min and the presses take 480/min. Four AM2s convert that cable, 60 green circuits and 60 plastic/min into 30 red circuits/min. These head south to (245,47) and turn onto y50. The two existing green circuit bays together have a nominal 180/min, all committed to science (90), red circuits (60) and modules (30) at this load. The northern blocks supply the additional green circuit capacity.

| Component | Inputs per minute | Output per minute | Evidence |
|---|---|---|---|
| Eight AM2s at x239 | 480 copper, 120 plastic, 48 steel | 24 low-density structures | Combined lab |
| Two AM2s at x253 | 30 green and 30 red circuits | 3 speed and 3 productivity modules | Combined lab |
| Upgrade bench at x259 | 4 speed modules and 2 AM2s per craft | Up to 0.75 AM3 from this speed line | Connected lab, requires automation 3 |
| Processor reserve x266–275 | 480 green, 48 red, 120 acid | 24 processing units from six AM2s at partial load | Space only |
| Fuel reserve x277–291 | 2,640 light oil including solid fuel | 24 rocket fuel from eight AM2s and four chemical plants | Space only |

At 24 rocket parts/min, allow **510 green and 78 red circuits/min** at these taps including the module shop. Making those reds separately adds 156 green circuits, 156 plastic and 312 cable/min. That puts the combined green supply at 666/min before science and the earlier shops. Keep the local cable lines off the bus. The shared steel lane needs 48/min left over at the structures splitter. Reserve y39, y42 and y44 for short deliveries to the two silo sites and x293–318 for the silos and staging. The layout check keeps x266–319 clear in the compiled district. Terrain, ore delivery, red circuit production and the north feeds still need field work.

The earlier 347-entity launch fixture includes the production trunk, splitter priorities and both output rows. With a six-minute warmup, two two-minute windows each delivered 24 structures and three of each module per minute. The earlier equal split sent steel into the unused extension and delivered 14.5 then 19 structures/min. The south priority fixes that startup penalty. The fixture supplies the five input mouths and drains the three bins. It excludes the AM3 bench, which consumes speed modules in production.

Rebuild with `python -B east_build.py` then `python -B launch_build.py`, run `python -B spine_check.py` and `python -B sb_lab.py --check`, then test with `python -B sb_lab.py upgrade --warm 10 --minutes 4 --windows 1`. Regenerate the map with `python -B spine_map.py`. All commands run in C:/fk/ember with PYTHONPATH=C:/fk. The plan queues module and structure research after processing units. Automation 3 still requires the later purple science track. No field replay has been run with these additions.

## Earlier field build from steady50_ninety

[Built district at 2h04m50s](Kilnway-site.svg) · [Planned layout](Kilnway-spine.svg) · [Plan](kilnway.plan)

The field map records **kw_startup125** using the opening at 9fa199c. It shows standing entities and ghosts from Nauvis. A machine counts as started only with direct evidence of production. The map was captured after the attack, so it also shows idle machines that worked earlier.

* At 1h58m55s five eastern drills were working. At 1h59m55s seven iron furnaces were working.
* At 2h02m55s the new furnaces had finished 495 iron plates and 29 steel plates. Iron reached the mall feed at (132,69) and steel crossed (115,66). The final district read found all 44 furnaces standing, with nine of 52 AM2s and 969 of 1,648 transport belts in place.
* The northern attack knocked out the labs and the east drills lost power. Iron and steel reached 641 and 53. Copper and the downstream workshops still need a first craft. The science bay is a lab-tested design.

The first attacks crossed the north approach before mines were available. An emergency gun cluster at x28–38, y−49 to −46 is intended to cover that approach until mines can take over. The ammo assembler feeds from the standing iron belt. Guns use small batch orders. Inspect actual ammo delivery before relying on this defense.

[Blocked district](Kilnway-blocked.svg) records the **kw_bridge125** defense trial at the same time. The gun output took the reclaimed storage chest at (−14,3). The brick pickup at (66,0) and magazine pickup at (−10,4) remained ghosts. At 2h04m50s the quarry held 488 bricks on site and the furnace assembler had 24 steel plates but no bricks. The magazine assembler had two magazines in a full output slot. Both guns were lost. This is why the plan now delays the three guard bins until two steel furnaces have been made.

The corrected **kw_brick99** replay confirmed the quarry pickup working at 1h38m, with 44 bricks and 79 stone in the chest and 10 bricks in the steel furnace assembler. Three steel furnaces had been made by 1h39m. The revised plan has only been played to that point. The attack remains unresolved.

Run `python -B sb_progress.py kw_startup125` for the construction log and first observed production events. Use `python -B sb_site.py kw_startup125 Kilnway-site.svg` or `python -B sb_site.py kw_bridge125 Kilnway-blocked.svg` to redraw the two district reads. The records stay local in the private game folder. The early 98-minute read covers the starter and quarry only. Subsequent tests should check guard bin construction and ammo delivery before revisiting contact.

## Measured production

[Oracle tests and supply budgets](KILNWAY-LAB.md) cover the actual east bus, science bay, board and engine modules and two shops. Plan on 30 blue packs/min per supplied pair. The current plastic belt bypasses storage at (92,100). Rebuild with east_build.py and check the fixtures after changing the modules.

The [metals fixture](sb_metals.py) couples the eastern pit to the warm 44-furnace district. Budget 598 iron, 450 copper and 60 steel per minute at the smelter exits before local withdrawals. It assumes a full patch, power, a supplied coal belt and copper ore, and the installed kw_orepair splitters. The optional second row adds 900 iron/min in the lab with independent ore. Keep the fast pickup at (51,26) and reserve one fast inserter for it. The steel monitor uses world x117 because the 2×2 furnaces are turned.

## How to iterate

* Edit the relevant track wherever its decision belongs, even before the last successful observation. Put a wait on the track that needs it. A construction order can be issued while an earlier build is still being supplied. Use `done` for issuance and `built` for an actual physical dependency.
* Change only the last `end` line to inspect a short window. Leave future actions in place. A short play can report unexecuted future lines. Check the actual last tick, findings and pending work before judging the result. Restore the intended horizon before committing.
* In C:/fk/ember with PYTHONPATH=C:/fk, run `python -m fk sim play kilnway.plan --check`. Run a bounded experiment using the private game folder and a new record name. FK automatically checks a checkpoint against the plan statements already started and the files already read. Use `--fresh` to force replay from the original 90-minute baseline when verifying. Keep the plan's `from` line fixed. Never introduce a new stage just to continue a short test.
* Inspect `git diff -- kilnway.plan` and `git log --oneline -- kilnway.plan`. Commit a coherent change together with the layouts or scripts it depends on. Keep the game folder, log files and unrelated experiments outside these commits.

Construction releases can now overlap. Shared workshop batches still have timed reservations, which can be changed as measurements improve. The old retry of the same storage chest conversion was removed because its wait can now continue. The temporary copper delivery to a chest later removed was dropped. The research queue refills as earlier technologies finish.

## Through bus and chest supply

[Compiled metal district](Kilnway-spine.svg) shows the current plan. Iron, copper and steel run east at y60, y63 and y66. An upstream iron split supplies eight steel furnaces. Ten branches supply the construction mall, circuit pairs, engine line and oil equipment shop. All three belts cross x116–232. Four circuit chests feed a common eastbound belt on y55 and the engine chest feeds y57. These are shared buffers. New downstream consumers compete with robot pickup. Both belts now continue through the science bay to x232.

The science branch mixes plastic with sulfur at (209,51). The sulfur requester is at (212,51). The mixed belt turns east along y53 and feeds the paired rows at x222. The feed takes a requester from the old flying-frame block after the two earlier requesters have been used. The new frame line on x207 uses belts and pipes, leaving the requester with chemical science. The dimmed sb_second overlay is a compiled optional 24-furnace stack. Supply a second full iron ore belt southbound at (133,26). The top output of the splitter at (117,26) now supplies its coal. Connect the poles at (123,39) and (129,38) when issuing it. Its belt at y59 shares the splitter at x139 with y60. The active plan includes the splitter and leaves the second stack off the construction queue until a second ore feed exists. One yellow belt of ore already matches 24 steel furnaces at base speed.

### Eastern bays beyond x206

The first paired bay is in the plan. The cable belt and green circuits join from opposite sides at (215,74). The advanced circuits flow south at x221, turn under the end of the chemical feed, then head north at x223. The one-tile gap at (222,100) prevents the chemical belt from spilling into the red circuits. Blue science exits at (230,70) for delivery to the two labs served by (11,-1). The second Boards instance extends the same rib south to y94, giving 180 green circuits/min at combined declared duty. The engine line and the green circuit lines also supply robot pickup.

The eastern bus, paired bay and chemical delivery require 484 regular belts, 32 underground endpoints, 4 splitters, 15 AM2, 25 normal arms, 22 long arms, 10 fast arms, 47 poles, 2 storage chests and one requester. Budget the additional port, starter arm shop and 76-entity circuit extension separately.

Before placing tiles, sketch each bay with its inputs, repeated machine rows, local intermediates and output destination. A simplified netlist rendered as an image can help compare arrangements. Review the compiled map at district scale for a straight spine, clear branch boundaries and short handoffs. Trace direction, ingredient coverage and crossings separately in FK.

The image experiment used the seven bus tracks and three proposed modules as a text netlist. The arrangement put the electric engines between red circuits and blue science. The red belt arrows went west, the chemical trunk lacked a tap and science had no engine connection. Use the following order for a shorter handoff. The rates below assume full supply and continuous output pickup.

* Repeat a paired red circuit and blue science bay three times for the [90/min goal](FOUNDRY-SIZING.md). In each pair put one cable AM2 above six advanced circuit AM2. Supply 90 copper, 90 green circuits and 90 plastic per minute. The cable machine can deliver exactly 180 cable/min at full duty. Leave space for another cable source if inserters limit it.
* Pass the 45 red circuits/min directly east to eight chemical science AM2 next door. Bring down 30 engines and 15 sulfur/min. Return 30 science/min north. Preserve through flow of both chemicals, with separate pickups so the wrong product cannot accumulate at a dead end.
* Put electric engines after the science pairs with lubricant arriving from the south. Give them their own green and engine taps and local output storage. An electric engine AM2 at full duty adds 4.5 engines, 9 green circuits and 67.5 lubricant per minute to demand.
* One circuit module at declared duty supplies 90/min and one engine module 38.25/min before robot withdrawals. Even a single science pair takes the entire circuit allocation. The second module adds headroom for other users. More engines and circuits are required before tripling this bay. The previous [routing comparison](Kilnway-routes.svg) documents the retired copper return.

From C:/fk/ember with PYTHONPATH=C:/fk run `python -B spine_build.py` for the original spine, then `python -B east_build.py` for the extension and `python -B spine_map.py` to check joins and refresh the map. The standalone `python -B spine_check.py` verifies footprints, power coverage from assumed live power connections including the starter poles at (5,7) and (6,-22), smelter outlets, through rows and tap paths to module inputs. It excludes the remote mine port and the intentional inserter replacements. Extend BAYS in spine_build.py, add a native FK shop and its input coordinates in spine_check.py, then include the layouts and power links in kilnway.plan.

The kw_scouted101 replay issued 645 placements at minute 100 across sb_east, sb_science, sb_chemfeed, sb_sulfur_in, sb_sulfur_out and sb_fast after scouting (236,84). Keep that waypoint. Without it chunk (7,2) was ungenerated and two strict pastes failed. The later extra Boards instance, the requester release and lab order have only static checks. The replay establishes placement, not live throughput or the completion of the new port.

The kw_returns101 replay accepted both returns at minute 100, with 91 circuit and 42 engine placements. This checks placement only. The earlier kw_spine102 replay issued twelve strict sb_ pastes at minute 100 covering 1,161 entities. At minutes 101 and 102 the whole base had 2,112 and 1,941 ghosts respectively, with 148 robots and zero idle. The short run checks placement only. The reserve arm swap, material delivery, production rates and later progression remain unverified. The observation script now includes steel and all four bays.

The current plan uses a dedicated steel chest assembler at (-4,6), direct insertion into the storage chest bench at (-4,2), a separate long-arm assembler and direct cable delivery to the green circuit maker. In kw_cases105, three storage chests, three new ports and 12 steel furnaces had been made by 105 minutes. The first steel order was still in progress. This short test does not establish the later output or copper startup.

## Eastern iron comparison

The local comparison is **522081a**. The short private plays ended at 107, 112, 120 and 126 minutes across successive edits, all from steady50_ninety with automatic matching. The measurement at 125m55s comes from kw_firstore126. This is a partial test of that schedule. A clean full replay remains open.

* The eastern connection was built at 113m10s. At 119m55s two missing splitters had stopped the mine. Four drills were blocked and seven were unpowered. The chestless splitter assembler had filled its output. Replacing the two junctions with three belts, supplying poles and taking splitters from the assembler let the system start. At 122m55s all 11 installed drills worked and ore had reached (245,-10).
* At 125m55s the new iron furnaces had completed **445 plates**. Eight were working, six had no fuel and ten lacked inputs. Both (90,61) and (101,62) carried iron plates. The mall belt machine had completed three cycles and its output was full. Total iron production in the minute ending at 126 reached **810**, up from 512 in the minute ending at 120. These are single minute samples. Copper at the new site was still zero. The reactor was running again at 968 degrees.
* At 126 the run had one new storage chest, 12 missing, 36 unbuilt drills, 28 unbuilt inserters and five missing ports. Explosives research was 25% complete. The next test should check the storage chest and circuit supply as well as the northern relay chain. The nests have not been swept.

The revision at df6306b gives the ore line its belt connections from the beginning and restores the full splitters when two are free. The mill waits for the workshop arms. The mine gets its port before the competing relays. The starter recipes are set on AM1 before upgrading because issuing the AM2 order did not prove the machines were installed. Chest batches keep the machine until their craft counts are reached. These changes passed the plan and layout checks and need a gameplay test. If circuits are scarce the shared workshop can still wait, so watch its finished count.

[Engine shop](kw_motor.fk) takes iron and steel and makes gears and pipes locally. Its ten machines were checked at 85% duty, 38.25 engines/min. [Plastic](kw_poly.fk) uses a dedicated five-drill coal line and the refinery tank, checked at 270 bars/min. [Copper extension](kw_north.fk) brings the planned north field to 15 drills. These are designs. [Flow probe](kw_flow.lua) samples plant statuses, belts, reactor temperature and port coverage. Run the native build script to check all 32 initial ore routes and both branches of each of the 32 full routes.

## Earlier comparison at 119 minutes

Use 3d17731 for the exact 119-minute comparison plan. The edited schedule below still needs a fresh play. It advances iron and circuits for the inserter shop, moves explosives and land mines ahead of logistics robotics, and releases the bus, steel, oil equipment and southern route without waiting for all the ports. The new kw_grid, kw_shop and kw_loop pastes leave space for the permanent return lane and bus splitters. The build script derives them from the original layouts and rejects footprint conflicts. No intermediate chest, inserter or temporary belts have to be torn out for the bus.

## Continuous run experiments

* The minute 99 conversion takes the idle requester chests from the old frame and engine lines and supplies the gear, port and furnace workshops. Returning to robot manufacture will need those inputs restored or a dedicated new line. The AM2 assembler shares the pole request chest. Check the router stock and the crafter inputs together.
* The drill input and output both stop at 26. From 107 to 116 cumulative drill production grew from 50 to 73. At 116 there were 26 available drills and 38 drill ghosts, with eight outstanding ports. More drill orders cannot connect an outpost. The eastern shop had made zero products at 115m55s.
* The bus and southern reach orders both issued at 111m55s. The oil route extends through three ports, seven well sites and 12 underground pairs. Five basic refineries feed one petroleum buffer. Rotate the jack assembler to refineries at seven available jacks and deliver 50 brick. The tank is a finite test load. The next consumer should be plastic. No well flow has been measured yet.
* Military science requires 50 crafts for the first 100 packs. One shop takes coal from the northbound lane at (50,16). Feed it 650 iron, 100 copper, 50 steel and 500 bricks across the order. Hand deliveries are requests and can wait or be clipped by available space. The explosives plant uses the water main and a sulfur pickup over the belts. A first 50 coal and 50 steel aim at 200 mines. Verify sulfur feed and the actual network count before committing to any wave.
* Run `python -B make_kilnway.py` to regenerate the native layouts and check occupied cells against the tracked 123-minute export. Five deliberate inserter replacements are allowed. The checks cannot establish build coverage, water crossings or throughput.

The kw_arms119 test reached 1h59 with 147 construction robots, six new ports, 46 steel furnaces and 73 total drills including the initial run. At 116 the four green assemblers had belts and no inserters. Supplying iron to (20,32) brought nine green packs and moved military science from 40% to 62.23% by 119. The next shortage there was electronic circuits. The main network met power demand at the 112 sample. At 119 the reactor fuel alert was active and 84 cells were in stock. Confirm automatic refueling.

The 118m55s survey showed seven spawners in two clusters near (88,-251) and (91,-296), one worm per cluster and another worm at (91,-153). The northern port line was still unfinished. These are observations from a branch. Check again before launching concentrated waves.

## Historical reference at 2h15

The save **kilnway_o_135** is a verified comparison point for the old sequence. The map and measurements below describe that earlier run. The revised schedule still needs its own full validation. [Map](KILNWAY.html) · [Sizing](FOUNDRY-SIZING.md) · [Direction](EMBER-DIRECTION.md)

The latest request puts basic equipment in a small starter mall. This supersedes the assumption that all early work belongs in the new district. Retain working builds. The old and new districts currently overlap on belts, inserters, drills and AM1. Let the old line handle routine Tier 1 supply. Give the new district priority for upgrades, lab and oil orders. Both use network stock limits, so the starter can run without returning products from the new bus.

## Verified at the checkpoint

* The two bottom green science machines now make splitters at (22,53) and underground belts at (22,56). The other four remain available for research. They reuse the original belt line, plus iron and green circuits on a shared feeder. The two converted machines delivered four splitters and 70 underground belts to their chests. Both were waiting for iron at the checkpoint. Reprice iron for continuing demand.
* The eastern iron field and northern copper field supply 24 iron and 12 copper furnaces. One short four-belt bank carries two belts for each metal. Each pair splits one source. The four lanes do not imply four saturated belts.
* The grouped shop has a cable and circuit line, two gear makers and one assembler per finished product. At 135 minutes it had completed 495 belt cycles, 29 drills, 56 inserters, 23 AM1s and four labs. Earlier gear and circuit starvation was addressed with smaller caps. The lab consumes local belts, gears and circuits. Finished buildings go to chests.
* The next block has eight steel furnaces, 248 steel completed, and local circuits, gears and pipes. It made 234 pipes, ten underground pipe endpoints, two pumpjacks, ten chemical plants and seven tanks. Chest stock differs from cumulative production because some items are in machines or already consumed.
* 159 construction bots, five busy on the final sample, no construction ghosts. Main network demand was met at each minute sample. The only reload alert was reactor fuel. Its existing feed is wired to insert below 650 degrees and 82 cells remain in network stock. Check temperature and actual refueling at the next interval. Logistics robotics is around 18%. The research queue still includes explosives and mines. No nest sweep or new perimeter in this branch.

## What to fund next

1. The starter has machine time for AM2, steel furnaces, ports, poles, long arms and storage chests but several still use batches. The port and upgrade shops were short a combined 44 gears and eight advanced circuits on the final sample. Give these lines steady feeds and protect research consumption. Inspect the four remaining green machines and the blue inputs. Release useful jobs before advancing again.
2. Provision refinery assembly, offshore pumps and connections to the seven southeastern wells. Add explosives, landmines and the nest sweep before major pollution growth. The oil equipment block makes the listed five products. The oil field itself is still undeveloped. More copper drills and additional iron and smelting will be needed for sustained throughput.
3. Resume the other sized tracks in parallel. The advanced packs, uranium fuel cycle and orbital objectives remain open. Use the previous survey for terrain and resources, and verify throughput over time.

## Reuse

From C:/fk/ember with PYTHONPATH=C:/fk run python -B make_kilnway.py. [Native build](make_kilnway.py) · [Twin furnace cell](kilnway_cells.fk) · [Grouped mall](kilnway_plus.fk) · [Bus](kilnway_bus.fk) · [Fluid equipment](kilnway_oil.fk) · [Starter retrofit](kilnway_starter.fk). The lab patch selects 22 added entities from the extended module and checks the 123-minute export. Reuse the same approach for changes to standing blocks.

The early stages reuse existing opening layouts and mining routes. No JS generator is required to build the new modules. FK judges the declared internal nets at their stated duties. Literal feed geometry and the starter retrofit rely on in-game validation. Endpoint samples are evidence of delivered items, not a long-run rate test. The map is a schematic of the two construction areas taken from the actual export. Distant mines and most of the starter are outside its crop.
