# The site and its conventions

One district = one `NAME.fk` + one `make_NAME.py` -> `out/NAME.fkp`; `make_all.py` holds the order they are
pasted in, and every district is compiled around the ones before it. All cells are map cells; every paste is `@0,0`.

## Ore side (north and west of the smelters)
- Ore trunk, rows 34-39, running east: 34 Cu2, 35 Cu1, 36 Fe1, 37 Fe2, 38 Fe3. Copper takes the north rows
  and turns off furthest east, so no drop crosses a standing row.
- The far iron field (`iron2.fk`, 275..306, -67..-40, sixty drills) comes west on rows 27-30, a belt to each column: three join the
  near ore through a splitter at the column's head (`joins.fk`), the last feeds Fe4 (`fe4.fk`) alone. Rows 31 and 32 stay free: what crosses to the columns
  comes up there and goes down again. The four rows of drills are not worth the same, so the
  four belts pass a balancer at x 160.
- The far copper field (`copper2.fk`, 520..560, -168..-121, sixty-eight drills) comes from the north over the iron's four rows. Its four rows of drills pass a balancer at x 500 and go on as
  three belts, one to each copper column, for the northern row gives out at thirty hours. Its big poles follow the ports, not the belts. The near field
  feeds one column and gives out at some twelve hours; this one holds three million.
- The southern copper (`copper4.fk`, 256..300, 629..656, seventy-two drills on some six million) takes over from the far one, which gives out at some hundred and twenty hours: two belts north
  through the gap in the cliffs at x 255 and up x 271, into the first and the third column's lines at a splitter each. The second column's line has only the far field; the bus balances what the two make.
- The far coal (`coal2.fk`, 380..410, -156..-142) lies on the far copper's way, under its ports: two rows of drills, a belt along the copper's lines, into the
  bus's coal by a splitter at (137, 46). Four point eight million; the patch at home, a third of a million, is then the smelters' own.
- The big iron (`iron3.fk`, 518..563, -82..-67, two of seven rows that fit; ten million) lies beside the far copper and hangs on its poles; its two belts follow the copper's
  lines to the steelworks. Two more rows (`iron4.fk`) come up, by red pairs
  under the trunk of lines, on the first tile of two rows of the nearer field: their ore runs through those rows, takes over drill by drill as they run dry, and
  needs no line, balancer or column of its own. Three rows as wide are left.
- Pole trunk along y=40. Coal row y=41 passes over the head of every smelter column; stone runs along row 33.
- Patches: iron W (-38..-2, 65..89) rows of drills up x 0, 1, 2; copper W down x -32; coal up x 56; stone down x 66.

