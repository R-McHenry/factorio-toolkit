# Tips from Rory (as given; reconciled in my own words below as the run teaches me)

- The object is the plan and the factory design, not any one save. Passing a save forward is a serial
  plan in disguise. Always be able to change any point of the plan. Checkpoints save test time;
  replay from `from start` periodically.
- Use triggers: meaningful gates that earn their place, parallel tracks and trees, not one long serial list.
- Use the design language: modules, stacks, rate planner. Organised layouts: main bus, grouped
  subfactories, production and consumption apart. Bus: producers at one end, long spine, thin factories
  against it like ribs. Need more of a resource: add it to the head or inject some. New consumer: new slot.
  A rib can be its own small factory (engines take iron and steel and make their own gears and pipes).
- Good layout = easy to draw as an SVG and pretty. Dozens of winding paths = debt.
- Construction robots busy expanding, hauling only short jobs. Logistic robots sparingly. Belts and
  inserters by the hundreds and thousands.
- Measure progress in doublings: iron, belts, robots, base area, patches, power, then everything.
  Be ready to trample the starter base; do not bend over backwards for what exists.
- Mall early. First: a belt factory that needs no robot hauling. Limit extras of each item.
- When construction robots finish researching, how many can be made at once? Engines, circuits, batteries
  made during the research. Next big build ready for them. Doubling robots needs matching mining,
  smelting and mall.
- Military: landmines round nests by ~20 robots at once, in rounds, no ghosts elsewhere. Clear near nests
  before pollution. Later a mine perimeter within construction coverage.
- One fuel cell at a time, inserter enabled only below 650 degrees; check the cells burnt under light load.
- If stagnating, go back over existing weak points and improve the core plan.

## Targets
- Strong belt-fed construction mall (ongoing)   <- starts early, keeps growing with every doubling
- Offensive landmine campaign (1h-2h)
- Construction robots 50 -> 100 (1h30)
- Nauvis tech set up: T2 modules, T3 belts, beacons deployed (2h-3h)
- Rocket (3h30)
- Several other planets (4h)
- Aquilo (8h)
Main goal: reach farther in the least game time, build large, use new strengths as they unlock.

## In my own words
- **Robots are the clock of the first hour.** The kit's 40 network robots place 60-70 parts a minute
  between them, because each trip is 30-60 tiles from a port or a chest. The same robot in the spider,
  with its parts in the trunk and the site under its feet, places 12 a minute. Ten robots in the spider
  beat forty at home. So the spider is a building site on legs: always loaded, never parked.
- **What looks like missing material can be missing robots, and the other way round.** Look at what each
  robot is doing (`robs.lua`) before choosing. Twice I read "0 available" as "waiting for items".
- **Taking things up costs as much as building them.** Twenty burner drills and furnaces were two hundred
  trips, most of them for the coal I had stuffed into them. Demolish in a lull, and starve a thing before.
- **Every fuel round by robot is a tax.** Four coal every hundred seconds is two trips; five is three.
- **Order things by how soon they earn themselves back.** Drills on an existing column: a minute and a
  half. A new column: two to three. The science row: never, but it is the critical path once iron is 900.
- **Match drills to furnaces.** 24 stone furnaces eat 450 ore, which is 15 drills, not 8 and not 12.
- **An even splitter starves nobody.** Priority to the mall looked right and stopped the science for ten
  minutes.
- **Water and gas over 200 tiles are fine with undergrounds,** and a branch joins a line where there is a
  plain pipe, not over a buried stretch.
- **Landmines beat turrets for clearing nests.** Twenty spider robots with thirty mines kill a nest of eight in ten
  seconds; six nests in five and a half minutes for about 220 mines. Two stops a nest, and wait for the robots to
  come back and charge before walking on.
- **The spider's reactor is the limit of its robots:** 750 kW feeds twenty robots, about 160 parts a minute. One more
  roboport and 16-32 solar panels in its grid give 200-250.
- **Cut a far site into pieces the spider can reach from one spot** and wait for each to stand (`pieces.py`, `east.py`).
  Guessed dwell times left half the northern copper unbuilt and nobody noticed for twenty minutes.
- **The cheapest part stops the biggest row.** Science stood dark for nine minutes for want of wooden poles, with
  eight hundred logs in the chests. Add up the poles of everything ordered before it is ordered.
