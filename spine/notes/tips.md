# Tips from Rory (given at the start; reconcile with experience in "My words" below)

- One bus with an open end: producers and smelters load it at one end, a long spine runs from there, thin
  factories (ribs) line up against it, inputs and outputs on the end that meets the spine. More of a resource
  goes in at the head and reaches everyone. Survey, pick the corridor first: which items, order, belts each,
  gaps, slot width, which end extends, which side widens. Leave more room than seems needed.
- Ribs are little factories. The bus carries what many ribs need (plates, steel, circuits, plastic); a rib
  makes its own intermediates. Several belts of one material are one balanced group.
- Modules and nets: a rib once, as a module with parameters and ports; `Stack` for rows; nets for joins,
  so a move is a recompile.
- Circuits for decisions that repeat: mall limits (logistic condition on the output hand is simplest),
  reactor fuel on temperature, cracking on tank level, heavy consumers wait for stock. stock.fk.
- Sushi where many items go in small amounts: science past every lab, a mall loop, asteroid chunks. Count
  the belt and limit each item by circuit. Bulk on ordinary belts. Measure its rates in the sim.
- A short plan: paste a district, wait on something meaningful, paste the next; triggers and parallel
  tracks. Many carry/turn/at lines for one machine means a belt or circuit is missing (first minutes excepted).
- The ground matches the design: change the design, compile, paste over; `decon --dropped FILE --of NAME` (without the name it takes every paste that shares one pole with the file); `fk compare`.
  The starter is scaffolding, out of the way, taken out when replaced.
- Rework is cheap; awkward to add to = look at the structure first. If it would not draw as a pretty SVG, it
  has debt. Look at the whole base this way at each milestone.
- Order: starter; survey and conventions; head, smelters, belt-fed mall; red and green on the lab belt and
  near nests mined out; oil, plastic, blue, robots' own rib, starter out, mine perimeter; lasting power,
  modules and beacons; purple, yellow, silo, space science; Vulcanus, Fulgora, Gleba by the same
  conventions; Aquilo; a ship for the edge.
- Game time is free. Construction robots build; logistic robots sparingly; belts and inserters move items.
- Nests: ~20 robots at once with landmines, in rounds, no ghosts elsewhere. Later a mine perimeter within
  construction reach, mines and repair packs stocked by the mall.
- Fuel one cell at a time under 650 degrees; measure the cells burnt under light load.
- Replay `from start` at each milestone. A save is a test aid, never the product.

# My words
(the diary, newest last; what holds is drawn together in `standards.md`)

- Count robots' trips before anything else. A chest ordered out goes with all it holds: 4,000 plates in a scaffold
  chest cost more trips than the 700 machines round it. So full chests stay, as the
  depot's. A build is slow because of what the robots carry, not of how many there are (`lua/robots.lua`).
- A limit on one item of a mixed belt stops the belt: whatever has reached its limit stands at the end and blocks the
  rest. Limit where the item gets on, or let the end take everything.
- A take-out is drawn as carefully as a paste. Rectangles go round what stays; `check_plan.py` walks the plan on
  paper and names each piece that a take-out removes and a later paste puts back as it was, each paste that lands on
  something, and each pole with no way back to the plant. Four belts of trunk under one rectangle starved the
  smelters for a quarter of an hour, twice, before I looked.
- When something does not come, follow the item up its belt one district at a time. The cause was each time upstream
  of where it showed: a missing pole, a cut wire, a cut belt, a full loop.
- Watch one number of the whole (plates a minute, ghosts left), and look when it stands still for two looks.
  "Ghosts falling" hid that nothing was smelted.
- A mall on one loop is as good as its count wire. Every hand onto the loop must read it; a part of a wire net with
  its middle missing reads nothing, and nothing means "short". One item over its limit fills the loop for all.
- A pasted pole that has any wire in its file gets only those. Each stage of a district carries the poles it hangs on.
- What a stage waits for must be buildable from what the base has then: medium poles before there is steel stopped a
  whole track behind one ghost.
- Steps are cheap when each district is one file and one script: a full recompile is two minutes, a replay to the mall
  ten. Changing the design and replaying beats mending the game every time.
- In orbit a chunk takes a whole slot of the hub, and a collector fills with the common kinds: filter collectors for
  the rare one, and hold a handful of each.
- A platform is laid like a hull: floor first and without holes, then everything on it (rings round empty space are
  never floored, collectors jam in unfinished floor, undergrounds need floor over their whole span).
- What a ship gathers goes past its takers on a belt and overboard at the end: with limits on each kind instead, the
  kind that is full stops the one that is short.
- A ship leaves on its own stock (magazines, and ice as the sign that the tanks are full), set in its timetable. The
  first one left empty-handed and lost its bow.
- One silo on automatic requests builds a platform by itself: starter pack, floor, mixed loads of machines. The plan
  only asks for the platform and pastes it. Packs come down on the pad's own request.
- Count the kit's scarce parts over the whole plan up to where they can be made. 116 medium poles before steel, with 93
  in the kit, was a stall two hours in.
