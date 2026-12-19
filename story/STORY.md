# The story: what it is meant to show

This folder is the project's one main test case. This file holds what Rory said the use case
should be, in his words, in the order he said it. The implementation beside it (`iron.fk`,
`cells.fk`, `make.py`, `plan.txt`) is free to change as the toolkit develops; these remarks are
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
cells it covers (242 cells for the 21 cliffs); `make.py` keeps routes (`keep_off`, an
underground may pass beneath) and both covers off exactly those cells, with no margin;
`ground_check` asks the game's own rule (`cliff_blocks`) for every entity and reports a drill on
no ore. Every compile passes it. The pastes need no `force`: the plan's `setup.lua` generates the
ground first (tiles -96..159 by -64..63; every part lies in -59..83 by -26..43).

**The design** (`iron.fk`, `cells.fk`, `ents/`). One iron net (written as several lines that
meet at ports, so one joined net, J7), without `any`. Iron and everything made of iron alone
stays on belts and in hands: plates, gears, and the yellow belts that become red ones never go
to the robots. Robots carry what is not pure iron (copper, cable, circuits) and the built things
they build with (drills, inserters, belts, machines). Red or yellow belts only: no express
anywhere. Free: copper, power, robots (150 logistic, 100 construction), a beacon, speed modules,
assembling machines, the mall's own fast inserters, undergrounds and splitters of yellow and red,
chests (a depot of infinity chests). The mall makes circuits, yellow belts, plain and long-handed
inserters, electric drills and red belts; robots construct every stage out of them.