- **A gate that waits for a technology can be a gate that waits for nothing.** Machines keep a locked recipe, chests
  can be filled for it: build the row while the labs work, and it starts in the second the recipe opens.
- **A trigger technology breaks the research queue in two.** What depends on it is not queued before it is in.
- **Robot-fed makers cost three trips a gear.** Fifty logistic robots carry about 250 items a minute; belts to the mall.
- **A ship for one trip to Vulcanus:** 25 kinds of thing round the hub (`ship_gen.py`), 12 guns; 420 plain rounds
  without damage upgrades got it 74% of the way. Piercing rounds and physical damage 4 make that about 150.
  No holes in the foundation, ground under every underground belt.
- **Drills first, before anything they feed.** A drill costs 23 iron and digs 30 a minute: under a minute to pay back.
  The home had 46 drills from minute 22 to 33 because circuits went into inserters for the science row; putting the
  columns' drills before every other order gave 81 at 29m and 129 at 40m, and iron at 1370 a minute seven minutes sooner.
- **Never let the old line die before the new one stands.** Its last fuel round ended two minutes before the first column
  worked, and iron halved for five minutes at the worst time.
- **Watch the start gate, not only the end.** "Idle robots" as an or-clause started the wrong work two minutes early and
  it took the copper column's inserters: worse by five minutes at minute 26. An or-clause wants a time, not a mood.
- **Take the few parts, not the whole row.** Fifteen belts of the mall's lower row early were a gain; the whole row early
  was a loss. `subset.py` cuts them out.
- **A chest cap is a promise about the biggest order.** 400 belts was plenty until a site wanted 900: from 40m the mall
  stood idle while the spider waited for it.
- **Two gates can wait on each other through a maker's cap.** The lab maker stopped at four spare, the next step waited for
  thirty made and the paste that would use them waited for that step. Every "made >= N" wants a look at what stops the making.
- **Settlers come at about 57-60 minutes.** Until then nothing attacks. A dozen guns along the north by 45, and mines round
  the near nests by 55, cost less than the blackout at 62 did.
- **Every wait wants a clock beside it.** A site waits for `built` or for its own timer (an empty layout pasted after so many
  seconds, whose label is the flag), and the last pass picks up what was left.
- **Compare plays minute by minute** (`cmpr.py A B`): made drills, belts, inserters, circuits, ghosts. The first column that
  falls behind is the cause, everything to its right is the effect.
- **A repeated paste is a build order, not only a refuel.** A fuel round over the burner line, fired a minute after the line was
  ordered out, put ten drills back on the new ore belt; the third iron column stood without ore for half an hour, and
  everything after minute 33 looked like a science problem. Rounds end before the first `decon` of what they fuel, and
  a column whose furnaces say "no ingredients" gets its belt walked back to the drill before anything else is changed.
- **Long robot trips want a big request.** The rate is request / trip time: forty bricks asked for from fifty tiles off made
  ten walls a minute with 450 bricks in store. Ask for a couple of minutes of work, not two crafts.
- **The game's research queue holds seven.** Names refused because a trigger technology stands before them are replaced by
  whatever comes later in the list, and that then runs first. Short lists that end where something opens.

- **Fifty robots place about a hundred and fifty parts a minute, and that is the whole budget from 35 to 60 minutes.** Belts,
  drills and assemblers stood in the chests while eleven hundred ghosts waited. Seven sites ordered at once all finish at
  the end of the lot; ordered by what they bring, the first pays for the rest. What nothing can feed yet goes last.
- **`robots construction idle` is not what the record's first number says.** `[50, 0]` is fifty out, none idle.
- **The spider is a building site's own port, not a cart.** Ten robots with parts in the trunk place more than forty flying
  eighty tiles. Its loading is what costs: logistic robots bring sixty-odd belts a minute, hands cannot reach into its trunk
  (tested), so load while the robot-fed makers rest, and once per site.
- **Two belts that stand full beside one that starves want a splitter**, and a splitter wants the belts under it lifted
  first: decon, ten seconds, paste, and paste it again later in case a robot was late.
- **A hand that serves a maker whose recipe changes** needs to be turned away for longer than one swing (sixteen seconds), or it
  hands the old recipe's plate to the new one and the machine jams for good.
