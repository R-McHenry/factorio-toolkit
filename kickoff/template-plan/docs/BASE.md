# A base for this target, in numbers

A base planned from this start for the same target, written down as numbers: what it builds, in what
order, what gates each stage, the sizes, and what plays measured. It has no positions and no layout:
where things stand comes from this map's ground (`game\map.terrain.json`) and your own designs. Two
of its modules are in `docs\examples\` as designs that build.

## 1. What the target takes

- 50 flying robot frames need `robotics`, which needs blue science: about 1,525 red, 1,315 green and
  250 blue packs of research on the way (about 33,800 lab-seconds) and about 17,500 iron plates in
  all. Science is the race, and science is iron.
- Per frame: 1 electric engine, 2 batteries, 3 circuits, 1 steel, 20 s; 2.25 a minute on an
  assembler 2. 50 frames from four frame makers is about 6 minutes once their inputs are stocked.
- Research to chemical science (the path below) is about 1,125 red and 915 green packs, about 21,800
  lab-seconds; the techs after it (battery, advanced oil, lubricant, electric engine, robotics) add
  about 12,000, and the last four, about 7,500 lab-seconds, take blue on every lab that works on
  them. All 33,800 lab-seconds take about 56 minutes on 10 labs, 35 on 16 and 28 on 20. The blue
  tail takes about 6 minutes on 20 labs that take blue and 25 on 5, while labs without blue stand.
- **How big the base has to be.** A minute-by-minute model of this run, from 0:30 (plates, makers,
  labs, research and what goes back into the factory; optimistic in absolute terms, so read it as a
  comparison between sizes), gave 50 frames at:

  | from 0:30 | 50 frames | robotics | iron into new factory | share of plates |
  |---|---|---|---|---|
  | 8 labs, 1 blue unit, iron to 540 | 2:00 | 1:52 | 2,700 | 14% |
  | 12 labs | 1:45 | 1:37 | 3,300 | 17% |
  | 16 labs | 1:39 | 1:31 | 4,000 | 20% |
  | 16 labs, 2 blue units | 1:26 | 1:18 | 4,600 | 21% |
  | **20 labs, 2 blue units, iron to 1,260** | **1:24** | **1:16** | **5,250** | **23%** |
  | 24 / 32 labs, 2 blue units | 1:22 | 1:14 | 5,900 / 7,200 | 25 / 29% |
  | 48 labs, 3 blue units | 1:23 | 1:15 | 10,000 | 35% |

  A base sized to keep up with research at 8 labs put about 1 plate in 7 back into the factory and
  stayed the size it was at 0:30; about 1 in 4 brought the frames about 35 minutes sooner. With one
  blue unit the blue techs waited on blue whatever the lab count. Past about 20 labs and 25% the
  build-out delayed the research it was meant to speed. A blue unit here is 3 blue-pack and 3
  engine assembler 2s, 3 advanced-circuit assembler 1s, a plastic and a sulfur plant and 3 steel
  furnaces: about 10 blue packs a minute.
- Off the path, by cost: research-speed 1 and 2 are 300 red and 300 green packs (about 2,300 iron)
  and 9,000 lab-seconds, and save about as much lab time as they cost; the circuit network fed an
  automatic mall that did not earn its place before robotics; `electric-energy-distribution-1` is
  120 red and green and 3,600 lab-seconds for medium poles, where small poles from trees cost none
  (section 6, Poles).
- An earlier estimate on a base at 15 to 20 packs a minute put 50 frames at about 3:15 to 3:25, and
  at about 2:30 to 2:40 at 30 a minute: science throughput is the long pole.

## 2. Yardsticks

What the plan aimed at, and what its best plays measured.

| by | aim | measured |
|---|---|---|
| 0:08 | electric-mining-drill researched | about 0:08:00 (automation about 0:06:25) |
| 0:12 | first producer cell mining iron | drill makers pasted 0:12:20; first cell standing about 0:17:50 |
| 0:20 | iron 300 a minute, copper 100; logistics researched | iron 124 at 0:21, 272 at 0:24; logistics about 0:23:40 |
| 0:25 | logistic-science-pack researched | about 0:38:40 |
| 0:30 | iron 600 a minute, copper 200; green running; 8 labs | iron 370 to 384 from 0:26, copper 233 to 238 from 0:27, coal 165 |
| 0:40 | steel, automation-2, engine researched; 12 labs | red 30 and green 20 a minute, iron 361, 6 labs, 11 technologies, automation-2 researching |
| 0:45 | oil-gathering researched; pumpjacks standing | not played |
| 1:00 | plastics, advanced circuits, sulfur; chemical science researching; 16 labs | not played |

The lab aims in this table (8, 12, 16) are the narrow sizing in section 1's model, the 1:39 row.
The sizes in section 6 are the 1:24 row.

An earlier base on this start, played to 6 hours with biters on, read iron 453 a minute at 1:00
(red 22 and green 36 a minute, 11 technologies), 971 at 2:00 (29 technologies, robotics), 810 to
1,068 at 3:00 (39 technologies, 285 construction robots) and 1,575 at 4:00 (557 construction
robots).

## 3. How the base is built

- **Sealed modules, each tried alone.** The world places modules and the trunks between their ports,
  and the plant and the kit. Each module is built and measured alone on the lab surface before it
  goes into the world.
- **Producers are lined columns** (`docs\examples\lined-column.fk`): ore is smelted where it is
  mined, with no ore belts and no splitters. A column grows one cell at a time.
- **Iron is one utility, not a factory per need.** All iron columns feed one iron plate line, and
  one coal belt feeds all of them. The columns are laid side by side with their heads (the end where
  coal goes in and plates come out) lined up along the start of that plate line and the coal belt,
  so a new column connects to both where they already run (copper the same). More iron is another
  cell, or another column beside the others, never a new column wired to one new consumer with coal
  drills of its own. Each area is drawn at its next doubling's size, so growing it moves nothing
  next door. The plate line is there from the first plate belts, not added after the base: a new
  block costs its own machines and a short tap, and it draws on every column. A science cell the
  plate line runs through was 239 placements for 30 red and 30 green a minute, against about 1,000
  for a block of twice the rate on trunks of its own: about half the robot trips a pack. One yellow
  belt (450 plates a minute) feeds two such cells.
- "Bus" in these docs means that plate line: belts of one item (one yellow belt per 450 a minute),
  loaded by the columns and tapped by the consumers. It is not the many-item main bus of common
  Factorio guides, and it need not be the toolkit's `Bus<...>` template: that template loads and
  taps through a staircase of splitters, one per belt, and the kit holds 10 splitters with none
  made until a splitter maker stands. A plain belt with side-loads and inserter taps can do the
  same job without splitters.
- **Only drills compound.** Every plate before about 0:25 goes first to what makes more plates:
  drills, circuits for drills, furnaces, coal. Belts and science come after, at their own caps.
- **Belts between modules; chests only where a belt can't go.** The kit's 10 requesters are all there
  will be until space science, so everything that grows is belt-fed. The robot-fed opening makers
  retire once belt-fed makers run.
- **One maker per steady product.** A maker that switches recipes is for one-offs (pumpjacks,
  refinery, chemical plants), and its schedule is a debt to pay down: a product wanted steadily
  holds it, and everything queued behind waits. A product of one ingredient off a lane already
  there (pipes or gears from iron plates, furnaces from stone) is the cheapest maker of all: an
  assembler, one hand off the lane, one hand into a capped provider.
- **Plate consumers stand between the ore patches,** inside the roboport areas that cover the mines,
  fed by belt from the column heads. A base whose makers stood by the kit, with robots carrying the
  plates from the mines, was held by those robots.
- **Every piece is gated only on what it needs:** the pieces it builds on, its research, and its bill
  in stock. No piece waits on an unrelated one, and two pieces never count on the same stock.

## 4. The producer: the lined column

- A cell: two electric drills dropping ore onto the column's in-belt, three stone furnaces taking ore
  and coal off that belt (coal on the other lane, fed at the column's head), plates out on a second
  belt back to the head.
- Per cell: 60 ore a minute mined, 56 plates a minute smelted (3 x 18.75); the drills run at about
  94%. About 70 iron and 12 copper plates to build (2 drills, 3 furnaces, about 4 belts, 6 hands).
- Measured alone, 4 cells (8 drills, 12 furnaces): 206 plates a minute against 225 modelled; the
  head cell's first furnace gets no ore, since no drill drops above it.
- A 6-cell column: 12 drills, 17 working furnaces, about 318 plates a minute and 23 coal a minute.
  Its ore lane carries 6 of 7.5 a second; its plates ride one lane at 5.3 of 7.5.
- Single-sided columns cap at about 300 plates a minute each; drills on both sides of one in-belt is
  the next size up.
- The home iron patch, read drill by drill under three single-sided columns, has about 10 to 11
  drills on full ore a column: about 900 plates a minute for the three. The ramp's 1,260 by 0:55
  (section 6) is past that: mirrored columns, or a second patch, are in the ramp from the start.

## 5. The stages

Each stage is a set of modules and the pieces that paste them, played to its end and judged there.

### Stage 1: the opening (0:00 to 0:10)

- At tick 0: the world's power grid, the robot-fed boot makers (3 makers of requester, assembler,
  provider; 2 kit smelters of 3 stone furnaces each for the kit's 400 + 400 ore; 3 labs), and the 10
  burner drills: 4 on iron and 3 on copper, each dropping into its own stone furnace, plates by belt
  to a provider; 3 on coal feeding each other.
- The makers' order that measured best: circuits and gears from the kit's plates into 3 labs first
  (the first research needs no furnace); then red on the circuit and cable makers, furnaces on the
  gear maker, which turns to red once 14 furnaces are made; red until 45 packs, then circuits, cable
  and assemblers.
- Research queue: automation, electric-mining-drill, logistics, fast-inserter, steel-processing,
  logistic-science-pack.
- Until the reactor is hot (about 3:30) the boot makes a few items a minute whatever is pasted:
  1 to 14 cable and 1 to 7 gears a minute, then cable 108 to 118 a minute at 0:04. Pasting less at
  tick 0 was no faster and added a stall.
- Each maker's stock is capped on its own output hand, so it never spends plates on stock nothing
  uses. A recipe switch is two settings-only pastes: the requests first, the recipe 10 s later, once
  the input hand has let go of the old ingredient.

### Stage 2: iron compounds (0:07 to 0:22)

- **The drill makers:** gears, two cable makers per circuit maker, circuits, and electric drills,
  belt-fed from the first iron column and the copper burners. Fast hands on cable and circuits (a
  plain hand caps a maker at about 50 items a minute). Drills capped at 2 in stock: made only as
  fast as they go down.
- **The first iron column grows a cell at a time:** each cell a piece of its own, gated on 2 drills
  and 3 furnaces free in stock. Coal from one requester at the column's head until the coal line
  runs.
- **Copper:** one copper cell for every 2 iron cells (copper at about 35% of iron).
- **Coal:** 4 electric drills (120 coal a minute) on one net to every column head, by about 0:20,
  when about 30 furnaces burn about 40 coal a minute.
- **Stone:** a stone drill into a furnace maker before the kit's 200 stone (40 furnaces) runs out.
- What it took: every maker link one hand (laid by hand); 3 chests for the makers (the kit's 10
  passive providers are all there are); the boot all but quiet while the first column starts (every
  plate it takes is one the drill makers lack); each burner drill on 4 ore tiles; every requester
  inside a logistic area.
- Measured: drill makers pasted 0:12:20, the six cells of the first column 0:17:50 to 0:23:30, stone
  0:20:10, the first copper column (4 cells) 0:24 to 0:25:20; iron 370 to 384 a minute from 0:26,
  copper 233 to 238 from 0:27, coal 165.
- From 0:28 nothing used the plates (the drill makers' caps met, robots idle) while red ran at 6 a
  minute on one boot maker, so research trailed.
- A paper model of this stage, every electric drill laid the minute it is made (a few drill-into-
  furnace cells, then columns, with stone, coal and copper drills as each runs short), gave iron 135,
  318, 698 and 998 a minute at 0:15, 0:20, 0:25 and 0:30, against 60, 60, 72 and 216 read in the
  base it modelled (the model read a little under that base). Without the coal line it stopped at
  405 and 453; red at its full 24 a minute ahead of the drills cost nothing (622 and 998); copper at
  20% of iron gave more iron but starved science later, and 35% held.

### Stage 3: the plate buses and science (0:22 to 0:40)

- The plates run on two one-belt buses, iron and copper. Everything that eats plates is a consumer
  module with an iron and a copper port, fed from a splitter tap on each bus; adding one touches
  nothing already laid, and a bus grows without moving a tap.
- The science block: 4 red and 4 green makers with their own gears, circuits, inserters and belts,
  into 6 labs. Pasted 0:29:20; at 0:40 red 30 and green 20 a minute.
- Green at 30 a minute is 6 green assembler 1s (5 a minute each) and about 165 iron a minute; red at
  30 a minute is 5 red assembler 1s and 90 iron a minute.

### Stages planned, not played

- **The belt mall:** belt-fed rows by family (belts and undergrounds, inserters, assemblers, small
  poles), capped at each maker to the next stage's bill; the boot retires and frees its requesters
  and providers. What the base places past the kit, if it all goes down 0:15 to 0:45: about 1,800
  belts (about 80 a minute, stock cap about 200), 280 inserters (30 a minute), 84 undergrounds, 73
  assemblers, 68 poles, 52 furnaces, 34 drills and 26 labs, each on its own maker; circuits for
  all of it and for green, about 90 to 120 a minute (two circuit cells of 2 circuit and 6 cable
  makers, about 180 copper a minute), are the binding line. Sized by family, the belt-fed mall is
  about 8 makers at 0:15, 16 at 0:30 and 22 at 0:45, about 811 iron to build, and it was bound by
  iron and copper, never by makers. Plays of this base read robots idle
  while ghosts waited on undergrounds, inserters and poles with circuits at 15 to 40 a minute: the
  mall's rate set how fast the base grew.
- **More science and steel:** labs 11 at 0:40, 19 at 0:50, 20 at 0:55, all on a belt that can carry
  blue later; red to 10 and green to 12 assembler 1s (about 60 a minute each) with their gears,
  inserters and belts; labs from a maker of their own, not a switched one; a steel line of 6
  furnaces off an iron column's plates.
- **Oil:** 3 pumpjacks, a refinery, plastic and sulfur, the one-offs on a switched maker; a second
  plant unit (an exchanger and 2 turbines) when the draw passes about 8 MW.
- **Blue:** two blue units (section 1) from about 1:00, about 20 blue packs a minute; about 14
  assembler 2s in all for blue, engines and electric engines, from an assembler-2 maker from about
  0:50.
- **Robots:** electric engines, batteries and frames for the target.

## 6. Sizes

The rows to 0:30 are this plan's; from 0:40 they are section 1's 1:24 row (20 labs, 2 blue units).

| at | iron a minute | copper a minute | labs | red / green a minute | blue a minute |
|---|---|---|---|---|---|
| 0:15 | about 170 | 45 | 2 | 6 | |
| 0:20 | about 330 | about 110 | 2 | 6-12 | |
| 0:30 | about 600 | about 220 | 6 to 8 | 24 / 10 | |
| 0:40 | about 800 | about 250 | 11 | 36 / 35 | |
| 0:50 | about 1,050 | about 400 | 19 | 60 / 55 | |
| 0:55 to 1:00 | about 1,260 | about 400 | 20, all taking blue | 60 / 60 | two units being built |
| 1:05 on | | | 20 | | 20 |

- Each column cell makes about 56 plates a minute, so 1,260 iron is about 22 iron cells, 400
  copper about 7 copper cells; the ramp's factory goes in at about 150 iron a minute from 0:30 to
  1:00, about 1,500 entities, which keeps 50 construction robots building.

- Coal: 1.35 a minute a furnace; 60 furnaces at 0:45 is about 80 coal a minute, 3 coal drills, one
  lane.
- Power: about 40 drills at 0:45 draw 3.6 MW of the plant's 10. At the ramp's size the base draws
  about 16 MW (24 assembler 1s, 14 drills, 8 labs and 180 hands drew about 8.5 MW): a second
  exchanger and 2 turbines by about 0:45 and a third by about 1:05, kit items placed. The reactor's
  100 cells last about 5.5 hours at that draw.
- Poles: the tick-0 grid takes about 78 to 88 of the kit's 93 medium poles, and the ramp's cells and
  science need about 40 more. Medium poles need `electric-energy-distribution-1` and steel; small
  poles need wood, and trees are the only wood.
- Stone: the kit's 200 stone is 40 furnaces; the ramp's columns, steel and refinery bricks need about
  60 and more, so a stone drill stands before the kit's stone is gone.
- Robots: 50 construction robots for about 1,500 entities by 1:00. Idle robots with ghosts standing
  mean a short item.

## 7. The plan as pseudo-code

```
from start
at 0:      paste grid, boot makers (3), kit smelters (2), boot labs (3)
           research: automation, electric-mining-drill, logistics, fast-inserter,
                     steel-processing, logistic-science-pack

