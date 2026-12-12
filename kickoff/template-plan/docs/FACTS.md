# Game facts

Factorio 2.1 Space Age on a headless server, as the toolkit plays it. The figures were read from the
game's data or measured in plays on 2.1.24 and 2.1.25 from a start like this folder's; the planner
here runs 2.1.27. A fact about this map's ground is in `game\map.terrain.json`, not here.

## The kit

- **At tick 0, standing:** one roboport with 50 construction and 50 logistic robots, 6 solar panels,
  2 accumulators and 7 medium poles; the kit spider (a spidertron with two personal roboports in its
  grid), with up to 10 of the 50 construction robots moved into its trunk (`docs\SPIDER.md`).
- **In the kit chests:** 5 roboports, 3 assembling machine 1s, 93 medium poles, 10 storage, 10
  requester, 10 passive provider and 1 active provider chests, 1 iron chest, the nuclear reactor, 100
  uranium fuel cells, 8 heat exchangers, 10 steam turbines, 30 heat pipes, 4 offshore pumps, 200
  iron and 200 copper plates, 400 iron ore, 400 copper ore, 200 coal, 200 stone, 200 belts, 20
  undergrounds, 10 splitters, 50 inserters, 20 long-handed and 20 fast inserters, 200 pipes, 10
  burner mining drills. No stone furnaces and no wood.
- **Researched at tick 0:** electronics, steam power, worker-robots-speed-1 (+35%) and
  worker-robots-storage-1 (a robot carries 2 items). Recipes open: belt, inserter, burner inserter,
  small pole, pipe, pipe to ground, stone brick, stone furnace, lab, gear, cable, circuit, wooden and
  iron chest, burner drill, offshore pump, boiler, steam engine.
- **Requester, buffer and active provider chests open with `logistic-system`,** which takes space
  science: the kit's 10 requesters and 1 active provider are all there are until then. Storage and
  passive provider chests open with construction robotics.
- **The kit's iron:** 200 plates and 400 ore. With nothing mining, a robot-fed opening has spent its
  plates by about 0:06, its coal by about 0:08 and its ore by about 0:10. Before the first electric
  drill, iron is the kit's 600 plus what the burner drills mine.
- **The plant** (`game\plant.fk`: the reactor, one heat exchanger, two turbines, a pump) gives about
  10 MW. Each further exchanger gives 10 MW more; the kit holds enough for 40 MW. The reactor takes
  about 3 minutes to reach 500 degrees after its first cell; until then the 6 solar panels (360 kW at
  noon) carry everything, the roboport takes most of it, and almost nothing crafts.

## Mining and smelting

- Electric mining drill: 30 ore a minute, 90 kW, a 5x5 mining area. Burner drill: 15 a minute on
  its own coal.
- Starter patches hold about 450 to 600 ore a tile. A drill in a double row has about 6,000 ore to
  itself, about 3 hours of mining; patch edges are ragged (5 of 42 drills along one edge stood on no
  ore).
- A drill ghost on a chunk not yet generated is refused; the paste's other ghosts generate it, and a
  second paste lays the rest.
- Stone furnace: 18.75 plates a minute, 90 kW of fuel (1.35 coal a minute). 24 stone furnaces make
  450 a minute, one full yellow lane of ore.
- Steel: 5 iron plates, 16 s; 3.75 a minute in a stone furnace, 7.5 in an electric furnace. One
  electric iron furnace (37.5 plates a minute) feeds exactly one electric steel furnace.
- A furnace sets its recipe from the first item it gets. Its output slot holds 100 plates, which
  hides a limit downstream for about 10 minutes.
- 140 stone furnaces burn 189 coal a minute. 48 furnaces on 2 coal drills (60 coal a minute) ran
  iron at only 153 to 273 a minute.

## Machines and recipes

- Crafting speeds: assembler 1 0.5, assembler 2 0.75, assembler 3 1.25; chemical plant and refinery
  1.
- Crafting times: gear, cable, belt, inserter, assembler 1 0.5 s; circuit 0.5 s; electric drill 2 s;
  lab 2 s; red pack 5 s; green pack 6 s; robot frame 20 s.
- Rates measured per maker: gears on an assembler 1 30 a minute (27 with a plain hand); a belt maker
  with its own gear maker 120 belts a minute, sharing one 60; red packs on an assembler 1 6 a minute;
  green on six assembler 1s 30 to 36 a minute; a circuit maker 20 a minute on an assembler 1, 30 on
  an assembler 2, and one cable maker is worth 40 circuits a minute; robot frames 2.25 a minute on an
  assembler 2; batteries 15 a minute in a chemical plant; engines and electric engines 4.5 a minute
  on an assembler 2.
- An assembler with nothing taking its output stops after about 4 products.
- An assembler pasted with a locked recipe takes about two crafts of ingredients and starts when the
  research lands. An item request on it fails.
- Changing a machine's recipe where it stands loses what was in the machine, and its input inserter
  keeps holding the old ingredient and stands for good. Taking that inserter up and laying it again
  clears it.