- **The mall** (two rows facing the corridor the trunk runs in, from the east). The makers of the
  factory's things first: drills, inserters, yellow belts and long-handed inserters each with a
  gear maker of its own beside it that hands its gears across (`GearFed`), plates by belt,
  circuits or inserters by robot (one request section each); the circuit maker; cable from free
  copper. Then, west of every one of them on both rows (downstream on the trunk), the two sinks:
  three gear makers putting gears on a gear belt (`GearCell`) that runs past a yellow belt maker to
  a red belt maker (`RedDuo`); both take their gears off that belt (the owner's card 0028), and
  the yellow belt maker hands its yellow belts across to the red one. 20 assemblers at the seed
  (22 before: the sinks' own gear makers are gone). The beacon (m5) stands behind the circuit
  maker and the long-handed inserter maker.
- **The ore spine** (the first field's collectors and the ore route to the smelter). The ore route
  is the player's (`ORE`, seeds at the seed: down x = -5, east along y = -6, a splitter at -2,-5,
  a branch down x = -1 under the trunk's head into the south ore belt), since routers since pass 41
  laid it elsewhere and the widening's priors are read off it. Yellow up to 14/s (i0-i4); i5 turns
  the spine red where it stands (the first column's collector by its parameter, the route up to and
  with its splitter by the patch `red-spine`: 15 pieces; after the split each branch carries half,
  which a yellow belt takes); i6 adds the second column, its collector yellow (`cbelt2`: its own
  7/s), its ore running on into the first's (28/s). The widening i7: the second column's last
  collector belt turns out of its side (`DrillHead`, red) and its ore runs on a belt of its own
  (`ore2`) into the old branch; the rest of the route turns red. Priors (`widen`): the branch given
  to `ore2` as seeds, its head (-1,-5) kept off and taken up after the stage is built (so the old
  branch carries the ore until the new belt stands), the old splitter kept. The ore nets are the
  script's (`ore_nets`, B12).
- **The second line** (`Line`, a Stack of none until i7): its own field and smelter on the second
  patch, south of the first. Its plates come into the trunk's head (`Tap`, standing at the
  smelter's mouth from the seed: the smelter's two plate belts pass through it, its ports kiss,
  and its second belt's splitter has a spare input from the south). The merge form is the
  splitter tap with the player's own belts from the line's mouth to the spare input (`LEG`,
  seeds): nothing of the first line is taken up. Given no prior, the router lays the whole iron
  net again (the trunk taken up); with the seeds the net is kept as it stands.
- **The trunk** (the mall's iron route) is laid once, for 45/s from the trunk's head, as if the
  first line alone made it (`TRUNK`, a design never built), and stands from the seed on, yellow;
  red in two halves: the head and the stretch up to where the sinks' flow splits (26 pieces,
  `first_stretch`, m3), the rest with the gear belts (m5). Its first splitter (-9,1) gives the
  factory's makers first call (patch `factory-first`, output priority to the factory's side) at
  the seed and the first mall stage; from m2 it splits evenly (patch `even-split`).
- **Circuits** (part 19). A red stock wire runs from the free roboport (reading the logistic
  network's contents) to every maker's hand and the red belt makers' provider hands, carried on
  the power poles (`place_wires(..., ride=True)`). Each maker's hand works while its product's
  signal is under its limit, staged by mall stage (a paste sets the new limit on the standing
  hands, seen in play): seed 1 drill, 2 inserters, 1 long-handed, 40 belts; from m1 4, 8, 2, 60;
  from m4 12, 24, 8, 100; circuits 10 throughout. The sinks have no gate (the splitter's priority
  does it at the seed); a red belt maker's red belts go to its provider chest while the network
  holds fewer than 200, the rest to an infinity chest (the export). No recipe changes.
- **Patches** (B14), each one call naming all its targets: `red-head` turns the first smelter's
  west quads' belts red where more than a yellow belt passes (more than 15/s: 2 quads at 14);
  `red-spine`, `factory-first`, `even-split` (above).
- **Iron track** (10 parts, `out/i0.fkp` to `i9.fkp`), ore per second: 2, 4, 6, 10, 14 (yellow);
  14 on a red spine (i5); 28 (i6, the second column); 36 (i7, widened); then the second line,
  yellow, 36 + 6 and 36 + 10 (45/s of plates). Each stage waits until the one before is built and
  the mall has made what it is built of; i7, the first of more plates than two yellow belts carry,
  also waits for the red head and first stretch (m3).
- **Mall track** (6 parts): m1 assembling-machine-2 at 6/s; m2 assembling-machine-3 at 10/s (the
  split even from here); m3 the head and the trunk's first stretch red once i5 (the spine) is
  built; m4 the larger stock once i7 is built; m5 the rest of the trunk and the gear belts red,
  speed modules and the beacon, once i7 is built.
- Every compile judges complete with no clash, no power finding, no cliff and no off-ore drill
  (`python -m fk compile story/make.py`).

**The last play** (`python story/play.py`, story pass 47, the toolkit frozen at `af4ee9f`): from
the seed to its stop in 11m50s of game time, no stall. i1 pasted at 2m50s (built 3m00s), i2 4m00s,
i3 4m30s, m1 4m50s, i4 5m20s, i5 and m2 5m50s, i6 and m3 7m20s, i7 9m00s, its taking up, m4 and
m5 9m40s, i8 9m50s, i9 10m10s (built 10m30s), stop 11m50s at 44.8/s. An exponential fitted from
i1 to 90% of the top rate doubles every 2.2 game minutes (r² 0.962 on the log). Pass 41: 16m50s,
3.0 min, 0.90; pass 27: 10m50s, 1.92 min, 0.985. `out/ramp.png` and `out/ramp.csv`
(`python story/plot.py`); `out/i0m0.png`, `i4m1.png`, `i5m2.png` (the spine red), `i7m4.png`
(widened), `i9m5.png` (`python story/pictures.py`).

**What is still not right**

- The seed runs at 2.5/s until i1 is built at 3m00s (pass 27: 2m10s): i1 waits on 30 yellow belts
  and a long-handed inserter, at the end of the factory's branch; the makers overshoot their
  limits by what a machine's output and a hand hold (16 inserters made for 4 asked at 2m30s).
- A flat at about 14-15/s from 6.7 to 7.7 minutes: the spine (i5) waits for its 15 red belts. The
  sinks make red belts only from the iron the makers leave, and a sink makes its first red belt
  about a minute after iron reaches it (its gear belts and gear makers fill first; the yellow belt
  maker gets plates last).
- A flat at about 28/s from 9.6 to 10.5 minutes: the widening's red belts and the second line;
  then the rate rises with the trunk's second red half and the modules (m5).
- The trunk's red halves are cut at a splitter named by its cell (`SINK_SPLIT`, `FIRST_SPLIT`): a
  trunk laid otherwise needs them read again.
