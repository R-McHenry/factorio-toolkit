# The plan

The goal is in `GOAL.md`, facts and fair play in `REFERENCE.md`. This page is the plan at its highest level; `SUPPLIES.md` has its sizes. `reference/` holds the first attempt, to look things up in and not to build on.

## What we are making

A factory that grows from the starting kit to a ship at the solar system edge. What we make is the plan and a set of blocks good enough that the last run is nearly a formality.

A few shared supplies carry everything: **land, ore, power, oil, steel, plastic, circuits**. Each is one supply for every use, built ahead of what is known to be needed, and can be made larger where it stands. Everything else is a small user hung on them. When something runs short, a supply is too small, and that is what grows. A supply of one's own is right only where sharing cannot be: on another planet, on a ship, or a part handed straight from one machine to the next.

One supply does not mean one place. Steel takes five iron, so it is smelted where the ore lies and only steel travels; there may be as many smelters as there are patches. It is still one steel supply: they all feed the same lanes, every user draws from those, and none of it belongs to anybody. The same holds for anything made in more than one place: green circuits too are made beside the smelting, for their copper and iron fill five blue belts where the circuits fill two.

Land is the first of them. Within five hundred tiles of the kit stand 29 spawners and 21 small worms from the start, just outside the ground first seen; they are weak, and robots with mines clear them cheaply for the first hours. Later they are many and strong. Everything we will want to build on or dig up lies in that ground, so it is taken early.

**Metal grows by foundries, not by fields.** Smelted in furnaces, phase two as built would dig 356 iron ore and 233 copper ore a second (`SUPPLIES.md`, the last table but one). On the real tiles (`bench/fields.py`) electric drills on all three eastern iron fields, 290,-55 among them, give 188 a second at first, 119 after ten hours, 90 after twenty and 50 after forty; both copper fields 124, 76, 56 and 34. That carries phase one's known need (63 and 21) for some thirty hours and never phase two in furnaces. Large drills on the same iron give 578 at first and 310 after ten hours, on fresh ground. A foundry melts with half more and casts with half more, so plates and steel cast at the same fields take 123 and 104 a second for the same goods, and Vulcanus's large drills take half the ore out of the ground for each piece dug. So the mines and the ground of phase one serve the whole run, if **Vulcanus is the first planet and its foundries come home before the six kinds of science are laid out**. What it costs is calcite, some 110 to 230 a minute from Vulcanus or out of ice chunks. Before that, home makes three kinds of science, launches and what Vulcanus needs, on phase one as built: its known 21 copper a second and 24 for thirty launches an hour stay under the 60 its smelters give, plastic 540 of 720 a minute.

## The order

1. **Opening.** From the kit to steel, oil and the first red circuits.
2. **Land.** Ports and mines before the ground is settled, out to fields that will last the whole run. The supplies are laid out here at their full width, on ground with room beside them.
3. **Supplies.** Iron, copper, steel, plastic and circuits as phase one of `SUPPLIES.md` builds them, twice the known need. Three kinds of science run on them at sixty a minute, and the first launches.
4. **Planets.** Launches, then **Vulcanus first**, for foundries and large drills: with them the metal supply is made three times as large on the ground it has. Then purple and yellow packs, Fulgora and Gleba with what each gives back: scrap circuits, biolabs. Then Aquilo.
5. **The ship.** Large, making its own ammunition and fuel out of asteroids. It reaches Aquilo on what can be made before Aquilo, and takes its railguns there.

## Where it stands

From `GROUND.md` and, cell by cell, `fields/*.ground` (`bench/site.py`, `bench/fields.py`). The first site, with the bus from y 20 at x 120, does not hold the core: the oil wells and two bands of cliffs lie under it and a lake at its end. **The core stands at core cells + (-48,-255)**: the bus begins at x 72, y -255 and runs south; circuits, refinery, red circuits, works and science lie on clean ground to its east, the labs 32 tiles further east than drawn, clear of the wells. It costs a few columns of the small stone field by the kit. The kit's own corner (-60..70, -24..92) stays free for the opening. Users to come have the clean ground west of the bus and the bus's way on south, x 64..128 down to y 480.

| supply | field | electric drills, a second at first / after 10 hours | |
|---|---|---|---|
| iron and steel | 542,-68 | 86 / 60 (measured) | first district, `fields/iron_east.fk`: 3,190 plates and 319 steel a minute at first, 2,465 and 221 after ten hours; above the known need of phase one (2,560 and 241) for some seven hours alone |
| more iron | 484,-205; 290,-55 | 60 / 38; 36 / 19 | second district, for the spare |
| copper | 541,-143, beside the iron | 48 / 24 | first: known need 21 |
| more copper | -405,217, west, 8.7M | 76 / 52 | when launches begin |
| coal | 393,-148 | 48 / 31 | power, smelters, plastic |
| oil | 180,239, seven wells, 98 a second at first; then -191,-607, 153 | | just south of the labs |
| stone | 391,328, and 162,588 | | by the kit first |

So the first ground to take is **one arm, eastward**: x 370..570, y -230..-40 holds iron, steel, copper, coal and the lake's water for power. Everything comes to the head of the bus from the north-east. The western copper is a second arm, taken early too, for early is when it is cheap, but not waited for. In its first trial, with the nests outside the first chunks left standing and smoke on, the iron district lost a strip of mines and part of its smelters within a quarter of an hour. The ground has to be ours before a district runs.

Set aside: the far east (828.., -208) has more ore, but fifty nests, no oil near, and the kit is not there.

**The core on its site (`core.fk`, now in world cells, 19,683 pieces, x 72..414, y -255..281):** the same 60 packs of each kind, 60 units, 17 goods, 30 batteries and all robots, 40 MW, on free supplies at its real heads; grown by plan while running, nothing standing changed. No cell in common with the trunks, the districts or the power plant. Rocks parted the works' row into pieces with small gaps. The refinery has clean ground beside it for one segment more and then a cliff, so the refineries that come with the third red cell stand in a second place and feed the same pipe.

**The east joined (`fields/iron_east.fk`, `copper_east.fk`, `trunks_east.fk`):** mined, smelted and carried some five to six hundred tiles to the heads of the bus, on its own coal, power given free. After twenty minutes 3,210 iron on four even lanes, 2,670 copper on two, 330 to 360 steel and 650 to 760 coal a minute; after an hour 3,060, 2,340, 312 and 775. The first iron is there four minutes after the paste. 3,190 fast belts. Two more iron makers and two more copper makers have their places at the joins, all entering from the east. The lake leaves no way north of the core, so the trunks cross its north-east corner.

**The whole of phase one with nothing given free (27 December, `bench/whole_*`, 28,086 pieces laid at once, no enemies):** power held, 50 MW at most of 72; iron, copper, steel, water and brick were enough. **Blue science did not run for three hours, for want of crude.** Six wells gave 77 a second, 57 after three and a half hours, where filling wants 145 and steady running some 75. Two causes, two answers:

- **Oil is an amount, and phase one needs more of it.** A well loses an eighth of what is left every hour, down to two a second. So all that lies in reach is taken: the seven wells at 180,239 (98 at first; one lay under a belt of the core), the three by the kit at 11,-9 (30), and **the northern field at -191,-607 (153)**, which is a second arm of land, north-west, as needful as the first. Together 281 at first, some eight million crude in all: thirty hours at seventy-five. In that time coal must become oil, which wants Vulcanus's packs: one more reason to go there first.
- **A long belt is a store that fills before anybody is served.** The battery lane ran the whole length of the bus for one user near its head; filling it took nearly all the sulfur for three hours. So a lane ends at its last user and is laid on when the next one comes. Nothing drinks from a supply but what uses it.

**The second time it held.** With the lanes cut short, seventeen wells and six boiler segments (`fields/oil.fk`, `links.fk`, `bench/whole_*`): blue from minute 36, all three kinds from 54, all goods of the works at 38, robots full at 52, and from minute 70 on 60 packs of each kind and 60 units of research a minute for three hours, nothing given but fifteen coal. 64 MW at most. Blacked out for want of coal it came back alone in two minutes. While it fills copper binds: 2,600 a minute dug where 3,000 are asked, so red science comes last. Afterwards nothing does: it uses 1,640 iron, 720 copper and 43 crude a second, where the wells give 245. **So phase one as built has room for the launches before it needs anything larger.**

**Coal is the tightest field.** It gives 48 a second at first and 31 after ten hours; the power plant at 72 MW takes 19, the smelters about 6, the core 6. That lasts phase one and nothing more. So **the second power supply is nuclear**: uranium lies at 431,107 (1.9M), beside the ground the first arm takes; by my sums four reactors make 480 MW on some three ore a second. It is asked for as soon as blue science runs, before the foundries, which want power more than coal. It stands drawn on its ground, see the last page (`fields/nuclear_site.fk`).

## The bus

It runs south from y -255, its west edge at x 72 (120 in the cells of `core.fk`). **One item to a group, four places to every group**, two free between: a supply is then made larger by laying its next lanes, and a tap finds the same ground everywhere. Belts are fast ones (30 a second) at first and express (45) where a lane fills up. A group is laid with one, two or four lanes, never three: three do not balance with plain splitters.

| group, from the west | laid first | as built in phase two, express belts |
|---|---|---|
| iron | 4 | 1.5 past the circuits |
| copper | 2 | 2.2 past the circuits |
| green circuits | 1 | 2.0 |
| steel | 1 | 0.9 |
| plastic | 1 | 1.0 |
| red circuits | 1 | 0.4 |
| stone and brick | 1 | 0.8 |
| coal | 1 | 0.6 |
| sulfur | 1 | a tenth |
| processing units | - | under 0.1 |
| low density structures | - | under 0.1 |
| batteries | 1 | robots, accumulators, later equipment |
| one group kept free | - | whatever we find out |

Thirteen groups are 78 tiles, x 120..197. Users begin at x 204.

A user's taps stand staggered along the bus, each a tap's length south of the one before, so that no taken belt comes up in the balancer of a neighbour. Makers stand on either side; a join takes them from the west or the east.

Every supply joins its own lanes at the head, from however many places it is made in, and is balanced there, so that no user hangs on one maker. Circuits stand east of the bus in rows of two cells, growing south; they take their iron and copper before the bus begins.