- Nests fall to rounds of 21 mines pasted on them, three rounds each, set by the spider's twenty robots: eight nests in twelve
  minutes for 240 mines. The robots must have nothing else to build near by.
- A demolisher heals 2400 a second and ignores mines, chests and a walking spider until something shoots or it runs into it. Piercing
  rounds in 78 turrets were not enough; uranium rounds in 30 turrets (10 a turret, built in 20 s by 40 robots) killed a small
  one in seconds. So uranium ammo comes before tungsten.
- A loop or ring with wants: one tile reads the whole belt, a constant combinator holds the bill, and the hands that fill it take their
  filters from the difference. Adding an item is one line of the bill, and no kind can crowd out another.
- Every closed store has a budget of slots, and the budget is written where the limits are set. A ship with a thousand ore, eight hundred
  carbon and five hundred explosives was full, and a full hub looks like a dozen different shortages at once.
- Guns want target lists. Bullets do nothing to a big asteroid and a rocket is wasted on a small one; without lists one leg
  took a hundred rockets.
- Before a wait is written, ask who can end it: is the ghost within a port's reach, does the network hold its item, does the thing
  that frees the item come later in the plan. A chest that only came free after the refinery, and that the refinery needed, stopped everything.
- Cold sites, sushi loops and reactors boot in stages: what makes the heat or the fuel first, and it alone. The rest is let in when
  the first stands on its own.
- Landing on a planet is a chain where each link feeds the next: pods, the spider, its robots empty the pods, the first port, its ten carriers,
  the pad, the port's own robots, and from there on it is a building site like any other. Three files a planet (yard, works, silo), a trip
  each. Rehearse it with the real ship over a bench silo: every fault I found was in the chain, none in the works.
- Trash orders stick to a spider. It sheds what it carries before it boards, and the order goes off again, or its robots shed the landing.
- Fight a patrol on its way, not in its den. The worm goes the same round each time it wakes, so the block of turrets stands loaded forty
  seconds ahead of it; built beside it, the worm was through the block before the rounds were in.
- A line of roboports is built from its live end. Every port needs its pole within the reach of the port before it, or it stands dark with
  the pole that would light it in its own ground (`lab/whole.py` walks that on paper).
- What a ship shoots is a choice of freight. An asteroid that eats ten plates of bullets falls to one rocket of two plates and an explosive,
  and a launch lifts five hundred explosives. The far ship's trouble ended the day rockets took the mediums.
- A ship is lost where it waits, not where it flies. It leaves full, and the stops far out are short.
- Research runs dry quietly, with every lab standing. Let the game's own tree write the order (`lua/techs.lua`), and keep one line per
  colour of pack that always has something left.
- One ship serves many planets when each planet's wants are lists of their own on its screen: the trip being carried, and what stands.
- A replay resumes from the newest checkpoint whose started statements still read the same at the same place in the plan. Every `on` line
  counts as started from the first tick: a new one goes below all the others, or the run begins again at the kit. What stands after
  `do` may change until it has fired.
- Three things a free-built bench never shows, so a checker looks for them (`lab/whole.py`, files in the order they are pasted): a pole whose
  wires lead to poles not there yet, a port whose power comes after it, a chest outside every port's 25 cells.
- A fight spends its own weapons. The first worm took 13 of 30 turrets and 100 of 150 rounds, so the same set moved on to the second worm was
  half a set, and lost everything with the spider. One full set for each fight, counted from what the last one left.
- A patrol's ground is not the question, its round is (`lab/rounds.lua`): of six worms with ground under or beside the works, one walked through them.
- A planet's first techs want its wild things picked, in the order of the tree, and robots' picking counts. The spider can do the whole round
  in ten minutes (`lua/pick.lua`), and the same fruit is the first seeds and spoilage.
- What travels a ring arrives at its count per lap, whatever the makers could take. The far ship's fuel stood at the end of a 55 second lap with
  16 carbon under way, an eighth of what it burnt; it stopped half way out, and a ship that stops out there is lost.
- When a bench takes an hour, make it resume: a save at its start and the plan's own checkpoints turn a change in the middle into minutes.
- Reach is a list too. Six ports covered everything pasted but one strip of the bus, and through that strip ran the blue packs and the military rib's
  feed; the seventh port needed blue packs. The base stood still for an hour looking complete, and the nests came first. `lab/reach.py` reads
  the plan and names what of each paste no port reaches when it is pasted.
- Nests spread. The ground cleared in the survey had a new nest on it four hours later, half as far away. Look for them again
  (`lab/foes.lua`) before each tour, and put mines on the near side of the base as soon as there are any.
- A ship's hold is its freight and its own stores together. The freighter kept 28 slots of ice, ore, plates and rounds for itself, so a trip of
  39 slots never loaded in a hub of 59, and "all requests satisfied" waits for ever. Two cargo bays cost less than any sorting.
- What a trip leaves over stays aboard and takes the next trip's room, unless the pad goes on asking for it.
- Speed is a weapon's worst enemy out there. The same ship with the same rounds meets half as many huge asteroids at a time at half the speed.
- On a platform the floor is the grid: nothing there needs a power pole, only wires do.
- Rehearse the planets side by side. A bench whose first planet may be any of them (`lab/landing.sh PLANET END 3 BENCH`), with a stand-in yard on the
  ones before, showed Fulgora's and Gleba's faults hours before the play in a row came to them: a launch that looked for its silo on the wrong
  planet, a spider that stood where it reached half the yard.
