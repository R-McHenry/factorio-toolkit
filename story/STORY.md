# The story: what it is meant to show

This folder is the project's one main test case. This file holds what Rory said the use case
should be, in his words, in the order he said it. The implementation beside it (`iron.fk`,
`cells.fk`, `build.py`, `plan.txt`) is free to change as the toolkit develops; these remarks are
what it answers to. The story exists to exercise unfinished features of the toolkit. Where the
toolkit would have to bend unreasonably to make the story work, the story changes instead.

## The remarks

1. The first statement:

   > I want to make a single main test case story. We can try and build a plan that has free
   > copper, stone, electricity, and some robots, and a bunch of assemblers that use requester
   > chests to deliver materials for a mall area. Then the belted factory should be iron
   > smelting, and the plan should demonstrate an extending expansion of the iron factory. It
   > should start with a few drills, that mine ore in one column, and then multiple columns.
   > Then it should also have the smelter area expanding, and finally the iron coming out of
   > the smelter area should drive all the machines in the mall. The fk source should only use
   > one iron net. We can also have a free beacon and module that gets placed in the mall
   > later, and some free machines to upgrade the makers as there is more iron. The test case
   > should end once there is 1.5 red belts of iron flowing, and the iron gets delivered
   > through 2 red belts. It can run on a lab surface with no cliffs and preset iron ore.

   A red belt carries 30 items/s, so the end is 45/s of iron.

2. Once it played in a game:

   > Can you show some of the layouts on the stages? Also a more fine resolution plot of iron
   > mined and iron invested into drills, belts, and inserters

3. Making it more realistic:

   > ok next try and make it more realistic. SO the mall area should craft red and yellow
   > belts, as well as the drills and inserters, and robots should place the machines that are
   > built

   > you can also possibly break some of the stages up into smaller substages, and also
   > throttle or place the redd belt factory once the yellow belts are getting filled up

4. Two tracks:

   > ok the last thing I want to mention about the story is that you should see if you can
   > have it run as two seperate async tracks, one that is about iron production and it is
   > gated on its segments being produced, while the other track is for expanding the mall
   > area with the beacons and upgrades and stuff based on the flow of iron increasing. This
   > demos the bootstrap loop nicely and parralelism in the plan

5. On its standing:

   > ok if its not smooth yet you can just save my remarks on how the use case should work,
   > and we will begin the next round of work. the story implementation should be free to
   > change as you continue developing

6. What a bootstrap loop is, and answers to five questions about it:

   > a bootstrap loop means that you are mining and smelting iron that is used to make the
   > factories that continue to extend the base.

   - How closed the loop should be:
     > I think at least red belts are a good thing to have since they use a lot of iron, but
     > you can wait till its applicable, or you want to test the routing and stuff on more
     > compex mall with intermediate steps.
   - What the end measures:
     > try and produce so much red belts that it uses up the iron. And also try and have it be
     > enough to neccesitate at least 3 lanes of red belt, and dont use turbo belts to force it
     > back down to one lane on the output. That can test the 2 lane routing eventually.
   - The seed:
     > the seed is whatever you want really. you can start it small to get a longer ramp with a
     > little more data.
   - Taking things down:
     > yes, taking things down should be done by bots and have storage chests for the items to
     > go, and also the plan should be able to work with minimal taking up.
   - The result:
     > seeing a smooth ramp up is the main thing. You can to speedrun optimize the plan a
     > little bit and naturally it should approach the exponential curve.

   > overall it is just an excercise to demo the toolkit so no need to have too much weight
   > on the finish line of it

   Read together: red belt makers are the iron sink, enough of them to take everything the
   smelter makes, so the flow is supply-limited and more than one red belt wide (three lanes
   or more, never a faster belt to squeeze it back to one). The seed can be small. Robots take
   down what a later stage drops, into storage chests, and the plan is laid out so little
   needs taking down. What the story is judged on is a smooth ramp, tuned toward the
   exponential curve; the finish line carries little weight.

## Where the implementation stands