## The core, as it is joined first

All users stand east of the bus, for their ports are on their west edges; the west side is kept for later. From the north, makers before what they feed: green circuits, the refinery with plastic and sulfur, red circuits, then the works, science, labs. A shortage is felt from the south end first.

The first joined base is this core alone: iron, copper, steel, coal, stone brick, crude and water come free onto the heads of their lanes at the rates of phase one as built, and nothing else is free. Mines into smelters are measured already; the long belts to the fields and the power plant come after.

**Joined and run (27 December, `core.fk`):** 72 red, 60 green and 60 blue packs a minute with all 17 goods of the works kept at their limits. While everything filled at once copper was short (50 a second asked, 43 given), steel went to the works alone for 14 minutes, and science waited for red circuits for 17. With plastic's coal cut for 15 minutes red circuits lived on their belts for ten and no pack was lost. Sulfur came free and the packs were drained; no labs, no power plant, no robots at work. It was laid by the older order of the bus; what did not fit is mended in this page.

**As one design (27 December, `core.fk`, on the bus above, with sulfur and sixty labs):** 60 packs of each kind and 60 units of research a minute, all works goods met, 25 MW steady and 37 at most, 452 x 441. Forty minutes without plastic's coal cost no pack; it was made good in thirty. A third red cell and a second green lane were laid into it running, and nothing standing moved.
**With acid, lubricant, batteries and robots (27 December, `core.fk`, 19,380 pieces, 452 x 536):** each join fed once, batteries on a group of their own at x 174, acid and lubricant by pipe. 60 packs of each kind and 60 units of research again, all goods of the works met, 30 batteries a minute, 8.5 construction and 4.3 logistic robots until their chests were full in half an hour; 40 MW at most. It grew by plan too, 916 pieces more, nothing standing changed, and with red circuits drained at the end of their lane three cells made 540 a minute. What it was short of: **gas, all the way.** Two refineries give 154 a second, plastic takes 120, and sulfur lives on the rest at 140 a minute of its 240. That does for the known uses. While everything filled, the acid plant took the sulfur first and the works waited twenty minutes for theirs, so acid is switched on after the works have filled. Batteries, acid and robots have not been enlarged in place inside the core yet.

**It grows by the toolkit's own plan** (`core_make.py core_grown OUT STANDING.fkp`): core and grown core are both judged complete, and the grown one was laid over the running core, 839 pieces more, none of the 16,286 standing ones changed, science at sixty throughout. The new red cell made 1,772 in its first twenty minutes. It wanted plastic at first: three segments of plastic (720 a minute) feed two red cells and no more, so **a third red cell comes with two more segments of plastic, and those with two more refineries** (200 gas a second for plastic, 60 for sulfur, against 77 from each). Planning the growth takes some eight minutes.

Copper is therefore smelted at a full belt more than the sums ask: 8 + 8 segments, 60 a second.

**A row stops at its head when its end is full.** Left to itself a full belt stops the last furnace first, and every one before it goes on until it holds a hundred plates of its own: a row of 48 steel furnaces takes some 24,000 iron before the head feels it. So the belt that leaves the row is read near its end, and a wire from there closes the feed at the head: nothing passes there, shut here. What tells a full belt that stands from a full belt that runs was tried in three ways, and **an overflow lane between two splitters won**: it gets something only when the main lane is backed up, and needs one red wire and no combinator (`blocks/backstop.fk`; `SteelBackstop<n>` and `PlatesBackstop<n>` in `blocks/smelter.fk`). The plain contents shut a row that ran near its full rate and lost a third of it; pulses, as we tried them, never shut a row that is only partly used.

My own run, eight segments each, plates taken per 20 minutes at 70 % demand, and iron lying in the row after 25 minutes with nothing taken:

| | taken at 70 % | laid up when stopped |
|---|---|---|
| steel, plain | 7,199 | 32,500, still growing |
| steel with the backstop | 7,199 | 1,700 |
| plates, plain | 25,201 | 6,100 |
| plates with it, 18 tiles of belt behind the reading | 20,788 | 490 |
| plates with it, 60 tiles behind | 22,778 | 1,100 or so |

So **steel gets it now, wherever it is made**. Both eastern iron districts have it (`fields/iron_east.fk`, `iron_east2.fk`): steel and plates come out as before, 317 and 3,200 a minute at the first, 360 and 1,280 at the second, and with the steel left lying the ore into its row stops within five minutes, where a plain row took 31,000 (the helper's runs; the first district compiled again by me). In the second district the plates behind the splitter get what steel leaves; in the first each row has its own mines, which then rest. A district that stands is changed over by its new drawing pasted on it, compiled from what stands (`iron_east_make.py OLD.fkp`). Its furnaces hold enough of their own to bridge the time to the first new plate. A plate row does not: shut whole, it sends a gap through itself and gives its users a tenth to a sixth too little. More belt behind the reading and shutting half the feed were tried and still lose a tenth near full demand (the helper's runs). What loses nothing there counts: one ore in for each plate out and a fixed number over (`BackstopCount`, 375 a segment; the helper's runs at 30 to 100 %, one row length). It halves what lies in the row, 6,100 to 3,200, but it needs power and two combinators, and a plate taken by hand or lost to an enemy is counted as still there for good. **So plate rows stay plain**: 6,100 plates are three and a half minutes of their own work, not worth a count that can go wrong. **Red circuits and science stay plain too.** I had 34,000 plates a cell and 36,000 a segment down for them; those were sums, and running blocks never fill so far. Shut for 25 minutes, two red cells hold 11,600 plates and two science segments 24,300; the overflow lane saves 4,300 and 6,200 of them, and the red cells then lose a twentieth when demand jumps (the helper's runs; `RedCircuitsBackstop<n>`, `ScienceBackstop<n>` are kept as choices, the second sound at every demand tried). So this is a piece for steel, where a machine holds a hundred plates of its own, and for whatever else turns out to hoard so.

## How we work

The plan and what a block has to do are written here, by me. Building the blocks and running the tests goes to helpers, who bring back numbers and whatever surprised them, mend nothing on the way, and measure in the toolkit's own games by its own rules. The game answers one question at a time, on whatever ground suits the question, and the answer changes this plan; then the save is done with. Whole bases now and then, on free items, to see if the plan holds together. The full run comes last.

## From sixty packs to rockets

The four launch blocks (`processors.fk`, `structures.fk`, `rocketfuel.fk`, `yard.fk`) are ordinary users of the bus: joined on a bench they sent up 30 to 36 rockets an hour from two silos. Processing units and structures get their groups on the bus, for yellow packs want both; rocket fuel goes straight to the yard. Rocket fuel burns spare gas first and light oil otherwise, so the refineries never stand still for want of a taker, unless the yard itself stops for a long time.

What thirty launches an hour ask of the shared supplies, a minute: 1,500 copper, 600 iron, 50 steel, 600 green and 50 red circuits, 225 plastic, 73 crude a second, and some 500 coal and 15 MW with all that lies upstream. Iron, circuits, plastic and acid are there. So these grow, in this order, and all before the first silo:

1. **Power, by nuclear.** Coal is spoken for. The reactors also give the coal back to the smelters.
2. **Copper, from the west** (-405,217): the eastern field falls to 1,440 a minute after ten hours where 2,200 are then asked. This arm of land is taken with the first ones. Drawn on its ground: `fields/copper_west.fk` and `trunk_west.fk`, 3,519 pieces, 134 drills, 92 **electric furnaces** (no coal lies near), a trunk of two fast belts round the north of all others into the last two places of the copper join. Alone through that join it gives 3,370 a minute at first and 3,250 after an hour, some 2,700 after ten by the sums (the helper's run). Laid on the running base beside the eastern field, nothing free, both came to share the draw evenly and science reached its sixty (my run). The two lanes of the group carry 3,600: enough for launches, and the next copper after that wants the other two lanes and a new join. It costs 40,900 iron, 2,600 steel and 1,600 red circuits, or 33,800 iron in its cheap twin.
   **It comes after the reactors.** It draws 36 MW, the base asked for 94 while the new belts filled, and the coal plant gave 79 at most for its want of coal: ten minutes at 82 % of what was asked. Two groups of nests, at -472,270 and -480,71, stand close to the field and go first.
3. **Steel and iron**, from the second eastern field (484,-205). Drawn on its ground: `fields/iron_east2.fk` and `trunk_iron2.fk`, some 2,540 pieces, 113 drills, one full row of steel that is served first and six segments of plates on what is left. Laid on the running base it gave 360 steel and 1,200 plates a minute after an hour, and by the sums the 360 steel last nineteen hours while the plates sink to 500 at ten (the helper's run). The steel goes onto the empty lane of the one steel belt and nothing standing changes: 670 a minute at the head of the bus, twice what it had. **Steel is what the silo, the reactors and the ship's deck wait for, so this field comes with the first arm of land and not seven hours on.** Its furnaces take 3 coal a second that the power plant leaves over: safe once the reactors run. It costs 29,900 iron and 2,100 steel, 17,800 iron as its cheap twin. The twin, laid on the base while that was still filling (my run), came to the same 360 steel and 1,230 plates, but took forty minutes to it where the drawn one took under twenty on a settled base; the first district lost nothing and science reached its sixty.
4. **Refining by one segment more**, in the refinery's own row.

**The core that launches (`core3.fk`; `bench/core_make.py core3e OUT core2.fkp`, `bench/core3_bench.py`):** 7,707 pieces grown onto the running core in one go: processing units, structures, rocket fuel, a yard of two silos, the second works and the third refinery segment. On free supplies at its heads it sent up **32 rockets an hour beside sixty of each science pack**, on 43 MW, 66 at most while it fills (my run). It takes 3,080 iron, 2,840 copper, 280 steel and 240 crude a second. What the building taught:

- **The gas for plastic and sulfur is what runs short while the new belts fill.** With two refinery segments science stood still for some twenty minutes; a third far in the south, on rocket fuel's pipes, changed nothing. In the refinery's own row it does: science dipped to 23 for ten minutes, was at sixty again half an hour after the paste and stayed there.
- The first rocket went up an hour after the paste: structures wait for plastic, and that lane fills last.
- **A stage is drawn from what stands, never from the stage before that.** Drawn both from the first core, the second stage's fuel line ran over the first one's red circuits, and they lay on it for good. Of the standing belts 51 are laid otherwise and nine carry sulfur where they carried steel: these sixty are taken up first, by order. The router names such belts now (`other-goods`).
- Copper held to 2,640 a minute stops structures first, after an hour, and rockets fall to 24; science hardly feels it. Steel never binds (the helper's run, on the earlier drawing).
- The accumulators' bench is left out: the router found no way for its iron.
- As its cheap twin some 34,000 iron and 4,000 steel for 129,000 as drawn (reckoned on the drawing before).

The works need new benches for this, and have them: `blocks/works2.fk` makes concrete, engines and electric engines, all that a reactor cluster is made of, the silo itself, and the odd parts nobody made. For one silo and one cluster it takes 9,400 steel, 21,600 copper and 24,600 iron and is done in under an hour on free supplies. On the bus steel decides: some 255 a minute are free at first, 130 after ten hours, so forty minutes to an hour and a half. Its place is south of the core, x 157..357, y 356..407, clear of everything drawn; six lanes of the bus are laid on to it. Ore for the concrete, some 430 pieces, is brought by robots to one of the kit's requester chests.

Seven studies stand between phase one and the silo: 2,450 red and green and 2,150 blue packs, forty minutes at sixty.

## Vulcanus, and what comes home from it

Phase two at home, melted and cast, digs 188 ore a second. That is 30 foundries to melt and up to 100 to cast, 325 MW, and some 100 large drills: one reactor cluster carries them.

**Foundries and large drills can only be made on Vulcanus**: both recipes ask for its air pressure. (I had planned to fly carbide home and make them there; the game does not allow it.) So the machines themselves fly, five foundries or twenty drills to a rocket: 26 + 5 rockets for all of phase two. And Vulcanus makes them, so it has works of its own. Made in foundries, three come out for two paid. For 130 foundries and 100 drills that is 5,700 carbide, 4,400 steel, 2,600 green circuits, 1,750 refined concrete and 1,750 lubricant, all of which its own metal, stone and coal can give, and from home 670 electric engines, 670 red circuits and 67 small drills, a handful of rockets.

So Vulcanus is a small place with four things to do: machines, packs, calcite, and the rockets for them.

| | an hour | rockets an hour |
|---|---|---|
| packs, sixty a minute | 3,600 | 4 |
| calcite for phase two at home, 225 a minute | 13,500 | 27 |
| foundries and large drills, over some four hours | 33 and 25 | 8 |

All three at once would be 39, and a yard like home's sends up 33. They do not fall together: calcite is asked for only as fast as foundries stand. **Calcite is the freight that never ends.** Ships cannot gather it yet when it is first wanted: crushing ice for calcite is a study of Gleba's packs with purple and yellow. On the ship it is 4,100 a round trip of eighteen minutes, 82 slots, so one freighter carries it all. A rocket of 500 calcite melts 25,000 ore into half as much again, twice over: it is worth its rocket many times.

**The ground of our seed** (charted by the helper; distances from the landing place). Lava at 76, coal 93 (1.1M, -73..-2 by 50..122), 23 acid geysers 104 (73..118 by -58..-27, 719 a second in all), calcite 184 (538k, 143..186 by 60..107), all of it free ground. **All tungsten lies on worms' ground.** The nearest (169k at -71..-29 by -248..-219) cannot be used: every way from it to the base crosses the ground of other worms. So the mine stands on the great field of 3.6M in the west, x -460..-423, on the ground of one small worm. Loose rocks hold some 4,400 tungsten ore within 300 tiles: enough for the 1,000 carbide that builds the base, not for packs. So the order is rocks, base, worm, packs. The small worm (30,000 hit points, mends 2,400 a second) is a solved fight from the first attempt (`reference/notes/lessons.md`): 96 to 120 gun turrets in a close block on the ground beside its own, ten plain magazines each, bullet damage 5 and speed 4. For the yard no free place of 128 x 96 was found within 256 tiles, only 96 x 64: it is drawn in two parts.

**Starting there without a foundry and without power.** The first foundry is made in an assembler on the spot. Solar gives 400 % there and pumpjacks are light, so: sun, acid, rocks, carbide, first foundry, large drills, plates, packs. The studies on the way cost no packs, each comes of making the thing before it, and robots mining a rock or calcite set the first ones off (tried in the game).

**What sixty packs and 35 carbide over ask, a minute:** 523 tungsten ore, 310 coal, 7,000 acid, 8,000 molten copper, 533 molten iron, 38 MW. No water. The yard asks as much again and more: 8,250 molten copper, 5,900 molten iron, 1,700 coal, 14,200 acid (most of it for water) and some 30 MW.

**Blocks**, on flat ground on Vulcanus, fed free, power given to all but the steam; every rate in the table came out the same in my run:

| block | 1 segment, a minute | grown |
|---|---|---|
| `blocks/vulc_steam.fk` `AcidSteam<n>`, acid and calcite to steam and power | 23.3 MW | 4: 93.1 MW |
| the same file, `Condense<n>`, steam to water | 5,400 | 2: 10,800 |
| `blocks/vulc_melt.fk` `Melt<n>`, lava to molten iron or copper; `Void<n>` throws the stone back into the lava by hand | 5,650 | 2: 11,300, and no more than 2 to a row for copper |
| `blocks/vulc_carbide.fk` `Carbide<n>` | 45 | 2: 90 |
| `blocks/vulc_packs.fk` `Packs<n>` | 36 | 2: 72 |
| `blocks/vulc_mine.fk` `BigMine` tungsten; calcite or coal | 60; 300 | 2: 120; 600 |

All were extended while running with nothing standing touched, and came back within two minutes from a cut or a full output (the helper's run for the outputs). The dark steam grid starts itself again from six solar panels. 

**The base on its real ground** (`fields/vulc_base.fk`, `fields/vulc_tungsten.fk`; 2,490 pieces, tungsten brought 340 tiles from the west). Pasted cold with nothing fed, it lit itself from the sun, had steam after a quarter of an hour, and full work from minute 25: **72 packs a minute, 36 carbide over, 300 calcite for home**, on 27 MW of its 47. My own copy held the same 72 packs and 300 calcite for three hours without a break; the carbide over settled at 28 after an hour and a half, still more than the works take. With the acid cut for ten minutes it went dark, and was back within four of getting it again (the helper's run). One worm was taken away by script, thirteen lived.

- **Keep sixteen tiles off a living worm's ground.** A belt four tiles outside it was destroyed.
- **Nothing goes underground beneath lava**, belt or pipe; `check_ground` says so now.
- Kept free for the works: x -18..29, y 14..53. For the yard: x -112..-57, y 56..95 and x -52..11, y 124..171. Acid, both metals, coal and carbide have an open end each for them.
- All that flies from home is 38 tonnes, 39 rockets loaded mixed.

**The start, by robots, from one dropped pod** (`bench/vulc_start.plan`, `vulc_start_gen.py`; all worms alive, no study and no recipe of the planet's given; my run gave the same minutes): first carbide 14:40, first foundry 19:30, first large drill 37:10, **the base complete but for its tungsten at 58:10**, nothing lost, 860 carbide lying ready. Things laid into the trash slots of a ship's hub fall to the planet with no pad and nobody there, one pod of ten stacks. The first holds the spider with its grid filled at home, 50 building and 10 carrying robots, the landing pad, nine ports, sun and poles; the pad then calls down the rest. The spider is set down by the toolkit's own `spider.lua deploy`, the one act a script does for a hand that is not there.
- It asks 46 tonnes in all, 21 before the first foundry. That is a good hour and a half of home's yard, or two ships' holds.
- The ports of a hundred and fifty robots want three times the sun the base was drawn with: 72 panels and 54 accumulators.
- Rocks under the ports gave 1,700 tungsten ore, enough but no more.
- Given for the test: home's studies, and a ship overhead with all of it aboard at once.

**The worm, and the first packs** (`bench/vulc_worm_*`, `vulc_tung_*`; fair, one chain of plays from the dropped pod). Ninety-six gun turrets, six wide, on free ground at x -128..-117, y -32..-1, six piercing magazines in each: robots set the block in two minutes and load it in two more. The worm comes by every 27 minutes, the guns open on it, it charges them and is dead within ten seconds. **Four passes of four on the bench, two in the fair play, and the third pass in my own run: 19 to 38 turrets lost and never anything else.** Its body leaves 430 tungsten ore, which pays for the large drills of the line. Then robots lay the line west: first plate at minute 89:40, **first pack at 89:50, 72 a minute from 91 on**, and in the hour after nothing was touched.
- It takes bullet damage 5 and shooting speed 4: some 2,500 red, 2,300 green, 1,900 military and 500 blue packs. They serve every other fight too.
- Do not send less. Sixty-four piercing guns, or ninety-six at damage 3, fail, and a worm that lives runs on into the base and breaks up to four hundred pieces. Plain rounds want 120 guns at ten each. Mines do nothing to it.
- The block weighs fourteen rockets, most of it rounds; the line eight.
- A worm that sees nothing of ours sleeps; the base wakes this one.
- **A port far out must have its power from what stands, not from what it is to build.** In my first run the line stopped for good at its first port: its pole hung on the next pole west, a ghost that only this port could reach. The helper's play had slipped past it by luck. Wired back to the standing pole, the line stood in sixteen minutes and gave 72 packs a minute again.

So **from the first pod to sixty packs a minute is an hour and a half**, and 46 + 14 + 8 rockets.

**The machine works on their ground** (`fields/vulc_works.fk`, `bench/vulc_works_*`): 2,120 pieces round the lava at x -20..50, y 82..138, on the base's own supplies, which grew for it by one row segment of iron, one of coal, 46 MW, a condenser and four pumpjacks. Robots build it from ghosts in sixteen minutes beside the running base, and packs stay at 72 (the helper's run).
- **The carbide the packs leave over is what binds: 1,730 an hour.** Spent on foundries alone it gave 52 an hour (my run, the small drills from home having failed to arrive), on both makers unchecked 26 foundries and 65 large drills (the helper's), which is the same carbide. So drills are capped at a stock of twenty; at 25 an hour 42 foundries come beside them, and home's 130 in some three hours.
- 26 rockets to build it; to run it one an hour, the goods for the drills.
- The base's carbide chest has to be held to one stack, or it keeps what the works wait for.

**The yard begins at half size:** two silos, some sixteen rockets an hour. Thirty-three are asked only when all foundries stand at home and eat calcite.

Not tried yet: the yard on its ground, the freight in real trips.

**The machine works and the launch yard** (`bench/vulc2_joinA.fk`, `vulc2_joinB.fk`), each joined end to end on flat ground there, fed free with molten metal, coal, calcite, acid, water and power:

- **Works**, 49 MW: from metal, stone, carbide and the three goods from home it had 42 foundries and 42 large drills lying ready, its stock limit, within half an hour (my run). New blocks: `vulcw_cast.fk` `Cast<n>` (steel, iron, copper, sticks from molten metal), `vulcw_solid.fk` (structures, brick, concrete), `vulcw_works.fk` (the two makers).
- **Yard**, some 75 MW: green and red circuits, plastic, processing units, rocket fuel and silos are home's own blocks unchanged. The helper's stood two hours at 24 to 28 parts a minute for want of oil. With two refineries and one cracker more it gave its full 30 a minute within twenty minutes and **sent 36 rockets an hour** from three silos over the next hour and a half (my run). It takes 12,400 molten copper, 6,100 molten iron, 2,000 coal on two belts, 350 calcite, 4,900 acid and 9,000 water a minute. That copper is more than one row of `Melt`.
- **Oil from coal by the simple way** (`vulcw_coal.fk`): known from landing, gives only heavy oil, and light oil and gas are cracked from it just as they are used, so nothing has to be balanced and nothing starts it but coal, calcite and acid.

No ground there takes them whole: works 110 x 66, yard 206 x 136. On the site they go in as blocks with the nets between.

The home mines need not wait for all of it. A row of furnaces is changed for foundries where it stands closest to running short: iron first, the eastern trio falling fastest.

**Foundries at home** (`blocks/foundry_home.fk`, the helper's bench): melted and cast beside the ore, onto the trunks that stand. A block is 27 x 41 with 16 to 18 foundries: iron gives 1,800 plates and 450 steel a minute from 25 ore a second, copper 3,150 plates; 28 calcite a minute and 41 to 47 MW each. Without calcite for two hours it stood still and was full again within seven minutes, likewise after forty minutes without power; steel shut off holds 510 and no more. The fields known last over 80 hours at what phase two is known to use. Not tried yet: scarce calcite shared by several blocks, and the change of a running row.

**Half the yard, on its ground** (`fields/vulc_yard.fk`, 3,850 pieces with the works beside it, `bench/vulc_yard_*`; pasted at once over the running base). Over five hours of my run the packs held exactly 72 a minute, foundries 33 an hour, large drills at their limit, and nothing was without power. **It launched 13.4 rockets an hour for three hours, then 15.5 for two** when the ship asked for more packs and foundries at a time: 2,000 packs, 20 foundries, 20 drills and 500 calcite came up each half hour. Of the four goods in the table that is the packs, the foundries and the drills, and one rocket of calcite in the hour where phase two wants 27. **Perhaps no second half is needed:** once home has its foundries and drills their rockets fall away, and thirteen of calcite an hour are 108 a minute, about the need that is known (110; 225 is what phase two as built could melt). That is being tried before more is drawn; the ground is kept.

- What binds is rocket fuel, 730 an hour out of seven refineries' heavy oil; an eighth should bring it to about fifteen rockets steadily.
- **A silo serves what a ship asks in the order of the item list, so packs come last.** A ship asks for no more than the yard can send while it waits.
- Red circuits, electric engines and small drills come from home; five hundred carrying robots serve the silos.
- **Robots build it from what the ships bring** (`bench/vulc_build.plan`, the helper's run, from the running base; 102 rockets at 32 an hour): the works at minute 63, the first foundry at 65, the first silo standing at 198, the first rocket at 232, then some 17 rockets an hour. What sets the time is the freight, so the works fly first and make what the yard needs on the spot: its 10 foundries, its 12 large drills, and **both silos, for a silo weighs ten tonnes and no rocket lifts one**.
- With an eighth refinery the parts made carry 17 rockets an hour; then processing units bind, for want of plastic.
- **Played again by me with the freight a quarter slower** (24 rockets an hour, 102 in 4 h 15): the works at minute 81, the first silo at 257, the first rocket at about 290, all of it later by just what the freight was late, and nothing stuck. Then 58 rockets in three hours, 19 an hour. So each hour the freight gains is an hour won on Vulcanus.
- **The half yard is kept** (`bench/vulc_late.plan`, the helper's run of five hours). Once foundries and drills are delivered and the ship asks only for calcite and packs, the half yard sent up 18 rockets an hour: 7,460 calcite, 124 a minute, and 3,430 packs. That is not calcite for all metal at home: what phase two is known to use wants 136 a minute, the size it is drawn for 272. So foundries go where they save most ore, steel first, then iron, on the patch that empties first; the other rows keep their furnaces. The ship asks at least 1,250 packs a trip, or the pack chests fill and the line waits.
- Light oil is what binds then: a rocket part costs 220 of it and eight refineries give 3,600 a minute. A third light cracker alone gives nothing (four hours, tried). If more is ever wanted, it is a ninth refinery, a fifth heavy cracker and a third light one together, by sums some 21 rockets an hour.
- The ship that waited overhead without guns was destroyed after 165 minutes. What stays over Vulcanus needs guns of its own.

## Fulgora, and what comes home from it

Scrap is one part in a hundred holmium, so sixty packs a minute want some 7,000 to 9,000 scrap, and everything else follows from that: four segments of the sorter, 24 large drills, two pack segments. **Joined end to end on flat ground there, under its lightning, it gave sixty packs a minute for three hours** (my run; the helper's two hours before it), and beside them **8,300 processing units and 4,100 structures an hour**. That is twice the units home needs and most of its structures; the first attempt threw them away.

- **Nothing that is full may stop the sorter.** The first one did jam, after two hours with its outputs full: a processing unit comes apart into five and a half pieces, a structure into nearly seven, a red circuit into two, and they went back into the loop they came from until no recycler could put anything down. (My own three hours had shown it, 8,800 scrap a minute and then 7,000, and I read past it.) **Now what grows in number goes one way through ten recyclers, and only what shrinks goes round, its own leavings before anything new.** Two segments with every output shut took their 3,600 scrap a minute for four hours, and ten single ones with one good each shut their 1,800 (the helper's runs). My run held both, and a single segment with everything shut besides, for **eight hours** at the full rate. A segment is 36 x 64 now.
- **The first base runs on lightning rods.** Collectors are studied with its own packs. 48 rod segments carried it from empty accumulators and never fell below three quarters full when looked at; it draws 51 MW on average. With collectors 22 segments do, half again in hand.
- Plastic, green circuits and cable come out of recycled red circuits, iron out of gears; water out of the ice in the scrap; holmium plate is cast in a foundry from Vulcanus. Only heavy oil is wanted besides, from the ocean by one pump.
- **What home wants made there: electromagnetic plants**, by the helper's sum 76 for all circuits of phase two, sixteen rockets.
- Every block carries lightning rods of its own: without them poles and chests went.
- Rockets: 28 an hour carry the units, half the structures and the packs; fuel comes out of the scrap's solid fuel.

| block | 1 segment | grown |
|---|---|---|
| `blocks/fulg_scrap.fk` `ScrapSeg`, 36 x 54 | 1,800 scrap a minute | 2: 3,600; 4 in the joined run |
| `blocks/fulg_packs.fk` `PackSeg`, 44 x 43 | 33 packs a minute | 2: 69 |
| `blocks/fulg_mine.fk` `ScrapMine<n>` | 600 scrap a minute | 3: 1,800 |
| `blocks/fulg_power.fk` rods or collectors, 18 x 18 | 1.75 or 3.6 MW through the calm | |

**The ground of our seed** (charted twice: at first two kinds of oil were read as land). The landing island is small, 2,363 tiles, and has no scrap. The rich one with 48M and a vault, x -74..-20, y -134..-68, lies behind 58 tiles of oil, and nothing but rails stands on oil. Tunnels carry across six tiles of it, big poles over 32: no use there. **The western island, x -440..-110, y -249..224, is large, 87,900 tiles, with 2.25M scrap in twenty small patches**, which large drills stretch to 3.7M.

**That is enough.** The whole way to the edge asks 8,500 of these packs, some 1.2M scrap; the plants for home a quarter as much again. So no rails: the base stands in the west, spread along its patches. **And it begins at half the size**, two sorter segments, one pack segment, twelve drills, 24 rod segments: thirty packs a minute make the 8,500 in under five hours, the units still cover home's 4,000 an hour, and the bill, some 190 rocket-loads for the whole, is halved. Its room for the second half is kept.

**More of its blocks** (`fulg_maker.fk`, `fulg_fuel.fk`, `fulg_pump.fk`; benched on flat ground there by the helper):
- The works for the plants, recyclers and rods: 27 electromagnetic plants an hour, each to a stock limit. The plants themselves come three for two, so home's 76 take 7,600 holmium plate. My run: 27 an hour until 80 lay ready, then none, and 28 an hour again once they were taken; five hours of lightning broke nothing.
- Rocket fuel from the scrap's solid fuel: 24 a minute. Home's yard unchanged, two silos: 48 rockets an hour with everything given.
- Lightning broke an inserter 17 tiles from the nearest rod: rods stand no more than fourteen apart.
- 3,744 accumulators would be the greatest freight of all, 75 rockets; the scrap's own batteries and iron make them on the spot.

**The half-size base on its ground** (`fields/fulg_base.fk`, `bench/fulg_site_*`; 10,673 pieces, one grid, no piece farther than ten tiles from a rod). **Pasted cold with nothing fed it made the 8,500 packs of the whole path in 5 hours 50 minutes**: nineteen a minute until eighty plants for home lay ready, at three and a half hours, then 34; beside them 4,400 processing units and 2,000 structures an hour and 18 rockets, on 32 MW at most (the helper's run). Holmium cut for ten minutes stopped the packs, and ten minutes after it came back all was well. My run took all freight away from it after forty minutes: for five hours and twenty minutes more it took its full 3,600 scrap a minute, filled every chest to its limit and stood ready, nothing lost.
- **Full, it shuts its own scrap.** Without that it ground the field to nothing, 430,000 scrap in the last two of those hours. `blocks/fulg_gate.fk` closes the feed when units, structures, packs and plants all stand at their limits, the same thought as the row that stops at its head. My run: freight taken away at minute 40, shut by itself about minute 190 with 3,000 packs lying ready, nothing jammed, then two and a half hours of no scrap at all on 2 MW; freight given back, it was at 3,500 scrap and 22 packs a minute within the first forty minutes.
- **Four mines, 22 large drills, the reserves waiting behind the first ones at priority splitters**, so nothing is swapped by hand; when the packs were made half again as much scrap was left.
- Two thirds of its belts are yellow now; that saves iron and no rocket, for they weigh the same. It is 153 rockets as drawn, 57 of them yellow belts and 37 accumulators; most of both is made there out of the scrap once the first segment runs.
- Lightning took two poles without a rod and the whole base went dark. Rods are set after the last pole, and the grid has more than one way round.
- **The spidertron walks over the oil.** It went to the rich island and its robots mined the vault, which gives the recycling study. The landing pad stands in the west; a pod can be dropped there from the ship.

Not made yet: the start by robots.

## Gleba, and what comes home from it

Sized and charted (`bench/gleb_size.py`, `fields/gleb_base.ground`); the pack chain and the farm are drawn, the yard and the power are not.

- **What rots decides.** The path to the edge takes 12,000 of its packs, 8,000 with biolabs, and a pack is worth what is left of its hour: at half fresh, some thirty minutes from making to use, twice as many have to be made. So it is small loads often, two ships in turn if one is too slow, and perhaps packs made only when a ship is near.
- **One segment, some 40 packs a minute** (with biolabs, below, 16,000 made are enough: under seven hours); room for a second beside it, some 87 together. The second is added to the first while it runs, with nothing standing changed. Labs stay at home. Processing units and structures for its rockets come from Fulgora, which has them over; fuel it makes itself. No iron and no copper is made there.
- **The chain is drawn and does not die** (`blocks/gleb_chain.fk`, 38 x 46, nine biochambers a segment; `bench/gleb_bench_hard.py`, my run, nine hours on flat ground with fruit given fresh): a pair from the start and a pair grown after an hour both held 84 to 88 a minute; without fruit for three and a half hours, when all of it had rotted, it stood at nothing and was at 31 a minute in the first half hour after; without power for an hour and a half, at 38 within the hour; shut for four hours, at 30 in the first half hour. Its five guns shot the 33 that hatched and none was lost; in the helper's runs one to three were, so there are more of them, and robots to put them back. Packs leave it 85 % fresh.
- What it stands on: a breeder on its own sun and accumulators lives on nutrients out of stored spoilage and starts the others again; an egg enters a machine only when it can be used; every belt ends in the fire, a store, or a hand that takes nothing but spoilage.
- **The farm on its ground feeds it** (`fields/gleb_farm.fk`, `bench/gleb_farm_*`): one tower of each fruit, 250 tiles of fast belt each way, 1,150 pieces. My run, nine hours: 33 to 43 packs a minute, 82 % fresh, fruit two to seven minutes old at the chain. The towers' hands stop when their belt holds 300 fruit; a belt left to fill makes fruit half an hour old and packs of 73 %. With nobody taking packs for two hours it stood ready and was at full rate at once. **After forty minutes without power it made next to nothing for a hundred minutes more**, the old fruit lying on the belts till it rotted: to be mended, and Gleba's power is to be made so that it does not fail.
- **The nests:** no nest lies in the farm's spores once those within 300 tiles are cleared, which one spidertron did in three minutes with 369 rockets (the helper's run). Six hours later some fourteen stood there again, so the spidertron stays and goes round. Gun turrets hold small waves; one small stomper a post takes the whole farm unless four rocket turrets stand there, and those want carbon fiber. The posts have places for them.
- Packs held back until a ship is near gain eight parts in a hundred of freshness and cost half the output: not done.
- It gives home carbon fiber besides, about 5,000 for all turrets and processors on the path, fifteen a minute.
- The eggs hatch after a quarter of an hour, so every egg is used or burned, the breeder stands beside the pack chamber, and guns stand over both. One breeder lives on nutrients out of stored spoilage, so that the line of eggs outlives a failed harvest; a lost line means killing a nest again.
- **The ground of our seed:** clear ground of 96 x 64 at 68 tiles from the landing place, natural soil for yumako 219 tiles south and for jellynut 216 north, 1,400 tiles each, more than two segments need. Stone near by, no other ore. The nearest nests are small, 118 tiles from the one farm and 125 from the other; five lie within the spores' reach of the farms, and one of them is large.

## Biolabs halve what the planets have to make

A biolab uses a pack at half the rate. I had left that out of every sum. All studies on the path to the edge, by kind, once in plain labs and once with biolabs from the moment they can be had (they ask 2,000 of Gleba's packs and 2,100 of the simple kinds first, for `captivity` and `biolab`):

| | red | green | blue | military | purple | yellow | space | Vulcanus | Fulgora | Gleba | Aquilo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| plain labs | 26,800 | 26,500 | 22,200 | 6,300 | 8,500 | 12,000 | 17,100 | 9,000 | 8,500 | 12,000 | 5,500 |
| biolabs | 18,900 | 18,600 | 15,400 | 5,300 | 5,300 | 7,000 | 11,300 | 4,500 | 4,300 | 8,000 | 2,750 |

The second row is the best case: what is studied before they stand is paid in full. So **Gleba comes early among the planets, and `captivity` and `biolab` are the first things its packs are spent on**, before Aquilo's discovery (3,000 of nine kinds) and all that lies behind it. A biolab wants ten biter eggs, three uranium-235 and two capture rockets; the eggs come from a nest caught at home. Not drawn yet: the biolabs' block and the caught nest.

So the bases are smaller than I had them: one Gleba segment (40 packs a minute) makes its 16,000 at half fresh in under seven hours while the others work, and Aquilo is built for fifteen packs a minute.

## Aquilo

Sized and charted (`bench/aqui_ground.py`, `fields/aqui_base.ground`); its blocks are drawn and benched, not joined yet. Heat, power and rocket fuel come from what the island gives; there are no enemies.

- **Fifteen packs a minute, 2,750 packs in some three hours**; beside them 1,100 quantum processors and eleven railguns. About 36 rockets of pieces and fewer than seventeen of goods, by sums to thirty in the hundred. Twice the size wants modules, two ship calls for its pieces, and gains an hour.
- **The landing island carries it**: 5,640 tiles, seven crude wells 29 tiles from the landing place; lithium brine on a small island at 80 (three wells), a fluorine vent at 81. **Brine is what is short**: a pumpjack gives one a second there and no more, and fifteen packs with the processors ask 2.6.
- A heat pipe warms only what touches it, corners counted; every belt, hand and machine draws heat whether it works or not, a pipe under the ground fifteen times one of ten tiles above it. Chests, poles and towers draw none.
- **The five blocks** (`blocks/aqui_*.fk`, the helper's benches): heat and power, 30 MW; ice, ammonia and fuel; lithium with the cooling fluid; packs, 18 a minute from three plants, a fourth to come; processors 12 a minute with a railgun every ten minutes. Each ran four hours and came back alone from a power cut and from the cold. By sums some 75 rockets for all, not 53: the heat pipe alone is 23.
- **Productivity modules in the lithium plant and its furnaces, nowhere else**: twelve of them, a quarter of a rocket, give 23.8 lithium a minute out of the three brine a second where 18 came (measured), and end the work an hour sooner by sums, some 3 h 10 after landing. In the pack plants they cost 15 MW and gain nothing.
- **What must not run out is fuel.** Two hours without any froze the fuel belt and the base did not come back alone. So chests stand beside the towers, handed over by burner hands: with them it did not dip. Crude gone stops the ice and then all else, for the ammonia has nowhere to go; four tanks of crude carry two hours.
- Two heat networks: a tower for the exchangers alone, which want 500 degrees, and one or two for all that only has to be warm. Robots lay the first fuel into the towers.
- **Heating towers on fuel made there** carry heat and power: five rockets, where nuclear would be fourteen and more, and fusion is one of the studies Aquilo pays for.
- **Carbide, tungsten plate, superconductor and holmium plate have to lie at home before the ship leaves**, and the carbon fiber too: the ship calls at neither Vulcanus nor Fulgora.

## Ships gather as they fly

Measured (`bench/chunks_*`; five of the cases asked again by me and alike within a few in a hundred). Chunks a minute, all kinds, rocks shot:

| | 30 wide | 80 wide | 200 wide |
|---|---|---|---|
| parked over Nauvis, nothing to shoot | 25 | 32 | 42 |
| Nauvis to Vulcanus and back, some 40 to 55 km/s | 134 | 300 | 640 |
| the same at 160 to 185 km/s | 430 | 860 | 1,950 |
| to Aquilo, slow and fast | 130, 400 | 290, 800 | 645, 1,800 |
| Aquilo to the edge, slow and fast | 195, 755 | 530, 1,540 | 1,230, 3,390 |

**A ship that lies still catches almost nothing; a flying one drowns in it.** Most of the catch is what shot rocks leave, two chunks to a small one and six to a medium. In flight only collectors on the bow count, one to every ten or thirteen tiles of width. Going out from Nauvis metal, coal and ice come three, two and one; towards Aquilo mostly ice.

**So a ship feeds itself on its way.** `blocks/shuttle.fk` was built to see what that takes: thirty wide, 110 long, 2,500 tiles of deck, 18 gun turrets, 28 electric furnaces, solar power. It flew ten round trips to Vulcanus and back in three hours with no damage studies, on magazines and fuel wholly its own, 500 packs and 1,000 carbide aboard each time; asked again it flew eleven alike, landing 670 to 870 calcite a trip, eight pieces short at the end (my run). What it taught:

- **Rounds bind, not fuel.** It makes 270 magazines a minute. At 26 km/s its guns ask 140, at 46 some 315, and then some stand dry. The first ship wants more iron on deck or better rounds, not more engine.
- **Walls and spares keep a ship alive.** Two before it, without walls on the flanks and with few spares, died on the first and third trip: a rock took one belt on the edge, the ice stopped, the oxidizer ran out; or a hole stood in the lane of the rounds. With both it wore away slowly: 220 tiles of deck, 15 hands and all spare collectors in three hours. So a ship is supplied anew every five trips, no lane it lives by runs along the edge, and guns cover the flanks too.
- **Speed costs pieces.** At 64 km/s on average it lost four in a round trip, at 98 thirty-four, at full fuel it was wrecked.
- Calcite, once it may, is a gift by the way: 44 a minute landed, not the 90 of my sum.
- It takes 88 rockets to build and 28 to stock. Deck is half of that, 48,000 steel.

**The first ship is therefore a plain freighter: `blocks/freighter.fk`.** Thirty wide, 92 long, 1,807 tiles of deck, 16 gun turrets with three down each flank, 24 electric furnaces, 24 solar panels, a hold of 139 slots. It needs red, green, blue and space packs only. Two copies flew twenty round trips each with nothing brought to them, landed **4,500 calcite a trip of 17.4 minutes**, 258 a minute where phase two asks 225, and lost one tile of wall each (the helper's runs; I read the records). It makes 209 magazines a minute and uses 140, up to 250 at the worst; 870 lie on its belts for that. It takes 66 rockets, some 52 if they are loaded mixed (not tried). For five trips it is given 20 walls, 20 tiles of deck, two collectors, two turrets and ten belts, and neither rounds nor fuel.

- **It cruises at 30 km/s, and one wire does that**: the hub's speed read by the two fuel plants. The toolkit cannot draw the wire yet, the bench sets it.
- My own copy did the same for six trips running, 4,500 each and nothing lost. **At 60 km/s it dies.** One trip at that speed looked safe to the helper; mine lost four pieces on the first, left again with 502 magazines on its belts, had turrets dry halfway through the second, then drifted backwards for want of fuel and never came home. A ship that has run low must not leave: its schedule should hold it in port until the belts stand full again (a condition to wire; not tried).
- It waits over Nauvis until its belts are full of rounds; the catch there is small, so that takes many minutes.
- Damage levels one and two cost 310 red and 200 green and save a third of the rounds. No military packs.
- What feeds back onto its own lane must be held well below what the lane holds, or it locks.
- For Fulgora it wants some 25 panels more, for Gleba six; not flown there.

## The ship to Aquilo

**It is drawn and it lasts (`blocks/aquilo_ship.fk`, `bench/aqship_*`): two copies flew ten round trips each, Nauvis by Gleba to Aquilo and home, 43 minutes a trip at 38 km/s, with 100 slots of freight out, on magazines, rockets, plates, power and fuel wholly their own.** No turret ran dry, nothing lay unmended, none to eight pieces a trip were lost and put back (the helper's runs). My own copy flew five trips with the small load of spares below: two pieces lost a trip at most and put back, no turret dry, 70 walls and 90 tiles left over, three fuel cells burnt.

- 34 wide, 147 long, 159 slots; eight collectors on the bow, 18 gun and 12 rocket turrets, five foundries, one reactor and 36 panels to start it. Parked it makes 180 magazines and 56 to 60 rockets a minute; in flight its belts are always full.
- **The two before it stranded on their fifth trip, on a rule of the game: the hub lays a lost tile only where the deck round it hangs together, never one that joins two parts.** So a narrow way that is broken stays broken, and no paste mends it. The deck is solid now, the pumps stand twice, the pipes run inside.
- That costs: 4,993 tiles in place of 3,023, 132 rockets to build, 100 tonnes of them deck. To fill only the narrow ways would do the same for less; not tried.
- For five trips it takes 9.3 tonnes of spares, ten rockets: 130 walls, 140 tiles, a few of each piece. The list stands as a request in `bench/aqship_requests.plan`.
- **A fresh paste at home wipes what was set by hand**, the belts' reading, the pumps' condition, the turrets' targets: both ships then sat in port for a hundred minutes with full belts the hub could not see. Whatever pastes sets them again.
- At 63 km/s both copies came through seven trips too, 28 minutes each. Rockets ran short first, and one ship had empty turrets at times: there is the edge.
- From empty its belts want a hundred minutes over Nauvis before the gate lets it go.

What was measured before, on a bare hull thirty wide with its turrets fed for nothing:

- **Guns for the small and the middle rocks, rockets for the big ones.** Magazines do nothing to a big rock, four rockets break it (bullet damage 5, explosives 6). Between Gleba and Aquilo at 33 km/s come 62 small, 21 middle and 8 big ones a minute; 12 rocket and 18 gun turrets used 105 magazines and 37 rockets a minute, 230 and 116 at the worst.
- **33 km/s again.** At 51 and 60 a single trip already cost a turret, at 75 the hull went in pieces.
- **Foundries on deck** make two and a quarter plates of an ore where a furnace makes one, for a little calcite the ice chunks give: 312 ore for 700 plates, and metal is no longer short.
- Power by one reactor, near 10 MW: sun out there is 60 %, 200 panels. It drinks 62 water a minute for a megawatt, three pieces of ice.
- **It leaves port only with its belts full**: shown on the freighter, whose belts are read onto a wire to the hub; the stop waits for time and 700 rounds. More than 739 those belts do not hold, so a higher mark would keep it there for ever. Fuel belongs into the same condition.
- It can only fly when purple, yellow, Vulcanus', Fulgora's and Gleba's packs are there: Aquilo asks 3,000 of nine kinds.
- On to the edge the huge rocks shrug off rockets: railguns across the bow, twice the rockets, and no sun at all.

## What it costs to build

All of phase one, 28,000 pieces as drawn, takes 358,000 iron plates, 12,800 green circuits, 4,300 steel, 2,900 stone brick and 470 red circuits. **Two thirds of the iron, 240,000, is in 20,900 fast belts**, and few of them carry more than the fifteen a second of a yellow one. A yellow belt costs an eighth of a fast one and is changed for it in place when the need comes. So a layout is drawn once, on fast belts, and first built as its cheap twin: yellow on the same cells wherever the flow of its phase allows.

**The twins (`bench/twin.py`, `bench/bill.py`):** the same pieces on the same cells, and the whole of phase one but its power plant falls **from 350,000 iron plates to 121,000**, to 98,000 with the eastern trunks all in yellow, which then bring 1,800 iron and 1,800 copper a minute.

| | drawn | twin |
|---|---|---|
| iron district | 23,300 | 13,500 |
| copper district | 13,300 | 7,500 |
| eastern trunks | 44,400 | 29,700, or 6,900 all yellow |
| core | 262,700 | 71,500 |
| links and oil | 6,800 | 2,500 |

In the game the eastern twin gives what the drawn one gives (3,061 iron and 2,338 copper after an hour, by the helper's run), and the core twin holds 60 packs of each kind and 60 units (my run), reaching them some ten minutes later. The drawn iron district was laid over its running twin by robots: 832 pieces changed in four minutes, the yellow ones back in the chests.

The order of building follows from the same sum. The power plant (7,700 iron) and the iron district (23,300, with 1,540 green circuits and 1,380 steel) come first, with the iron trunks in yellow; that much the opening has to make out of the small fields by the kit. From then on three thousand plates a minute pay for the rest.

## The ship to the edge

**It gets there** (`blocks/edge_ship.fk`, `bench/edge_*`): the Aquilo ship with a new bow, five railguns level with its front and collectors between them, eight more gun turrets, 1,200 railgun rounds in the hold. Three copies at 30 km/s arrived after 55 minutes and one at 42 after 39, no tile lost; at 55 and 75 the ship was lost (the helper's flights). My two copies: at 39 km/s it arrived after 43 minutes with four of its five railguns and no spare left; at 51 it was lost at half way, its railguns gone. **So it flies at 30**, and the margin wanted is railguns that last: more of them over, or better cover.

- **One railgun round breaks a huge rock, with no railgun study at all**; rockets do nothing to one. A flight uses about a thousand rounds and 260 huge rocks are on the way. Railguns also shoot the big ones: held to the huge ones, a flight wants 5,000 rockets, far more than the deck makes.
- **Railguns are what is lost**: up to five a flight, put back at once out of the hold. So eleven are made, five to stand and six over. Set five rows ahead of the hull all died in four minutes.
- The bow cannot be hung on a ship that stands. **So the Aquilo ship is built to this drawing from the first**, and only the railguns are added over Aquilo. It has not been flown on the way to Aquilo in this form.
- The rounds are 240 rockets from home, the greatest freight of all. Steel and cable for making them on deck would be 27: not built, worth it.
- The studies: railgun and fusion reactor 2,000 each, stellar discovery 1,000, quantum processor 500: 5,500 of ten kinds of pack and 2,000 military. The fusion reactor is asked for by the last study, not by the ship.
- From Aquilo, in plain labs: 5,500 cryogenic packs and 1,100 quantum processors, for which some 7,900 lithium plates, 23,000 fluoroketone and 16,500 ice. In biolabs half the packs.

## The opening

Everything phase one is built of hangs on 27 studies: some 2,000 red and 1,800 green packs and 350 blue, less what the kit knows. And the first true piece of the base, power and one furnace row of the iron district with a yellow trunk, wants some 25,000 iron all told, circuits and steel counted. So the opening has one task: **to reach that first row as soon as can be**, and nothing it builds has to last.

1. *Home.* By the kit, on the small fields (iron -17,78; copper -46,31; coal 47,53; stone 66,-13): some 750 iron and 350 copper plates a minute, a small works for belts, hands, drills, furnaces, poles and pipes, and red and green packs at sixty a minute. The first attempt had 375 and 206 after 66 minutes and thirty packs a minute after 85; twice that is the aim, for both waits are the opening's length.
   The first play of it (`opening/`, enemies on, fair) stood at 375 iron and 281 copper after forty minutes with nine thousand plates idle: **iron does not hold the opening up, making does.** Three assemblers changed from recipe to recipe for half an hour. So the first study is automation and the first plates go into assemblers, a dozen and more, each with one recipe for good, fed by belt.
   The second had its works of single-recipe benches by minute twenty and was slower still, full plates at seventy: the works, its stock limits and the red packs ate the ninety iron a minute the rows were waiting for. A furnace row of 150 plates costs some 230 iron, back in under two minutes. **Until the rows stand, every plate goes into the next row.**
   The third play did so: **750 iron and 360 copper a minute from minute 33**, twice the first attempt's in half its time, played twice alike (`opening/home.plan`). What held it up was power for the first five minutes (a new port fills its buffer at 5 MW, so none goes in before the reactor is warm), then iron, then the robots' flights. From there nothing used the plates. The field by the kit holds 245,000 iron and the way to the first district asks for some 55,000, so the rows are doubled once more before the works and science take the plates.
   The fifth has the goal of this stage: **at minute 77 the chests hold all that the power plant and the iron district are made of, and the nine studies they need are in at 73** (played twice alike). Six iron cells, 870 to 900 plates a minute, copper 260, steel to a stock of 1,460, brick, thirty red and thirty green packs a minute from minute 60, 8 MW of the kit's 20. No attack and no smoke on a nest till then. Not made yet: the pieces themselves out of that stock.
   **The arm east, tried straight out of that stock** (`opening/arm.plan`, `make_plan.py 100m arm`; ghosts, robots and the kit's spider): one steam row of the plant and one furnace row of the iron district stood by minute 90, one group of nests cleared for six turrets. In the first play half the row was dark: the spider's stations were pasted from cut files, and a paste cuts a standing wire between two of its poles that the file does not list. With that mended the whole made some **2,200 iron plates a minute from minute 100 to 105**, 900 of them at home (my run). **By minute 110 a hundred small biters were in the plant**, 24 turrets were gone and ten of its boilers: eight guns had been set, at the very end, and four groups of nests were left standing. It taught what the next one has to be:
   - *A works of standing benches, not benches that change.* 33,000 plates lay idle at home at minute 100 while five benches changed their recipes by the clock, and nearly every change moved the shortage elsewhere. Iron is plenty from minute 40; so from then on a small `Works`, a bench for each good up to its limit, all from one shared supply.
   - *Ports before pieces.* One spider with twenty robots carried and built it all. A chain of ports along the way lets the hundred robots at home build. That wants some 500 red circuits, so the first oil comes before the arm and not beside it.
   - *Guns before pieces too.* The ground is cleared and held first, all five groups while they are small, and every piece has its guard standing when its first machine starts.
   **Then the nests alone** (`opening/guns_early.plan`): two benches of turrets and rounds from minute 50, the spider thirty tiles off every worm, a block of 18 turrets put down and put down again: all five groups gone by minute 84. It cost 38 turrets and **23 of the kit's sixty building robots, and no more can be made before blue science**. That is too dear.

**The order now: rockets, the nests, the eastern iron; and only then the rest of home.** I had it turned round for a while (home first, whole, then the arm at one stroke, points 2 to 5 below as they were tried), and that was wrong. Every try made home's bill longer, up to 148 turrets, ten ports and a hundred robots, while its small field ran dry under it: the last three tests had not got it together by minute 189, each short of iron somewhere else (`opening/home2/run_*.txt`). It was the old mistake in new clothes: staying on the ground of the kit until everything was ready to leave it. What the plays had already shown:
- At minute 77 home holds the whole bill of the first steam row and the iron district, and by 80 it has 23,000 plates lying idle.
- One steam row and one furnace row in the east gave **2,200 plates a minute at minute 105**, against home's 600 to 900. That play was lost to nests left standing, not to want of anything.
- Rockets clear all five nest groups without the loss of a robot, and **rockets ask for no blue science**: 740 red packs' worth of studies after steel and poles, no plastic, no red circuits, only sulfur out of a small oil block. Fast belts (200 packs) wait, for the first pieces are built as their yellow twins.

So: science doubled out of the idle plates from about minute 55, rockets about minute 88, nests gone by 95, power and the first iron row by about 105, guns standing at each place and at home's north by 115, when the first raid came (from a new nest at 29,-155). From there three thousand plates a minute make oil, blue science, robots, ports and `Works` a matter of making, not of saving up. These minutes are sums until a play has them.

**Played so (`opening/east/east.plan`; the helper's play from the kickoff, played again by me and alike):** science 55 to 60 of each a minute from about 75, rocketry at 88, all five nest groups gone by 100 with a tenth of the spider's health, nothing lost to biters up to 150. The oil for it is one well, one refinery and seven machines. **The east gave nothing yet**, for two reasons. The spider was ordered out by the plan's own clearing of the cell it stood on and slept there (the toolkit now leaves vehicles alone). And the goods were not ready: at 110 no steel furnace of 48, 7 fast inserters of 62, while 23,000 plates lay idle. So what is short is benches, not metal: **a second row of benches fed by belt stands by 45 to 50**, for good, and makes the arm's bill by 95. Home's own iron falls from 870 to 300 after 105 as drills run dry; new drills on what is left of those patches go in before that.

*What was tried the other way round, and is still of use for its figures:*
Home first, whole, then the arm. Two things I had not seen. Ports cannot be built before construction robotics, which asks 350 blue packs; red circuits alone do not give them. And iron holds nothing up: 900 plates a minute are more than home can use. The studies are the same either way, for phase one wants them all, so nothing is lost by doing them first, on the small fields, that hold 245,000 iron.

2. *Oil at home*, from minute 60. The three wells stand ten tiles north of the kit's port and give thirty crude a second. **The block is drawn and run** (`opening/oil/`; pasted, with its studies given, at minute 60 of the opening): two refineries, a plastic and a sulfur plant and eleven assemblers with their own cable and green circuits, on belts split off home's. It stood in six minutes and gives **28 red circuits a minute beside the sulfur of 30 blue packs**, for 156 copper and 72 iron plates. So copper is what home lacks next: its rows are doubled.
   The studies for all of it, from the pieces to ports, robots and rockets: 2,370 red, 2,130 green, 350 blue and 120 military packs. At thirty a minute that is more than an hour, so red and green go to forty-five or sixty. The order is in `opening/studies.py`.
3. *The works at home, and no open tap beside it.* Tried twice, pasted with its parts given: benches round the kit's provider chests (`opening/home2/`, on a save of minute 60) had the bill of the arm ready at 246, the base's own `Works` cut out of the core and fed from home (`opening/works/`, minute 80) at 223. Both times the makers stood idle for want of iron, and both times I looked for the fault in the drawing. The record has it: **of 85,000 plates used in the second, 40,000 went into 8,000 steel, where the bill asks 1,140.** The steel furnaces had been fed again with nothing to stop them. And home's own iron falls from 850 a minute to 600 by minute 140, for the thin edge of its small field runs dry.
   So: the compact works at home, which lie in the robots' network and have little belt to fill; steel stops at what is asked; the iron passes the works first and only what is left goes into chests; the plates that lie in chests by then, some ten thousand, go back on its belt. **Mended so (third try, the helper's run on the save of minute 60, parts given), the bill is whole at minute 175 instead of 246**; all but the robots and the ports lie ready at 128. What holds those two:
   - *The study.* As ordered, construction robotics comes in at 118. Robots before rockets, and fast belts last of all, bring it to 110 at the same pack rates, and to 102 with thirty blue packs a minute instead of eighteen; rockets then come at 119 to 127, while the ports are being made.
   - *Steel, this time too little.* With the works served first the steel furnaces get what is left over, and engines, frames and ports waited for steel from minute 90. They get a small share of their own, until 1,300 lie in store.
   - *The field.* Home's iron falls to 600 a minute by 140, ten of its thirty drills dry, and no free ore beside them.
   - *Home has no guard.* In one variant a raid between minutes 128 and 145 cost over a thousand belts, a hundred hands and 35 robots. Guns stand at home by minute 120.
   `Works` itself is built after the arm, when three thousand plates a minute fill its nine long belts.
   **What is measured is iron in, iron out and where it went, before anything is drawn anew.**
4. *Rockets for the spider*, from the same oil. **Tried (`opening/rockets/`): all five groups in under four minutes with 172 rockets, a fifteenth of the spider's health and no robot.** Its launchers reach 36 tiles, small worms 25; it stands 29 off every worm. It loads itself where a request `rocket=100` can be met; what lies in its trunk unasked it never loads, so it is filled before it goes. On the map as the opening leaves it at minute 120 (my run) the nests had not grown at all; the spider ordered its 200 rockets, lost a twelfth of its health and wiped out three groups. Two were left half shot, for the play gave each its 25 seconds and went on, with 27 rockets still loaded. So it stays at a nest until nothing lives there, and carries 300. And the opening's own order that it throw out what it has not asked for threw out a first load of 200: ask first.
5. *The arm east at one stroke:* a chain of some ten ports with new robots in them, guns at each place first, then power plant and iron district out of the stock. From there the base builds itself, in the order power, iron, trunks, copper, core from its north end down, oil.

## What I do not know yet

- **Where the oil comes from.** Phase two asks for some 630 crude a second as built, half of it known need; a well starts near ten and sinks to two. Wells carry phase one. After that: coal made into oil (it wants Vulcanus's packs), modules that make more plastic of the same gas, or both.
- **Aquilo's base** is sized, not drawn. **The biolabs** and the caught nest that gives their eggs are neither.
- **Purple and yellow packs at home, and phase two's metal cast in foundries**: summed up, not drawn on their ground.
- **How it all joins in time.** Each piece has its own hour measured from its own start. No play has yet carried one piece's end into the next one's beginning, but for home into the arm.

## The second power supply, on its ground

`fields/nuclear_site.fk`, 2,236 pieces beside phase one, laid over it while it ran: reactors at x 279..326, y 32..124, room for a second cluster at x 231..278, y -36..56, the uranium mine and its plant at x 400..445, y 18..107, water from the eastern lake, acid off the core's pipe, iron plates 72 an hour by a hand off the eastern trunk. It takes nothing from phase one but that, and no coal.

Played twice alike: science held at sixty from the laying on. First cells 19 minutes after it, reactors lit after 55, hot after 75; then 500 MW asked on top of the base and all of it given, 470 to 489 MW by the turbines. At rest the turbines carry most of the base and the coal plant burns 2 a second where it burnt 15 (in the longer of the two plays; the other ended before it settled): **so coal goes back to the smelters**. A switch that wakes the coal plant only when the accumulators sink would save those two as well; not built.

- **The wait is luck.** Uranium-235 comes in seven of a thousand: one came in the first forty minutes where five were due. The reactors want 40 cells to start, and the kit gives a hundred with its own reactor. **Forty of those are kept for this**, and power should come some 25 minutes after the laying; not tried.
- It costs 19,600 iron, 20,400 copper, 8,100 steel and 2,760 red circuits. Steel is the long wait: 25 minutes of all that phase one makes.
- A counter on the cells holds 150 under way for one cluster, 72 more for each further one, so the uranium is not spent on full belts.

## The blocks

Each is one shared supply, or a small user of them; each grows at its open end. Made on a bench, on full belts and ground given free:

| block | what it is | measured |
|---|---|---|
| `blocks/circuits.fk` `Circuits<n>` | green circuits; a cell is 18 x 22, 720 a minute, 6 MW; two cells to a row of fast belts, more rows below | 720, 1,440, 2,880 a minute at 1, 2 and 2 x 2 cells; the second cell added to a running first and nothing of it touched |
| `blocks/smelter.fk` `Plates<ore, plate, n>` | a row at an ore field, 225 plates a minute a segment of 6 columns, 13 high; 8 segments fill a fast belt | 675 and 1,800 at 3 and 8; on half the ore exactly half, coal cut for 25 minutes and back: full again in three; extended while running, nothing standing touched |
| `blocks/smelter.fk` `Steel<n>` | the same, each ore furnace handing to a steel furnace, no plate travels; 45 a minute a segment, 21 high, 8 at most | 45, 135 and 360 at 1, 3 and 8; the same tests |

Phase one, as built: iron 8 + 8 + 7 segments, steel 8 + 3, copper 8 + 8.
| `blocks/red.fk` `RedCircuits<n>` | red circuits from shared green circuits, plastic and copper; a cell is 45 x 18, 180 a minute, 4.9 MW; five to a row of fast belts, more rows below | 180, 360 and 899 at 1, 2 and 5; on half of one input half comes out, the far cells stopping first, and all recovers; extended while running, nothing standing touched |

| `blocks/oil.fk` `Refinery<n>` | crude and water into gas, light and heavy oil, each on a pipe; a segment is 34 x 21, four refineries, 80 crude a second; cracks only what stands over | 160 crude at 2 segments gives 88 gas, 72 light, 40 heavy, or 156 gas if only gas is taken; stopped 15 minutes and back within one; extended while running, nothing standing touched |
| `blocks/plastic.fk` `Plastic<n>` | plastic from shared gas and coal; 240 a minute a segment of 3 columns, 13 high, 7 to a fast belt | 240, 720, 1,680 at 1, 3, 7; 720 beside a refinery of 2 |
| `blocks/lanes.fk` `Join<k>to<m>`, `JoinE<k>to<m>`, `TapE<m>`, `TapW<m>` | makers onto the lanes of a group, 9 x 22; a belt off a group and the rest spread again, 15 long | 2 to 1, 2 to 2 and 4 to 4 even on every lane and side, also with makers of unequal size; a maker and two lanes added while running, nothing standing touched; a tap beside a loaded copper group mixes nothing; joins from the east measure as from the west; three groups with a tap each and a maker from the east in one design, complete (`bench/lanes_bus.fk`) |
| `blocks/science.fk` `Science<n>` | red, green and blue packs from the bus, each kind on its own row; a segment is 28 x 36, thirty of each a minute, 4.2 MW | 72 red, 60 green, 60 blue at 2 segments, drawing 11.1 iron, 1.2 copper, 1.0 green and 1.5 red circuits, 1.05 steel, 0.5 sulfur a second; one input cut stops only what needs it, and it recovers; extended while running, nothing standing touched |
| `blocks/mine.fk` `Mine<ore, n>` | drills either side of a belt, 2 ore a second a segment of 7 x 7; three strips of five (60 drills) fill a fast belt, one below the other | into `Plates<8>` 1,800 plates and into `Steel<8>` 360 steel a minute, drill-fed; as a strip runs out the output stays full till a fifth of the drills are dry, then falls evenly; extended while running, nothing standing touched |
| `blocks/steam.fk` `Steam<n>` | boilers and engines, 18 MW a segment of 35 x 14, 4.5 coal a second; one pump does for twenty | 36 and 72 MW at full and half load; coal cut till dark, back in two minutes; hands burn coal themselves |
| `blocks/nuclear.fk` `Reactor<n>` | four reactors, 48 exchangers, 84 turbines, 48 x 93; fuel goes in only when the reactors cool; hands on a small sun-fed grid of their own | 480 MW at 72 cells an hour, 240 at 36, idle none; cold to full in 27 minutes, first power after 12; a second cluster added while running, 959 MW, nothing standing touched; 40 cells must lie on its belts before the first start |
| `blocks/uranium.fk` | ore with acid, four centrifuges, fuel cells; the surplus uranium heaped for some 108 hours | 78 cells an hour from 3.3 ore a second; joined to the reactors on the real ground |
| `blocks/works.fk` `Works`, `Bench<good>` | what the base builds itself of, each good to a stock limit in chests for the robots: ports, poles, mines, belts, hands, machines, drills, furnaces, pipes, turrets, rounds; 240 x 38 | all 17 at their limits in 34 minutes, 15 ports in six; at the rates of `SUPPLIES.md` all kept up, drawing 22 iron, 3.3 steel, 2.4 green and 1.6 red circuits a second; without red circuits only ports stop; a bench added while running, nothing standing touched |
| `blocks/works2.fk` `Works2` | concrete, engines, electric engines, reactors, heat pipes, exchangers, turbines, centrifuges, the rocket silo, pumps, combinators and more, each to a stock limit; 201 x 52, 2.6 MW at work | all 18 goods at their limits by minute 51 on fast belts, by minute 57 on yellow ones for a fifth of the iron (12,000 against 63,000); nothing drawn when full; steel or lubricant cut for ten minutes stops only its users and all recovers; a big machine is held to one craft's worth, or a silo hoards 1,250 steel; accumulators have a bench of their own beside the batteries, not yet run |
| `blocks/sulfur.fk` `Sulfur<n>` | sulfur from gas and water; 240 a minute a segment of 3 columns, 17 high, 7 to a fast belt | 240 and 720 at 1 and 3; full for ten minutes and back at once; extended while running, nothing standing touched |
| `blocks/labs.fk` `Labs<n>` | labs in pairs on four belts, a lane to each of eight kinds; a further kind is only packs on an empty lane | 10 and 60 labs use 10 and 60 of three kinds a minute; a fourth kind added while running, full rate in six minutes; none holds more than two of a kind |
| `blocks/acid.fk` `Acid<n>`, `Lube<n>` | acid from sulfur, iron and water, lubricant from heavy oil, each by pipe; a segment is 6 wide, 11 and 7 high | 3,000 and 6,000 acid, 600 and 1,200 lubricant a minute at 1 and 2 |
| `blocks/battery.fk` `Battery<n>` | batteries from iron, copper and acid; 30 a minute a segment of 4 x 16 | 30 and 150 at 1 and 5 |
| `blocks/robots.fk` `Robots<n>` | construction and logistic robots from shared batteries, circuits, steel, iron and lubricant, each kind to a stock limit; 4.5 frames a minute a segment of 11 x 17 | at 3 segments, joined to acid and batteries, 9.0 construction and 4.4 logistic a minute; without red circuits only logistic ones stop; all four blocks extended while running, nothing standing touched |

Red circuits, as built: two cells in phase one, six in phase three. Two cells take 720 green and 720 plastic a minute; the 1,130 green of phase one has that in it, so one row of `Circuits` (1,440) does.

Oil, as built: two segments in phase one, eight in phase two; plastic three segments, then two rows of six. One line of pipes holds together for 320 tiles and then moves nothing at all: eight segments and their users are the most on one line, more is a second line beside it.

Gas has nothing to crack into, so gas standing full stops the refineries, and light oil with it. So whatever makes rocket fuel takes gas for it first whenever the gas stands high, and light oil otherwise. While plastic is made that never comes up.

When a supply is short the first user on the bus takes its belt whole and the last gets nothing; `Tap` cannot share out what is not there. So what must never stop (the works, that everything is mended and enlarged with) stands first on the bus, and science last. A block at half feed likewise stops from its far end.

Power stands at the coal: the field at 393,-148 has 4.9M and the great lake is forty tiles north of it. An electric coal mine stops in the dark and the plant then never starts again, so the plant's mine hangs on a grid of its own: three boilers and six engines (5.4 MW) beside it that carry its 48 drills and nothing else.

**Built on its ground (`fields/power_plant.fk`):** 72 MW from 19.3 coal a second. Its robots had it up in four minutes and it gave full power within nine, lit by fifteen coal. Asked for 110 it held 72 and its mine did not slow. With the coal cut for ten minutes all was dark; given back, it stood at 72 within two minutes, unaided. Grown to 90 MW while running, nothing standing changed. What phase one draws as measured is about 40 for the core and 16 for the iron district, some 10 more for copper by my guess and the ports besides: seventy, so 72 is no surplus. **We build six segments, 108 MW**, which is also what one belt of coal can feed. (In the whole base they held 79 and no more: its strips do not dig the coal for the rest.) The plant's own strips can dig for some 85 MW without a break and its belts carry the peaks; past that comes nuclear power and no second row.

Sulfur: one segment does for phase one, with 150 wanted.

Labs have lanes for eight kinds and that is enough up to the planets. Four studies near the end take ten kinds at once and there are eleven in all. Those labs will be another block, of biolabs, which do more with each pack, laid beside these when Gleba has given them; it takes eleven kinds from the start, and packs that rot must be able to leave it. No more is spent on `Labs` for that.

Robots want acid, lubricant and batteries, and processing units and faster belts want the first two again. So **acid and lubricant are shared supplies too, by pipe beside the bus, and batteries have a group on it**; the robot works is a small user like any other.

Acid, lubricant and batteries: one segment of each in phase one, 2, 2 and 5 in phase two. Robots: three segments, 13 a minute against 12 wanted. The hand at a stock chest reads the robots' network and **stops altogether where the network has no power**: ports over the works and the robots belong to what must never go dark.