- When a bench goes through its lines at one tick, nothing happened: a `when built` over a paste that was refused is true at once. Read what
  each line answered (`lab/said.py`) before believing how far it is.
- A line that everything queues behind must be able to move by itself. Military research at the head of the queue waited for packs, the packs for a
  bus piece, the piece for a port, the port for research further back in the same queue. Each was sensible; together they were a ring.
- Cut the old belt last. The far mines were to replace the ore line I took out first; with 2,800 other ghosts in front of them the base ran an hour on
  a tenth of its iron. The new line stands, then the join goes in, then the old one comes out.
- The swarm wants to grow like everything else: a roboport takes a standing order for robots (`request @X,Y roboport construction-robot=50`), the rib makes
  them, logistic robots bring them. Forty had built the first five hours, and the backlog was all of the sixth.
- What a spider can reach from where it waits is a circle of 21 cells. A yard wider than that needs a second stand, or it is never finished and
  everything behind `when built` waits for good.
- Look at the ground before giving a building a place that needs it dry, or free of cliffs: an offshore pump beside a cliff nobody can blast yet held up all of
  Fulgora (`lab/footing.py`, and a look at the tiles).
- An armed spider is a nest's end: 56 rockets and 12 seconds, where mines take three rounds, thirty robots and luck. It rides empty; the port's
  robots fill its launchers where it lands.
