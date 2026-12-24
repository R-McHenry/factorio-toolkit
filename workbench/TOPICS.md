# Factorio Toolkit: topics

## Built, waiting to be merged

All of it is on the branch `claude/rails` (0.5.0.dev7, on `main` 0.4.2); the test benches and documents are in its `workbench/` folder.

- **Interfaces and mating in the `.fk` language**: `interface`, `plug`, `socket`, standing a module by its faces, and `length=fit`. Examples in `examples/mating`.
- **Modules that take any bus** (`belts.fk`): straight, turns and steps to the side, one of each for every interface. Placed against a face they take that face's bus.
- **Sushi crossings as library parts** (`sushi.fk`), with splitters (a small ring of its own) and without (four belts, one giant loop). Without
  splitters, a closed block of roads makes a second loop that never mixes; one splitter crossing on the block joins them.
- **A design with an error in its source is no longer called complete**, and a face that meets nothing is named.

## Built: train networks, tree and brick wall (`networks/`, `examples/rails/tree.fk`, `wall.fk`)

- **Both are built from library parts.** In the game, trips a minute on tiles of track: tree 34 on 1143 for 12 stations, 44 on 2539 for 24; wall 35 on 2613, 62 on 6005, and 94 on 12919 for 48.
- **The tree takes half the track or less, and ends near 80 trips a minute.** The wall carries more from about 24 stations on.
- **On factory blocks of any size** the study's wall needs a circuit so that the two stops of a station share one booking; without it the tree carries more, too.
- **The game frees a station when its train has left the block the stop is in.** A signal half way along a bay locks two trains for good; the judge warns.
- **Left:** a tree or wall laid round given factory blocks by a script (the studies have planners for it), a shared booking for two stops, longer trains.

## Built: bigger train intersections (`junction/`, picture `junctions2.png`)

- **Two tracks each way pays off.** The flat 42-tile four-way passes about 65 trains a minute (sd 4), against about 40 for the best one-track design.
  Its lane change should stand at least 28 tiles before the junction; with none it drops to 46. The two-track T passes 56.
- **One track each way tops out at about 42 to 48** with mixed routes: the first train in line waits for a busy way out and holds the rest up.
- **Raised four-way:** works, with no crossings at all (42 of 66 pairs of routes at once), in 106 or 90 tiles. With mixed traffic it is no faster than the
  flat 54; it gains 22 to 29 % only when nearly all trains go straight on or all turn left.
- **Lock-ups:** the signals added none wherever the search finished, and 45 minutes at full load in the game had none. The two-track 42 with four trains
  taking any way was stopped unfinished; two of the bigger ones were not searched that far; more than four trains was not tried.
- Earlier numbers corrected: the T passes 40.5, the 38 passes 35.8, the 54 passes 40.1.
- New parts with the matching port: a straight, a bend, one track to two, and a lane change.
- **Left:** a raised one with two tracks each way (about 90 a minute, a guess), other trains than the one 21-tile type.

## Built: trains in the toolkit (branch `claude/rails`)

- **Junctions are designed by the toolkit.** A module is a box, its rail ports anywhere on the edge, and one line, `track main: n, e, s, w`. The compile lays the
  track, picks shapes that let the most trains through at once, and stands every signal, inside too. One-way lines leave out turns nobody needs.
- **Better than the hand-made ones:** four roads in 30 tiles with every pair of ways there can be at once, 49.5 trains a minute in the game, against 23.6 for the
  old one of that size and 40 for the old 54-tile one.
- **A library** (`rail.fk`): Straight, Bend, Loop, Cross, Tee, Over, Split, Branch, Branches, Fork, Forks, Ends, EndRight, EndLeft, EndBoth, Station, Load, Unload. No rail is written in any of them.
- **Cargo:** Load and Unload join a train to a belt. `train.lua` asks for trains by plan lines, and robots build them from storage with fuel and orders.
- **Measured with trains running:** `fk oracle trains` counts arrivals and says what holds trains up; `fk oracle measure --put ...` gives a design's rates with
  its trains. One train carried 8 ore a second as asked, 11.7 at the most, over a short road.
- **Shorter double track:** roads may run at 22.5 degrees. Cheaper on all 21 test fields it could do before, by 0.8 to 9.4%, and one more field solved.
- **A fault found:** a signal beside a curve fits or not by the way it faces. The old table missed that; 9,334 places now agree with the game.
- **Left:** two tracks each way, raised track, ports at an angle, stations for longer trains, trains as part of the design
  (which train serves which station) instead of plan lines.