- Per unit, in plates (steel counted as 5 iron): red pack 2 iron, 1 copper; green pack 5.5 iron,
  1.5 copper; electric drill 23 iron, 4.5 copper; assembler 1 22 iron, 4.5 copper; lab 36 iron, 15
  copper; blue pack 12 iron, 7.5 copper, 3 plastic, 0.5 sulfur.
- Advanced circuit: 2 circuits, 2 plastic, 4 cable, 6 s. Engine: 1 steel, 1 gear, 2 pipes, 10 s.
  Electric engine: 2 circuits, 1 engine, 15 lubricant, 10 s. Battery: acid, iron, copper in a
  chemical plant, 4 s. Plastic: 20 gas and 1 coal make 2 in 1 s; sulfur: 30 gas and 30 water make
  2 in 1 s; a chemical plant makes 120 a minute of either.
- **The flying robot frame:** 1 electric engine, 2 batteries, 3 circuits, 1 steel, 20 s. A
  construction robot is a frame and 2 circuits; a logistic robot a frame and 2 advanced circuits.
  In all, a construction robot is 2 steel, 6 iron, 2 copper, 7 circuits, 40 acid and 15 lubricant;
  200 frames need 200 steel, 200 engines, 400 batteries, 600 circuits and about 3,000 lubricant.
- Roboport: 45 steel, 45 gears, 45 advanced circuits.
- Measured alone on the lab surface: frames 2.02 a minute on an assembler 2, engines and electric
  engines 2.70, batteries about 14.7 per chemical plant, sulfur 39 and acid 328 a minute per
  chemical plant, chemical packs 3.99 per assembler 2. Two frame, two electric-engine and two engine
  makers with one battery, acid and sulfur plant make 50 frames in about 15 minutes.
- What output costs to build, in plates (recipes summed): an ore cell of 8 drills and 10 furnaces
  with its belts and hands about 385 iron and 75 copper for 240 plates a minute, about 2 minutes of
  its own output; a red maker (assembler 1 and hands) 30 iron and 7.5 copper for 6 a minute, a green
  maker the same for 5; a blue unit (3 blue and 3 engine assembler 2s, 3 advanced-circuit assembler
  1s, steel, plastic) about 600 iron and 100 copper for 10 blue a minute; oil (pumpjacks, refinery,
  pipes) about 500 iron and 80 copper once; the frame chain about 650 iron and 110 copper.

## Belts and inserters

- A yellow belt carries 7.5 items a second a lane, 15 a belt; red 30, blue 45, turbo 60.
  Undergrounds reach 5, 7, 9 and 11 tiles by tier.
- A drill drops on the belt's near lane, an inserter on the far lane. A belt into the side of an
  underground entrance loads one lane. A splitter takes nothing from its sides, and no splitter
  network moves items between lanes. An inserter dropping onto a belt turn from the outside fills the
  inside lane; a long-handed one from the inside fills the outside lane.
- An underground pairs with the nearest facing one on its line: a new tunnel in line with standing
  ones can cut a trunk.
- Hand rates chest to chest, at hand size 1: plain 0.83 to 0.87 items a second (about 50 a minute),
  long-handed 1.2, fast and bulk 2.5. A plain hand caps a maker at about 50 items a minute: plain
  hands held a cable maker to 48 a minute where fast ones gave 120, and a drill maker to 5 drills a
  minute.
- Dropping onto a moving yellow belt a fast inserter at hand 3 gives 75% of its chest rate.
- `inserter-capacity-bonus-1` raises only the bulk inserter's hand; `-2` adds 1 to every inserter.
- An inserter feeding an assembler picks only what the current recipe takes. One at a chest takes
  whatever the chest holds unless it is filtered (every inserter has 5 filter slots).
- An inserter's logistic condition counts storage and provider chests, not requester contents, and
  a hand with one outside every logistic area never moves.

## Robots and roboports

- A roboport's logistic area is 50x50, its construction area 110x110. Networks join only where the
  logistic areas overlap (two roboports 54 tiles apart stayed apart, the far one with no robots).
  Growing a network outward needs each roboport within about 50 tiles of the last; a lattice pasted
  at about 96 tiles apart never grew past its first ring.
- An unpowered roboport is in no network; ghosts outside a powered network's reach are never built;
  robots in dark roboports never rebuild the poles that cut them off.
- A roboport draws 50 kW, and up to about 5 MW while it charges robots. Eight solar panels do not
  carry one roboport charging 50 robots.
- A roboport holds its robots as items: taking one up takes its robots with it.
- A robot flies about 4 tiles a second with the tick-0 bonus and carries 2 items.
- 50 construction robots build about 70 to 90 entities a minute (about 130 beside the stock, about 70
  at about 100 tiles from it); build rate scales with robot count, about 1.2 to 1.4 entities a
  minute a robot. 2,000 robots built 43,755 entities in 26 minutes.