**The ground** (part 20: `setup.lua`, `ground.py`, `ground.txt`). `setup.lua` makes the world
from stated lists: two iron ore patches (rounded boxes, richer in the middle, 2700 cells) and
21 cliffs in three runs: one between the first smelter and the second line, one across the
second field's way north, one west of the mall. The plan runs it at its start; `ground.py` runs
it in a private game of its own (`C:\fk\.game\story-ground`), reads the ground back with
`terrain_from_game` and writes `ground.txt` with `write_terrain` (both `fk.api`). A cliff is the
cells it covers (242 cells for the 21 cliffs); `build.py` keeps routes (`keep_off`, an
underground may pass beneath) and both covers off exactly those cells, with no margin;
`ground_check` asks the game's own rule (`cliff_blocks`) for every entity and reports a drill on
no ore. Every build passes it. The pastes need no `force`: the plan's `setup.lua` generates the
ground first (tiles -96..159 by -64..63; every part lies in -59..83 by -26..43).

**The design** (`iron.fk`, `cells.fk`, `ents/`). One iron net (written as several lines that
meet at ports, so one joined net, J7), without `any`. Iron and everything made of iron alone
stays on belts and in hands: plates, gears, and the yellow belts that become red ones never go
to the robots. Robots carry what is not pure iron (copper, cable, circuits) and the built things
they build with (drills, inserters, belts, machines). Red or yellow belts only: no express
anywhere. Free: copper, power, robots (150 logistic, 100 construction), a beacon, speed modules,
assembling machines, the mall's own fast inserters, undergrounds and splitters of yellow and red,
chests (a depot of infinity chests). The mall makes circuits, yellow belts, plain and long-handed
inserters, electric drills and red belts; robots build every stage out of them.

- **The mall** (two rows facing the corridor the trunk runs in, from the east). The makers of the
  factory's things first: drills, inserters, yellow belts and long-handed inserters each with a
  gear maker of its own beside it that hands its gears across (`GearFed`), plates by belt,
  circuits or inserters by robot; the circuit maker; cable from free copper. Then, west of every
  one of them on both rows (downstream on the trunk), the two sinks: three gear makers putting
  gears on a gear belt (`GearCell`) that runs to a red belt maker, fed its yellow belts by hand
  from a yellow belt maker beside it, whose gears come by hand from its own gear maker
  (`RedDuo`). The gear makers' hands onto the gear belt work only while the network holds more
  than 40 yellow belts, so the sinks take only what the factory leaves. The beacon (m3) stands
  behind the circuit maker and the long-handed inserter maker.