## Built: drawing a layout without the game (`fk draw`, branch `claude/rails`)

- An SVG plan of any layout: machines with recipes, belts with direction and net, hands, rails, signals, stations, modules by name. `--blocks` colours rails by signal block.

## Built: scripts that write factories (`scripts/author.py`, `scripts/arrange.py`)

- **A module from a recipe and a rate**, and **a whole factory from what is wanted**: recipes, modules, places and roads, as source the player reads and changes. All 330 recipes a
  machine can make in the plain game compile complete. In the game: red and green up to 120 a minute each, red, green and blue 30 each, production science 15, all as asked.
- Works on Bob's and Angel's with the same code. **Left:** raw things from sides other than the west, two things on one road, recipes that take their own product.

## Built: planning scripts (`scripts/ways.py`, `scripts/timeplan`)

- **Which machine, modules, beacons and quality** to use for a recipe, at any price of time, energy and ground. The core counts modules and beacons as the game does now: 240 random
  machines agree; the old rule had the speed wrong in 147 of them.
- **A timetable for a goal from any start:** what to build, research and make, minute by minute, each plan checked step by step against the game's facts.
- **How fast a base is built follows from its robots** (`workbench/robots`, measured): a flight for each thing, and roboports to charge them. From the kit, 20,000 processing units take 1:28 with the plan
  free to make robots, 2:43 with the first 50. The kit has no player's hands, and the plan knows that.
- **Attacks are paid for** (`workbench/attacks`, measured): what of its pollution reaches a nest comes back as biters, and the plan makes the mines and rounds that stop them. On 20,000 processing units it changes the time by a few
  minutes at most.
- **Left:** quality, other planets and nuclear power in the timetable, places on a map, a player who has to walk.

## Built: land mines first (`docs/LANDMINES.md`, `fk help mines`)

- Four rows of mines alone, 3 raw units a tile, stopped every wave of 200 up to evolution 0.7, and ten in a row with robots behind. The brief has the tables, the usual doubts and the limits.

## Running: combat (`claude/combat`, a session of its own)

- Waves of biters against walls of many designs, measured in the game, and in the toolkit a way to spawn waves and a few measured wall defences. Its brief is `combat/BRIEF.md`.

## Built: finely signalled train intersections (`junction/`)

- An algorithm places the fewest chain signals that let the most routes run at once. Model and game agreed on every pair of routes.
- **T, 30 tiles:** 6 signals reach the most its track allows; 24.7 trains a minute became 37.8.
- **Four-way, 30 tiles:** signals cannot help it, because its left turns leave no room for any. It needs longer legs.
- **Four-way, 38 tiles:** 8 signals, 22 of the 26 pairs its track allows, 34.6 trains a minute against 23.0.
- **Four-way, 54 tiles:** 24 signals, all 26 pairs, 39.4 against 20.8.
- The signals add no lock-ups on a ring of four Ts, in the model. The four-ways have not been searched for lock-ups.
- **Next:** routing the track automatically (today it comes from one family of shapes set by numbers), two-way track inside.

## Running

- **Keystone, a run planned from both ends** (goal in `GOAL.md`, facts and setup in `REFERENCE.md`; the first brief is `KICKOFF.md`, and `KICKOFF-REVIEW.md` says what was wrong with it): its own cloud session, with its work on the branch `claude/keystone-run`.
  The goal is the whole plan: any part of it can be worked on at any moment, reasoning from both ends, then it is played once.
  It decides by itself when the plan is ready. Restarted on December 23 with a new brief, and on December 24 with a five-sentence goal and its earlier work to read; the branch `claude/keystone` holds the few minutes
  of the first start and can go.

## Open

- **Deadlock guard: built and tested, and not needed in normal running** (`guard/`). An earlier premise was wrong: the game keeps a station's
  slot taken until the train has left the bay, so ordinary running never reached a lock-up. One wire per station covers the odd cases (a train
  switched to manual, a stop rebuilt). The dead states counted in `railkit` rest on the wrong premise and need a recount.
- **Stackers and single-headed trains** as `railkit` modules.
- **Router fault still there:** ports one row off are joined by a long detour and called complete.
- **Universal belt router:** a core that knows only sources, destinations, obstacles and belt physics.