- 50 logistic robots carry about 85 items a minute over a 130-tile hop and about 300 a minute over
  short hops. Robot-fed requesters 110 to 140 tiles from the plates had all 50 logistic robots busy by
  about 0:12 to 0:19.
- Construction robots fly item requests (2 items a trip) into chests and machine slots; on a
  requester they fill it while the logistic robots are busy.
- Robots do not build the oldest ghost first: one belt ghost waited 10 minutes under 733 newer
  ones. A ghost on a cliff, or overlapping an entity, traps a robot and the ghosts behind it.
- Deconstructed items go to any storage chest already holding that item, however far. A chest
  marked for deconstruction does not count as stock. A chest one tile outside every logistic area
  is never served. Unfiltered storage chests fill with anything.
- A stock gate never fires while ghosts take each item as it is made; a gate on items made does.
- The `robot_attrition` mod runs in this game at its default settings. In a large game it crashed
  about 111 logistic robots a game hour with about 1,600 busy; networks with 50 or fewer busy robots
  had none.

## Power

- Draw: drill 90 kW; assembler 1 75 kW, assembler 2 150 kW; electric furnace 180 kW; lab 60 kW;
  chemical plant 210 kW; refinery 420 kW; beacon 480 kW. 9 assembler 2s drew 1.4 MW, 12 labs 0.7 MW,
  16 drills with 24 furnaces' inserters 1.8 MW, 10 roboports charging up to 4 MW for minutes.
- A reactor is 40 MW (+100% for each touching reactor); a heat exchanger 10 MW; a turbine 5.8 MW. A
  fuel cell lasts 200 s at full burn; a plant at about 20 MW burned 8 to 10 cells an hour.
- An offshore pump needs ground under it and two water tiles ahead; on grass it reads working and
  pumps nothing.
- Medium poles: supply 7x7, wire 9; in 2.1 they take copper cable, and their recipe needs steel and
  `electric-energy-distribution-1` (green science). Small poles need wood, which comes only from
  trees. A pole holds 36 to 40 copper wires by blueprint.
- A base on one pole tree loses most of its draw to one lost pole.

## Research

- `automation` is a trigger technology: crafting a lab researches it, and that unlocks red packs.
  Nothing else is researched until a lab stands with red packs. `oil-processing` triggers on a
  pumpjack mining crude and cannot be queued.
- The queue holds 7. A technology at the head with no packs coming stops every lab.
- Costs: `logistics` 20 red x 15 s; `electric-mining-drill` 25 red x 10 s; `fast-inserter` 30 red x
  15 s; `electric-energy-distribution-1` 120 red and green x 30 s. `fk sim game research` lists
  what can be researched and what each costs.
- From automation-2 to chemical science is 875 units: engine 100, fluid handling 50, oil gathering
  100, plastics 200, advanced circuit 200, sulfur processing 150, chemical science pack 75.
- Robotics is 75 units of red, green and blue after electric engine and battery; construction
  robotics 100 x 30 s; robot speed 2 100 x 30 s.
- After chemical science 52 technologies remain to the end of Nauvis's tree: 11,595 red, 11,595
  green, 9,475 blue, 2,625 production, 400 utility and 1,400 space packs.
- `cliff-explosives` takes metallurgic and space science: no cliff on Nauvis goes before then.

## Oil

- Advanced oil processing: 100 crude and 50 water make 25 heavy, 45 light and 55 gas in 5 s; a
  refinery takes 1,200 crude a minute. On basic processing one refinery makes 540 gas a minute from
  1,200 crude.
- A refinery needs 10 bricks.
- 60 plastic a minute fed five advanced circuit makers about 30 advanced circuits a minute.

## The planner

- A play is deterministic: the same plan from the same save gives the same log, tick for tick.
- A play's waits look every 10 game seconds and at each `at` time.
- `fk sim play` returns within 30 s and the play goes on in a process of its own; one play runs in a
  sim folder at a time; a play goes on after its shell stops, and `fk sim stop` ends it.
- Speed: with `speed 100` in the plan, a 10-minute play takes about 35 s of wall time on the
  laptop, a 1-hour play about 10 minutes. Without a speed line the game runs at speed 1, about
  real time; a late-game sim runs about 400 ticks a second alone. Three sims side by side ran 135 ticks
  a second each against about 114 alone.
- A paste's bill, stock and material lines are reports and stop nothing.
- `fk capital` (and the `game capital:` line a play logs) prices everything the base owns in raw
  units (an iron plate 1, an assembler 2 54). Working: machines by their share of the time running,
  robots in the air, researched technologies whose unlocks are in use. Idle: every item anywhere,
  machines that stood, robots in roboports. Belts, inserters, poles, pipes, chests, roboports and
  power are left out of both, so its machine figure understates what a base built. At 0:10 the kit
  read 38k raw units, 26k of them items in its chests and 3.7k its 100 robots.
- Lua output through RCON is cut at about 200 characters; a read can write
  `sim\write\script-output\*.txt` instead.