- **A lane is eaten from its head.** Three gear machines at the front of the science row left the inserter maker behind them a
  third of what it asked. A second feed past the greedy ones costs a splitter and twenty belts.
- **`trash=yes` on the spider's requests costs the load, once the base is rich** (before 30m its leftovers are the base's only roboport and belts: let them go back). Everything it does not ask for goes to its trash slots, and the network's
  robots carry that off first: at 40 minutes twenty-eight of fifty were hauling wood and spare hands out of it while it stood
  for two hundred belts and got fifteen. The trunk has eighty slots; let the leftovers ride.
- **What a generator writes is not to be edited by hand.** A splitter put into a generated part file was gone at the next run of
  the generator, and two plays were read for a science problem that was that one splitter.
- **One part of a kind nobody makes holds a whole district.** Nine undergrounds kept oil, blue science and the yard "not built"
  from 45m to 66m, and with them every block that waits for them. When ghosts stay, ask of each kind who makes it and whether
  that machine has its food; `built X` gates turn a missing belt into a missing hour.
- **Smoke finds the nests nobody has seen.** The western ore's smoke made new ground at 60m, a nest was on it, and thirty-seven
  biters took the power plant by 68m. The first mines go to the side the newest mine smokes at.
- **What a checkpoint keeps.** A replay resumes where every statement that had *started* is word for word and place for place the
  same, and a gate that waits counts as started. So a new block goes at the end of the plan, and a changed gate at the head of
  a block costs the replay from zero. New blocks last, edits deep inside a block that has not run yet.
- **Fifty logistic robots are the first hour's real mall.** From 36m to 57m all of them flew: twenty-four parts a laboratory, fifty-five
  a refinery, forty a gun, and the spider's load on top at eighty items a minute. A site that left by the clock left with a
  third of its belts (wfe stood with 129 holes, and iron flat at 1400 for fifteen minutes). Load early, few things first,
  belts last; and let a thing be made where its parts pass on belts.
- **A roboport is a movable thing.** There is no making one before construction robotics, but one whose ground is finished can be
  ordered out and stand at the new edge: forty network robots place 150 parts a minute there, out of the chests.
- **Count what is placed, not what is made.** From 52m the stores grew (two thousand belts, two hundred drills, two hundred and
  sixty furnaces by 69m) while the ghosts fell by twenty-five a minute: the forty robots were flying a hundred and seventy tiles
  for each part. When a store fills, the next doubling is a matter of carrying. Robots take from the chest nearest to the ghost
  (tried on the bench: sixty belts beside the site went first, five hundred at the mall stayed), so a belt from the mall to a row
  of chests beside the forward port turns a minute and a half a trip into fifteen seconds.
- **A chest outside every port's square is a cellar.** Three hundred and twenty mines were made at (112,48); the port's logistic
  square ended at y=45. `made` said 320 and `have` said nothing, the spider went to the nests with an empty trunk, and the swarm it
  should have stopped took the base at 69m. A gate on what a thing is needed for reads `have`, never `made`.
- **The spider never waits for one thing.** It stood ten minutes for eighty mines beside a full store. Between two errands that
  wait there is always a piece of a site.
- **A ghost that finds no robot goes to the back of the line.** With four hundred ghosts waiting every block stood nine parts in
  ten and none worked: one long hand for the gears kept eleven engine makers still for eight minutes. Order the next block when
  fewer than fifty wait (`alert no-robots <= 50`), and give the spider the block that must be whole.
- **Stores along the way double the robots.** A belt from the mall to two chests by the eastern port: forty robots placed two
  hundred parts a minute there instead of a hundred.
- **A priority is a tap that wants two hands.** Steel took a quarter of the iron while two hundred bars lay unused. Science first
  when the bars pass 120, even again below 40, as two rules in the plan.
- **Look for the one slow hand.** Green packs were fifty a minute through four changes of iron, circuits and machines: one plain
  inserter behind the belt maker moves fifty a minute. Read each machine's state from the end of the row back to its start.
- **Seven guns together, never seven apart,** and rounds in them before the clock says so: six single ones without a round were
  walked over by thirty-seven small biters.
- **A piece cut out of a bigger part wants its pipes counted.** The mine maker stood ten minutes without gas (four plain pipes
  short in the oil field) and then without water (its main belonged to the bigger part).