## Started: search through modules (`modroute/`)

- A search whose steps are modules: road pieces and whole factories. Asked for red and green science at a rate, it writes the small modules, places
  them, and the toolkit lays the belts. In the game it made exactly what was asked.
- It packs its own answers into bigger modules and uses those one level up: four times the science worked the first time that way, and not at
  all from the small ones.
- **Done on Bob's and Angel's (`overhaul/`):** red and green science from raw ore, 12 and 15 a minute in the modded game, every machine used. It
  chooses recipes, leads by-products away and handles fluids; with the usual copper ore taken away it found another way to copper.
- **Not there yet:** a factory of its own *large* modules compiles one road or pipe short there; by-products are led off, not used; recipes that need some of their own
  product are left out. Seablock does not load on the current Bob's and Angel's.
- **Double track as a test of the general router: passed** (`parts.py`, `railparts.py`). The core knows no rails, only parts and ports. With the
  parts of the dedicated router: the same track on 20 of the 21 fields it can solve, equal cost on the other. With 185 parts found by itself: cheaper on
  all 21 (up to 8%), and it solved one of the 3 fields the dedicated router calls closed. All 22 tracks were accepted by the game. It is slower on open fields.
- **Further out:** a program that plays Factorio by itself.

## Started: planning a whole game over time (`timeplan/`)

- **A factory that builds itself, as one linear program:** at each moment, how many machines stand and what they run, all from one stock.
  Runs on the base game, to a rocket. Machines are real numbers, nothing has a place, belts take no time.
- **Kinds of run:** a person, a robot swarm and a scripted run place at very different speeds, so that is a setting. Also run with no build time and free
  movement: the limit of production alone.
- **Belts without a layout:** a proven least number of belt tiles for a block of machines, and a second limit from carrying items over a distance.
- **Later, a discrete version:** whole machines, and every inserter at every machine counted as part of the plan.
- **Next, Space Age:** every machine, quality, module and beacon choice is one more *way* to make a thing, and the program can weigh thousands of
  ways at once. What it cannot weigh (order of research and planets, what to skip) goes to a random search on top, which keeps the best plan of
  each kind instead of one best plan.
- **Measured (`ways/`):** beacons, modules, machines and quality. The formula fits 300 random set-ups in the game. For the EM plant a rare one beats a legendary one on
  solar power for good, and on coal until legendary has run about a day (an hour, late in the game); assemblers and foundries are worth
  taking to legendary. Millions of combinations a recipe come down to a few hundred or thousand worth offering to the planner. Joined to the time plan in `plan2/`, below.
- **The link to space:** the program puts a price on every item at every moment; the module search could use those prices, and hand
  back real modules with their real size as new ways.

## Built: the time plan with modules, beacons, better machines and quality (`plan2/`, pictures `worth.png`, `story.png`)

- **One rocket** (half a second a thing placed): 89.9 minutes with modules, 92.6 without. Beacons and assembler 3 add nothing. At one a tick, 42.9 and 43.4.
- **200,000 processing units:** 400 minutes with none of them, 382 with modules, 337 with beacons, 313 with assembler 3, 290 with quality up to rare.
  EM plants from a guessed Fulgora trip, without quality: 247, or 260 with the trip twice as long and the metal four times dearer.
- **The order of technologies matters most:** 106 minutes in the first order, 90 in the best, with the same choices. A choice can only be priced once the order is good.
- **The random search over kinds of plans did not beat plain improvement;** it was hardly tested (three seeds, 270 seconds each).
- All times are plans that hold, not bounds. Every quoted plan was solved and checked again.
- **Left:** quality together with EM plants (the solver gives up), the order of technologies for the large goal, whole machines, ore that runs out,
  the one-beacon-for-twelve layout tried on ore. The time one base takes to build another, from Keystone's trials, is a real number to check it against.

## For Rory

- Push Tern's folder. (The newest toolkit, 0.4.2 with the Linux update, is on `main`; `claude/rails` sits on it, tested, with the other branches merged in.)
- Say when `claude/rails` may go into `main`. It holds everything built here. It calls itself 0.5.0.dev7.
- Decide whether to save this setup for future sessions.
- Voice bot and local MCP servers: at the computer, update the Claude app and check its Remote Control settings
  (Settings, Claude Code, Remote Control). Its four folders are listed, but not offered to cloud sessions yet.
