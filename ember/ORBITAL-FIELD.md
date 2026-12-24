# Kilnway reaches Vulcanus and returns

[Open the interactive survey](Kilnway-white.html). **Southwest** shows where the attack came through. **Oil defenses** compares both ends of the line by the wells. **Science deck** and **Orbit** show the same ship before and after the refit.

| Save in the private Ember game | Time | Use |
| --- | --- | --- |
| `kilnway_berth801a` | 13h20m55s | **Continue here.** Kilnway is back at Nauvis with all 140 deck entities installed and 437 spare magazines |
| `kilnway_passage715b` | 11h54m55s | First intact arrival at Vulcanus. The ship needs ammunition to remain here |
| `kilnway_shield709b` | 11h48m55s | Ready at Nauvis, guns upgraded, 771 magazines in reserve |
| `kilnway_chests641a` | 10h40m55s | Operating science deck, 2,000 space packs made and 1,924 consumed |

## Current game

The latest save is in `C:/fk/.game/ember-parallel/planner/write/saves/`. At the 13h21 sample, the game counted 26,520 fixed structures, 8,740 mines and 84 roboports. The swarm had 559 construction robots and 162 logistics robots. Another 152 mine requests and one silo were pending. The last survey found no enemy structures in the three western engagements. Enemy colonies remain outside the line, including a group of 35 units near (126,349). Use **Western outposts** on the map.

From the split at 11h48m55s through the homecoming and the three western fights the loss counters show 2,179 mines and 16 construction robots. No fixed structures were lost in that interval. Research speed 4 reached 56.5%. The labs have used 300 of 372 production packs, 409 of 867 utility packs and 2,008 of 2,055 space packs. The refit took white science offline. The ground landing pad has 52 free slots. Kilnway has four free slots and holds 52 repair packs and 58 spare foundation tiles. All 12 guns are loaded with 123 magazines in total.

## Vulcanus arrival branch

The arrival is in orbit. The surface has no settlement. At 11h55 the grid met demand, with 26,504 fixed entities, 81 roboports, 575 construction robots and 162 logistics robots on Nauvis. The game counted 7,127 mines, including those beyond the interactive map. Fifteen mine replacements and the second silo were still pending. From the three-collector save to that sample, the defense destroyed 3,768 biters and spitters and lost 1,120 mines and eight construction robots. No other losses were recorded on that branch. Four groups were visible at the last survey, including 25 near (−53,234) and 20 near (242,286).

| Packs on the intact arrival branch | Produced | Consumed |
| --- | ---: | ---: |
| Production | 333 | 300 |
| Utility | 867 | 409 |
| Space | 2,055 | 2,008 |

The four orbital machines finished 411 batches of five before the refit. Continuous white science needs its own deck now. The new research included space platform thrusters, Vulcanus discovery, Logistics System, worker robot cargo size 2 and worker robot speed 4. The first two levels of projectile damage and shooting speed went into the ship test.

## Southwest defense test

Choose **Southwest** in the map, then toggle **Show the gap and earlier damage**. The pink squares are 111 unfilled orders for destroyed buildings in this window. Replacements already completed by the survey are absent from those marks. The counters below capture all reported losses.

| 10h56m55s to 11h13m | Mines lost | Other losses | Of those, construction bots | Enemies killed |
| --- | ---: | ---: | ---: | ---: |
| [Open approach](five-tanker.plan) | 54 | 1,140 | 80 | 203 |
| [Reinforced](five-south.plan) | 74 | 0 | 0 | 238 |

Both runs start from `kilnway_refit657a`. The exposed branch recorded a group of 38 near (−82,246) at 11h03 and a group of 33 at (48,73) at 11h12m55s. The first non-mine losses appeared at 11h06. The replay built three [relays](kw_southposts.fk) at (−103,89), (−66,87) and (−18,99). The [inner screen](kw_southshield.lua) ordered 225 mines immediately. At 10h58m20s all three relays transmitted, enabling another 410 placements across the approach. The outer rows run along y121–130. Enemy paths differed between runs, so the loss comparison describes these two plays. The exposed branch remains available for diagnosis.

## Construction record

[The previous survey](Kilnway-deck.html) ends with three working collectors. In the table, each plan starts five seconds before the previous record ends. Replaying any earlier plan is also possible. The field records have the prefix `kw_` and saves use `kilnway_`.

