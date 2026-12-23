# Kilnway in Nauvis orbit

Continue from `kilnway_triplet525a` at 8h44m55s. Open [the ground and orbital surveys](Kilnway-deck.html) or [the first launch survey](Kilnway-launch.html) to inspect the factory and its minefields. Select a district, show construction reach and move the pointer over a tile for coordinates. The survey covers x −380 to 590 and y −311 to 275. The launch map shows 5,029 mines. The later map shows 5,702. The game counts the whole surface, including the outermost placements.

Continue in the private `ember-parallel` game. Each row names the field record. Replace the leading `kw_` with `kilnway_` for its save. The save is written five seconds before the end of each recorded interval. Counts use the last sample in each record. Fixed structures exclude live mines, mobile robots and unbuilt requests.

| Field record | Plan | Fixed structures | Active mines | What the field showed |
| --- | --- | ---: | ---: | --- |
| kw_inlet326a | [Inlet](three-inlet.plan) | 16,557 | 3,326 | All six centrifuges and the first 100 fresh fuel cells |
| kw_campus340a | [Campus](four-campus.plan) | 17,959 | 3,318 | All 1,402 campus placements complete. Frames, batteries and motors in production |
| kw_basin361a | [Basin](four-basin.plan) | 20,889 | 3,435 | Both twelve-machine science rows, the eastern copper mills and rocket-fuel research |
| kw_exchange380a | [Exchange](four-exchange.plan) | 24,600 | 3,913 | Rocket fuel, concrete and both advanced science packs in production |
| kw_casting400a | [Casting](four-casting.plan) | 25,955 | 4,177 | Second ore field, 96-furnace steel works and 83 logistics robots |
| kw_copper420a | [Copper](four-copper.plan) | 26,253 | 4,357 | The eastern copper branch reached the central crossing. Four tiles unbuilt |
| kw_lake442b | [Lake](four-lake.plan) | 26,316 | 4,324 | First silo, landing pad and 48 platform foundations |
| kw_ascent460c | [Ascent](four-ascent.plan) | 26,336 | 5,179 | Kilnway in Nauvis orbit. The silo produced 82 parts during this leg. |
| kw_freight475a | [Freight](four-freight.plan) | 26,338 | 5,181 | Worker robot speed 3 completed. Kilnway reached 82 tonnes. |
| kw_deck485a | [Deck](four-deck.plan) | 26,337 | 5,171 | Three crushers, two furnaces and ten solar panels installed in orbit. Labs used the first 78 purple packs. |
| kw_rim497a | [Rim](four-rim.plan) | 26,338 | 5,181 | All 16 panels installed in orbit. Another 84 purple packs made. The missing pole was rebuilt by 8h06. |
| kw_oilguard522c | [Oil defenses and collector orders](four-oilguard.plan) | 26,338 | 5,859 | No losses except mines. Three collector orders in orbit, with a rocket ready on Nauvis. |
| kw_triplet525a | [Collector delivery](four-triplet.plan) | 26,336 | 5,853 | The rocket delivered all three collectors. Space science unlocked and the orbital science line was ordered. |

## Latest field report

Between the lake save and the final sample, the factory killed 1,985 biters and spitters. It lost 402 mines and one small power pole. The pole was replaced within a minute. The network has 1,201 spare mines. Worker robot cargo size 2 reached 63%.

The final sample at 8h45 shows 583 construction robots, 162 logistics robots and 78 roboports. The grid met full demand in the protected replay. There were 28 pending mine replacements, 11 turret orders and a second silo order. Consumption records show all 189 purple packs used and 156 of 651 yellow packs used. Fuel production reached 410 uranium cells.

The [three-collector request](kw_triplet.lua) dispatched the ready rocket after the automatic construction queue had stalled. At 8h43m15s the hub reported three installed collectors, zero pending and the manual order cleared. All three collectors left ground stock. This triggered space science. The hub finished with ten ice and 40 carbon. The 111.6-tonne platform remains in Nauvis orbit.

**Next flight.** Complete the pending science line with 82 belts, 12 inserters, eight long inserters and four tier 2 assemblers. Its initial order required 152 foundation tiles with 47 in the hub. The ground network had 64 more in stock at the end of the play. Keep supplying steel to the foundation presses. The landing pad already requests 600 white packs. Check actual carbon, ice and iron on each trip. The filter helper reported zero configured collectors despite all three machines operating. There are no white packs yet. Propulsion and armed transit to Vulcanus still need to be built and tested.

## What changed at the oil field

| Same 25-minute interval | Mines lost | Other entities lost | Rocket parts made |
| --- | ---: | ---: | ---: |
| Before reinforcement | 130 | 521 | 87 |
| With the new minefields | 148 | 0 | 87 |

Both runs start from `kilnway_rim497a`. In the [first comparison](four-mount.plan) a group of 15 reached (180,181) among the oil works at 8h32m55s. On [the same branch](four-catch.plan), a group of 14 reached (34,75) in the steam plant by 8h38. The map marks these two contacts. They are distinct observations, with no assumption that the groups were the same.

[Oilguard](four-oilguard.plan) starts the [mine orders](kw_oilscreen.lua) immediately. The outer line runs below the wells at y254–263. The next crosses y193–202 below the refineries. A four-row return runs along x128–137, with further lines below the coal and steam works. Of 702 sites, the first pass ordered 615 mines and skipped 87 occupied or unbuildable tiles. All remaining candidates were in construction reach. A second pass at 8h25 fills open sites. In the map, choose **Oil defenses** and toggle **Show mines at 8h17** for a comparison.

Run `python -B kw_advancement.py --oil` in Ember to compare the two branches at matching times. Run `python -B kw_advancement.py mount513b catch522a` for the detailed comparison records. Losses include repeated damage after reconstruction. The saved plans now use the revised collector placement check.

