# Lessons (keystone), newest last

- Twenty roboport chargers are more than six solar panels: two new roboports before the reactor was warm stranded every robot. Power first, then reach.
- A hand at a bench whose machine comes and goes needs a filter. Two of eight benches locked up on one wrong item (Spine's tips.md says the same).
- Burner drills dropping straight into furnaces give 15 plates a minute each from the kit alone: six on iron made the rated 90 a minute from minute 8.
- **The 86 technologies are not enough for a ship like Spine's Albatross.** Same ship, same hold: with no damage research it lost pieces before Fulgora and
  was destroyed a quarter of the way to Aquilo with 9,500 rockets still aboard. With damage 6, firing speed 6 and explosives 8 it reached Aquilo unhurt.
- That ship's oxidizer and its magazines are made of the same ore, and the magazines win. It stood at Aquilo, and again at 7 % of the last leg, with fuel, ice and
  8,000 rockets but no oxidizer. A ship's timetable must ask for oxidizer as well as fuel, and its ore needs a floor the ammunition cannot go under.
- Ice decides when a ship leaves Nauvis: its reactor drinks what little comes in. 48 game minutes were not enough to fill the oxidizer tank.
- Armour is not the point, health is: a medium asteroid (400) takes 89 plain bullets or 56 piercing, a big one (2,000) ignores bullets and takes 11 rockets with no
  explosives research. The second lost ship had 7,400 rockets aboard and 21 big asteroids round it: **four launchers were too few, not the rockets**. So launchers
  and rounds are a cheaper answer than research, as far as they go (`lua/asteroids.lua`).
- A departure rule has to be one the ship can meet: "ore > 1500" on a hull that stops gathering at 500 waits for ever.
- "Built" is not "running". The shelves all stood while half their furnaces had no fuel: two burner drills dig 0.5 coal a second, pits and shelves burn 0.8. Read
  the rates of the layer after its last line, and `fk alerts`, before calling it done.
- The far ship's ring belt is its throat. Flight a died with 5,660 rockets in the hold while 7, then 9, then 12 turrets stood empty. Launchers need rounds from
  near by, not a place at the end of a lap.
- `when built` said the mall was done and it had never seen a plate: both trunks' last tiles faced east, the lanes began one cell south. Each layer's test
  has to be something it *made* (`when made`), not that it stands.
- A mall with its signal wire missing does not stop, it floods: 174 stone on the ring against a limit of 30. A bench that leaves the wires out tests another machine.
- Three bench faults looked like module faults in one afternoon: split power, missing signal wires, two feeds on the same cells. A bench now says NOT A TEST for the
  first and the third. Look at the belt before the port when a module measures wrong.
- Requester chests are a budget of ten until logistic-system, which costs space science. After F4 all ten stand: plant, two hubs, lab, four coal feeds,
  stone and wood. The next one needed has to come from F1's yard, or the item has to come by belt.
- The kit's roboports are spent too, and new ones need red circuits. Until F6 runs, robots build only within x 152 and y 164.
- The kit's 200 stone and the loose rocks lasted until F4, then the mall had none, and nothing said so: it had simply stopped making furnaces. After each layer, read the
  stock for what is *missing* as well as for what is there.
- The parked spider's robots help take things down, and what they take goes into its trunk, not the base's store. One requester chest lost that way kept steel from starting for
  an hour. It walks clear (21 cells) before anything scarce comes out.
- A technology behind a trigger (first crude, first uranium, first rock) cannot be queued before the trigger has fired, and the line says so only in the record. Research lines
  are cut at every trigger, with a `when research` between. 29 of the 86 are triggers, so this comes back on every planet.
- The game's research queue holds seven and drops the rest without a word. A long list goes into an `on ... when alert no-research do research` line instead.
- A port of two items on one belt is only for items that go nowhere else. As soon as one of them branches off, the other leaks with it (plastic and sulfur, red circuits and
  sulfur, both caught by the compiler). A module takes them on ports of their own and pairs them inside.
- Blue science ran at 29 a minute on the near fields alone, where I had worked out a third of that: a full mall draws nothing, so what it leaves is far more than its full appetite suggests.
- An outline that reads well can still have eleven holes. Written as data with a check (`sketch.py`), it showed in a second that the kit's 20 MW runs out before the first far smelter,
  that crude is short four times over, and that military science stood before there was iron for it. Redo it whenever a measurement changes.
- A splitter's anchor cell moves with its direction (N: x-1 and x; E: y-1 and y; S: x and x+1; W: y and y+1). Two of Ram's stood one cell off, and every gun was empty.
- `fk paste ... ghosts` refuses a whole layout if one chunk under it is not generated; the play goes on and only the record and `fk paste` say so. `force` generates the ground. The first M1 trial
  spent an hour of game time with 4 of 6 pastes missing. The record marks a refused paste as built at once.
- A ship that vanishes with its guns standing has lost its hub. Look every twenty seconds, not every two minutes, and at the hub's health first.
- What a cargo bay holds goes when the bay goes, and bays that hang on it go too. "Thousands of rounds left in the hold" can mean no hold.
- A railgun kills what of ours stands in its line. A drawing that puts anything before one shoots itself.
- Two spares that found no room (splitters, undergrounds) cost a ship: the bench's own line said `ONLY` and I had not read it. A hold is a budget.
- One ship flown once says nothing. The same drawing was lost at 36 % and at 93 % of the leg. Three of each, and the hard stretch alone (`lab/duel.sh`), is 40 seconds.
- **Ask what the tree demands before sizing a stage.** Purple and yellow science had a stage before the planets; nothing before Vulcanus and Fulgora asks for them, and foundries make them for about half the ore. Both holes in the plan closed.
- A whole base put down for free found in a quarter of an hour what no module could: with the far copper running, the nests beside it take the base apart.
- A spider that stands among its own turrets cannot lift its legs and stays there, "moving" at speed 0. It stands beside a stand, not on it.
- The robots' stock is thin (a tap stops at a hundred): ask for 400 plates and 120 come. Several small deliveries, or a belt.
- A worm reaches 25 cells and a turret 18. A stand between the two is only shot at: one beyond 25, the next about 12 from the worms.
- Nests cleared once grow back elsewhere: two hours after the raid the mine they had stood by was attacked from new ones. A raid buys time for a build; a mine needs a guard.
- Roboports more than 50 apart are two networks, and nothing says so: the far one stands, charged and idle, and all beyond it stays ghosts. And they go first: behind 2,700 other pieces they came last.
- A mine whose belts nobody empties stops within minutes and looks like a fault, or hides one. M1's iron and M3's copper both did.
- A wait in a play that can never come true costs hours. Look at the ghosts by kind as soon as the count stands still.
- A plan that adds up its research and never asks how fast the labs are is wrong everywhere at once. Any total in the sketch needs a rate beside it: launches, research, then robots.
- What a played base really does is worth a look even when the play was about something else: M3's record held the labs' real rate all along.
- A bench with "research ALL" has productivity the plan never buys. `lua/plain.lua` takes it back.
- A works that melts the water for its own steam dies of one module too many, and cannot start again. Its load needs a margin, or its melters a source apart.
- Give a works one thing it lacks for free and look what it does next: brine for nothing showed in ten minutes what Aquilo is worth and what holds it.
- **A rate that holds for half an hour can still be stock.** Blue science ran at 30 a minute on red circuits made at 12: the belts and chests held an hour's worth. Compare what is made with what is used (`get_flow_count` both ways), not packs alone.
- **Wells run down**: 12 % of what is left for each hour pumped, to a floor of 2 a second each. Speed modules only pump them out sooner; mining productivity is the one free gain. An oil field is an amount, not a rate.
- Basic refining gives 45 gas for 100 crude, advanced with cracking 97. Change home over as soon as it is known.
- The game joins any two pipes that face each other, whatever they carry. The router knows standing pipes only as taken cells: `district(joins=...)` says which are meant and keeps clear of the rest.
- A roboport missing in the middle makes two networks, and robots born in the far one never leave it. `lua/nets.lua` lists them.
- A smelter's belt has plates on one lane. A side-load (a dummy belt behind the corner) moves them to the other.
- A layout that ran on the bench goes into the base as it is; route only the lines to it. The whole site at once did not route.
- **Home needs a closed ring before hour 5.** Eleven scattered stands held till hour 7; then biters tore out the poles between the reactor and the base, and the chests with every fuel cell. 44 stands of four turrets, 24 cells apart, let nothing through: 2,500 biters by hour 10. Guns first, whatever else waits.
- Which nests grow, and where, changes with every small change of the plan. A defence that knows where they come from is no defence.
- **A plan must not hang on one thing that cannot be had again.** The kit's spider died twice at a spot it had passed twice before.
- Turrets run dry in an hour of siege. Each stage opens with a tour that fills every one below twelve magazines.
- **A reactor stops at fifty spent cells in it**, fuel or no fuel: hour 9.4 with the kit's. A hand must take them out.
- Turrets, belts, furnaces for a stage are made in the stage before: the mall's hands get higher limits by pasting them over themselves. M4 took 36 minutes once nothing was missing.
- A second `carry` into the same chest takes the place of the first one while that is under way. One load at a time, or a chest each.
- One lane is half a belt. L1's line gave 7.5 a second until a second plate row was led onto its other lane.
- A belt's end that faces another belt drips onto it. The mall's iron blocked its brick for good that way; four hours later six furnaces were missing.
- Robots of a base that builds have no time to carry. What a works needs steadily comes by belt.
- Platform floor is steel, 20 a piece: a freighter's hull is as much iron as an hour of the far iron.
- `made` counts nothing that is made in orbit.

- **A silo fetches a mixed load for a platform only when every item of it is in stock.** The freighter's three collectors lay in a chest for an hour because sixteen turrets and two speed modules were missing: `lab`-look `orbit.lua` shows what a platform still asks for, and each of those has to have a maker.
- **`ghosts` in a plan's wait looks at Nauvis alone,** and `have FLOOR < 40` never holds once the works make floor: for a platform's floor a set time does.
- **What an attack leaves behind is taken back by box, not by distance.** `creep.lua back` once took the iron mine's own stand along, and fifty minutes later the mine was gone: it now gets every stand the plan wants to keep.
- **The first worm of Vulcanus needs neither yellow science nor uranium** (`lab/worm.sh`, block at -56,-143 on its round, ten rounds a turret): plain magazines at bullet damage 5 and speed 4 in 96 turrets kill it with 63 left, at speed 5 with 75 left; 120 turrets lose about 35; at damage 4 it is won by a hair. Piercing rounds, 96 turrets, damage 4 speed 4: 23 lost. Below speed 4, or with 40 turrets, or damage 3, everything is lost. The ship makes plain magazines out of asteroids, so the fight costs two or three rockets of turrets.
- **Read the worst findings of a compile, not the first fifteen.** M8b's coal had no route at all, because the compile knew none of M3's roboports; the line that said so stood behind 130 lamps without a pole. `base.py` now sorts it to the front, and `others=` brings the other drawings' ports.
- **A mall is as fast as the hand at the end of its goods belt** (one plain inserter: 50 pieces a minute for everything it makes), and its ring as good as its fullest lane: at 200 iron plates steel found no gap, and in two hours four assemblers were made. At 130 it makes five a minute.
- **What is swapped into a running belt goes first and alone.** R1's taps were ordered with a thousand other ghosts, and copper stood still for 26 minutes.
- **A two-by-two piece's anchor is its lower right cell; a cliff refuses a ghost without a word** (`cl.lua`-style maps show both).
- **A worm of Vulcanus is fought from the ground beside its own** (`lua/edge.lua`): turrets there do not wake it, a compact block of 14 by 12 with plain magazines wins four times of four at damage 4, a long shallow one two of three. A cargo pod holds ten stacks.
- **A box ordered out takes the spider in it along**: it is marked, stands still for ever and its robots with it. Order round it. And it does not cross lava: the way west from 14,-139 goes round by -12,-100.
- **A start from a stage's save leaves out what that stage's plan still had to say.** R1's second load of circuits never came, and M3 waited half an hour for two chests. Rehearse with the stage before in the plan.
- **Every far works needs a guard on every side with nests behind it** (`lua/threat.lua X,Y` lists nests, worms, stands and their rounds by distance): M8b was open to the south, where eleven nests lay 80 cells off, and lost half of itself at hour 8.6. One strike from a depot on that side took them all for three turrets.
- **Home's copper ore is gone at hour 5.5** (`fur.lua`-style counts: 22 of 25 drills on empty ground), and red science, circuits and the mall lived on scraps: blue packs at 5 a minute instead of 30, the silo known an hour late. M3's far copper takes the line over (`make_homecopper.py`). Look at what the drills say, not only at what the belts carry.
- **One reactor is 40 MW, and the base asks that much at hour 7.** `lua/plant.lua` shows cells, heat and load. `make_react.py` sets a second one beside it.
- **Two kinds of packs on one lane stop each other** as soon as a study wants only one of them: white comes down only when the last military study is done.
- **A drill on uranium is refused before uranium mining is known; a request to a pad in the second it is built is answered "gone".**
- **Two orders into one chest get the same slots, and what comes second goes home**: 445 of 500 circuits, half an ore order, the wall and grenade chests. `make_run.py` gives every order slots of its own (`slots()`, stack sizes in `ents/stacks.txt`).
- **A silo sends the least load a list names or nothing.** Twenty-five poles with twenty-one in stock, ninety circuits still lacking of a hundred with a least load of a hundred, ten panels asked for by ghosts: each held a ship for hours. So: stock limits above every list (`mall_up`), the least load halved (`base.least`), the last pieces of a hull asked for by hand (`lua/ask.lua`).
- **What a hull asks for blocks every other platform until all of it can be made.** The freighter's thrusters wanted the white packs of the station whose panels waited behind them.
- **Does the plan study what it makes?** `lab/known.py` reads the joined plan and answers; repair packs, radars and solar panels were missing.
- **`stands` counts Nauvis, `arrived` is true of a spider that never left**: it gets a new name on each planet, and boards only when the hub holds its first load (`aboard=`).
- **A works whose hands ask the network needs the network over it**: the centrifuges stood 6 cells outside every roboport's 25 and did nothing for four hours.
- **A requester asking for one cell at a time is a reactor's death** when the cells are made 440 cells away: the robot flies longer than a cell lasts, power sinks, the robots' ports with it.
- **The home coal pit is dug out at hour 13**; M4's branch and with it the rocket fuel hung on it (`make_coalturn.py`).
- **One pole on a worm's ground wakes it.** The ore line's northernmost pole stood 7 cells inside; a third of the works went before the block was up.
- **On Gleba turrets find no ground** (wetland), the spider's rockets do the work; it waits six minutes for its launchers to be loaded, or it dies on its first walk. Twenty-five rockets fill a launch.
- **Fulgora's lightning takes a piece now and then**: a trip counted to the last pole stands unfinished.
- Look for a repeated count when a landing is rehearsed with freight stood in: my own stand-ins (what flies, what counts as flown) cost three plays.
- **A silo sends a rocket only when the whole load fits in the hold.** It tops a rocket up to a full tonne with whatever else the ship asks for (14 panels, then 700 iron plates), and with 6 free slots of 159 it stood ready for three hours and sent nothing. A freighter needs ten slots free at the last load, and one for the spider: she asks for 7,500 iron plates now, not 9,000.
- A silo outside every port's reach makes rockets and never gets cargo: the yard's third stood so.
- Works that burn calcite stop all at once when the robots' stock is out. M11 in full eats 17 a minute.
- Home's fields run dry one after another: iron by hour 12, the coal for the mall's steel by 17. Each first shows as something else (no green packs; no steel in stock).
- **A refinery's least product stops all its others.** The launch yard's gas went into a little plastic for the structures; once M11 brought plastic of its own the gas stood, the light oil with it, and rocket fuel fell from 36 a minute to 11. The gas goes into the fuel itself now (`make_gasfuel.py`): 41.
- A wait for a study that does not exist passes `--check` and never ends (`assembling-machine-3` for `automation-3`): `lab/techcheck.py`.
- `when made X >= N` counts from the kit on, and orders of earlier stages count too: `lab/made.py` finds the marks that are met before anything is made.
- A study without its packs at the head of the queue stops every lab, whatever stands behind it.
- **An idle home is a quiet home, and proves nothing about its guard.** The chain whose circuits starved held to hour 33 with 255 turrets lost; the same base with that mended worked, smoked four times as much (10,000 against 2,400 standing in the air), and was overrun from hour 15 on: 1,400 piercing rounds an hour beyond what was made, none left at 16.5, 1,600 turrets gone at 19.
- **Over half of home's smoke is its drills** (599 of 1,070 a minute). Three efficiency modules a drill take four fifths of it and of its power: 33 drills were fitted by robots in half a minute (`make_clean.py`, `lua/clean.lua`).
- A chain from a save loses whatever the plan's earlier blocks still had to do, here the rounds' loads. What hangs on counted loads should feed itself once request chests are known.
- `keeps` or not: a landing pad with all its trips' lists takes another planet's goods out of the ship. The pad's standing list alone (`trip=stay`) when she calls with a load for elsewhere.
- A play that says nothing may stand still: look at its last line and its hour, not at the silence.
- **A strike lives off what lies beside the port** (hour 22, evolution .59). Out of home's store, 400 cells off, 130 turrets were shot piece by piece. With two buffer chests at the port (100 turrets, 800 piercing rounds, repair packs), steps at 40, 28, 18 and 15 cells and three minutes each, 72 turrets took five of six nests for about thirty. Stands more than 32 from any nest come home between the steps, or the third step finds the store empty.
- **Robots run out unseen**: 477 builders at hour 14, 88 at hour 21, not one free; 97 carriers, not one free. A hand on the port's own count (`read_robot_stats`, signal T < 300) keeps the builders up out of a buffer chest; the carriers' works asks for its own red circuits.
- **`back` takes only what `go` placed** (it is written down in the game). Before that it sent a whole side of the home ring to the store.
- **Never put an old file back while another game plays from the same folder.** The south-west ring went that way: 70 stood, none was left.
- **A nest that settles between home and a mine kills by the minute and never shows as an attack**: the robots fly straight. At hour 13.4 the efficiency modules for the far drills began to cross the nests at 500,0: ten robots a minute, 700 in an hour, no other loss. Taken out at hour 12.4, with a depot at the port beside it, the same nests cost one turret; at hour 14.7 with 180 robots left and no depot sixty turrets fell and all eight nests stood.
- **Low on rounds, she left with half her cargo.** The timetable's "home" clause gave a low ship three minutes to unload. Now: till nothing has moved for a minute (`lua/route.lua`).
- **"Loaded" waits for everything on every list.** What a list asks for ever and nobody makes for ever holds the ship over Nauvis: refined concrete, lubricant barrels (thirty, all used; the empty ones stay on Vulcanus). Standing lists hold only what has a maker.
- **A maker without a limit is a drain on the ship**: 84 big drills and 28 foundries on Vulcanus by hour 28 (`out/vulcan_caps.fkp`).
- **A leg costs the freighter some 430 rounds**, and Vulcanus to Fulgora is two legs, by way of Nauvis. The round Vulcanus, Fulgora, Gleba (five legs) with 1,300 aboard: none left at Fulgora, a wreck before home. Vulcanus, Gleba, Fulgora is four; with 1,700 and 3,000 plates for the press she came to Fulgora with 800 (`base.py`, `threeround`).
- **Two stages from one save share the benches.** Gleba and M10 both begin where Fulgora ends: the later order for a bench sets its recipe over the other's loads. M10 waits for Gleba's last marks; its lime round for Gleba's first packs.
- A maker beside the silo's takes from the same stock: Fulgora's plant maker had 240 of the silo's thousand concrete.
- **The northern ground is taken at hour 6.3, before anything is built on it** (`north.plan`): by hour 14 no nest stood inside it, for 171 turrets and 22 builders lost in all. A later round of strikes on nests outside it (hour 14.5) cost about a hundred turrets and a hundred builders and freed nothing the plan needs: strike only what lies on ground a stage uses.
- **A chest no port reaches starves in silence**, a requester and a store alike: the rockets' store on Gleba, the heavy-oil barrels at the yard. `lua/unseen.lua` lists them; a look at each new stage.
- **Barrels are a stock, not a flow**: what fills them has to stand and run a stage before the first machine that asks for them.
- **Plastic is what the structure casters lack first**: with a way of its own from M11's coal (`out/caster_way.fkp`) they went to 42 a minute.
- **The third iron field** (`make_farore.py`) and copper of their own for the robot works (`make_robotcopper.py`) come before home's fields end, not after.
- **A far ship ordered too early holds every silo**: Albatross waits for purple's first bench.
- **A stage put into the middle of the plan sends a resume to minute 0.** New content goes to the end of a stage not yet begun, on a condition, without a new `on` line.
- **Gleba's packs are studied on Gleba** (`make_glabs.py`). They live an hour and count for what is left of it: on Nauvis they came three quarters gone, 800 made half a study of 500 units, and the way to the edge asks 12,000. Sixteen labs beside Gleba's pad, eight chests, every other pack flown in (none of them spoils), 1,800 of a kind a round: 900 units in a quarter of an hour, then 33 a minute, what Gleba makes.
- **Count the packs of the whole way out before the last stages** (`lua/need.lua solar-system-edge's studies`): 12,700 red to blue, 12,500 white, 12,000 of Gleba's, 10,500 yellow, 8,500 purple. The white station stood still from hour 20 on with the pad full at 6,000 (`out/white_store.fkp`).
- **A list of five and a list of one of the same goods**: the larger list's least load holds for both. The sixth foundry lay in store beside a ready rocket and was never sent.
- **What nobody asks for stays in the hold for good**: a thousand spoilage and 360 motors were fourteen slots, and with nine free no rocket of a thousand plates goes in. The home pad asks for them.
- **The round of packs costs more rounds than the round of trips**: home with four magazines left. Five thousand plates aboard, and she does not leave with fewer than 3,800.
- **The run from the kit is far ahead of the chain from old saves**: Vulcanus' works 16:32, Fulgora whole 24:16, the launch yard's first works 25:06 (chain: 18:51, 33:18, 44:42).

## Ground and mines (25 December; measured in `lab/mines.md`)
- **Rory's advice, tried and true: mines do what turrets did, for a hundredth of the price, and best together with more ground.** A nest that took 390 turrets an hour fell to 193 mines. The strikes by turret stands and the artillery are out of the plan; `make_mines.py` is the guard now. `claude/combat` has waves against rows of mines.
- **Turrets die to neighbours, not to raiders.** No nest stood in smoke in any play. Ask first what lives within 45 cells.
- **A field must end inside the builders' reach**, with a strip left over: what settles nearest must settle where it can be got at.
- **Outposts before sowing**: on a grid of four no port finds a place any more.
- **Gleba had eight gun turrets.** One play lost all of it after hour 68 and I did not see it for twenty-five hours, because I looked at the ship and not at the planet. A look round has to name what *stands* on each planet.
- **A landing pad that is full does not say so.** What is dropped then lies on the ground: 28,000 things round Gleba's pad, 10,500 cryogenic packs among them. And with the storage chests full every builder hangs in the air with something in its hands. Look at the free slots of pads and storage, not only of holds.
- **Rocket fuel for lighting a tower is asked for ever after** (Aquilo): the four chests burnt what the silo needed, and the ship came home empty.
- A file used by a play and then changed sends the play back to its first use: new ways go into new files while one runs.
- **What goes to the head of the queue must have every one of its packs being made.** `stronger-explosives-2` wants military packs; they had run out by hour 14, all labs stood for eleven hours, and I looked at turrets only. `watch.sh`-like looks have to name the study and whether it moves.
- **A chest that asks for what spoils needs its rubbish taken away.** Every pack that rots keeps a slot to itself; after some fifty idle hours all 48 slots of the lab chests on Gleba were spoilage, and neither fresh packs nor cryogenic ones got in. The chests now send away what they do not ask for (`trash_not_requested`, a tick in their window). With that the first cryogenic packs of any play went into a lab (`raid3`, hour 127, Gleba's farm restarted by hand).
- **Nests are struck by many builders at once or not at all**, with the mines their hit points take (a big worm ten). Four mines to a worm fed it a builder at a time: a thousand gone in ninety minutes, eight left.
- **A lab does not empty itself of what rots in it**: the slot of the next pack stays taken. One hand per lab with a filter for spoilage; the labs went from one at work to sixteen.
- **Count the goods of the last guns too.** Thirty railguns are three thousand quantum processors: 2,000 units, 2,000 carbide, 3,500 superconductors, 2,600 fibre. The bench had been lent the guns and never said so. Fibre takes carbon, one each, and Gleba got fifty a round.
- **A loop wants a gauge, not a guess.** Aquilo's coolant maker ran by the count of packs in store; with packs waiting it never ran, and the processors use coolant up. A plant shows what lies in it to a wire (`read_contents`): the maker now hears the two that matter.
- **A paste over a machine sets all of it**: a line without its direction turned two plants away from their pipes; one without a pole's copper wire cut it.
- **A bench that changes its recipe must have eaten what it holds.** Two minutes after the count, or the hand holds the old goods for ever.
- **A change of recipe throws out what lies finished in the bench.** The count was full, the piece still in the slot: one boiler of four, and Fulgora waited eight hours. `make_run.py` (`settle`) puts half a minute before every such change; there were fifty places.
- **Give up the mines in the shadow of a nest that cannot be reached.** Renewed, they cost 270 builders an hour, twice what is made; taken up, none.
- **A watch has to name what a stage waits for**, not only that the base is well: the replay stood eight hours behind one boiler with every number I looked at in order. `lua/lacks.lua` over the ship belongs in it.
- **Look at what a thing weighs before planning who carries it.** A railgun is a whole rocket. Brought home by Albatross and lifted to Ram, thirty are sixty launches; Ram passes Aquilo and takes them there.
- **A ship's belts get nothing until the hull stands.** The hands' limits read the ring of belts; while it is being laid they read nothing and load without end. Fifty ore on a lane for eight: no steel, nothing pressed for nine hours (`raid3`, hour 142 to 151).
- **"Quiet for a minute" is shorter than the time between two launches** of a single silo (three minutes): Albatross left Aquilo after the first or second thousand packs of three.
- **A gauge must see everything between the hand and itself.** Ram's ring was read, the seven belts from the hands to it were not: twenty-six pieces nobody counted, every limit passed by as much, two jams. Read them too and the limits hold to within three.
- **What every load asks for is made to stock, not to a count.** Concrete stopped the ship twice, by 177 and by 31; `out/concreteworks.fkp` keeps 1,500.
- **Do not save on what a test said was the cure.** Fourteen spare railguns had brought Ram through three times of three; I sent her with two, for the sake of a dozen launches, and lost her at 0.95.

## From the replay's hours 45 to 95 and the fresh run's behind it (26 December)
- **Circles of waiting stop a run more surely than any nest.** The freighter waited for purple, purple for stone, the stone's drill for the freighter (hour 68). The third iron waited for two splitters, the splitters for circuits, the circuits for iron (47). The plastic works waited for a first barrel of heavy oil that stood behind forty structures in the kit bench's list, and structures wait for plastic (48 to 55). Before a stage is called done, ask of each thing it waits for who makes it, and what that maker waits for.
- **What has no limit eats the last of something.** Purple was made without end: ten thousand packs for three thousand five hundred wanted, and all of home's stone in them. No bricks, no concrete, no walls from hour 84 on.
- **A silo takes the parts first.** With four silos to fill no structure is ever left in store: nothing may wait for forty of them "in store", and the freighter's own two hundred came only when nothing else asked (yellow now takes them out of a surplus).
- **"Quiet for four minutes" over the home pad may never come**: calcite went down 500 at a time as it was used, and every landing began the wait anew. She stood four hours, full. Name the goods instead.
- **Rockets for platform pieces leave full or not at all.** A rocket takes ten rocket turrets; Albatross lacked six, the shop kept eight in store: ten hours. A store's limit must be over one rocket's load.
- **Belts in no port's reach are ghosts nobody sees**: fourteen of the north copper's way, for sixteen hours. After each stage count the ghosts that are not mines.
- **The ring of mines lay on the fruit trees.** 5 trees of 17 plots, then 4, and the farm starved. `lua/sow2.lua` keeps off them.
- **Guard first, and by the straightest way.** Rocket turrets from their own bench half an hour after the first fibre, flown alone: hour 46.4 instead of 52 (never). And their rockets: 200 in store were shot off by hour 62, twelve labs went; 600 now.
- **Aquilo's pipes want a floor, not ice**; two cells of the fluorine line were sea.
- **Quarries**: home's stone fields give some 25,000, 95,000 and no more; one big drill empties its square in ten to fifteen hours.
- A checkpoint's key holds the *content* of every pasted layout and Lua file already used, and the text of each statement begun, a `when` that still waits included. So a mended file of an early hour sends a play back there: a new file, a new block at the end of the stage's list, and the play goes on. `lab` helper: the replay runs from a frozen copy of the plan in a worktree.

## From the fresh run's hours 95 to 120 (26 December): home's copper runs out while Ram loads
- **Copper is the run's clock.** Home, the north and the far field were empty at hour 109, with every study done and nine tenths of Ram's ammunition still to press. The eastern field (922,-247) was tried and cost 3,700 robots for two hours of ore: its straight flight crosses three groups of nests.
- **Fulgora throws away what home dies for.** Its scrap yields 1,550 processing units and 780 structures an hour; the chests kept 300 and 150, and the recyclers took the rest apart. Two limits raised, and the freighter on a round, and home launches without a copper mine. One machine at the end of the belt (copper plate, steel, plastic, all on it) makes 300 structures more.
- **A list's least load is what a silo sends when goods are short.** A quarter of a rocket was the rule of our lists: fifty structures lifted by fifty structures. Where the goods are made more slowly than the silo works, the least load has to be the whole rocket.
- **Send home the scarce half only.** Units and structures are used one for one, so 2,400 units over were eight launches for nothing.
- **A pad that is full stops every ship.** 240 slots of white packs, ice and Aquilo's parts nobody asked for any more. The pad has a switch for it (trash unrequested, `lua/padtrash.lua`); without it nothing ever leaves.
- **Orders by the clock go wrong with a late ship.** The pack trip was ordered, she still waited for units, and two hours later the calcite trip took its place: Gleba's labs stood without a pack while she hung over home with 3,400 of each. One round that does both needs no clock.
- **What stands at the head of a list does not go first.** Albatross waited two hours for three rockets of explosives behind Ram's lists. To send one ship off, empty the other's lists.
- **Never let a ship wait at home for what only she can bring.** Iron for her magazines needs a launch, a launch needs structures, and those lay on Fulgora: leave with five hundred, not eight hundred.
- **Yellow packs and purple want a cap by what is left to study**, not by the shelf. Yellow ate half of the last copper.
- A resume reads the whole record again: with 340 MB of it, four minutes before the play goes on.

## Why the late game choked: no land (26 December)
- **What happened.** The run guarded what it had built and took next to no new ground after the first fields. Biters settled the empty land round it: no nest on the ground seen at hour 4.3, 195 at hour 12.2. From then on every new field lay behind nests, robots died on the way to it, copper ran out at hour 109, and the last twenty hours went into ships and lists that made up for a mine we could not reach.
- **What I missed.** I had the numbers (1.3 million copper ore left at hour 78, three thousand plates a launch) and treated each shortage as its own fault to mend. They had one cause, and I did not find it; it was pointed out to me.
- **Why land is the answer.** Empty ground costs a port and some mines. The same ground settled costs nests: 0.7 builders a kill early, 3.5 at hour 14.5, and more nests come. Ground held early keeps them away from the base, leaves room to build, and has the next ore in it before the last is gone. So late biters are avoided early, not fought late.
- **How much** is a judgement, like spare power: enough that the next thing to build, and the next field, already lie inside. Several times what is built on is cheap at hour 4 to 8; the hand plan uses 5 to 10 as a figure to size by, no more than that.
- **How**: mines go forward, nests in reach are struck at once, and nothing is built or flown over ground that is not ours (`lab/mines.md`).

## Room to grow I did not see: industry aboard ships (26 December)
- **A ship can make what it uses.** Ram pressed her ammunition herself, but of iron, steel and explosives lifted from home: some 140 launches, each fifty structures and fifty processing units. Asteroids give iron and copper (metallic, advanced crushing), carbon and sulfur (carbonic), water and calcite (oxide); carbon, sulfur and water make coal, and coal, sulfur and water explosives. So rockets, magazines and railgun rounds can be made without a launch. To be measured first: chunks caught an hour over Nauvis and under way, against 12,000 rockets, 6,000 magazines and 2,800 rounds.
- **Small ships are growth left lying.** With more floor, collectors, crushers and furnaces a ship supplies itself, and could send goods down. An avenue to try and measure, not a must.
- **What a leg needs must be makeable before the leg.** Railguns are made on Aquilo: a ship gets there on guns and rocket turrets, and is armed with railguns over Aquilo for the last leg.