## Smelter columns (11 wide, head y 41-47, furnaces y 48-95, plate out at (x0+5, 96))
- iron x0 = 100, 82, 70, 58 (Fe1..Fe4); copper x0 = 112, 124 (Cu1, Cu2); brick x0 = 141 (half as long).
- East of the east strip, for what takes a belt by itself, no lane between: x0 = 160 the third copper (`cu3.fk`: red circuits' second half, structures, platform floor), and the steelworks
  (`steelworks.fk`): iron 173 and 186, steel 199 and 212. The far coal passes along their heads, column to column. Their steel joins the bus's lane at row 190 (`Load1E`) and goes down
  x 212 to `floors.fk`, four makers of platform floor beside the silo.
- Growth: a new column goes to the west (iron); a faster furnace is an upgrade in place.

## Spine (from y 97, open end south). `make_spine.py` holds the table and is the one place it is written.
- Lanes: iron 100-103 | copper 106-109 | circuits 112-113 | plastic 116 | steel 119 | coal 122 | stone 125 |
  brick 128 (coal, stone and brick turn into their lanes on rows 100, 101, 102) | red circuits 131 | blue circuits 134 | sulfur 137. Two free cells beside every group, so one
  underground pair passes a group. A lane starts where its maker's rib is.
- A lane is a stack of tiles; a tap or a load is a staircase of splitters, one row a belt and one to run out on (`taps.fk`). Between them everything is a
  net, and the router lays the line under the lanes to the rib. A rib gives the row it wants; the line ends at x 93 (W) or x 140 (E; 139 for steel).
- `make_spine.py` reads what a line must carry off the rib's own port. A rib without a tap says so, and the table it prints sets what the ribs ask against
  what comes in: copper, green circuits and steel are the short ones, so the largest takers have columns of their own in the east.
- It is compiled in eight sections, one a slot (whole it takes the router seven minutes, a section ten seconds); `a` is what the first ribs need, `b` the east's.
- One item a lane where a tap takes it: two items on one belt block a rib that uses only one of them.
- Strips: W x 94-98 (poles 94, the science loop 96 south and 97 north, hands 95 and 98); E x 139 poles every 7
  rows from 98, so east lines keep off rows 161, 168, 175, 182, 189, 196, 203, 210, ...

## Belts are nets
Every belt between two things is a net from port to port, long lines and the lines off the bus too: the router lays them, the judge follows them, and moving
a rib moves its lines. What is placed by hand is a tile in a module with ports: a lane, a loop's ring, a shelf, a reader. Those belts are on a net as well
(`limited` on the loops), so `compile` says `unchecked=0`; anything else is a belt nobody has looked at. Big poles follow a routed line (`lines.py`).
A hand between a belt and a machine stands with the belt's last tile and the machine in one module (`Chopper`, `Ash` in `gleba.fk`), or the net has nowhere
to end. A rib's `in` ports lie one cell short of the spine's last one (x 92 for 93; 141 in the east), or its first tile lies over the spine's way up.

What no single compile sees, over all that the plan pastes, in seconds: `lab/clash.py` cells two files want; `lab/holes.py` cuts in standing lines that no paste right after them fills; `lab/cut.py` undergrounds that cut each other; `lab/touch.py` pipes of two files
side by side;
`lab/before.py` hands that stand before their machine and have no filter; `lab/fed.py` ribs pasted before the belt that feeds them; `lab/idle.py` hands with nothing before or behind them; `lab/whole.py` poles and ports with no
power when they are pasted; `lab/reach.py` ground no port covers; `lab/nets.py` net belts against placed ones.

## Ribs: slots of 24 rows. W x 45..92, E from x 141.
| slot | west | east |
|---|---|---|
| 97-139 | circuits (116-137) | steel x 139-152, oil x 153-202 (rows 98-160) |
| 140-163 | mall on a sushi loop | (oil, steel) |
| 164-187 | labs, on the loop of all packs | red circuits; `red2.fk` goes on from the ends of its belts, x 173-212 |
| 188-211 | red and green science | blue science |
| 212-235 | military science, landmines | robot frames, construction and logistic robots |
| 236-259 | production science (packs join the loop at 95,254) | blue circuits, batteries |
| 260-283 | the second mall (platform parts, silo, modules, reactors) | structures (LDS), utility science (packs along row 278) |
| 296-319 | the third mall (fast belts, chests, turrets, boilers, what the planets' yards take) | - |

The east lanes end above the cliff that runs from (130,298) to (139,318): a rib below row 296 stands in the west.

South of row 212 the labs' loop goes on to row 296 (`packs.fk`; what rots in the pad is burnt in a heating tower on its west, `pyre.fk`): the landing pad and the hands for the packs that
come from space stand at its south end. East of the ribs, x 204-266: the silo yard (`silo.fk`), rows 252-300: six plants of solid fuel and six assemblers, eighteen rocket fuel a minute, which is a silo's own pace;
with four it stood waiting for fuel half its time while structures and blue circuits lay full on their belts.

An east rib's packs run west along one row to column 99, where a hand puts them on the loop beside a counting tile.
Rows of makers are `Twin` cells (twin.fk): two makers over and under one product belt, two feeds on each side.

## Fluids beside the bus
`mains.fk`: acid x 216, lubricant x 219, light oil x 222, from the oil complex south past the east ribs; a rib takes
its fluid at its own east end. Acid also leaves east at row 146 for the uranium.

## East: the lasting power
The kit's reactor feeds the starter and the first ribs until its cells are gone, some thirteen hours in, and never more than 40 MW: the far copper's machines ask for that within the hour.
So this branch starts early. The road hangs on the wells' port alone, the drills follow it, and the first ore opens `uranium-processing` (a deed, not packs); nuclear power is researched before the silo.
Its centrifuges and reactors wait for the second mall, and the lake's pumps for the third.
`cistern.fk`: two tanks on the plant's water main at (-8, -21), ten minutes of steam apiece. The pump and its pipe (-32..-8, -33..-31) lie at the lake's tip; the fence goes round them.
`road.fk`: six roboports 48 apart, big poles and one acid pipe, from (199,149) to (413,84). `uranium.fk`: drills on the
patch (422..440, 101..107), centrifuges and the maker of fuel cells beside them; the hands stop at 200 cells held.
`nuclear.fk`: four reactors, 480 MW, on the lake's west shore (410..490, 36..97). Each reactor takes a cell at a time
below its set temperature. The cells come by belt from their maker's chest, in through a corridor two tiles wide between the arms.
The steelworks and the third iron field wait for it: the kit's 40 MW carry the ribs up to blue circuits and no more.

`synth.fk`: plastic out of coal, east of the steelworks (x 224..268, y 86..135) at the end of their coal line: four refineries on liquefaction, seven crackers, three plastic plants, some 250 plastic a minute
for 600 coal. The wells sink to a fifth of what they gave, and with them went plastic, structures and rockets. Its heavy and light oil are one with the oil rib's (`oil.fk`), whose heavy oil starts it; its plastic
joins that rib's own belt at (154,153). It wants Vulcanus's packs for its research, so it comes after the first planet.

## The middle game: the order, and what it is an order of
Builders are the scarce thing from five to seven hours (47, a few pieces a minute each), copper from five hours until the far field's joins, and from then on steel, red circuits and power, in turn. So, after
the far iron:

1. Robots, their batteries (the blue circuits' slot) and the wells.
2. At sixty builders the far copper's lines and the uranium road, then its drills, the third copper column and the far coal: the patch at home gives its last at 8.3 hours.
3. The far copper's join, two splitters and nothing else in the paste, then the far coal's.
4. The second mall with the spine it eats from (`spine_a6`, `spine_b6`), then the fourth iron column.
5. The third mall, the centrifuges, the reactors on the lake: some 3,300 steel and 2,000 red circuits. Whatever else eats these waits: speed modules (`After` in the second mall), the silo's maker, the
   freight's steel store (`mall2_steel`), both late sciences, platform floor.
6. With the lake warm, the third iron field and the steelworks before anything else; the lasers and the reactors' other half; yellow, and on it the silo's yard and purple; with a ring of lasers standing,
   two more rows of iron.

Anything pasted beside a stage makes it later by its own share of the trips. After a change of the order `lab/checks.py` runs all of `hang`, `fed`, `clash`, `holes`, `cut` and `touch`: what a paste hangs on, eats from,
stands on or closes may now come after it.

## Provider chests
The kit has ten; nine are in ribs by seven hours. The tenth is the second mall's north store (`mall2_store`, pasted with the south port), for that mall makes all the others.
Its makers of big things (`After` in `sushi.fk`) take parts only while the network has a provider chest to spare, the reactors' only while it has a centrifuge to spare.

## Asking chests
The kit's ten, all in work until packs come from orbit: the plant 1, the first mall 1, concrete 1, the second mall 6, uranium 1 (`lab/early.py`). The third mall's own, the refined concrete and the wares
come after `logistic-system`, the first research that space science pays for.

## Roboports
A store belongs to the network only while it lies within 25 cells of a port: a port that moves drops the chests it covered.
The kit has six. Later ones come from the mall (red circuits by its one requester) and hang on `ports.fk`.
F (-30,52), B (47,28), C (97,50), D (97,100), E (73,150) in the mall loop. When the west patches are complete F
moves to (147,150) for the east ribs. Further ones come from the mall after blue science.

## The starter (scaffolding, out when the mall runs)
Hubs of a requester chest and makers round the kit's roboport; the bank's 12 furnaces under the ore trunk feed
them by one belt. 50 logistic robots carry about one item each a trip, so what comes in bulk comes by belt.

## Planets
Each planet is compiled with `planet=`, over its own `ground-PLANET.txt` (Gleba's wetland is in `ground-gleba-wet.txt`), in
the order yard, lines, works. The yard holds the pad, a roboport, the maker of the silo and the silo. A line is a field or a
farm tower with a net for its belt and big poles beside it; the works take the lines' ends.

- **Vulcanus** (`make_vulcanus.py`): works at (4,-85) south of a lava lake; tungsten from (-47,-236) in a demolisher's
  ground, coal (-12,76), calcite (150,82), acid geysers in the east; 35 metallurgic packs a minute. Two worms make their rounds through
  the ore: a first stand of 30 turrets at (-62,-138) kills one and comes down, a second at (-46,-222) kills the other and stays.
  The first tungsten is loose rock the spider's robots clear, 192 ore a field; two foundries come first (`vulcanus_first`: molten iron, and the maker
  of big drills), then the drills, and the other four when the ore runs by belt (`vulcanus_cast`).
- **Fulgora** (`make_fulgora.py`): scrap island (-46,-104), yard on the spawn island. Drills drop into recyclers, everything
  rides one loop past a bank of recyclers that eats what nobody takes; about 15 electromagnetic packs a minute. A chest stands behind each recycler of the
  bank, one wire adds the chests up, and the drills dig while no kind counts two thousand in them. Loop and works are one design
  (`fulgora.fk`: one net round the loop with every taker on it) and two pastes, `scrap` first. A 25k tank
  keeps the night's ice water for the day's boilers.
- **Gleba** (`make_gleba.py`, `make_gleba_lines.py`): works at (-68,-291), 18 agricultural packs a minute, four fifths fresh. Both fruits grow on the soil that is there: yumako
  round a tower at (-166,-432), jellynut round one at (-10,-240), a line and its ports to each (`gleba_yumako.fk`, `gleba_jelly.fk`, the `Farm` in `field.fk`).
  Each line ends at its chopper; what has rotted on it goes into stock. The first tile at the tower counts all fruit on the line, and the tower's hand waits at 250 yumako or 80 jellynut: the works take 50 and 20 a
  minute, so fruit is five minutes old at the chopper and not nineteen, and all that is made of it keeps that much longer. One loop carries nutrients, bioflux, eggs, seeds; spoilage and spare seeds
  leave it for the heating towers. No fruit is burnt, for only chopped fruit gives seeds. Every hand onto the loop is told what it carries and how many.
  The order is the point: fields, lines and choppers first, on assemblers that eat nothing, so seeds come back for an hour while no clock runs.
  Wild fruit left to lie gives the spoilage for the towers and the first ten nutrients, which unlock the chamber. Only then one nest is emptied
  for its eggs (a quarter of an hour), and `gleba_first` (bioflux, nutrients, a breeder), `gleba_more`, `gleba_chop`, `gleba_cells` follow each other.
  Where a line crosses wet ground its cells are listed for landfill (`out/NAME_fill.lua`); `lab/dryway.py` finds the way that wants least.
- **Aquilo** (`make_aquilo.py`): works on the main island, 5 cryogenic packs, quantum processors and railgun turrets. Two heats that never touch: two towers heat the exchangers
  and nothing else (1000 degrees, 23 MW), and the hearth, a third tower held at 450, keeps some 700 frost pipes warm (two hundred degrees are lost on the 128 pipes to the last of them, and that last one is the crude the fuel is made of). On one net, the cold pipes of each new stage took the steam away and the
  planet never came back. The hearth's chests are filled first, the power's towers burn what stock has over sixty: a tower burns whatever it gets, however hot it is. `lab/heat.lua` shows both.
  Everything hangs on ice being got rid of, for the ammonia comes no faster: a recycler at the belt's end grinds what nobody took. It gives back a quarter on a belt of its own, and new ice waits
  while that belt is full (`ground`, `fresh`); dropped on the full main belt it stood still, and an hour later so did the fuel, the heat and the ammonia itself. `plat` makes the ice platform
  the two lines cross the sea on, one in forty seconds, so their floor and their pieces are said three times over an hour and a half.
  Two lines bring brine from (79..92, 2..17) and fluorine from (-50,63), each with its heat pipe and its own floor
  (`out/aquilo_lines_floor.lua`: concrete on ice, ice platform on the sea). Both are compiled together, or they cross.
  Nothing works cold, so it goes up from the west corner (`aquilo_west`: port, both heats, the parting of the ocean; the pad beside it) on rocket fuel and fifty ice, twenty minutes to its own steam, then
  the works, the lines with a port each, the cryogenic plants, the silo.

**Landing.** A planet has three files beside its lines: `PLANET_yard` (what the spider's robots build out of the pods), the works, and `PLANET_silo`
(the silo and the chests that ask for its parts, last, for they take the yard's steel). Machines the planet makes itself (foundries, chambers, cryogenic
plants) are a file of their own, `PLANET_cast`, `PLANET_cells`, pasted when their makers stand; the freight carries what they are made of (`MAKES`). What goes along is counted off the files into trips
(`make_cargo.py`, `out/cargo_PLANET.lua`): 1 the yard, 2 the works, 3 the lines, 4 the silo, `keep` what the planet goes on needing. The same list
is written on the ship's hub (each item from the planet that makes it, with a minimum payload, or the silo waits till its stock holds a whole
rocket of the item) and on the landing pad. The blocks `# vulcanus {` ... `# vulcanus }` of
`spine.plan` play on the bench as they stand: `bash lab/landing.sh vulcanus 9h`. The spider rides by three beats at the plan's end (launch, drop, deploy,
each said again till it takes), which stop when a planet's radar (`marks.fk`) stands beside Nauvis's silo. A silo's maker comes out once the silo stands.

**Defence.** The spider clears every nest near enough to matter, trunk full, home between two sides, then goes round once an hour while it is on
Nauvis, or till the ship to Vulcanus is loaded. The mines go up a side at a time, as ports reach it: `guard_west`, `guard_north`, `guard_east`, `guard_copper`, `guard_south`, `guard` (the lake).

Inside the fence stand the pickets, gun turrets some twenty cells from every port (`make_pickets.py`, `pickets0`..`4` as the ports come), armed by
`lua/arm.lua` and armed again three times an hour if one has shot itself empty. The first seventeen, round the plant and the first patches, stand at an hour and a quarter, made by
the armoury on the starter's red packs' hub (`armoury.fk`). Later turrets and magazines come from two slots of the first mall that made labs and refineries before (`mall_arms`).

When the lasting power stands, the ring goes up seven cells inside the mines: 83 big poles, some three lasers against each, a stand every 26 cells (`make_lasers.py`, `lasers.fkp`), all one grid;
along the far copper's north and east a second stand between each two (`make_thick.py`), where forty lasers an hour went; and the uranium's south and west, which the ring had missed.
Beyond the ring stand three outposts (`outpost.fk`, `make_outpost.py`): a roboport of its own, eight lasers and mines, east of the wall, under the far field and at the coal's west end. From the first two
the ground before them is sown with mines, on which nothing settles.
Lasers eat no magazines, so nothing has to be carried to them, and the spider may leave. It goes its rounds while no burner inserter stands on Nauvis (a mast of a kind the plan uses nowhere else); the plan sets one beside the silo (`mark0`)
when the ship is nearly loaded.

**Oil.** Three wells by the starter (`pipes.fk`) start the refineries; six of the southern field (`wells.fk`), under the slots of the robots and the blue circuits, give four times as
much through their own main at x 225. `make_blues.py` keeps their ground free.

**Modules and beacons.** `mods_RIB.fkp` is the rib's own machines again, with their modules as requests: pasted over the standing rib, it changes nothing
but the slots (`make_modules.py`). `beacons.fkp` stands in ground the labs and the silo have kept free. Both wait on what the mall has in stock.

**Inlets.** A rib with two items on a belt is pasted in two goes: `NAME.fkp`, and when that is built `NAME_in.fkp`, the first tile of every belt that comes in.

**Stores.** What robots carry a few of comes from chests: the kiosk's plates (iron off lane 103, the first to come and, at some ninety hours, the first to run dry), and beside the silo four chests at the end of a belt (`freight.fk`), which the ships live off, steel, green and blue circuits and gears off the second mall's loop (`Off`), each rib's hand into a chest (`stores.fk`, bounded by what the network
holds), the row of small makers by the lubricant main (`wares.fk`: magazines, lasers, accumulators, combinators). Freight and repairs live off these.

## Ships
A hub has 59 slots and 32 cells of edge; both are budgets, written in the ship's make script. A full hub stops every maker on it.
- **Lantern** (`lantern.fk`): stands over Nauvis and makes space science out of the hub, no belts.
- **Swallow** (`swallow.fk`): Nauvis to the three inner planets, guns only, sun power, one collector row, all three upstream of the crushers. The hub and three cargo bays hold 119 slots; its own
  stores take some 56 of them (20 magazines, 20 plates, ore, ice, carbon, floor), so a trip and what stands of other planets' `keep` stay under 63
  (`make_cargo.py` counts). A leg eats 400 to 550 magazines; 700 come up as they are and the rest are pressed aboard from plates, a rocket of which is
  250 rounds. Its timetable is the guard: no stop is left with less than the next leg eats. The press has two speed modules and fast hands, a round a second: a trip is as long as its rounds take.
  The second of the kind, Martin, ends as the packs' shuttle, Nauvis to Gleba and straight home with 450 packs or more; it leaves with its rounds and sixty each of structures and processors, the rocket that sends the packs up. What rots aboard comes down to the pad, and a hand puts it by.
- Each hub is wired to its pole the moment the ship is pasted (`lua/meter.lua`): the wire is how the hands know what the hold has. Unwired, the crushers filled the hold with ore, and the ship's own last parts had no slot.
- **Albatross** (`albatross.fk`): Aquilo and the edge; six rows of cargo bays, 299 slots, their budget in its make script. One ring belt round the whole ship carries three kinds of ammunition and the
  fluids' ice, ore and carbon; two hands fill it with whatever a constant combinator's bill says it is short of. Guns shoot at small and
  medium, rockets at medium and big, railguns at huge and big, by target list. Two rocket turrets to a bow corner, and some 280 rockets on the ring: with one and half that they stood empty by turns, and the first big rock that came through took a tile of the ring. Ammunition rides the ring's inner lane, the fluids' stuff the outer one.
  Railguns turn 36 degrees either way, so four stand on the flanks beside the three at the bow. What the ship starts to the edge with is the route's own condition (12,000 rockets, 5000 magazines, 700 rounds), and it goes there at half its speed: flown so on the bench from 10,000 rockets it arrived with nothing damaged and 330 left, an hour and a half after leaving Aquilo's sky. Power is one reactor, its water ahead of the engines' in the ice.