| Record | Issued plan | Verified result |
| --- | --- | --- |
| white539a | [White](five-white.plan) | Recovered the processor tail beyond the live silo, restocked the circuit works and dispatched deck materials |
| lab550a | [Lab](five-lab.plan) | Filled all 242 science deck tiles. Four assemblers completed 40 crafts, 200 white packs. Labs consumed 115 |
| wing559a | [Wing](five-wing.plan) | Rebuilt the jammed oxide collector, added the east hook and built the 66-piece foundation shop. White production reached 475 |
| jets572a | [Jets](five-jets.plan) | Installed the ammunition shops, unlocked thrusters, manufactured the first engine and started Vulcanus discovery |
| return578a | [Return](five-return.plan) | Powered the magazine shops and opened 45 of 59 hub slots in 50 seconds. Labs reached 621 white packs consumed |
| guns593a | [Guns](five-guns.plan) | All 12 turrets installed. The first inventory check found them empty. The labs had consumed 981 of 1,010 white packs |
| escort605a | [Escort](five-escort.plan) | Removed 65 chunks from the landing pad and started fetching from backed-up smelters according to actual demand |
| discovery621a | [Discovery](five-discovery.plan) | First verified 12 loaded turrets. Vulcanus unlocked at 10h17m10s |
| chests641a | [Science reserve](five-chests.plan) | All four science machines still installed, 2,000 white packs made and 271 spare magazines aboard |
| refit657a | [Refit](five-refit.plan) | Logistics System complete. The mall made all three new chest types. All 38 drive components installed and both propellants produced |
| south673b | [South](five-south.plan) | Three new relays, ten requester chests feeding the magazine shops and 454 piercing magazines produced |
| ice691a | [Ice](five-ice.plan) | All three crushers processed oxide at high reserves. The ship held 621 spare magazines at the last scan |
| shield709b | [Shield](five-shield.plan) | Finished the four gun upgrades. Added 58 spare tiles, 50 fast inserters and a total reserve of 771 magazines |
| passage715b | [Passage](five-passage.plan) | Departed at 11h48m55s. First observed at Vulcanus at 11h51m25s. All 140 deck entities in place |

## Comparing the crossings

Both trials start at `kilnway_ice691a`. The [first departure](five-burn.plan) and [crossing](five-cross.plan) reached Vulcanus and ran out of reserve ammunition. The [second load](kw_spares.lua) raised the ammunition order, requested repair materials and two replacement collectors, and ran [the gun research](kw_transit.lua) before launching. The spare collectors never arrived. The flight used the three already on board.

| At last survey | First crossing | Upgraded crossing |
| --- | ---: | ---: |
| Reserve at departure | 621 | 771 |
| Reserve at end | 0 | 155 |
| Magazines in turrets at end | 99 | 120 |
| Loaded guns at end | 10 | 12 |
| Repair packs at end | 38 | 52 |
| Missing collectors | 2 | 0 |
| Missing tiles | 15 | 0 |

The first crossing also left orders for two belts and three inserters. The second had zero outstanding orders. While parked at Vulcanus, reserve fell from 240 at 11h52 to 155 at 11h54m55s. Both times the guns themselves held another 120. This is the cost of waiting in orbit on this particular flight.

## Bringing the ship home

[Supply](six-supply.plan) and [Cargo](six-cargo.plan) branch from `kilnway_shield709b`. The first raised the ammunition order to 1,271 and replenished red science. The second sent the bots to clear the landing pad and fed the processor inputs. Both tanks filled. The ship had 921 magazines in reserve after Supply and 1,071 after Cargo. The ground base lost 286 mines during loading and no other entities.

[Courier](six-courier.plan) left with 1,171 spare magazines at 12h35m25s. The first Vulcanus reading was at 12h37m40s, with 762 magazines in reserve. The [schedule](kw_cargo.lua) immediately sent the ship home. At 12h40m10s the platform was in Nauvis orbit. That schedule stays on Nauvis. At 12h51m55s the hub had only 42 spare magazines after resupply, five repair packs and outstanding orders for all three collectors and one crusher. This version proves the route and records the damage.