- **Join things with nets, and let the router place the belts.** A part drawn cell by cell only fits the ground it was drawn on:
  when the copper had to move, nothing of the old one could be kept. The same smelter written as two mines, a stack of cells and
  three nets took one evening's port-naming and then compiled in twenty seconds, and moves by changing two numbers. New parts are
  nets between ports; an old literal is turned into one when it has to be touched anyway.
- A net names the port it goes to, and a stack's first cell is a port like any other: a head that merely stands against the stack
  is not joined to it (`net feedl: head.l_out -> col[0].ore_in`), and the router then calls the whole block out of bounds.
- **Look at what is aboard before a campaign starts.** Four campaigns flew with no mine in the hold, because the request was given
  twenty-five seconds and every logistic robot was busy.
- **Find the raw plate that caps growth before building more of anything that eats it.** From the hour on it was copper: five of
  eight cable machines empty while the spider put up an iron field.
- **Check that the poles of a new field belong to the old network.** A hundred and twenty furnaces stood dark behind a gap of
  eleven tiles.
- **Count what a builder is short of: robots, material, or work.** `alerts` says which (`no-robots`, `no-material`). From 38 to 60
  minutes it was robots only: forty of them flying fifty tiles place eighty parts a minute, however much is ordered. A spider with
  twenty robots, standing in the site with the parts on board, places a hundred and twenty. So the big far pieces go to the spider,
  the many small near ones to the base, and nothing that can wait (the long road of belts) is ordered while the others are open.
- **The spider's trip is mostly loading.** Fifty robots bring a hundred and fifty things a minute when its dock is twenty tiles
  from the stores. Dock it among the chests.
- **A new mine is a new neighbour's quarrel.** The nests beside the northern copper came six minutes after its drills began. The
  guard goes up with the mine, armed by the same trip.
- **An input port's side is where the things come from.** One wrong letter turned a belt round, and sixteen guns stood empty in
  front of a full iron belt. After a part with guns stands, read the rounds in the guns, not the bill.
- **Robots that feed machines do not feed builders.** Three makers fed by robots with gears, circuits and plates held thirty of the
  fifty logistic robots, a refinery took ninety seconds and the spider's load four minutes. The same makers on the mall's own belts
  ask the robots for bricks only; the spider was loaded in forty seconds.
- **A side branch fills before the main one runs full.** The splitter behind the engines gave the robots' row half of them, and its
  belt took three hundred and eighty engines before it was full: as many blue packs not made. A splitter to a row that cannot work
  yet gets its output priority turned the other way.
- **Machines in a chest are packs not made.** Fifty second-grade assemblers lay in stock from 63m on behind a gate that waited for
  something else. Gate an upgrade on its own parts, not on the site that comes before it in the list.
- **A raid leaves its defenders alive.** The eastern nests died in two minutes and forty-five biters that lived there walked to the
  refineries. The band of mines before that side goes down before the raid sets out.
- **Water is power.** Sixteen biters ate two offshore pumps on the lake and everything stopped two minutes later, with thirty-two
  loaded guns standing elsewhere. The first guns after the mine's go round the pumps and the reactor.
- **Order by what waits behind it.** The far oil field before the blue row: the mine maker, the sulfur and the plastic all stand on
  gas, and the blue packs need them too.
- **The robots' minutes are the budget from 36 to 60m.** Pulling one small row three minutes forward put steel five minutes back.
- **A paste over a standing machine is also a recipe order.** The mall extension pasted a second time for one splitter set its first
  slot back from refineries to turrets, and there was no refinery at 54m. What is pasted twice carries belts only.
- **Science first is wrong once blue is what counts.** Red and green packs are cheap to make too many of. When the next kind opens, turn
  the iron splitters to the mall and the steel, and let the first two run on what is left: engines are steel, gears and pipe.
- **Look at a whole hour ahead on the bench.** Open the later research there, put up all the later parts, and run ten minutes: it
  showed a yard without a power line, a pump field without pumps and a steel belt with nobody at its head, in one go.
- **A part planned on another part's belts or poles falls with it.** The heavy yard hung on an eastern works that had left the plan.
- **After every redesign, ask three questions of the whole plan and not of the part.** Do two files want the same cell (`clash.py`), does
  a paste cut a wire that stands (`cutw.py`), does a file lean on a pole that no earlier file brings (`dep.py`)? Each of the three has
  ended a run: a belt road through the new smelters, a mine field gone dark, a mine that waited for the heavy yard's pole.
