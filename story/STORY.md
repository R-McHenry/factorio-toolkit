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

**The design** (`iron.fk`, `cells.fk`, `ents/`). One iron net: the smelter's two plate belts
drive every maker of the mall, joined by a balancer at the smelter's mouth (the net is written
without `any`: the router reckons an `any` net as separate belts, each loaded from one side, and
asks a driver per belt). Free: copper, power, robots (150 logistic, 100 construction), a beacon,
speed modules, assembling machines, the mall's own fast inserters, express belts, undergrounds,
splitters, chests (a depot of infinity chests). The mall makes gears, circuits, yellow belts,
plain and long-handed inserters and electric drills; robots build every stage out of them. The
field's collector and the ore route are express belts from the seed on, so they never change
tier.

- The mall stands whole from the seed: two rows of makers along a corridor, the makers of the
  factory's things first on the iron (drill, circuits, inserters, belts), then seven gear makers
  (the long-handed inserter maker ahead of the gear makers on its belt), then two sink pairs at
  the west end. All seven gear makers work from the seed: gears are what the seed is short of,
  and a maker left idle on the route only lets half the seed's iron fill a belt to nothing. Each
  maker's hand stops once the logistic network holds `limit` of its product (4 drills, 6
  inserters, 2 long-handed, 60 belts, 30 circuits, 10 or 20 gears): small stocks, so the first
  gears go into drills.
- The sink: four red belt makers fed by robots with gears and yellow belts (a red belt is 11.5
  plates). Their red belts go to provider chests while the network holds fewer than 200 (the
  factory's own red belts come from here) and the rest into infinity chests. A sink maker works
  only while the network holds more than 10 circuits and more than 40 yellow belts. Until the
  second mall stage the sink stands idle without its chests.
- **Iron track** (8 parts, `out/i0.fkp` to `i7.fkp`): 2/s of ore and 4 furnaces at the seed,
  then 4, 6, 10, 16, 32, 32, 48/s of ore; 45/s of plates from 18 quads at the end. The smelter's
  belts are yellow except where more than a yellow belt passes: a quad's belts carry 1.25/s for
  each quad east of it, so from 12 quads on the west quads turn red (`build.py`, `red_head`):
  2 quads (48 belts) at i6, 7 quads (168 belts) at i7, never the whole smelter at once. Each
  stage waits until the one before is built and the mall has made what it is built of (`have`:
  made and not used in a recipe), or half the stock beyond the stage before.
- **Mall track** (4 parts, `out/m0.fkp` to `m3.fkp`): the sink opens and the makers become
  assembling-machine-2 at 6/s of iron; assembling-machine-3 and red route belts at 15/s; speed
  modules and the beacon at 25/s. The flow is held by the smelter, not the mall.
- **No taking down.** The last stage is built first and its iron route through the mall stands
  in every build, and the covers keep off whatever a later stage stands on, so each part keeps
  everything the part before laid (or replaces it in place by a faster tier or a bigger
  machine). The covers take the poles and roboports of the build before as standing buildings
  (each where its cells are still free, with its wires) and add what more is needed. `build.py`
  would add a `decon --dropped` line for a stage that drops something; none does.
- The plan (`plan.txt`, written by `build.py`): the two seed parts built at once, then two async
  sequences of ghost pastes; it stops at 44.55/s (45/s less the toolkit's 1%) with both tracks
  built. The iron leaves the smelter on two red belts (the route takes yellow or red belts,
  never a faster tier; red from m2 on).
- Every build judges complete with no clash, no power finding and no taking down
  (`python -m fk build story/build.py`; from an empty `out/store` about twelve minutes now, most
  of it routing the last two builds).

**The last play** (`python story/play.py`, after a build from an empty store): from the seed to
its stop in 11m50s of game time, no stall. Iron per second over the last minute at each paste:
i1 at 2m10s 2.5/s, i2 3m30s 4.7, i3 4m00s 5.4, m1 4m20s 6.3, i4 5m30s 9.7, i5 7m10s 14.0, m2
7m30s 15.8, i6 9m10s 24.6, m3 9m20s 25.1, i7 9m30s 25.5, stop 11m50s 44.8/s. The rate starts
rising at 2m20s and rises without a flat from there to the end; i6 is built 20 seconds after it
is pasted. An exponential fitted from the first growth paste to 90% of the top rate doubles
every 2.4 game minutes (r² 0.98 on the log). `out/ramp.png` and `out/ramp.csv` (`python
story/plot.py`) show it with ore mined, plates made and the iron standing in drills, belts and
inserters; `out/i0m0.png`, `i3m1.png`, `i5m1.png`, `i7m3.png` are pictures of four builds.

**What is still not right**

- The seed runs at 2.5/s for its first 2m20s: the first stage's drills are made of gears at
  the seed's own rate, and that is the shortest the seed allows without a smaller first stage.
- The mall track's flow gates no longer decide much: the mall upgrades within five minutes of
  the sink opening.
- The game behaves less evenly than the judge's flow: a maker after a gear maker on a belt gets
  no iron until the gears reach their limit, so the makers' order along the corridor is chosen
  against the route the router lays today; a different route can bring that back.
