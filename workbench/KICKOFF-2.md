# Keystone: plan the whole game, then play it once

## The goal

A whole Factorio run, planned before it is played, from the starting kit to a platform of yours reaching the solar system edge. Then
that plan is played once, from the start, and wins.

The planning is the work. The run at the end is its proof. So judge yourself by the plan as a whole: it is only as good as its weakest
stage. A perfect opening with no idea of the middle is worth little, and so is a perfect ship that nothing can build.

You have the fk toolkit to design with and as many private games as you need to test in. **You are not playing yet.** Ten hours of
planning before the real run is fine, and so is more. An early start earns nothing.

## First, a sketch of the whole game

Before you work on any factory, sketch the entire plan from the kit to the solar system edge. It is a rough sketch: a few minutes' work, with
estimates good to a factor of two. What matters is that it is **connected**: every stage is there, and each one's needs are roughly met by what
the stages before it give, with no hole in between. Work from the end:

1. **The ship that reaches the edge.** Start from the best the game offers by then: a large hull, railguns as a main weapon, and room for
   the ammunition and the power they need. Do not start from the smallest ship that might survive.
2. **The research that ship needs.** Every prerequisite, and the weapon and damage levels it relies on, in packs of each kind and lab
   time. The shortest way to the edge is 86 technologies and 1.13 million lab-seconds; take that as the floor, not as the bill.
3. **The factories that can do it in a reasonable time.** Choose how long the research and the launches should take, and say why. Then
   work out packs a minute, labs, ore, power and launches, planet by planet. Compare a few sizes, and count the time each takes to build.
4. **The stages in between,** down to the kit. For each one: what it gives, what it needs, roughly where it stands, and which better
   machines, modules and beacons are worth having by then. Say which stages everything else hangs on.

Then put it on the ground. Everything stands on the same map, so choose sites for the late factories as well as the early ones, and write
down the bus, its lanes, the spacing and the directions.

Expect the sketch to be wrong in places. Redo it whenever you have learned something, since it costs only minutes, and keep it connected from
start to finish at all times.

**This is the only gate.** Without a connected sketch of the whole plan, do not work on factories. With one, everything is open.

## Then, any factory, at any stage

Design whatever stage of the game you like, in any order: the last ship, a factory for low density structures and circuits, a landing, the opening.
Nothing has to wait for the stages before it. In a private game you have free items, free research and free buildings, so a factory
from hour twenty can be drawn and tested as easily as one from the first ten minutes. The sketch tells you what to feed it and what it should give.

- **Choose from the whole sketch each time.** When you finish something, look at the sketch again and ask what in the entire game is
  least known or matters most. The early base answers within minutes whether something works, and there is always one more thing to improve in it, so
  the work slides there if you do not look up.
- **When something sticks, leave it.** After three failed tries at the same thing, write down what is known, put a stand-in of a stated size in its
  place, and work on something else for a while.
- **When a measurement changes a stage, correct the sketch** and look at its neighbours.

## A card for every stage

Keep them together in one file, short enough to read in one sitting:

| | |
|---|---|
| **State** | sketched, drawn, tested with free items, or joined to the stage before it |
| **Gives** | items and rates, stock, research, reach |
| **Needs, once** | what it takes to build and start it, as counts |
| **Needs, running** | rates, power, fluids |
| **Needs, known** | technologies, and what must already stand |
| **Shown by** | the arithmetic, the bench or the play behind the numbers |
| **Still standing in** | its stand-ins (below) |

One stage's *needs* are its neighbour's goal. Keep the sketch at the top of the file as a table: every stage in order, its
state, and whether the stages before it give what it needs. That table is your measure of progress.

## Stand-ins

On a test bench you may break any rule of fair play. Fill infinity chests, build for free, grant research, load a ship's
hold by hand, jump to any stage. That is how a late factory gets tested before the one that feeds it exists.

Every stand-in is a promise, though, so treat it like one:

- **It has a size.** It gives a stated rate or a stated total, and no more. A chest that never runs short hides the very
  shortage you are looking for.
- **It has a name.** One list says what each stand-in replaces and which layer will take over from it.
- **It goes away** in the end. Until then it is what lets you work on a stage whose neighbours do not exist, so use them freely.

Only designs, plans and measurements leave the bench. No item, save or research made there goes into the real run.

## When the plan is ready

You decide. It is when all of this is true:

1. Every stage is joined to the one before it, and played fairly from what that one really left behind. The list of stand-ins is empty.
2. Every stage's needs are met by what its neighbour was *measured* to give, in the order the technologies allow.
3. The risky moments have each worked several times, with room to spare: clearing nests, each landing, each ship's trip,
   and above all the last one.

Write half a page saying why you believe it is ready, then play it from the start. If it fails, you have learned something about the plan:
fix the plan and play from the start again. Do not nurse a failing run along by hand.

## Learn from the other three

Three other players use this toolkit. Read their work, and leave it as it is.