- **Compile in the order things are built.** A part is tied to the nearest pole that stands in its world. When that world holds parts that
  come later, it stands dark till they come.
- **Nothing is rebuilt before construction robotics.** What falls before 79m leaves no ghost: the outer parts are pasted again by a trigger
  on losses, and guns far out get their first ten rounds by hand.
- **Split a far part where the base's reach ends.** The smelters go to fifty base robots in one paste, the mines to the spider.
- **A drill the game refuses holds the whole piece.** A mine cell half off the ore never counts as built, and the spider stands there until
  its clock runs out. Ask the ground first (`noore.lua`) and leave those drills out.
- **Idle for a moment is not done.** The spider left with thirty-eight furnaces of ninety-eight because no logistic robot was free just
  then; it stood six minutes over the ghosts. Ask twice, twelve seconds apart, before leaving.
- **Plain hands at a cable maker are half a maker.** Four plain hands put down two hundred cables a minute where the circuits eat three
  hundred. Look at the hand before adding a machine.
- **Plan the power before the thing that eats it.** One kit reactor is forty megawatts: iron, copper, science and oil take twenty-six, two
  steel lines four, a circuit district eight.
- **The spider goes when its robots are aboard.** It walks faster than they fly, and with their charge gone they fly at a fifth. Two of six
  guns and three of ten road pieces stood after a play in which every line had "passed". Fourteen seconds after the last piece cost
  four minutes in all; a mine field that never comes costs a third of the iron.
- **Robots die in raids.** Seven of ten in the north. Take twenty, and give the far building to another trip or have more made first.
- **A clock beside a wait hides what failed.** It keeps the run moving, and nothing says the piece is missing. After every play list what never
  stood (`names.py`), before looking at any rate.
- **Guns stand where biters came by, not where the nest is.** Sixty came down between two batteries. And look at the rounds, not at the guns:
  twenty-four stood there at 71m with three rounds each.
- **Kill the nest before the gun line has to hold.** Mines ready ten minutes earlier (the oil field before blue science) ended the northern
  raids; guns only put them off.
- **An upgrade pasted later can turn standing belts back.** `turned.py` finds cells two parts draw facing different ways; it was half the copper.
- **A pipe beside a foreign pipe joins it.** `pipemix.py`; compile with the standing pipes kept off, not only their cells.
- **One maker, one thing, or a gate that waits for the last one.** The laboratories' maker went over to assemblers at 43 of 48.
- **In orbit give each collector one kind.** Open to all, they stand full of metal and never catch ice, which is one chunk in six.
- **What flies must not hang on what lies in the hub.** The engines' makers take from the crusher; a tank between plant and engine is a trip.
- **Look for the thing in short supply before adding machines.** Two stations with one ice stream make as many packs as one with four presses.
- **A missing small thing far out stops everything behind it.** Three wooden poles short on the wells' road: seven pumps dark, no gas, no
  explosives, not one rocket, no raid, and the copper mine eaten at 91m. The stock of the cheapest part is the one to keep high, and a load
  leaves only when all of it is aboard, however late.
- **Know which robots are idle, builders or carriers.** `memory.networks` gives builders first, then carriers, each as (busy, idle). I had the
  two the wrong way round twice, and drew the wrong lesson twice. A bench look settles it: forty builders at home and ten in the spider (not
  twenty, as I wrote for a day) make "40 busy, 10 idle" whenever the spider stands at the dock.
- **The carriers were the narrow place, not the builders.** All fifty in the air from 48 to 80m, one iron plate to a flight: rounds take four
  plates each, a turret forty things, and two asking chests ordered three hundred a minute. So every load of the spider's left by its clock,
  without furnaces, rounds or rockets. Whatever is made by the hundred stands on a belt; robots bring the tens.
- **Do not add to a full queue.** Eight hundred belts for smelters whose ore was half an hour away went in between blue science and the yard,
  and neither stood. Order the next site when the last one stands.
- **A port gets a pole line of its own.** Leaning on a wire of a later part it stood dark for thirty minutes.
- **An engine wants a level, not a quantity.** Thrust goes with how full the tanks are: under an eighth the ship falls back to where it came
  from. Water in barrels fills them: forty barrels, one rocket, a trip.
