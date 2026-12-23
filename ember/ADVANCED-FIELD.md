# Kilnway after the uranium works

Open [the launch survey](Kilnway-launch.html) to inspect the factory and its minefields. Select a district, show construction reach and move the pointer over a tile for coordinates. The survey covers x −380 to 590 and y −311 to 275. It contains 5,029 mines. The game counts the whole surface, including the outermost placements.

Continue in the private `ember-parallel` game. Each row names the field record. Replace the leading `kw_` with `kilnway_` for its save. The save is written five seconds before the end of each recorded interval. Count construction separately from live land mines, mobile robots and unbuilt requests.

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

## First launch

Load `kilnway_ascent460c` at 7h39m55s in the private game. The 7h40 report shows 78 roboports, 571 construction robots and 132 logistics robots. There are 1,200 spare mines. Eleven turret orders, 15 replacement mines and the second silo are still ghosts. The first silo and landing pad stand. The hub consumed its first ten foundations. The collectors, crushers and solar panels still need deliveries. Automatic construction requests are enabled.

The launch leg cost 98 mines and no other recorded losses. The swarm cleared the northern mill approach down to the last worm. An outlying colony near (538,250) is beyond current coverage, along with enemies farther north, south and east. Keep the screen supplied. [Outreach](four-outreach.plan) is an optional fragment for adding five relays during a future attack. Leave it out of the launch run.

The first launch test lost power when fuel ran out. The successful replay replenished the reactor, its reserve chest and the boiler bank. The grid held at full supply from 7h26 through 7h40. The final reading showed 14 cells in the reactor and 60 in the nearby chest. Check the fuel feed before the next long run.

Cumulative production reached 651 yellow packs, 78 purple packs, 100 uranium fuel cells, 96 platform foundations and 88 rocket parts. The labs used 112 yellow packs. Worker robot speed 3 was at 74%. No white packs had been made.

Replay details for the earlier records are worth keeping. A campus wire to an absent pole was dropped and the connection made later with the flight stock. The exchange connection at y −36 was corrected to y −35 during casting. The southern relay in the lake plan has its own file, `kw_lakeguardpost`, distinct from the uranium works.

## Why these connections matter

* **Circuits.** Both board banks were built and starved. At (105,49) and (143,59) ordinary belts still occupied the planned taps. The exchange order swaps them for splitters. [Copper West](kw_copperwest.fk) then shares a full smelter output between low-density structures and the common copper feed. Its [splitter net](kw_coppertee.fk) and three routed sections bring plates from the east to (151,7). Four belt ghosts remained at (167,−59) through (167,−56). The [underpass](kw_burrow.fk) uses the reachable ends and delivered copper past both ends in the recorded field.
* **Launching.** The first silo needs 200 processors. Finished boards had accumulated on the long feed to the empty launch sites and on the yellow science belt. The lake plan picks up those loaded sections, feeds the silo assembler and restores the routes. The first silo at (297,76) can use the material at the second site while the second silo is still a ghost. The stock on the belts is separate from the logistics count.
* **Defense.** The northern and southern attacks use [50-mine waves](kw_assault.lua) with checks on actual transmitting cells and idle construction robots. The first test of reaching several distant colonies together exhausted the reserve. The selected lake branch recovers spent assault fields, clears replacement jobs near (279,269), and establishes the southern relay before opening the northern fight. A group of 56 got as far as (251,189) during that change. The swarm rebuilt the damaged science rows. [Four rows of mines](kw_goldsill.fk) now run across the approach. On a fresh run build this screen before clearing the old southern jobs.
* **Auditing.** Run `python -B kw_advancement.py` in Ember with `PYTHONPATH=C:/fk`. This reads the saved records without running the game. `python -B kw_copperwest.py` recompiles the four copper nets and the underground crossing from the casting survey and tests cuts in each routed segment. Use `python -B kw_front.py <unique-record> --play <file.plan>` for new plays on the private server.