- **Spine** (`spine/`) has gone furthest into the late game, so it has the most to teach about the end. `notes/design.md` has the
  planets, the landings and the ships; `notes/tips.md` is a long list of hard-won lessons; `friction.md` says where the toolkit
  trips you up. Its far ship, Albatross, has reached the edge on a test bench, and has been
  lost on the way in most later flights. Learn from how it fails; it is too small to copy.
- **Ember** (`ember/`) is the one to study for a fast build-up: what it orders first, what it waits for before each
  district, and how it fights. It is also a warning. Its plan became very long, with robots carrying items to single machines.
- **Tern** is not in the shared copy of the toolkit. If its folder turns up, read it. Its columns and mall are laid out clearly,
  and its stock limits are simple.

Take facts and ideas, and say in your notes where they came from. Then design to your own conventions: pieces from three
different bases will not join up. Check any number that you lean on.

## How to build

- **The design is the product.** Your files are the run; a save is only a shortcut while testing. You must always be able to change
  an early decision and replay.
- **A bus with an open end.** Load it at one end and let it grow at the other, with small factories lined up along it. Leave more room
  than you think you need.
- **Modules with ports, joined by nets.** Then moving something means compiling again, not drawing belts again.
- **Finish a module once it has proved itself.** A rough drawing is right at first. When a design works and the plan will use it, make it a piece to pick up: it
  stands anywhere, its ports say what goes in and out and at what rate, its size is a parameter where that helps, and one list says what
  each module is for.
- **Let the factory decide what repeats.** Stock limits, reactor fuel and oil cracking belong in circuits, not in the plan.
- **Keep the plan short.** Paste a district, wait for something meaningful, paste the next.
- **Mixed belts for small amounts of many things**, with a limit on each item. Bulk goes on belts of its own.
- **Rework is cheap.** If a stage is awkward to add to, fix the stage.

## Fair play, in the real run

It must be a run that a person could have played from the map view.

- Everything is placed as ghosts and built by robots from what the base holds. In a plan, that is the word `ghosts` on every
  paste. Take things out with `decon`, never `remove`.
- Machines make items; belts, inserters, robots, trains and ships move them. Nothing is created or moved by script.
- Research is paid for with packs in labs.
- Reading the game is always free. Changing it is limited to what a button in the game could do.
- Whatever happens over time is done by the factory or by the plan, never by a script that watches and steps in.
- There is no player character. Nests fall to landmines placed by twenty or so robots at once, or to an armed spidertron.
- If the toolkit has no fair way to do something a player at the screen could do, find the closest honest way and write it down.

## The start

`fk sim start --kickoff` makes the map, with cliffs and nests. The kit is a roboport at 8,8 with 40 construction and
50 logistic robots, a spidertron near 14,4 with ten more, six solar panels, three oil wells to the north, and six chests of
supplies at 2,8 to 4,9, including a nuclear reactor in parts with 100 fuel cells. Four small technologies are known. Read the chests
yourself: scarce things like medium poles must last until you can make them.

## Where you work

- You are in a cloud session, in the toolkit's repository, already on the right branch. Use the toolkit as it is. Its `CLAUDE.md` is for
  the people building it, not for you, and `workbench/` is other work that you can ignore.
- Save this brief as `keystone/BRIEF.md` first, and read it again whenever you have lost the thread.
- Everything of yours goes in `keystone/`, on a branch of your own named `claude/keystone-run`. Do not push to `main`. Leave everyone else's folders alone.
- **This machine is temporary.** Commit and push after every finished step. Saves stay behind when the machine goes, so anything
  you need again must be rebuildable from your files. Write down how long that takes.
- Setting up takes about a minute, and these steps have been tried on a clean copy. Run them from the repository, and keep them as a script
  in your folder for the next machine:

  ```
  export FK_FACTORIO=$HOME/factorio-2.1.28/factorio/bin/x64/factorio
  mkdir -p ~/factorio-2.1.28
  curl -sSL https://factorio.com/get-download/2.1.28/headless/linux64 | tar -xJ -C ~/factorio-2.1.28
  python3.12 tools/native_build.py                                     # the fast router
  python3.12 -m fk sim start --kickoff --folder .game/keystone         # the map and the kit, as the save `start`
  ```

- The game folder goes under `.game/`, which git ignores. Use a separate one for each bench. Two or three games at once
  is plenty for a four-core machine.
- `python3.12 -m fk help` is the guide, with pages on designs, make scripts and plans. `fk sim play` plays a plan, `fk sim table` shows
  what happened, and `fk look` shows the ground.
- When the toolkit gets in your way, write the command, what it said and what you expected in `keystone/friction.md`, and carry on.

## Telling Rory how it goes

Every hour or so, and whenever a stage changes state: the table of all stages, what moved, what is stuck, and what comes
next, in a few plain sentences. Add a picture when there is something to see. Say plainly what failed and what has not been tested.
Then carry on without waiting for an answer. If Rory writes, that comes first.