- **Iron up, magazines aboard.** A rocket takes a hundred magazines or a thousand plates, which are two hundred and fifty.
- **Pad and hands instead of robots.** A landing pad asks for packs from orbit by itself; a hand onto the free lane of the packs' belt feeds
  all laboratories. A belt that joins from the side lands on the near lane, and that one was full.
- **Settlers come between two looks.** Aim raids by area, look again before each, and expect a new nest within the hour.
- **A gate on `made` must lie under the maker's own stock limit**, and every item in a list needs a maker: `made steel-chest >= 38` with a limit
  of fourteen, storage chests that nobody made.
- **Count plates of each kind before adding what eats them.** Iron went to two thousand a minute while copper stood at five hundred.
- **Scout for the big patch in the first quarter hour of the spider's life.** Eight million copper lay four hundred tiles away.
- **Look for the hole in the build, not for the slowest part of it.** Parts standing, minute by minute, shows it at once. The eastern iron
  (seven hundred parts) went into the ten empty minutes and stood at 50m instead of 75m; iron went to 2,500 a minute at 68m.
- **One site after another.** The smelters stood nineteen minutes short of their last twenty belts, because four more sites had been ordered
  behind them. Ghosts are served in no order; a belt with one gap carries nothing.
- **Do not take from one gun line to give to the next.** Three replays: whichever battery I put off was the one they came through, at 64, 66
  and 68m. The answer was more turrets and rounds (a fast hand for one plain one), and a gate that keeps a reserve and lets go what is above it.
- **A plain hand is fifty things a minute.** Twelve magazines, a turret and a quarter. Look at the hand that feeds, before the machine.
- **New iron needs a road to the mall too.** Nine hundred plates more went to a row that eats four hundred and fifty, and the mall's gear
  makers stood dry beside it. One splitter and nine belts.
- **The spider at the dock is ten robots off work.** Sixteen minutes for the last three hundred belts, and copper came that much later.
- **Hands do not load a spidertron** (bench: held, waiting, for a chest on each side of it). Its load comes by robot, one thing a flight.
- **An escort first, then its rounds, then the walk on.** Six guns with a round each are six guns lost, and the robots behind them.
- **Count the bill of a whole chain before setting a maker's limit.** Seventeen chemical plants stand between the wells and the lubricant. The
  slot stopped at fourteen, and thirty minutes later there was not one electric engine.


## Middle game, 23 December (89 to 141m, five replays)

- **One root under many symptoms.** Robots stuck at seventeen, plastic backed up, red circuits at a third, roboports late: all of it was copper, and the
  copper was one nest. Two single spawners west of the home (-211,-4) and (-351,-11) bred everything that came from there till 85m. Sixty rockets,
  forty seconds beside each on the way past, and the western iron, the power line and the smelter stood untouched.
- **A raid is finished or not started.** Beside the rockets' own store two launchers fill in a minute; two and a half minutes beside six nests kills all of
  them. Twenty-two seconds with one launcher killed none and woke eighty.
- **What feeds a far mine is its weakest pole.** The copper's power ran past the western iron: thirty-two drills dark because the neighbour's poles fell.
- **A clock starts when its own work starts.** My sites' clocks ran from the piece before, so a guard or a raid in between ate the next piece's time:
  the spider walked away from thirty-six belts with a hundred and forty aboard. An ore belt with one hole brings nothing.
- **A paste that is refused reads as built.** Unseen ground under any part of a file (what stands there and is only named in it, too) refuses all of it, and
  `built NAME` holds at once. Far parts wait for the spider to have been there; a long chain is cut where the seen ground ends.
- **A gate above a maker's stock limit never opens** (again: passives >= 44 with a limit of 24). `gates.py` before each replay.
- **Home robots are for what is near.** Seventeen robots flying steam engines five hundred tiles left the heavy yard next door as ghosts. Far work waits till
  forty are idle.
- **Two takers on one pipe share it evenly, whatever matters more.** The cracker had the lubricant's heavy oil; a tank with the cracker behind its level puts
  the lubricant first.

## From the long replays, 84 to 215 minutes
- **One cheap thing at zero stops everything dear.** Wooden poles were out at 120m; the eastern circuits, two ports and every bitten power line stood dark
  for ninety minutes, with 250 robots idle. When many robots idle over a few ghosts, count what the ghosts are, and look at that item's maker first.