- **The ore spine** (the first field's collectors and the ore route to the smelter). Yellow up to
  14/s (i0-i4); then the drop-in stage i5 turns it red where it stands (the collectors by their
  parameter, the route by the patch `red-spine`, which names every yellow piece standing: the
  router never changes a standing piece's tier, the owner's rule) and adds the second column,
  whose ore runs on into the first column's collector (28/s, 14/s a red lane). Then the widening
  i6: the second column's last collector belt turns out of its side (`DrillHead`) and its ore runs
  on a belt of its own beside the first (`ore2`) to the smelter's south ore belt, the first column
  feeding the north one (18 + 18/s). The build script decides it with priors read off what the
  router laid (`widen`): the old branch to the south ore belt is given to `ore2` as seeds, its
  head is taken up so the new belt comes in round a turn, the old splitter stays (nothing on its
  second output, it passes everything to the north belt), the head's cell is kept off. Taken up:
  2 pieces (the branch's head, and the turned collector belt, ordered out and laid again turned).
  The ore nets are the script's (`ore_nets`, B12), since they change at the widening.
- **The second line** (`Line`, a Stack of none until i7): its own field and smelter on the second
  patch, south of the first. Its plates come into the trunk's head (`Tap`, standing at the
  smelter's mouth from the seed: the smelter's two plate belts pass through it, its ports kiss,
  and its second belt's splitter has a spare input from the south). The merge form is the
  splitter tap with the player's own belts from the line's mouth to the spare input (`LEG`,
  seeds): nothing of the first line is taken up. Given no prior, the router lays the whole iron
  net again (the trunk taken up); with the seeds the net is kept as it stands.
- **The trunk** (the mall's iron route) is laid once, for 45/s from the trunk's head, as if the
  first line alone made it (`TRUNK`, a design never built), and stands from the seed on.
- **Circuits** (part 19). A red stock wire runs from the free roboport (reading the logistic
  network's contents) to every maker's hand, the sinks' gear hands and the red belt makers'
  provider hands, carried on the power poles (`lay_wires(..., ride=True)`: no pole of its own).
  Each maker's hand works while its product's signal is under its limit (4 drills, 6 inserters,
  2 long-handed, 60 belts, 30 circuits, 200 cables); the sinks open while the network holds more
  than 40 yellow belts; a red belt maker's red belts go to its provider chest while the network
  holds fewer than 200, the rest to an infinity chest (the export). No recipe changes.
- **Patches** (B14), each one call naming all its targets: `red-head` turns the first smelter's
  west quads' belts red where more than a yellow belt passes; `red-spine` (above).
- **Iron track** (9 parts, `out/i0.fkp` to `i8.fkp`), ore per second: 2, 4, 6, 10, 14 (yellow);
  28 (red, i5); 36 (widened, i6); then the second line, 36 + 6 (35 + 5/s of plates) and 36 + 10
  (35 + 10 = 45/s of plates). Each stage waits until the one before is built and the mall has
  made what it is built of; i6, the first stage of more plates than two yellow belts carry,
  also waits for the red trunk (m2); the widening's taking up comes before its paste (its ghosts
  need the cells).
- **Mall track** (4 parts): assembling-machine-2 at 6/s; assembling-machine-3 with the red trunk,
  head and gear belts at 10/s; speed modules and the beacon at 25/s.
- Every build judges complete with no clash, no power finding, no cliff and no off-ore drill
  (`python -m fk build story/build.py`).

**The last play** (`python story/play.py`, after a build from an empty store, 107 s; the toolkit at
`77c4e8b`): from the seed to its stop in 16m50s of game time, no stall. Iron per second over the
last minute at each paste: i1 at 5m50s 2.5/s, i2 8m10s 4.3, i3 8m40s 5.5, m1 8m50s 6.2, i4 9m10s
7.8, i5 10m00s 9.9, m2 10m10s 10.7, the widening's taking up 13m30s, i6 13m50s 16.4, i7 14m40s
15.9, i8 and m3 15m40s 28.6, stop 16m50s 44.8/s. An exponential fitted from the first growth
paste to 90% of the top rate doubles every 3.0 game minutes (r² 0.90 on the log).
`out/ramp.png` and `out/ramp.csv` (`python story/plot.py`) show it with ore mined, plates made
and the iron standing in drills, belts and inserters; `out/i0m0.png`, `i4m1.png`, `i5m2.png`
(the spine red), `i6m2.png` (widened), `i8m3.png` (`python story/pictures.py`) are pictures of
five builds on their ground, the ore and the cliffs drawn.

**What is still not right**

- The seed runs at 2.5/s for its first 5m50s (it was 2m10s when gears went to the robots): the
  first stage waits for a long-handed inserter, the end of a chain (circuits, inserters by robot,
  a gear maker per maker) that the seed's 2.5/s feeds slowly; part of it goes to filling the
  trunk's branches to the sinks, which a splitter feeds whatever lies upstream.
- A flat at about 16/s from 11 to 14.7 minutes: i5 (the red spine) and m2 (the red trunk, head
  and gear belts) wait for red belts, which only the sinks make (a red belt is 11.5 plates, and
  the sinks open only while the factory's stock is full). Before, the sink made red belts from
  gears the robots had pooled.
- The sinks are hand-limited at the end: a gear maker with four speed modules takes 9 plates/s,
  so each has two plate hands; the end is reached with little to spare.
- The widening's ghosts need the cells of the pieces it takes up, so the plan orders those out
  before the paste, and the second column's ore stops for the moments between.