on reactor hot (about 3:30):   paste the roboports that reach the mines
on roboports up:               paste coal burners (3); paste iron burners (4); paste copper burners (3)

boot maker A: circuits until 30 and gears until 30 -> labs (3) -> red (20 cap)
              -> circuits once red is done -> furnaces once the assemblers are done
boot maker B: furnaces (15) once 3 labs stand -> red once 14 furnaces exist
              -> gears for assemblers -> gears low (5) while the first column starts
boot maker C: red once 3 labs stand -> cable -> assemblers (10) once automation is in
              -> belts (150) -> red -> undergrounds once logistics is in -> fast inserters

on burners running and 6 assemblers free:        paste the drill makers
on drill makers and electric-mining-drill:      paste the first iron column's head
for each cell k of the first iron column:
    on cell k-1 standing and 2 drills and 3 furnaces free:   paste cell k
on stone drill free:                             paste the stone maker
on drill makers and the first cells:             paste the coal line
on coal line and drill makers:                   paste the first copper column's head
for each copper cell: one for every two iron cells, same gate as an iron cell

on both columns full and the buses' belts free:  paste the plate buses
on buses:                                        paste the science block (4 red, 4 green, 6 labs)
on logistic-science-pack researched:
    research: automation-2, engine, fluid-handling, oil-gathering, plastics,
              advanced-circuit, sulfur-processing, chemical-science-pack

next, each a consumer on a bus tap, each gated on its own bill:
    belt mall -> second science block -> steel line -> iron and copper columns, one
    cell about every 5 minutes to about 1,260 iron and 400 copper by 0:55
    -> labs to 20 (all taking blue), red 10, green 12 -> oil (pumpjacks, refinery,
    plastic, sulfur) -> assembler-2 maker -> two blue units -> electric engines,
    batteries, frames
```

## 8. What held it back

- Research continuity: red stopped at 0:09 and logistics sat at 55% until about 0:25 while every
  plate went to the first column, so logistic science landed about 0:38:40 where an older base had it
  at 0:28. Science earlier, and red kept running through the column phase, is the open trade.
- The 0:00 to 0:03:30 power: until the reactor is hot the kit's solar carries everything.
- The plates held about 360 a minute with robots idle from about 0:33: the next consumers (the mall, a
  second science block, steel, a second iron column) were the next step.
- A design that asks for more of a kit-only item than the kit holds (undergrounds, splitters, fast
  inserters, logistic chests) leaves ghosts that never build: 118 belts and 8 splitters for two-belt
  buses against 7 splitters left; about 34 undergrounds against the kit's 20.
