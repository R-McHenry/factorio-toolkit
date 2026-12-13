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
it in a private game of its own (`C:\fk\.game\story-ground`), reads the ground back with the
toolkit's terrain read and writes `ground.txt`. `build.py` reads that file and decides what it
means: a cliff is one cell in the file, so the script keeps 3 cells round each clear (7x7);
routes (`keep_off`), wire poles and both covers stay off those cells; `ground_check` reports a
drill on no ore and anything standing by a cliff. Every build passes it.

**The design** (`iron.fk`, `cells.fk`, `ents/`). One iron net, written without `any`: the
default (every driver reaches every consumer) holds, because the second line's plates join the
trunk before its first splitter, so both lines reach every maker (the router's `any` fix of
a9ecb32 would allow `any`; the stronger promise is kept because it is true). Free: copper,
power, robots (150 logistic, 100 construction), a beacon, speed modules, assembling machines,
the mall's own fast inserters, express belts, undergrounds, splitters, chests, combinators (a
depot of infinity chests). The mall makes gears, circuits, yellow belts, plain and long-handed
inserters and electric drills; robots build every stage out of them.

- **Two lines.** The first line: a drill field north of its smelter (1 then 2 columns), the
  smelter growing east to 13 quads. The second line (`Line` in `cells.fk`, `line2` in `iron.fk`,
  a Stack of none until stage i6): its own field of one column on the second ore patch and its
  own smelter of 2 then 5 quads, south of the first, its ore on a net of its own. Its plates
  join the iron net by the player's own belts (`build.py`, `MERGE`: seeds, S4): belt a up x=-3
  side-loading the trunk's south belt, belt b up x=-4, under the trunk, side-loading its north
  belt, between the smelter's mouth and the trunk's splitter. Nothing standing is taken up: the
  router is told to leave the iron net alone from then on (S6) and the judge reads it as it
  stands (complete, 45/s asked, 47.5/s carried at the end; each side-loaded lane 14.4/s of 15).
  The router could not do this merge itself (NOTES, story pass 27: given the new drivers it lays
  the trunk again; held, it fails; seeded whole, it refuses).
- **The trunk** (the mall's iron route) is laid once, for 45/s from the first smelter's mouth, as
  if the first line alone made it (`TRUNK`, a design never built), and stands from the seed on;
  the second line is not in it.
- **Circuits** (part 19). A red stock wire runs from the free roboport, which reads the logistic
  network's contents, to every maker's hand and to both sink pairs (`wire stock` in `iron.fk`,
  laid by `lay_wires` with two poles). What starts and stops a maker is a circuit condition now:
  - each maker's hand works while its product's signal is under its limit (4 drills, 6
    inserters, 2 long-handed, 60 belts, 30 circuits, 10 or 20 gears, 200 cables): it was a
    condition on the logistic network, with a chest bar behind it; the bars are gone;
  - the sink pairs stand whole from the seed; a decider (the gate) passes the sink's asks (a
    constant combinator: 20 gears, 4 yellow belts a maker) to its requester chests, which take
    their requests from the wire, while the network holds more than 40 yellow belts and more
    than 10 circuits: before, the sink stood without its chests until the mall's second stage
    pasted them (a paste gated on 6/s), and its hands had logistic conditions;
  - a sink's red belts go to its provider chest while the network holds fewer than 200, to the
    infinity chest while it holds more than 40 yellow belts: logistic conditions before.
  - No recipe changes in the story, before or now: every maker keeps one recipe; the mall track
    replaces machines, not recipes.
- **Patches** (B14). Two, each a list of targets named by cell in the enclosing module with the
  kind expected there, applied on every build (426 targets over the nine builds, none missed):
  `red-head`, after the standing layout and before the route step, turns the first smelter's
  west quads' belts red where more than a yellow belt passes (2 quads at i6, 3 at i7); before
  routing, so the router sees the smelter as it will stand (the build from an empty store takes
  2.5 minutes, from about twelve); `express-ore`, after the route step, makes both ore routes
  express (the router lays the lowest tier that carries the stage's ore and cannot be told
  otherwise). The router's iron route itself is one a player keeps: no patch was needed there;
  what the bus needed was the merge, which a patch cannot add (seeds do).
- **Iron track** (8 parts, `out/i0.fkp` to `i7.fkp`): 2/s of ore and 4 furnaces at the seed,
  then 4, 6, 10, 16, 32/s of ore; then the second line: 32 + 6/s (30 + 5/s of plates), and
  36 + 14/s (32.5 + 12.5 = 45/s of plates). The second line's stage also waits for the mall
  stage whose red trunk its merge side-loads (m2). Each stage waits until the one before is
  built and the mall has made what it is built of, or half the stock beyond the stage before.
- **Mall track** (4 parts): the makers become assembling-machine-2 at 6/s of iron;
  assembling-machine-3 and the red trunk at 10/s; speed modules and the beacon at 25/s.
- **No taking down.** Each part keeps everything the part before laid, or replaces it in place
  by a faster tier or a bigger machine. The covers keep off the trunk's cells and the second
  line's end footprint in every build, and off its whole area before it comes.
- Every build judges complete with no clash, no power finding and no taking down
  (`python -m fk build story/build.py`: 2.5 minutes from an empty `out/store`).

**The last play** (`python story/play.py`, after a build from an empty store): from the seed to
its stop in 10m50s of game time, no stall. Iron per second over the last minute at each paste:
i1 at 2m10s 2.5/s, i2 3m30s 4.5, i3 4m10s 5.6, m1 4m20s 6.1, i4 5m00s 8.2, m2 5m30s 10.2, i5
6m10s 13.8, i6 (the second line) 8m10s 24.8, m3 8m20s 25.0, i7 9m00s 29.2, stop 10m50s 44.8/s.
An exponential fitted from the first growth paste to 90% of the top rate doubles every 1.9 game
minutes (r² 0.985 on the log). `out/ramp.png` and `out/ramp.csv` (`python story/plot.py`) show
it with ore mined, plates made and the iron standing in drills, belts and inserters;
`out/i0m0.png`, `i3m1.png`, `i5m1.png`, `i7m3.png` (`python story/pictures.py`) are pictures of
four builds on their ground, the ore and the cliffs drawn.

**What is still not right**

- The seed runs at 2.5/s for its first 2m10s: the first stage's drills are made of gears at
  the seed's own rate.
- A short flat at 25/s (8.0 to 8.5 minutes): the first line's i5 is built, and the second line
  waits for the mall's red trunk, whose red belts the sink makes only while the factory's stock
  is full (m2 is pasted at 5m30s and built at 8m10s).
- The merge is the player's, so from i6 the router leaves the iron net alone: a later stage
  that changed the mall would have to be merged by hand as well.