## Construction accounting

The planner builds a single named entity immediately. An early collector test left the three manufactured units in storage and skipped the rocket cost. Discard that test, `kw_mount504a`. [The mount helper](kw_rimfill.lua) checks the collector's physical fit with the leading edge over empty space, then places only ghosts. It also fills the narrow deck gaps behind the rim with foundation orders. The platform pays for all construction from its own inventory.

The inherited run also used direct single-entity pastes to replace four assembly machines, add two power poles and restore a belt. Those seven placements remain in the save history. For future replays the [mine assemblers](three-frontier.plan), [poles](three-clear.plan) and [silo feed](four-lake.plan) now use robot orders. The [replacement belt](kw_patchbelt.fk) has separate processing unit and electric engine nets. The modules were compiled and the plans parsed. The earlier hours were not replayed after those changes.

## Getting the platform supplied

* **Steel.** The logistics stock at the first launch showed 87 steel plates. More than 4,000 were sitting in full eastern furnaces. The freight plan draws from successive rows and resupplies the foundation presses. It produced 102 foundations, 118 rocket parts and 260 nuclear fuel cells in 15 minutes. The first two deliveries brought platform mass from 62 to 82 tonnes.
* **Processors.** In the launch survey, all 19 processor assemblers had green circuits and acid. Nearly all were waiting for advanced circuits. The northern red circuit rows were short of plastic. Supply coal to all three plants at (98,96), (102,96) and (106,96) with the existing construction network. Plastic reached 5,408 bars and processor production rose to 140 on the freight leg. The preceding 18 minutes produced 36 processors.
* **Equipment.** The asteroid collector and crusher assemblers each need 60 low-density structures for three crafts, with room for 50 at a time. A second delivery of ten to each site funded both third crafts. The hub builds automatically from cargo. The two rows of temporary belts establish foundation under the collector rim. Wait for them to stand before removing them and ordering collectors. The three collectors must face empty space.
* **Research.** The first 78 purple packs took worker robot cargo size 2 to 26%. The deck plan omitted the recurring deliveries of coal and steel and the emergency mine orders. The reserve kept power up, but the foundation presses ran out of steel. One small pole was destroyed at 8h05. The rim plan restores those orders, refills the steel presses, and supplies red circuits to the productivity module bank for purple science.

## First launch

The launch branch is saved as `kilnway_ascent460c` at 7h39m55s in the private game. The 7h40 report shows 78 roboports, 571 construction robots and 132 logistics robots. There are 1,200 spare mines. Eleven turret orders, 15 replacement mines and the second silo are still ghosts. The first silo and landing pad stand. The hub consumed its first ten foundations. The collectors, crushers and solar panels still need deliveries. Automatic construction requests are enabled.

The launch leg cost 98 mines and no other recorded losses. The swarm cleared the northern mill approach down to the last worm. An outlying colony near (538,250) is beyond current coverage, along with enemies farther north, south and east. Keep the screen supplied. [Outreach](four-outreach.plan) is an optional fragment for adding five relays during a future attack. Leave it out of the launch run.

The first launch test lost power when fuel ran out. The successful replay replenished the reactor, its reserve chest and the boiler bank. The grid held at full supply from 7h26 through 7h40. The final reading showed 14 cells in the reactor and 60 in the nearby chest. Check the fuel feed before the next long run.

Cumulative production reached 651 yellow packs, 78 purple packs, 100 uranium fuel cells, 96 platform foundations and 88 rocket parts. The labs used 112 yellow packs. Worker robot speed 3 was at 74%. No white packs had been made.

Replay details for the earlier records are worth keeping. A campus wire to an absent pole was dropped and the connection made later with the flight stock. The exchange connection at y −36 was corrected to y −35 during casting. The southern relay in the lake plan has its own file, `kw_lakeguardpost`, distinct from the uranium works.

## Why these connections matter

* **Circuits.** Both board banks were built and starved. At (105,49) and (143,59) ordinary belts still occupied the planned taps. The exchange order swaps them for splitters. [Copper West](kw_copperwest.fk) then shares a full smelter output between low-density structures and the common copper feed. Its [splitter net](kw_coppertee.fk) and three routed sections bring plates from the east to (151,7). Four belt ghosts remained at (167,−59) through (167,−56). The [underpass](kw_burrow.fk) uses the reachable ends and delivered copper past both ends in the recorded field.
* **Launching.** The first silo needs 200 processors. Finished boards had accumulated on the long feed to the empty launch sites and on the yellow science belt. The lake plan picks up those loaded sections, feeds the silo assembler and restores the routes. The first silo at (297,76) can use the material at the second site while the second silo is still a ghost. The stock on the belts is separate from the logistics count.
* **Defense.** The northern and southern attacks use [50-mine waves](kw_assault.lua) with checks on actual transmitting cells and idle construction robots. The first test of reaching several distant colonies together exhausted the reserve. The selected lake branch recovers spent assault fields, clears replacement jobs near (279,269), and establishes the southern relay before opening the northern fight. A group of 56 got as far as (251,189) during that change. The swarm rebuilt the damaged science rows. [Four rows of mines](kw_goldsill.fk) now run across the approach. On a fresh run build this screen before clearing the old southern jobs.
* **Auditing.** Run `python -B kw_advancement.py` in Ember with `PYTHONPATH=C:/fk`. This reads the saved records without running the game. `python -B kw_copperwest.py` recompiles the four copper nets and the underground crossing from the casting survey and tests cuts in each routed segment. Use `python -B kw_front.py <unique-record> --play <file.plan>` for new plays on the private server.
