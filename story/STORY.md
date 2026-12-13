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

- Free: copper, power, robots, a beacon, speed modules, and every entity the mall does not
  make (a depot of infinity chests feeding provider chests). Stone is no longer used.
- The mall makes gears, yellow and red belts, inserters (plain, long-handed, fast) and electric
  drills. Its makers' chests are capped so iron passes down the belt.
- `build.py` holds two tracks. The iron track grows the field and the smelter in eight parts
  (`out/i0.fkp` to `i7.fkp`); each waits until the mall has made the belts, inserters and
  drills it is built of. The mall track has four parts (`out/m0.fkp` to `m3.fkp`): the red belt
  maker once 300 yellow belts are made, then upgrades of the makers, the beacon and modules as
  the iron made per second rises. `plan.txt` is written by `build.py` from those tracks.
- The first two pastes are built at once; everything after is laid as ghosts that robots build.
- Played in the game so far: both tracks started on their own (the red belt maker at 27 game
  minutes, the second iron part at 36). It has not yet run to its stop. The last thing seen
  wrong: the long-handed and fast inserter makers took every plain inserter, leaving none for
  robots to place; their chests and requests are capped now, not yet replayed.
- An earlier, simpler version (four stages pasted whole, built at once) ran to its stop at
  6m30s of game time; 45/s was met only on the rise after the last paste, and the steady state
  was 41.1/s, because the mall is the only consumer of iron and its chests fill.
- The last build of the last mall part judges short: three mall ports ask more than the one
  inserter the router lays for each can carry.