On the exposed run, contact reports placed an enemy near (−226,90) at 12h36m55s and another sighting near (−166,77) a minute later. The westernmost coal drills ended at x−157, outside the old line. [West](six-west.plan) places a [new relay](kw_coalpost.fk) near (−145,98) and ties it into the drill power line. At 12h31m15s the relay was transmitting. The first pass placed 320 orders inside construction reach. The five outer rows stretch from x−180 to x−168 with a second, denser screen between the main rows and the drills. The **Western coal** map compares the two surveys.

| 12h29m55s to 12h52 | Exposed | Reinforced |
| --- | ---: | ---: |
| Mines lost | 838 | 930 |
| Bots lost | 12 | 10 |
| Fixed entities lost | 29 | 0 |
| Enemy units killed | 283 | 321 |

Both start at `kilnway_cargo750a`. These counts cover the entire surface. The exposed run lost six drills, one roboport, 15 poles and seven belts. The reinforced run added a relay and also waited for one more rocket before leaving. Routes and encounters changed. The figures measure the two outcomes together.

The reinforced flight left at 12h42m55s with 1,221 spare magazines. The ship was seen at Vulcanus at 12h45m10s, turned with 849 and reached Nauvis by 12h47m40s. At 12h47m55s, 87 remained in the hub. One delivery took the reserve to 137 at the 12h51m55s survey. The 12 guns held another 123. All three collectors and all three crushers stood, all 140 deck entities were present and the ship still had its 52 repair packs and 58 spare tiles. Inspect **Nauvis return** on the map. The upgraded trip spent most of the ammunition on board. A trip with time for unloading on Vulcanus needs a larger reserve or its own ammunition production.

The return branch brought **Mining productivity 2** and the first two inserter capacity upgrades. Grid satisfaction dipped to 64.7% at the 12h52 sample. The western fringe had another issue. The last reach check found no target in range, while the wider survey still showed a nest at (−372,147) and a worm at (−376,147). Seventy-one pending mine orders were concentrated in the 32-tile block containing them.

[Haven](six-haven.plan) added the relay at (−343,105) and launched three 50-mine waves. The last nest and worm disappeared from the wide survey. No western mine requests remained in that block. In the same interval, the landing pad and hub went from two and zero free slots to 26 and 41. [Headland](six-headland.plan) then destroyed a second colony west of x−350 near y14. Nine waves of 50 mines cleared the area by the 13h06m55s survey. Neither of these two operations lost a construction robot. Use **Western outposts** to see both sites. Other colonies stand beyond the protected area.

## Restoring power

The 12h58m55s survey found the nuclear reactor running with eight operating turbines. The network had 298 unused uranium fuel cells and the six centrifuges had full outputs. Nineteen of the twenty boilers were short of fuel and 36 steam engines had no steam. [Steam](six-steam.plan) uses [fuel inventory requests](kw_restock.lua) to supply up to 32 solid fuel per boiler from a stock of 2,000. Each bank asks only when there are 360 units available. The condition belongs to the plan. Keep that order in future runs until a permanent delivery line takes over.

At the end of the Steam run all 20 boilers and 40 steam engines were working. The network met the full load at every minute sample from 13h07 through 13h13.

## Closing the western gap

At 13h12m55s a new colony was forming near (−361,55). [Berth](six-berth.plan) reused the [southern relay](kw_westpost.fk) 49 tiles north, with its own connection to the existing pole at (−308,52). The first volley hit the spawner closest to the port. Follow-up waves targeted the expanding colony and its worms, including a turret near (−368,43). The final survey showed no hostile structures in the strip x−395 to −326, y−11 to 161. The robots received 500 concentrated mine orders for this fight. Four staggered rows join the earlier positions and turn at both ends. Some nearby replacements are still in flight. The last sample showed 615 mines available.

The reduced landing pad requests leave room for cargo. The 20 boilers kept working and the grid met demand over the whole last run. Use the two fuel rules in [Berth](six-berth.plan) for subsequent play. The ship's hub has limited space as the ice, ore and carbon stocks build up. For another departure, unload surplus material through the pad and allow time for the silo to replace the ammunition.

## Getting the ship moving

The [refit check](kw_refitcheck.py) reads the actual ship from the pre-refit survey, checks the four removal rectangles and tests the exhaust clearance and ground stocks. Kilnway gave back four assemblers, 100 belts and 22 inserters to its own hub. The tanks needed three tiles at x5 alongside the original deck. The conversion left the three collectors, three crushers, 12 turrets and 31 panels in place.

