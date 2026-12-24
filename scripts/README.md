# scripts: make-script recipes

Python a make script can import (`from scripts.alone import alone`) or copy. Each module uses
only `fk.api` (B18; `tests/test_compile_api.py` and `tests/test_scripts_p50_imports.py` check it),
and each runs its own example on a corpus design: `cd C:\fk` then `python -m scripts.<name>`.

**author** (a module written from a recipe). `python3.12 -m scripts.author logistic-science-pack 15/min -o green.fk`, or
`author(recipe, rate="15/min", *, machine=None, belt=None, inserter=None, fuel=None, research=None, rows=None, width=36,
pair=True, tries=40, seconds=60)`, writes a small `.fk` that makes one recipe at a rate (`15/min`, `0.25/s`, `900/h`), which the
player reads, changes and compiles like their own: a cell of one machine with the belts and pipes that pass it, a `Stack` of `n`
such cells, a box, and a port named for each ingredient and product. The nets are written and the toolkit lays them; the shape
(which side each belt passes on, how far out, the machine's turn, the free columns) is tried from small to large until one
compiles complete and has room for its poles. Two solids share a belt, one a lane, where a lane carries each (`pair=False`: a belt
each); a row longer than `width` tiles turns back under itself; a burner has its fuel beside its ingredients; where the hands
round a machine cannot serve it at full speed there are more machines, each asked for a part of it (`duty`). The kinds are the
ones named, else what the research offers: the electric machine that does most on a tile, the slowest belt that carries every flow,
every electric inserter. The research is `research=`, else the script's own `force(...)`, else the least that gives the recipe, a
machine for it, belts, hands and pipes; the file's first lines say it. Returns `Authored(text, name, ports={name: End(item, out,
cell, side, rate, fluid)}, size, count, machine, rate, layout, plan, tried)`; `make_script(source, layout)` (`--make FILE`) is a make script for
it. What cannot be written is a `CannotAuthor` that says why. Example: the command above prints "LogisticSciencePack: 3
assembling-machine-1 in 10x7, 15 logistic-science-pack a minute, complete (2 shapes tried)", and the file is

    # one machine and what passes it, west to east; cells stand side by side and their belts join
    module LogisticSciencePackCell<machine = assembling-machine-1> box (-1, -3) (1, 3) {
      m = Assembler<entity=$machine, recipe=logistic-science-pack> @(0, 0)
      port transport_belt_in, inserter_in: in transport-belt | inserter @(-1, -3, w)
      ...
    # `n` machines a row
    module LogisticSciencePack<n = 3, machine = assembling-machine-1> box (0, 0) (3 * $n, 6) {
      port transport_belt, inserter: in transport-belt | inserter @(0, 0, w)
      port logistic_science_pack: out logistic-science-pack @(3 * $n, 6, e)
      row = Stack<cell=LogisticSciencePackCell, n=$n, machine=$machine> @(1, 3)
      ...

Measured over the plain game with Space Age (three machines of each recipe, or as many as its belts carry): all 330 recipes that a
technology gives and a machine makes compile complete, 95 in 100 by the second shape, half of them in under a second; the 8 others
are never given in the game and are refused. Of the 313 recycling recipes 221 compile, 90 give back only what they take, scrap has 13
things to sort and one has more than the hands carry. Run in the game (`measure`), modules of 25 kinds made what they say.

**arrange** (a factory arranged from modules). `python3.12 -m scripts.arrange automation-science-pack=60/min
logistic-science-pack=60/min --raw iron-plate --raw copper-plate --area 90x50 -o science.fk`, or `arrange(goals={item: rate},
raw={item: belts of it, or the rows it comes in at}, area=(columns, rows), *, research=None, belt=None, inserter=None, avoid=(),
keep_off=(), tries=12, seconds=600)`. The toolkit places no machine, and this does not change that: the script writes a design the
player reads, moves about and compiles. It chooses a recipe for each thing from the raw things down (the fewest tiles of machine for
one a second, all the way; `avoid=` leaves a recipe out), has `author` write a module for each at the rate it is wanted (a belt for each
item, `duty=` for the part each machine is asked), and looks for places: it walks backwards from what is wanted, a road piece or a
module at a step, until each road starts at the west edge or splits off a road of the same thing that has enough to spare. A raw
thing comes in on the belts there are of it (`--raw iron-plate=2`, or `--raw iron-plate@10,11` for the rows) and is split
between what takes it; a by-product leaves by the east edge, and where half of it covers a later need that need takes from it. No road
carries more than a belt, or a lane where hands load it; a thing wanted beyond that has more modules. Then the whole is compiled, each
module's cell laid once, and the next arrangement is tried until the toolkit's verdict is complete and every machine has power.
Without `area` it takes about five times the modules' own tiles, and more after each fourth try. Returns `Arranged(text, complete, short, size, layout,
makings, placed, roads, raw, left, offer, tries)`; one that is not complete is the arrangement with the least wrong, and `short` says what that is.
`make_script(source, layout)` (`--make FILE`) is a make script for it. What cannot be done is a `CannotArrange`: "1100 iron-plate a minute are needed and 1
transport-belt of it brings 900: bring 2, or ask for less"; it says so too of a thing nothing makes and of an area with no arrangement. Example: the
command above prints a line for each module and

    try 1: 90x50, 7 modules, 9 roads, looked at 1867 places; complete (17.1 s)
    science.fk: complete

and the file ends in the ports on its edges, a line for where each module stands and a net for each road:

    port iron_plate_in: in iron-plate @(0, 24, w)
    make_transport_belt = TransportBelt @(16, 23)
    net road_iron_plate: iron_plate_in -> make_transport_belt.iron_plate, make_iron_gear_wheel.iron_plate, make_inserter.iron_plate, make_electronic_circuit.iron_plate

Counted in the game (2.1.28, `measure`, after ten minutes of filling, 25 at 90 a minute), each asked and made a minute, all on the first to the fifth arrangement and
compiled in 9 to 80 s with four processes beside it:

| a minute | from | modules, roads | made |
|---|---|---|---|
| red and green science, 30, 60, 90 and 120 of each | plates, one belt of each (from 90: two of iron) | 7, 9 or 10 | 30.0, 60.0, 90.0, 120.0 of each |
| military science 30 | plates, coal, stone brick | 5, 11 | 30.0 |
| blue science 15 | ores, coal, crude oil, water | 13, 18 | 15.3 |
| red, green and blue science, 30 of each | plates, coal, petroleum gas, water | 14, 22 | 30.0, 30.0, 30.2 |
| production science 15 | plates, stone, coal, petroleum gas, water | 10, 19 | 15.0 |
| utility science 10 | plates, coal, sulfur, lubricant, petroleum gas, water | 16, 26 | 9.4 and 10.0, its belts still filling after 25 minutes |
| processing units 20, by three outlets | plates, coal, sulfur, petroleum gas, water | 14, 22 | 20.1 |
| Bob's and Angel's red science 12 (`FK_PACK=bobang`) | two ores, wood, coal | 9, 13 | 12.0 |
| Bob's and Angel's green science 12 | four ores, wood, coal, water | 32, 46 | 15.0 |

What it does not do: raw things from any side but the west, two things on one road, recipes that take what they make (they are
left out of the choice), a flow of one thing beyond what one module gives to one taker, the smallest or the cheapest factory.

**alone** (the prototype's `alone`, `fk lab`, `standin`). `alone(source, kind, params=None, *,
rates=None, options=Options(), committed=None, game=None, research=None, ticks=3600)` compiles one
module kind by itself in its own frame (B9: what `route_module` does, step by step so rates can
be written first), judges it, and with `game="routed"` measures the routed layout in a private
game (`measure`) or with `game="lua"` takes the design's own figure (`lua_mode`). `rates`
({port: items/s}) are written on the module's edge ports (`alter(..., rate=, rate_written=True)`),
so the ask table, the judge and the oracle's stand-ins (a chest and loader at each loose edge
port, metered or capped at the rate, O2) all use them. Returns `Alone(design, table, routed,
judged, measured={port: (asked, got)}, measurement, lines)`. Example: `alone(corpus
chain-redchain, "FurnCell", {"plate": "iron-plate", "ore": "iron-ore"}, rates={"ore_in": 2,
"pl_out": 1.19})` prints "FurnCell alone: 10 entities, complete". Measured in a private game
(`game="routed"`, 2.1.27, research all, 12 s, steady after 10,800 ticks): `.pl_in` asked
1.190 got 1.189, `.pl_out` asked 1.190 got 1.189, `.ore_in` asked 1.062 got 0.017, `.ore_out`
asked 0 got 0.017. The furnace made nothing: the stand-in at `.pl_in` fills the plate belt at the
1.19/s the cell passes on in its stack, so the furnace's output has no room. A cell measured alone
wants `rates={"pl_in": 0, ...}`: nothing comes down a stack's first cell.

**netedit** (the prototype's `split-to-chest`, `net-to-chests`, `chests-to-net`, `insert`,
`merge`). Edits of a `Design` between steps, each returning a new design: `split_to_chest(d, net,
name, at, *, role="consumer", entity="iron-chest")` adds a chest as one more end;
`insert(d, net, name, kind, at, *, params=None, inp=None, out=None, consumers_of=None)` puts a
module (a `Buffer`, a `Chest`, a balancer...) in the middle of a net; `net_to_chests(d, net,
provider=(name, at), requester=(name, at))` cuts a net into a robot hand-off through a provider
and a requester chest; `chests_to_net(d, provider, requester)` joins the two nets back into one;
`merge_nets(d, a, b, name, at, *, item=None, rot=0)` puts two nets onto one belt through the
library's lane `Merge`; `split_net(d, net, ports, name)` moves some connections to a new net.
`undo_insert(d, net, name)`, `undo_split_to_chest(d, name)` and `chests_to_net` remove what the
edit added (`remove_net`, `remove_instance`): on hourglass-8to8 each undo gives back the design
as written and `EDIT_LEFT` (what is left for the player: a requester's request) is empty after
them. `rename_net(d, net, name)` is a script helper.
The prototype's `insert` of a whole component file is `add_instance(d, name, kind,
source=FILE)`; its `merge` of whole factories into one plot is a source that instances both.
Example: on corpus `hourglass-8to8` each edit is routed and judged (see the pass 50 note).

**checks** (the prototype's `tools/isotropy.py` and golden step files). `isotropy(source, *,
options, rots=(1, 2, 3))` routes a design as written and turned by each quarter turn and names
the first difference of each turn after turning it back (`turned`): verdict, net table, route
pieces by name, where each piece stands (G26). The turned design is made from the source text
(`turn_source`, `turned_copy` into a scratch folder) and checked against `turned` of the
written design's entities before routing. `golden_record(design, routed, judged)`,
`golden_write(path, record)` and `golden_compare(path, record)` keep a compile's step outputs
(layout digest and entity counts, verdict, per-net judge table, route records) and name the
first difference in words. Example: `hourglass-8to8` prints "rot 1: the same up to the turn"
for each turn; the golden of an inserters-only compile against an express one names the belts.

**hierarchy** (B9, pass 44's recipe). `route_hierarchy(source, *, options, kinds=None,
committed=None)` routes each distinct module kind once (`route_module`), pastes its routes at
each copy (`place_routes`) and routes the top (`route`). By default the copies are the outermost
module instances that own nets; `copies_to_route(design, kinds)` says which. Example: corpus
`bay-redbay` (one `RedChain`, two copies): one kind routed alone, 174 pieces pasted, the same
verdict and entity count as the flat route.

**bill** (the prototype's `material`, `buildstock`, `cost.item_cost` and the design-time part
of `capital`). One shape, `Bill` (lines of item, count, bucket and raw-unit value; raw
resources; intermediates; `table()` and `headline()`), for three questions: `bill_of(*layouts)`
(each entity's placing item, the catalog's `placed_by`, and the modules its `items` attribute
inserts), `added(before, after)` (what a stage adds; what it removes is in the notes) and
`bill_from({item: n})`. `raw_cost(bill, *, stock=(), machines=None, recipes=None)` expands it
through `ratio`, the toolkit's own rate planner, so a recipe is chosen as `ratio` chooses it
(the item's own recipe, then the oil recipes it prefers, else the first, with a
`several-recipes` note; a multi-product recipe's other products are `ratio`'s `also` and are
not credited), stopping at `stock`. Values are the prototype's raw units: every raw resource
1, a fluid 0, furnaces planned electric so a plate carries no fuel (`item_value`: an iron plate
1, a gear 2, a green circuit 2.5, an assembling-machine-2 54). Buckets are the prototype's:
productive (assemblers, furnaces, drills, labs, silos, beacons, and their modules), robots,
infrastructure. `payback(design, layout)` gives the productive capital per unit of output and
the payback in the design's own output (`rate_plan`'s end rates valued in raw units).
`as_filters(bill)` is the library `Bill` module's `bill=`. `tech_value(name)` prices a
technology's packs; `tech_total(name, researched=())` sums it with every prerequisite not yet
researched (packs, lab-seconds, trigger technologies listed, raw units).
`standing_capital(record)` values what a play's record says stands at each interval. Example:
corpus `chain-redchain` is "133,852 raw units, of which 116,340 productive capital, 17,512
infrastructure", 13,961 raw units per red pack a second, payback 78 minutes; the story's stages
one headline each.

**Pricing rules** (card 0036: kept, printed with every table). `Rules(raw=1.0, fluid=0.0,
machines={"smelting": "electric-furnace"}, military=0.25, weights={})` in `bill.py`; `DEFAULT`
is the prototype's figures. Every pricing call takes `rules=` (`item_value`, `raw_cost`,
`Bill.headline/table/buckets/under`, `payback`, `tech_value`, `tech_total`,
`standing_capital`, `capital.score`, `capital.score_read`); the price cache is keyed by the
rules, and a `Bill`, `Payback`, `TechTotal` or `Score` keeps the rules it was priced with. Every
headline is two lines, the second naming the rules: "priced with: a raw resource 1, a fluid 0;
furnaces electric (no fuel); military-only technology x0.25" (a weight adds ", crude-oil 0.1";
`machines={}` reads "machines as ratio chooses them (furnaces burn fuel)"). A raw resource the
rules price at 0 is named once in the notes with its quantity ("362,084 crude-oil priced at 0").
Example: chain-redchain is 133,852 raw units by default and 170,061 with
`Rules(weights={"crude-oil": 0.1})`; an iron plate is 1 with electric furnaces and 1.072 when
furnaces burn coal. The military weight changes the line but no figure today: the api's
`technologies()` carries only the hand and belt-stack effects, so no technology reads as
military-only.

**quality** (the prototype's `fk quality`). `one_craft(recipe, *, at, quality, productivity)`
and `recycling_loop(recipe, target, *, quality, productivity, final_productivity,
recycler_quality, rate)`: the prototype's exact one-pass loop (ingredients, crafts, made, kept,
recycled per tier; crafts' worth of ingredients per target item). The recipe amounts and the
recycler's return (0.25 for gears) come from the `Catalog`; the roll, the tiers and the modules'
effects from the api (`quality_roll`, `qualities`, `module_effects`, card 0035; `roll=` and
`tiers=` stay parameters for another rule). `effects_of(modules)` sums a machine's modules.
Example: four quality-module-3 give quality 0.1 and speed -0.2; one craft of gears at 10% makes
0.9 normal, 0.09 uncommon, 0.009 rare, 0.0009 epic, 0.0001 legendary; gears to legendary at
10%/10% take 1,211.72 crafts' worth of normal ingredients, the prototype's figure.

**ways** (which way to make a thing). `ways(recipe, have(...))` lists the machines, qualities, module
fills and beacon layouts worth having for a recipe: at any price of time, energy and ground tried
(written off over 1 to 1,000 hours, energy from a tenth of coal's price to four times it, ground free
to 300 raw units a tile) one of the rows is the cheapest of all, or within 2% of it (`near=`).
`have(science="chemical")` says what the player has: everything that pack and those before it can
research; or `technologies=["automation-3", "processing-unit-productivity=4"]`, each with what it needs
first; or `machines=`, `modules=`, `beacons=` by name, and `quality=` for the best one to use. A `Way`
has the machine, its modules, the beacons that reach it and the share of them it pays for, crafts and
items a second, productivity, power, cost in raw units, tiles, and `stock` (what stands for one).
`cheapest(w, hours=10, energy=0.25, ground=0)` is the one way that costs least an item, with where the
cost goes. `rate=2` counts machines whole. The sums are the api's `machine_work` (A2). Prices are raw
units as **bill** counts them; a better quality costs what the loop of crafting and recycling takes to
get one with the quality modules the player has; `prices={"crude-oil": 0.1, "beacon@rare": 5000}` gives
any of them. Not counted: belts and inserters, shipping, spoilage, where a recipe can run. It works on
another data set (`FK_PACK`), where prices are rougher. From the command line `python -m scripts.ways
RECIPE [--science PACK,PACK | --tech NAME,NAME=LEVEL] [--rate N] [--hours N] [--quality Q] [--price
THING=RAW] [--json FILE]`. Example (`python -m scripts.ways processing-unit --science chemical`):

    you have: all that automation, chemical, logistic science researches
      machines for it: assembling-machine-2
      modules: efficiency-module, productivity-module, speed-module; beacons: none; quality: up to rare
    processing-unit: 126 ways weighed. Worth having: at any price of time, energy and ground, one of these 4 is the cheapest or within 2% of it
      machine                        modules                  beacons (reach it)  makes/s  more   power    cost  tiles   each
      assembling-machine-2           2 productivity           -                    0.0729   +8%  275 kW     159     21  62.11
      assembling-machine-2@uncommon  2 speed                  -                     0.137     -  305 kW   1,792     21  66.92
      assembling-machine-2@uncommon  2 productivity@uncommon  -                    0.0969  +10%  275 kW   4,969     21  61.92
      assembling-machine-2@uncommon  2 productivity@rare      -                     0.099  +13%  275 kW  34,500     21  68.89
      priced at 0: sulfuric-acid (--price sulfuric-acid=0.1 gives it one)
    cheapest over 10 hours: assembling-machine-2@uncommon, 2 productivity@uncommon
      61.92 raw units each: ingredients 59.78, energy 0.71, what stands there 1.42 over 10 hours
      from 1 h: assembling-machine-2, 2 productivity
      from 10 h: assembling-machine-2@uncommon, 2 productivity@uncommon
      from 100 h: assembling-machine-2@uncommon, 2 productivity@rare
      from 300 h: assembling-machine-2@rare, 2 productivity@rare

**timeplan** (what to build next, and when the goal is met). `python -m scripts.timeplan rocket-part=100`
finds a plan over time: which technologies at which minute, how many machines of each kind on what,
what to put down and what to do by hand, until the goal is in store. The goal is items
(`processing-unit=20000`, several with commas) or a technology's name. It needs a solver, which the
toolkit does not: `pip install highspy numpy scipy`.

- **Where it starts** (`--from`): `bare` (a new character), `kit` (the kickoff kit, its nuclear plant
  taken as built), a state file, or a reading of a game (`fk read -o FILE`) with what is researched
  (`--science logistic`, `--tech automation-2,...`), which a reading does not say. In a running game this
  prints it: `fk game 'local t={} for n,x in pairs(game.forces.player.technologies) do if x.researched
  then t[#t+1]=n end end rcon.print(table.concat(t,","))'`. A state file holds `machines:`, `stock:`,
  `technologies:`, `science:`, `power:` and `hands: 0` for a run without a player (`scripts/timeplan/state.py`
  shows one). The kit is such a run: 50 building robots, a roboport and five more, and no hands.
- **What it may use** (`--allow modules,beacons,machines,research,robots`, all of them unless said): beyond
  what the goal needs, technologies for faster machines, modules, beacons, faster labs, richer drills and
  building robots come in where they pay. The cheap ones start in the plan and are left out one by one where the plan is no
  longer without them; `--search SECONDS` tries the rest, and other orders. `--without NAME,...` does
  without a recipe, machine or technology.
- **Who builds.** How fast a base grows is not a setting. The player's hands put a thing down in `--place` seconds
  (0.5; `none`: it costs nothing). A robot flies to each thing and back, one a flight, so robots build as fast as
  there are robots, as research lets them fly, as far as they have to go and as roboports charge them; and robots
  and roboports have to be made first. The rule is measured (`workbench/robots`, `scripts/timeplan/robots.py`). The way
  is 30 tiles at first and grows with the base; `--trip 200` where the fields lie far out.
- **What its pollution costs.** Running machines pollute, the ground takes most of it up, and what reaches a nest comes back as
  biters. The plan makes the land mines and the magazines that stop them, whichever is cheaper at the time, and robots or hands lay
  the mines. Who comes follows from the enemy's evolution, how many one mine reaches from the size of the crowd, and research on
  either weapon counts. Rounds need the turret researched, and from evolution 0.45 on turrets that fall are put back. All of it is measured (`workbench/attacks`, `scripts/timeplan/attacks.py`). `--nests` says how near they are: `far`
  (300 tiles, the kickoff's map), `near` (200, as on most maps, and what is taken where nothing is said), `none`, or a number. A factory that stands
  says how far the enemy is: `--evolution 0.4 --hours 6`, or `evolution:` and `hours:` in its file.
- **What it takes for granted**, said with every plan: machines are real numbers, nothing has a place,
  things are where they are wanted at once but for the belts that carry them (each item once, the mean
  way from the middle of a factory that size; `--no-carry` leaves that out), ore and oil never run
  out. Gun turrets are counted as they fall, but not the line that has to stand, nor walls, nor clearing nests. Beside a machine go its inserters, belts and poles; a drill stays on its ore. So a
  plan is a pace to steer by and a list of what comes next. Quality, recycling, nuclear power built by
  the plan and other planets are left out.
- **What is shown holds.** `scripts/timeplan/audit.py` replays every plan from the game's facts without
  the program that found it: stocks, power, fuel, machines at work against those that stand, every
  technology's science, the player's time, hands and robots enough for all that is put down, mines and rounds for all who come. A plan that breaks a rule is refused with the rule's name.
- From Python: `plan(goal, state, place=, trip=, nests=, allow=, without=, seconds=, search=)` gives a `Timetable`
  (`minutes`, `lines`, `data`, `write(path)`); `bare()`, `kit()`, `read(path)`, `of_reading(reading,
  science=)` give states.

Found on a shared machine with one solver thread (`--seconds 100` unless said): 100 rocket parts from a bare
character after 56:55, with 2,759 biters on the way; the same from the kit, by robots alone, after 53:21, with 970; 500 logistic
science with Bob's and Angel's mods (`FK_PACK=bobang`, no enemies) after 26:30. A plan moves by a few minutes in a hundred seconds
more: two starts are tried, and small moves from there.

What robots are worth, from the kit, no enemies: the rocket silo researched after 76, 55, 46, 41 and 39 minutes with 10, 25, 50, 100
and 200 robots at the start (`--seconds 60`). 20,000 processing units after 1:28:23, with 2,573 robots at the most and 56,465 things
put down; after 2:42:38 with the first 50 alone, `--allow modules,beacons,machines,research` (`--seconds 400`).

What attacks cost the 20,000 processing units, from one order of technologies, with land mines and what they need put in: 86 minutes with no enemies,
85 with nests far, 88 with nests near. So on that scale they cost little more than the plan's own noise; some 14,000 or 26,000 biters come, and 1,600 or 2,900 mines
stop most of them.

Example, the first lines of `python -m scripts.timeplan chemical-science-pack=1000 --from here.txt`, from 48 stone furnaces, 24
assembling machines 1, 54 electric drills, 20 steam engines and 10 labs, with logistic science, steel and `automation-2` known:

    1,000 chemical-science-pack: done after 19:46 (1,872 things put down, 9 technologies)
      from here.txt; things are put down by hand, 0.5 s a thing; found in 75 s and checked step by step against the game's
          facts; more time finds better plans (--search SECONDS)
      assumes machines are real numbers, nothing has a place, things are where they are wanted at once but for the belts
             that carry them, ore and oil never run out; beside a machine go its inserters, belts and poles; an oil well
             gives 20 crude oil a second
      attacks 60 biters, evolution 0.04 at the end; stopped by 18 firearm-magazine, made and paid for in the plan; nests
             are near; gun turrets are counted as they fall, not the line that has to stand, nor walls
      takes your 54 electric-mining-drill to stand on iron-ore (31), copper-ore (11), coal (9.4), stone (2.2)

    build next
         0:00 to    0:16 put down 6.8 inserter; by hand dig wood, craft copper-cable, craft iron-gear-wheel, craft
                        electronic-circuit
         0:16 to    0:42 put down 13 inserter, 7.2 stone-furnace; by hand craft electronic-circuit, craft inserter, craft
                        stone-furnace, craft transport-belt
         0:42 to    1:53 put down 15 stone-furnace, 15 inserter, 5.9 assembling-machine-2, 1.7 lab; by hand craft
                        electronic-circuit, craft stone-furnace
         1:53 to    3:07 put down 18 electric-mining-drill on iron-ore, 9.1 stone-furnace, 3.9 electric-mining-drill on
                        coal, 3 electric-mining-drill on copper-ore, 2.7 assembling-machine-2, 2.1 lab, 0.3 inserter; by
                        hand craft electronic-circuit, craft stone-furnace, craft lab

    timetable: l learned (when), r who builds, a who attacks, + put down, = at work at the end of the stretch: what is
               made and by how many machines
         0:00 to    1:53 + 35 inserter, 22 stone-furnace, 5.9 assembling-machine-2, 1.7 lab
                         = iron-plate: 40 stone-furnace; iron-ore: 31 electric-mining-drill; copper-plate: 14
                          stone-furnace; copper-ore: 11 electric-mining-drill; research: 9.9 lab; coal: 9.4
                          electric-mining-drill; logistic-science-pack: 7.1 assembling-machine-1; automation-science-pack:
                          6.8 assembling-machine-1; iron-gear-wheel: 3.9 assembling-machine-1; copper-cable: 3.3
                          assembling-machine-1; 5 more things
         1:53 to    4:52 l engine (3:07), gun-turret (3:07), fluid-handling (4:02)
                         + 24 electric-mining-drill on iron-ore, 22 stone-furnace, 18 lab, 12 electric-mining-drill on
                          copper-ore, 12 electric-mining-drill on coal, 3.8 assembling-machine-2, 0.3 inserter
                         = iron-plate: 71 stone-furnace; iron-ore: 49 electric-mining-drill; research: 29 lab;
                          copper-plate: 18 stone-furnace; copper-ore: 14 electric-mining-drill; coal: 13
                          electric-mining-drill; logistic-science-pack: 4.8 assembling-machine-2 + 4.3
                          assembling-machine-1; automation-science-pack: 3.8 assembling-machine-2 + 3.7
                          assembling-machine-1; iron-gear-wheel: 5.9 assembling-machine-1; copper-cable: 4.6
                          assembling-machine-1; 7 more things
          ...

**capital** (the prototype's `capital.score`). `score(reads)` prices each capital read a plan's
record carries (`fk.api.capital_reads(record)`, pass 51: raw counts taken while the plan runs)
with `bill.item_value` and sorts it into the prototype's buckets: working (production entities
and their modules times the share of the time they ran: the read's `run_s / (count x
seconds)`, at most 1, else by status; drills, labs and beacons by status; robots in the air;
technology in use; the research under way by its progress), idle (items wherever they sit, the
part of a machine that stood, robots in roboports, technology nothing uses) and left out (the
read's `infra`, reported only). Each `Score` has the headline working / (working + idle) and
the doubling time of working capital since the first read. Example (the record shape's own
example read, after a first read by status): "tick 3600: capital 10.3% working", "tick 7200:
capital 12.2% working (392 of 3,216 raw units; 56 infrastructure left out); working capital
doubles in 3.4 min" (50 docked robots are most of the idle part).

**room** (the earlier toolkit's `inspect --room WxH` and `--taps`). Free ground for a new piece,
from a reading (`read_reading`, X1), the terrain of its area (`read_terrain`, Z1) and optionally
a layout still to be pasted (`pasted=`, `at=`). `rooms(reading, terrain, w, h, *, area=None,
pasted=None, at=(0, 0, 0), limit=40, ghosts=False)` gives the distinct free rectangles of `w` by
`h` cells, those a roboport's construction area holds whole first, then nearest the area's
middle. Each `Room` has its box, how many of its cells a standing pole supplies and a standing
roboport's construction and logistic areas hold, the nearest standing pole and the resources
under it. A cell is free when nothing of the reading stands on it (a ghost and an entity ordered
out take theirs), the pasted layout does not cover it and the ground lets a piece stand; a
resource is no obstacle. What reaches a cell is asked of the covers' own checks (Q4, Q9):
`join_standing` brings the reading's poles and roboports in, and `check_power` and
`check_robots` judge a one-cell probe on every cell (`reach(reading, cells)`). `taps(reading,
terrain, *, area=None, names=(), carrying=())` lists the spots beside a standing belt, machine
or chest where a hand's cell and a chest's cell beyond it are both free (a belt from the two
sides beside its run); `tap_plan(tap, "take" | "feed")` is the two `paste` lines for it.
Example (corpus `sushi-red` standing on open ground with a pole and a roboport): "room 8x6 in
-4,-4,40,30: 6 distinct, robots construct all of 6; 1501 free cells, a 8x6 fits at 651 cells",
the first "21,2 to 28,7 supplied 15 of 48 cells construction all logistic all nearest pole
medium-electric-pole 20,3 (1 off)"; 11 taps beside the mixed belt.

**beltread** (the earlier toolkit's `set NET: read=hold-all` and `set X.out -> CHEST: if=` /
`logistic=`). After the route and before the wires step: `read_belt(layout, design, net, *, to,
colour=None, wire=None, mode="hold-all", cell=None)` patches one belt of the net's route (the
one on `cell`, else the nearest to `to`) to read its contents (`circuit_read_hand_contents`,
`circuit_contents_read_mode`: pulse 0, hold 1, hold-all 2) and adds it to the design's wires as
a driver with `to` (an entity key, `.in` or `.out` for a combinator's side) as reader.
`limit_hand(layout, design, net, end, *, circuit=None, logistic=None, wire=None, colour=None,
to=None)` finds the hand the router placed at a port of the net (`hands_at`: the hands that
pick from a driver's cells or drop on a consumer's, by `hand_cells`) and patches a circuit
condition on it (the hand joins `wire` as a reader) or a logistic one (no wire, Y12).
`condition(signal, comparator, constant)` writes a condition as the blueprint has it. Both use
`patch(set=)` (B14), so what they set is the player's and a seed (S7), and return `Edited(layout,
design, keys, wire, findings, lines)`; `place_wires(e.design, e.layout)` then places the wire. A
colour, a condition or a wire left out is a `Misuse` that lists the choices. Example (corpus
`sushi-red`): "belt ~mix/b12 at 4,3 reads mix (hold-all) onto wire read1 (red) with end/m/m",
"hand ~mix/i3 at 3,13 (cu.take) moves while copper-plate < 40 on wire read1", "wire read1 red:
3 segments, 1 pole placed", no wire finding.

**fresh** (the earlier toolkit's `fk fresh`). `fresh(reading, layout, design, *, at=(0, 0, 0),
paste=None)` matches a reading to the layout (`reading_nets`, X4) and lists what holds items its
net does not carry: a belt, underground belt or splitter with an item on a lane no net of it
carries; a hand holding an item its net does not carry or the machine it drops into does not
take; a machine holding an item its recipe neither takes nor makes (modules and fuel are its
own). `Fresh.entities` is the list a removal takes (X11: `((cell, name), ...)`), `Fresh.plan`
the `decon X0,Y0,X1,Y1` line of each one's own box and, with `paste=FILE`, the paste that puts
each back; `unjudged` counts carriers with no net of the design and machines with no recipe
that hold items. Example (corpus `sushi-red` pasted at 10,20, iron plate left on it): "fresh: 5
entities of 31 hold what does not belong", among them "transport-belt 15,30 ~mix/b4:
iron-plate=4; mix carries copper-plate, iron-gear-wheel" and "decon 15,30,15,30".

**switch** (the earlier toolkit's settings-only paste and `fk cut`). `switch(before, after, *,
at=(0, 0, 0))` compares two layouts of one design cell by cell and writes, for each entity that
stands the same in both and differs only in settings, the plan lines that change it in the
game: `recipe @X,Y MACHINE RECIPE`, `request @X,Y NAME ITEM=N ...`, `turn @X,Y NAME DIR`,
`upgrade @X,Y NAME TO` (another name of its fast-replace group, `upgrades_in_place`), `carry
MODULE N out|in @X,Y --name NAME` and `wire` / `cut` for a wire only one layout has between two
entities that stand in both. `Switch.plan` is the lines in the order the game takes them,
`Switch.fragment` the same as one `[ ... ]` block that reads as a plan (`parse_plan`) and hangs
on a trigger (`on NAME when CONDITION do [ ... ]`). Listed and not changed (`Switch.listed`): an
entity only one layout has, a cell with another kind of entity, and an entity with a setting
no plan line sets (a filter, a circuit condition, a request a line cannot say);
`Switch.paste` is the after layout cut down to those last, to write and paste (X10). The
example changes corpus `sushi-red`: a recipe, a request, a hand turned, a hand upgraded, a
filter set and a belt gone.

## Capital: where each figure comes from

Words: a *live game* is a real-time game that moves forward and is not meant to be tick
accelerated; a plan's game (the planner, where a play can be undone and tried again) is not
one. Design-time (from layouts and the catalog, `bill`): the raw-unit price of every item and
technology, a layout's and a stage's value split into productive capital and infrastructure,
capital per unit of output and payback. From a plan's record (`capital.score`): each machine's
share of the time it ran, the items held anywhere, robots in the air against docked: the
capital reads the record is gaining. Before those reads, the K19 record holds stands per
entity, robots busy and idle, research done and made/used totals: `bill.standing_capital`
values what stands from it and the doubling time of the productive part.

## What entered the api, what stays a script helper (card 0035, the owner)

Entered the api: `remove_net(design, net)` and `remove_instance(design, path)` (B12), and the
quality facts `quality_roll(quality, effect, top=None)`, `qualities()` and
`module_effects(module)`. So an undo leaves nothing (`chests_to_net`, `undo_insert`,
`undo_split_to_chest`), and `quality.py` runs on the game's facts.

Entered the api for the scripts over a reading: `reading_nets(reading, layout=None, *, at=(0, 0,
0), catalog=None)` (the reading with each entity's key, path and net filled in: matched to the
layout, X4, then the nets that stand, X3) and `hand_cells(name, cell, d=0, attrs=())` (the cell
an inserter picks from and the cell it drops on).

Script helpers by the owner's decision, not api calls:
- taking one connection away: `alter(design, net, connections=...)` (the recipes follow it with
  a call that works the joins out again);
- `netedit.rename_net(design, net, name)`: the new net added, the old removed;
- a connection's items: `netedit._carrying` gives a library `Chest`'s ports the net's items
  before `add_connection` (in source the net says what a chest holds);
- a `set` line from a script: `patch(layout, design, name, module=..., set=...)` on the layout
  (`net_to_chests` leaves a requester chest's request to the player; `EDIT_LEFT` says so);
- a turned design: `checks.turn_source` / `turned_copy` (or one module placed `@ rot r`);
- a module routed with changed ports: `alone` does `route_module`'s three steps by hand.

Dropped: naming the oracle's folder. `measure` makes its own temporary folder under
`C:\fk\.game` with free ports, stops its own server and deletes the folder.