- **A shared machine needs one owner.** Two chains of triggers on one mall slot: the second took the medium poles off it, and the first waited for them
  for good. One slot, one chain; anything else that wants the slot goes into that chain in its place.
- **A gate must be reachable under the maker's own limit.** "Made 34" behind a hand that stops at 20 in stock never comes true unless something eats them.
- **When a chest or machine is taken for another job, ask who still lives off it.** The pole pair lost its two asking chests to the silo's maker.
- **Read the fluid side before adding machines.** Advanced circuits fell by a third because one plastics plant sat on three old wells while five new
  refineries stood full. Eight pipes gave it back. Full output on one side and nothing on the other is a missing pipe.
- **Count a rocket backwards before the silo stands.** Fifty of each part: one low-density pair and three fuel makers are a rocket in eleven minutes. Six
  belt-fed structure makers and six more fuel makers fit the refineries that exist.
- **Reach is a box, and the last tile counts.** The power plant's pump was half a tile outside the last port's reach: forty engines, no water, no power.
- **Ports before modules, and port by port**: each new port shows the ground for the next. A chain pasted whole over unseen ground is refused.
- **Guns empty themselves.** Three of the steel works' four guns had no rounds at 150m. A repeated order of five rounds each keeps them honest.
- **A ghost on a robot's book is nobody else's.** The spider's robots order what they pass, and it walks thirteen tiles a second: they run after
  its trunk for the belts, spend their charge, and creep back at a fifth of their speed, five hundred tiles. Thirty-five belts of a road stood open for
  ten minutes with sixty idle builders and fifteen hundred belts beside them. Order a site where the spider will not pass, or after it has; and let
  it carry nothing home that the ghosts on its way could ask for. (`rord.lua` prints each flying robot's orders)
- A block added to a plan that has been played goes after the last clocks, right before `end`: put before them it moves their place, and the play goes on from the first clock that had not begun, an hour too early (12-23).
- `look.sh 0` reads the bench as it was last loaded, not the play: I took a stale silo for an unfixed one for half an hour (12-23). Give it the minute.
- A generated file edited by hand is undone by its generator's next run: three slot programs went back to old limits and a wrong ingredient, and one slot stood from 90m to the end (12-23). Edit the generator.
- **What a changed plan must keep to resume** (three restarts from zero on 23 Dec): a block's first `when` counts as started from tick 0, and a padding block's second one from
  60m. So: never touch an old block's first wait (put the new condition second), new blocks go behind the last one in the order they were added, and a new site takes a tag
  that begins with `v` with its own `{clocks()}` at the very end. `python whynot.py OLDPLAN MIN` names the statements that differ, in seconds: run it before `lspz.sh`, not after.
- **One short load idles a whole field.** The spider left with 322 of 585 belts, 83 cells of the south-western copper road stayed ghosts, and copper ran at half for the
  rest of the run: no ground, no structures, a third of the units. A trip that carries a road takes a hundred belts over its bill and goes when its robots are idle.
- **Count the slowest metal, not the busiest one.** A platform's ground is 20 steel a tile: two platforms are 13,000 bars and the base made 230 a minute.
- **A part's own old pieces are obstacles.** `planned()` keeps new routes off everything the plan pastes, which includes the last cut of the same part and of its neighbours that
  move with it: nets then fail one after another with no visible obstacle. Name every part of the chain that is being remade in `but`.

## After the review of 23 December, 14:20
- **Finished is not in service.** Two hundred construction robots lay in chests while 280 did all the building: the hand-over was written robot by robot and ended at the 240th.
  A standing rule (thirty in stock, twenty-five into a port) has no end.
- **What is given to one user for a while needs the line that gives it back.** The advanced circuits went to the silos at 156m, and blue science made nothing from then on; every
  technology after the silo waited behind it, unseen, because I was looking at rockets.
- **A program pasted at an old slot brings its chest along.** Two asking chests cleared for the silos were back at the mall, and the first silo stood twenty minutes for want of one.
- **An order into a machine queues behind every ghost.** With fifteen hundred ghosts out nobody carried one starter pack in four minutes. Load rockets when builders are free.
- **Follow a new splitter's belt to its last user.** Eight makers of advanced circuits stood without a single green one in every play so far, at the end of a belt that the
  processors before them ate empty.