The [ammunition order](kw_loadout.lua) exposed a mismatch between the old 100-magazine minimum and a capacity of 50 per rocket. The live replacement order brought the minimum down to 20. [The general stores helper](kw_cargo.lua) now caps each new delivery minimum at rocket capacity. The earliest play still records the original request.

Use [ice watch](kw_icewatch.lua) to change the center and right recipes according to material stocks. It waits for empty machines and hands. The permanent left station keeps taking oxide. At Nauvis the [fuel control](kw_fueltrim.lua) pauses the iron pickup above 16,800 oxidizer until the fuel tank reaches 16,000. It restores iron on departure. The travel check also requires 12 loaded turrets, 500 spare magazines, five repair packs and all three collectors.

## Oil approaches

At 9h09m55s there were 89 enemies in a group near (229,277), just beyond the east end of the original oil curtain. [Wing](five-wing.plan) issued 242 mine orders to turn the end north at x259–268 and cover the approach behind it. At 9h18m55s the next group numbered 106 near (126,350). [Jets](five-jets.plan) added 246 orders at the west turn, the wells and the steam road. Both passes used live port coverage, with no orders outside it. Inspect the **Oil defenses** tab and toggle the earlier mines to see the difference.

[Active contact checks](kw_ridge_contact.lua) refill only where enemy units are close to a legal site. [The offensive sweep](kw_assault.lua) stays on one cluster down to its last worm. The colony near (538,250) is beyond the maintained line. Keep it separate from the reports on the wells.

## Running the launch works

* [Deck shop](kw_deckmill.fk) connects two copper inputs to two cable machines, feeds four presses off the passing steel lane, and collects their output in three bins. The four presses provide 18 foundations per minute at full feed. The original three remain available. The copper wire from (305,−49) to (309,−46) joins the grid.
* [Magazine shops](kw_magazines.fk) use two copies of a module. Each basic magazine machine supplies three piercing-round machines. Combined capacity is 45 piercing magazines per minute. Join the grid from (360,125) to (356,130) at placement. That tie was made in Return in the recorded sequence. [The automatic supply extension](kw_magloader.fk) adds two iron pickups per basic machine and a shared copper and steel chest per piercing assembler. The checker removes each of 22 connections in turn and requires every broken version to fail. Only the 24 additional entities are issued.
* [Foundry orders](kw_foundry.lua) ask real construction bots to pick up from stocked furnaces on the silo network. They leave 16 plates in each tapped stack and use 140 idle bots as the dispatch threshold. [Machine top-ups](kw_restock.lua) use the same item request system. The first fixed pickup schedules sometimes met an empty stack or a full destination. The field audit reports those as short or refused orders.
* [Ballast](kw_ballast.lua) sends crusher byproducts down via the landing pad. The first pass also cleared accumulated iron. Relief mode leaves subsequent iron on board for white science. The pad itself went from one free slot to 55 after the three chunk orders in Escort. Monitor both inventories. [Armament](kw_armament.lua) checks actual gun inventories. A loaded gun here holds at least two piercing magazines.


## Rechecking the records

Run these from `C:/fk/ember` with the FK root on `PYTHONPATH`. The checks read local play records and saves from `../.game/ember-parallel`. They work while the planner is stopped.

```powershell
$env:PYTHONPATH='C:/fk'
python -B kw_advancement.py --south
python -B kw_advancement.py --home
python -B kw_advancement.py --flight
python -B kw_advancement.py --crossings
python -B kw_advancement.py --courier
python -B kw_advancement.py --courier supply729a cargo750a west772b
python -B kw_advancement.py --coal
python -B kw_advancement.py passage715b
python -B kw_refitcheck.py
```

The flight check reads the last counter before dismantling the white science machines, verifies each named save's timestamp and tests the archives. The crossing check reads the actual destination, gun inventories, hub stocks and pending construction. The courier check looks for both schedule changes, the intervening Vulcanus stop and the final location. Some recorded plans end with a warning for a conditional order that never fired, including spare furnace and chip orders when free red and blue circuits were scarce.

The seven direct placements in the inherited save remain part of its history. The earlier plan files now use robot orders for those four assemblers, two poles and one belt. [The launch record](ADVANCED-FIELD.md) lists the changes. The branch here began from the existing `kilnway_triplet525a`. The ship was assembled and repaired from delivered materials.