- Arm before you wander. The rockets were to be made on Gleba out of plates the ship had not brought; the tour started on the clock anyway.
- A belt is a store. Twenty cells of belt to the reactor swallowed the twenty fuel cells it was to burn over fifty hours.
- When a play is slow, measure it: nine tenths of the time went into reading ten thousand pieces that nobody waited for (`lab/run.py`).
- A bench's yard is stocked for the plan it was made from. Change a trip, and the yard has to be stocked again (`lab/landing.sh` from its dock).
- What must be made in a chain that rots is started from its end: first the works, then fruit, then eggs, and last the thing that turns stock into
  nutrients. Anything pasted early that takes from stock takes all of it (the nutrient hand, the soil maker's landfill, breeders that hold eggs).
- A belt that is meant to flow for ever stops the day its last taker is full. Something that always takes what has rotted, whatever the rest does, keeps it honest.
- "It waits until it has enough" is a trap where there is no more to be had: a ship over a planet that makes no rounds waits, shooting, until it has none.
  The guard belongs at the stop that can fill it.
- Fuel for the way there is half the bill. The far ship reached Aquilo on 2200 rockets and had none to come home with.
- A silo sends whole rockets unless each request says how little it may bring. Set it on every list, or one foundry holds up a planet.
- After a change to a rib that stands early, look at what it takes that was counted out by hand (one more chest from the starter): the play waits for it in silence.
- Batteries are also the mouth of the lightning: what they cannot swallow in the second of the stroke is gone.
- Two designs that each compile clean can still cut each other below ground. Check the whole site at once, not file by file.
- A hand that faces a place where nothing stands yet picks up whatever passes and lays it on the ground, or holds it for good. The chambers of Gleba stood
  hungry for an hour beside hands full of carbon. Whatever serves a machine that comes later gets a filter, or comes with the machine.
- A spider loads its launchers out of its own trunk, once each has a first round in it. So carriers fill the trunk beside the store, and it goes
  round all the nests in one go; builders are always busy just when it matters.
- Nests move: expansions land elsewhere in every replay. Before a tour, list what stands (`lab/units.lua`, the nests by cluster), nearest first. The one beside the
  oil rib was on nobody's list, and its twenty biters ate a thousand pieces in a quarter of an hour.
- A field where every tree gives one seed back on the average never grows, and dies of bad luck. Productivity goes into the choppers first.
- A ship's hold is a budget: what the timetable asks for in ammunition takes slots from the freight. Ask for what the next legs eat, not for a full rack.
- A side without mines is the side they come in by. A ring that waits to be whole is no ring for two hours; a file a side, each when its ports stand.
- Two things that wait on each other look like two things that are merely slow. When a count stands still (36 robots for an hour), follow its
  ingredients down to the first machine that has never finished anything: batteries, whose rib waited for copper, which waited for robots.
- Before something that rots is fetched, ask what must be known, stand and be powered to use it, and wait for all of that by name.
- Robots of a port or a spider reach a square; count the farthest cell of what is pasted before choosing where it stands.
- Nets for everything that flows, the four-hundred-cell lines too. A belt typed by hand is a belt nobody checks: in a week of them stood one tile that ran
  backwards, and the same lines routed took the same length and a tenth of the text. When a thing cannot be a net, it is a tile in a module, with ports.
- When the router cannot reach, make the case small: the same ground with a short line tells in a second whether the ground is at fault or the search.
- A hand that is one cell off looks like a slow factory. The robots' maker stood full beside an empty port for four hours, and copper, purple and yellow
  waited behind it. When a count stands still, open the last chest before the thing that is counted.
- A play runs from a copy of the folder; then the design can be taken apart while it runs.
- What a run found is worth more than its save: a slip found at ten hours costs three quarters of an hour to play again from nothing, and the plan is right.
- The order of the pastes is a design too. Steel's tap for the mall came with the red circuits, the red circuits after the oil, the oil after pumpjacks, which are
  steel: each file was right and the base stood still for good. `lab/fed.py` reads the plan and names every rib whose feed comes after it.
- Two limits on one stock want an overlap. The furnaces stopped at 200 plates and the press began at 250: with 248 aboard and 400 ore the ship made no round
  ever again. Whatever fills stops above where whatever takes begins.
- Where a row passes its takers, count who stands upstream of them. One collector in three dropped its chunks behind the last crusher, on both ships, for
  weeks, and it drew well. The net asked at once: "no carrier joins c1 to metal".
- What is taken out goes to the nearest chest with room, and the nearest may be one the plan forgets. Two hundred poles lay in a scaffold chest that no port
  reached any more, and a rib stood dark for want of thirty. A chest that must stay gets a filter for what it is there for.
- With living things the first thing to run is what multiplies: seeds go back to the ground before anything that rots is asked for.
- A spider sees its first stand done before it walks on (`when built`, by name), and that stand is chosen from the farthest cell of what must be done there.
- Power goes before what lives on it, at every scale. A port sets the pole that gives the next port its power, so each of a line's ports is fed from the side of the
  one before; and a new port is a load: six of them on eleven panels, and for nine hours no robot flew. Walk a district paste by paste and ask at each: is it lit now?
- A wire is measured from middle to middle. My joining code counted cells, and one wire in nine hundred was 7.9 long where 7.5 is allowed: the game says nothing.
- The edge of a robot's square is not for building. A tree stands on a quarter of a cell more than its own, just outside, and the belt beside it never comes: keep two
  cells inside. When one ghost of a thousand holds a plan up, look at what else is ordered out around it.
- Where one machine makes two things, the one nobody takes stops the other. Aquilo's ice stopped the ammonia, that the fuel, that the heat, and what was warm froze.
  Give the second product an end of its own that works from the first minute, not one that comes with the next stage.
- A cold start is a chain with one missing link, and the link is often a handful of something that travels easily: fifty pieces of ice are a gigajoule of steam.
- A scratch copy swapped into the folder for a test is a trap when anything else reads the folder meanwhile. Test on a copy elsewhere.
- Tell the compiler what the hands can really do. Every rib was compiled for a force that had researched everything, whose hand swings with four; mine swung with one, so a red
  circuit row that read "complete" got 40 % of its cable, and everything dear waited on it for hours: chests, modules, blue circuits. The research a design is judged by is a line
  in the plan as well. Two cheap technologies that double every hand in the base are the best 450 packs there are. `lab/hands.py` counts hands against machines at a given swing.
- "Starved" and "backed up" can stand three cells apart. Copper was short in the red rib and jammed at the mine: look at the machine between a full belt and an empty one, not at the mine.
- A fighter stands off at its own reach, not at the enemy's door, and goes only when its ammunition has landed. Order the rounds with the trip before the fight.
- On a planet where things rot, build backwards: the end that eats before the end that bears. With the works standing first, Gleba went from the first fruit to agricultural packs in an hour and
  ran five more untouched: ten thousand packs, more seeds made than sown.
- What brings a thing says when it can be used. Rockets that ride with the heat are there when the heat is built: wait for the thing you can see that came on the same trip.
- A landing list typed by hand drifts from the layout it feeds: eleven pieces missing froze a planet. Whatever is counted twice gets a check that counts it (`lab/drops.py`).
- Research is a queue seven deep, and whoever fills it first decides an hour. Safety goes into a short line of its own on top; everything that is merely better waits behind it.
- The spider leaves when the carriers stand idle (`when robots logistic idle >= 7`), not after minutes and not when the mall's chests look full: eight carriers with one piece each need a quarter of an
  hour for seven hundred, and it twice left with four undergrounds while fifty lay in the chest. Ask for the thing itself; a sign that usually goes with it is a guess.
- After a raid ask which nests are left, not where the mines were thin: two groups of nine nests stood within 420 cells of the base, and every raid came from them. A tour is drawn from the list of nests
  (`lab/nests_all.lua`), nearest to the smoke first, and a nest it does not name is one it does not visit.
- Follow a shortage to the ground before widening anything. Blue packs waited for sulfur and red circuits for plastic; both hung on three oil wells giving a quarter of what four refineries drink, while a
  field four times as rich lay under my own ribs, with a port drawn for it and no pumpjack. After every survey, list each patch and say which design draws on it. `lab/rib.lua X0,Y0,X1,Y1` says what a
  rib's machines are out of.
- Mines hold a line; they do not hold a base. Three biters that found a gap ate four hundred pieces, and the spider's sweep comes after the meal. A gun turret with ten magazines beside every port costs
  forty iron and asks for nothing (`make_pickets.py`).
- A maker in the mall whose work is done (labs, refineries) is a free slot: take it out, paste it again with another trade.
- Two pipes that stand side by side are one pipe, whoever drew them. Crude from the new wells ran into the blue circuits' acid at three cells, both designs "complete", and robots, blue circuits and all that hangs
  on them stood still an hour before I looked. `lab/touch.py` looks for it over every file the plan pastes. When a machine lacks a fluid and its maker is full, ask first what is in the pipe between.
- A nest that comes back comes back somewhere else. A patrol's stand is worth its reach: 36 cells for rockets, and the biggest nest sat at 38 from the path. The fence's last gap is where they all walk in, so the
  port that closes it comes when its neighbour stands, not with the yard it is named after.
- Give every loan a due date and plan back from it. The kit's fuel cells were a loan of thirteen hours; the plan had lasting power, but at the end of a branch that waited for six provider chests nobody
  made, and at 13h06 the base went dark, then was eaten: four thousand things lost to a missing chest. What keeps everything alive gets a branch of its own, with only what it truly needs in front of it.
- A wait in a branch holds up all that stands below it. Before a run, read each `when` and ask who makes the thing it waits for, and what else is stuck behind it if nobody does.
- Bulk wants a maker beside its own belts, not a slot in the mall. One slot gave four pieces of platform floor a minute and the ships want four thousand; four makers off a steel belt and a copper belt give
  eighteen, and the mall's loop goes back to things that are wanted by the dozen.
- When the near ore gives out, everything it fed must hang on the far field already. Home iron and home copper were gone at eleven hours; the third columns and the far iron exist because the count said so at nine.
- Ask of each thing robots fetch: which chest is that from, and who fills it? The makers of combinators, and now of lasers, asked for green circuits, and the only ones in store lay there since the starter came down. That works for hours, and then it does not.
- A trigger can listen to anything that stands. A rod nobody else uses is a flag: it says "come home" to the rounds of the spider, and the map shows that it was said.
- A defence that wants carrying, magazines or a spider's rockets, is a job for ever. As soon as there is power to spare, buy the kind that only wants a wire.
- A loop has to have room for what it is told to hold. Each limit looked modest, but they added up to a lane and a half, the belt closed up, and what was short was always the item that found no gap: one
  plate of copper while the bus lay full. Hands outside the ring fill the inner lane, hands inside it the outer one; keep each at three quarters or less, and an item's limit is also all of it that a lap brings.
- Play what comes next before the run gets there: the run's own save on a bench, the next hours built free, the clock let go. The second mall's silo, its floors and its reactors were all starving, and that
  cost an evening on the bench instead of a day of the run.
- Hang each rib's poles on what its own branch has built. A wire to a pole that is not there yet is not made later, it is simply not made: a port of the west fence stood dark for four hours, and the third
  mall would have stood dark for good, each because another branch came second that time. `lab/hang.py` counts only the wires that no race can lose.
- One belt with a metal a lane is only as good as the order it was built in. Two lines that join from both sides fill a lane each, but the first to arrive finds a curve there and fills both, and nobody eats
  the wrong half: four makers of floor stood still for good. Where the lines are live before the rib is, give each its own belt, and let a long hand reach over the nearer one.
- A silent thing is not a working thing. The silo had compiled complete for weeks without a hand for its fuel, because a net was written twice. What has never yet run gets run on a bench before it is counted on.
- Open the taps last. Robots lay a rib in any order, and a belt that is live while they do can fill the wrong lane before the crossing that keeps two items apart is down. So a rib's inlets are a file of their
  own (`gate=True` in the make script, `NAME_in.fkp`), pasted when the rest stands; it costs two minutes a rib.
- Wait for the thing, not for the clock. "Half an hour after the ship was ordered" was true until a silo ran short, and then its floor was laid on a platform that was not there, without a word. The starter pack
  counted as *used* is the moment the ship exists. After a play, `lab/refused.py` reads what it was refused.
- A hand with a stock condition must itself stand in the network's square, the chest beside it is not enough; half a tile outside it is simply off, and its maker says "full output" for ever. Eight makers of wares and
  four of the third mall stood like that. `lab/whole.py` names them.
- Before a maker goes, count who still asks for what it made. Wooden poles were nobody's product any more, seventy were missing, and behind that one ghost list stood the third copper column, the far coal and the
  second mall. A gate (`when built`) turns one missing piece into a halted branch, so what a gate waits on should be plain and plenty.
- A round that fights is as long as its rockets. The spider spent two hundred of three in the west, walked to the largest nest with ninety-six and died there with four hundred in store at home: a stop for more
  goes before the far leg, not after it.
- A layout that lists its neighbours' poles lays the ones that are not there yet. The road named a hundred and three of the steelworks' poles "standing", and seven hours before the steelworks the robots spent the
  last wooden poles on them. `heed()` in base.py leaves a file only the neighbours it is wired to, or that stand in reach by then. (A paste's bill in the play's record shows such things at once.)
- A base that builds itself and a base that sends ships want different stores. A rocket goes with half a load or not at all: twenty robots in store under a limit of twenty never leave. And what the starter base
  put in store last (cable) nobody did afterwards. `lab/lifts.py` compares every trip with every limit.
- Count a fight in rounds as well as guns. Thirty turrets with five uranium rounds each took the first worm from 30,000 to 8,321 at damage five, then stood empty; the same block at damage six killed it with
  rounds over, and so did eight a gun at damage five. The plan now waits for damage six and loads eight: a fight won by a hair on one replay is lost on the next.
- `on NAME repeat` in a `[ ]` block holds the block until it has acted once. A "say it again if it didn't work" that is never needed stops everything after it: write a timed second try, or put the trigger outside.
- Some things of the kit cannot be made again until a rocket has flown: ten asking chests. A free bench gives a design as many as it draws, so four districts asked for thirty-seven, and the lasting power
  stood behind the one that would have waited for ever. `lab/early.py` counts them. What asks by the hundred is better served by a belt anyway: the reactors' cells now come down one.
- One missing piece holds a whole `built`. Look at what a stage waits for as a list of single things (a provider chest, a pole line that another branch lays) and bring those first; the second mall stood
  three hours for a chest and one more in the dark for a pole.
- Two files that share a tile must write it the same: the later paste turns it. The calcite line ended on the works' first tile and pointed it at a wall.
- A run that came through a raid once has only shown that it can. The same plan with a few poles elsewhere met the first raid with no gun near the reactor, and the reactor took the plant with it.
  The first guns cost ten red packs and four hundred iron: they belong to the starter, not to the mall that follows it.
- Rows of drills on one patch are worth different amounts of ore, so a column that hangs on one row dies while the others stand full, and with it all that waits for both (no copper, no
  structures, no rocket: the whole base stood still behind it). Rows go through a balancer before they part.
- Big poles follow the ports, not the belts: the robots of the last port must reach the next pole.
- Carriers are few until a rocket has flown, and they serve every chest that asks in turn. Two chests asking a thousand concrete each took nine trips in ten; the mall's red circuits, so the ports, so the copper
  line, waited behind them. Ask small, and let the builders bring a one-off thousand (`carry`): there are a hundred and sixty of them, idle between two pastes.
- Files that share cells have an order: a join's splitter stands where a column's belt was. Pasting the column again puts the belt back, and copper falls to nothing with every drill and furnace whole. After any
  repair by hand, ask the ground for all of it (`lab/missing.py`), and paste in the plan's order.
- Turrets round the ports leave the long pipes bare: two lines from the west wells, 140 cells with no port along them, bitten through twenty-eight times in an hour, and plastic stood at nothing. A pipe with one
  hole carries nothing at all, a belt with one hole loses a belt. Guns every twenty-eight cells over them, inside a port's reach.
- Count a hold with everything that rides: the trip, what the planets before go on needing, their packs, the ship's own rounds. Each list alone fitted; together they filled 116 of 119 slots, and the ship
  waited for six more slots of iron that no rocket could bring.
- A trigger that repeats starts its block over, wherever the last round has got to. So a round has no open wait in it (put the stock it needs in the trigger's own condition), begins and ends at home, and is
  a good deal shorter than its beat. The spider died of the one `when have rocket >= 200` in the middle of its patrol.
- A paste is refused whole if one chunk of its box has never been seen, and the plan goes on as if it had been done. One file of turrets from the ribs to the far copper covered land no one had walked: thirty-three
  guns that never stood. A file is one part of the country; `lab/refused.py` after every run, not only when something is odd.
- A turret pasted without its rounds is a thing to be eaten. Paste and arm in the same breath, and before the rib it guards, not after the mines.
- Ask what the whole base waits for, and count it: plates a minute, half hour by half hour, beside what the builders were doing. Four hours ran on 330 copper a minute while forty-seven builders set wells, a mall and
  three ribs; the far copper, ready to go at seven, came at half past nine and made six times that. The scarce thing is builders' trips; spend them on the bottleneck first.
- Some techs open by doing, not by packs: uranium processing wants one ore mined. A queue that holds it says nothing and goes round it. What opens by doing goes into the plan as early as its first deed can be done.
- The power for the next step is part of the step. A field that brings six times the copper brings the machines that eat it, twenty megawatts within the hour.
- One long pipe can be the life of the whole base. Walk the line from the pump to the turbine and ask of each piece what happens in the ten minutes after it is bitten; a tank inside the fence is the cheapest answer.
- The machine that makes the thing must not need the thing. A mall whose store is a provider chest cannot make the first provider chest; keep one back for it, by name, from the first hour.
- On a shared loop the biggest eater wins. A maker that wants five hundred of a part holds it from ten that want one each; let it take only while what is scarcer lies spare in the store.
- Reordering a plan moves every shortage. After each reorder, count again who takes the last of the kit's ten.
- When something late is slow, walk back from the machine that waits before building more of anything. Twenty-four labs waited for Gleba's packs, the packs rotted in their chest, the ship for them stood in orbit, its
  rocket stood loaded with nothing, the robots had fifty plates to bring from two hundred cells away, and the hands that store plates stood at the one lane of four that had run dry. Every maker in the base was
  full. A line of belt from the bus to four chests beside the silo, and a trip that took hours took twenty-five minutes.
- A thing that works for the end may be wrong for the beginning. Those hands moved to the lane that runs dry last, which is also the one that gets its iron last: a base of one hour had no plates for its robots till
  the eighth. What serves early stays where it is; the late game gets its own.
- A new field needs no new line if it comes up at the head of an old one: its ore runs through the old row and takes over drill by drill.
- Cut a living line last, and alone: the paste that closes it must hold nothing else. Two splitters in the copper line once queued behind two thousand belts.
- What picks goes in after what carries away and what sows. Towers that stood before their belts were whole stripped the wild trees, and the seeds that should have replanted them rotted in the arms.
- A slow hand can disarm a ship with a thousand rounds in its hold. A gun with its damage and speed researched empties two and a half magazines a second; a plain hand brings less than one.
- A hold full of freight nobody asked for has no room for what the ship lives on. What a pad needs over all its trips it goes on asking for.
- On Gleba a belt that stands full makes everything old. A thousand fruits lay on the way, nineteen minutes of them, and what was made of them was born a third as fresh as it could be: nutrients that lived a minute,
  packs worth a third. The tower's own first tile counts the whole line and stops its hand at two hundred and fifty; a tree keeps its fruit fresh as long as one likes.
- A pack that spoils is worth what is left of it, so count minutes from tree to lab, not packs. The ship that carries them goes straight there and back, and asks for the rounds of two legs, not of three.
- A ship that stands is not pasted over. The paste lays floor under the edge of what it holds, floor laid round a collector jams its arms for good, and a ship with no chunks has no carbon, no oxidizer, and two hours
  later no rounds: it hangs in orbit and is eaten. A change to a flying ship is a part swapped, or the next ship.
- An order that is only in the notes is not an order. "The lake first" stood in the design for days while the plan pasted yellow science and platform floor before it, and the two took three and a half thousand steel
  an hour from under four centrifuges that wanted two hundred. Ask of a thing in short supply where the last hour of it went (`lab/eats.lua`), then put the gate where the answer is.
- What multiplies the scarce thing goes in the moment it can run. The steelworks waited for a science that itself waited for steel.
- A paste over a landing pad that stands wipes what it asks for. The labs went two hours without a pack from orbit, and the ships stood overhead with full holds. What is set by hand on a thing is said again after
  any paste that names it.
- A ship mends itself from its own hold or not at all. At three quarters of the last leg one hit took a turret and one tile of the ring belt; there were rounds for hours aboard and not one spare belt, so the ring stood,
  every gun ran dry, and the ship was gone in ninety seconds. Spares of everything the guns hang on cost eight slots.
- A test flight that is lost leaves nothing to look at. Saved every two minutes, the last minute can be flown again as often as it takes (`lab/voyage.sh`).
- A spider shoots at what is nearest. From the edge of a colony that is every biter as it hatches, eighteen rockets each, and the nests stand; from the middle of it the nests go in fifteen seconds.
  Two steps: outside until the guard has come and died, then in. One colony to a rack, and home between: twice a long round ended at the last one with an empty rack, and the far fields were eaten in the hour after.
- Before you fly a fight in the run, take the checkpoint to a bench and try the stops there: five tries cost five minutes.
- A rocket leaves full or when it is asked by name. The first platform stood finished but for four collectors, four lay in the store, a rocket stood ready, and nothing moved for four hours: the silo flies the odd
  pieces of a ship only from a store with a whole rocket of them. What is left over at the end of a count has to be asked for as such (`lua/odds.lua`; `lab/whole_rocket.py` says which kinds).
- A base that falls asleep looks like a base that is dying: plates, circuits and power all sank together. Look at a furnace first. If it says its output is full, nothing is broken, something further on is not asked for.
- Every hand on Gleba is told what it may take, also between two machines that make and eat one thing: what the first one makes rots in its tray, and a hand with a rotted nutrient in it waits for ever before a chamber
  that will not have it. The second egg chamber made three eggs in sixty hours, the labs got half the packs, and nothing showed: the first one worked. A pair of machines is two machines; look at what each has made.
- A landing pad that asks for its planet's parts takes them out of any hold that comes by. A ship bound elsewhere keeps its load by its timetable (`keeps`).
- Look at what is under a drill before it is pasted: the coal of Vulcanus was dug at the field's thin edge, five hundred ore to a drill, and with it went carbon, carbide and the packs. A field's heart costs twenty belts more.
- Whatever only one thing does, stops with that thing. The spider was the only gun at a works whose eggs hatch: fifty-four hatched, fifty-four rockets went, the fifty-fifth
  killed it, and with it went the next planet, seventeen hours later and unnoticed. A place that makes its own trouble gets its own standing defence.
- A signal must be something the place allows. The mast that calls the spider home was a lightning rod, and the game puts those up on Fulgora only; the paste said "1 pieces the game
  refuses" in a log nobody read. Read the first paste of everything that others wait on.
- Two orders to one hand need the longer one's length written beside the shorter one's wait. I made the patrol longer and did not look at who counts on its end.
- A button that must hit a moment is pressed often. Ten minutes between presses and ten minutes of the ship's stay miss each other sooner or later.
- A file that is the sum of others takes their settings along: pasted over a landing pad it wiped what the pad asked for. The sum leaves out whatever has a list of its own.
- What guards a place goes there with it, or before it. The far copper stood five hours before its lasers did, and was built three times over in that time.
- Before a changed plan goes to a run that stands, ask what it costs (`lab/back.py`): the same change written two ways cost nothing or sixteen hours.
- What everything hangs on must be able to drain, also when nobody eats. Fulgora's loop ran a hundred hours and locked the day the stock of packs was full: no hand feeds a recycler that still holds pieces, every
  recycler held some, and the way back was full. A chest behind each, and a hand after it, and the pieces always have somewhere to go; but then the chests filled, for more came in than one lane brings round, so the drills stop when pieces pile up. Aquilo's ammonia hung the same way on its ice, and its heat on both.
- A list of wants needs somebody at the other end who puts it by. Two of Aquilo's materials were asked of planets that made them and handed all of it on to the next machine; on the bench I had filled the hold by
  hand and seen nothing. A bench that is helped along proves only what comes after the help (`lab/stocked.py` reads both ends).
- Moving one study to the front moves another back, and something stands behind that one too. A ship lay ready but for one inserter that only a machine makes that is fed by chests that wait for a study I had put off.
  The better answer was a plain inserter: ask first whether the rare part is needed.
- Two orders for the same cell cancel each other (floor under floor: the robots build neither), and a hand on a mixed belt without a filter takes what jams its machine.
- A word that takes no place takes the wrong one some day. "Drop" goes to whatever the ship hangs over; for two runs the ship had always been gone by then, and when its load was late the spider came down at home
  again, packed up in its pod. A timed word that is only safe because something else was quick needs that something as its condition.
- A script that skips something must say so where I cannot miss it. The ring of lasers printed "no stand at" four times over the uranium's southern side and I read past it; two days later the biters read it too.
  A wall is checked from the enemy's side: for each thing worth eating, what stands between it and the nearest nest, on all four sides.
- Where the wall loses most, it is too thin, not unlucky. Forty lasers an hour went at one corner and were replaced without fail, and I took the replacing for health. A second stand between each two, and it was four.
- What spoils needs an end too. Packs rotted in the pad until all its eighty slots were spoilage and the next ship's packs went into a storage chest at the far end of the base. A hand and a fire beside the pad.
- A bench grows old: at 166 hours its first fields were empty and its bus dry, and for a while I took that for a fault of the design. The run will be done before; note the hour a field ends and compare.
- A loop that is topped up to the brim cannot take anything back. Aquilo's coolant comes back hot, the maker of new coolant filled every hole the moment it opened, and the quantum processor stood with its work
  done and nowhere to put the rest. Whatever fills a loop stops short of full; here the count of packs in store tells it when, a condition on a machine that stood there already, where a tank had cost sixty
  heat pipes. Before a new piece: does something that stands already know what I need to know?
- What is in short supply goes to whoever is first in line, and the last in line stops altogether. One tap filled its red circuits before a plate of plastic went on, so blue packs ran at two thousand an hour and
  the structures at nothing, and with them every rocket and every yellow pack. While something is short, share it at the split; when there is enough, sharing costs nothing.
- When all waits on one thing, look for what ends the wait and fetch that first. Coal gives plastic as soon as five hundred metal packs come home, and four thousand lay on Vulcanus for three hours while the
  ship loaded for the next planet, slowly, for want of plastic.
- A place that is attacked again and again costs what rebuilds it. Two gun posts before a new nest cost two hundred and fifty robots in a quarter of an hour. Count what dies while mending, not only what is mended.
  The answer was the tip I was given at the start: a stand with its own port near by, and mines on the nest: sixteen dead in ten minutes. And mines sown before anybody comes keep the ground empty.
- A worm that outranges my guns and sits just past the port's reach shoots every robot that comes. Reach first, then the mines.
- What goes up before its recipe is known stands empty for ever after. Look for machines without a recipe after every study that brings one.
- I had learned on the way to Aquilo that a pad takes what it once asked for out of a hold that comes by, and cured it there. The two trips before it still had the fault. A lesson is not learned till every place
  that can have the same fault has been looked at.
- A ship with a ghost aboard is never "loaded" anywhere but at home. What a ship is to be fitted with lands at home first; then its place is pasted.
- A pipe has no first and last: three plastic plants and one sulfur plant on it, and the plastic had it all. The conditions I hung on the plastic plants helped by halves, for one had none. The cure is in the pipe, a pump
  behind the tank that opens above a level, the same as for heavy and light oil, which had stood there from the first day.
- I sowed mines in front of a colony with three big worms and called the field held. It cost a thousand builders an hour to keep, and the nests were no fewer for it. Twenty-odd of anything that dies at the same spot every few
  minutes is a price; ask what it buys.
- The notes had grown to a hundred and fifty lines in the order I learned them, and I went on making mistakes that stood in them. What I need at a moment has to stand under that moment, and what can be looked for by a script is not a line but a check.
