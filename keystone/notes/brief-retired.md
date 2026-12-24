<!-- Retired on 24 December 2026. The goal is in ../GOAL.md, facts and fair play in ../REFERENCE.md. Kept for what it records about how the work changed. -->

# Keystone: plan the whole game from both ends, then play it once

## The goal

A whole Factorio run, planned from both ends before it is played. One half of the plan grows forward from the starting kit. The other grows
backward from the win, which is a platform of yours reaching the solar system edge. They meet in the middle of the game and become
one plan, in which every factory rests on the one before it. Then that plan is played once, from the start, and wins.

The planning is the work. The run at the end is its proof. So the thing to judge yourself by is the plan: how much of the game it covers,
how much of it has been tested, and how small the gap in the middle has become. No single factory, ship or opening is the goal.

You have the fk toolkit to design with and as many private games as you need to test in. **You are not playing yet.** No live game is
waiting for you, and nobody is watching a clock. Ten hours of planning before the real run is fine, and so is more. An early start
earns nothing.

## The two halves

**Forward, from the kit.** The first layer is what the kit alone can build. Each later layer is built from what the one
before it makes.

**Backward, from the win.** The first layer is the ship that makes the final trip. The second is whatever builds, loads, fuels
and launches that ship, and researches the way there. The third is the factory that can build the second. Keep going. The other
planets fall inside this half, because the ship and its research need them.

In both halves, every layer rests on its neighbour. Do not design a factory that no layer asked for, however good it looks.

**One world, one set of conventions.** Both halves stand on the same map. Know the ground, choose sites for the late
factories as well as the early ones, and write down the bus, its lanes, the spacing and the directions before either half
grows. Two halves that fit on paper but not on the ground have not met.

**Move between the halves.** Work on whichever one will teach you more. When a layer changes what it needs, its neighbour
changes too, so go and look at it straight away.

## A card for every layer

Keep them together in one file, short enough to read in one sitting:

| | |
|---|---|
| **Gives** | items and rates, stock, research, reach |
| **Needs, once** | what it takes to build and start it, as counts |
| **Needs, running** | rates, power, fluids |
| **Needs, known** | technologies, and what must already stand |
| **Shown by** | the play that tested it, and what was measured |
| **Still standing in** | its stand-ins (below) |

One layer's *needs* are its neighbour's goal. The gap in the middle is the difference between the last forward layer's *gives*
and the last backward layer's *needs*. Work it out often: it says what to design next.

## Stand-ins

On a test bench you may break any rule of fair play. Fill infinity chests, build for free, grant research, load a ship's
hold by hand, jump to any stage. That is how a late factory gets tested before the one that feeds it exists.

Every stand-in is a promise, though, so treat it like one:

- **It has a size.** It gives a stated rate or a stated total, and no more. A chest that never runs short hides the very
  shortage you are looking for.
- **It has a name.** One list says what each stand-in replaces and which layer will take over from it.
- **It goes away.** The number left on that list is the truest measure of progress you have.

Only designs, plans and measurements leave the bench. No item, save or research made there goes into the real run.

## When the two halves have met

You decide when the plan is ready. It is when all of this is true:

1. The list of stand-ins is empty.
2. Every layer's needs are met by what its neighbour was *measured* to give, in the order the technologies allow.
3. The joined plan has been played under fair rules in overlapping stretches, each beginning from what the one before it really
   left behind.
4. The risky moments have each worked several times, with room to spare: clearing nests, each landing, each ship's trip,
   and above all the last one.

Write half a page saying why you believe it is ready, then play it from the start. If it fails, you have learned something about the plan:
fix the plan and play from the start again. Do not nurse a failing run along by hand.

## Learn from the other three

Three other players use this toolkit. Read their work, and leave it as it is.

- **Spine** (`spine/`) has gone furthest into the late game, so it has the most to teach your backward half. `notes/design.md` has the
  planets, the landings and the ships; `notes/tips.md` is a long list of hard-won lessons; `friction.md` says where the toolkit
  trips you up. Its far ship, Albatross, has reached the edge on a test bench with its hold filled for it.
- **Ember** (`ember/`) is the one to study for a fast build-up: what it orders first, what it waits for before each
  district, and how it fights. It is also a warning. Its plan became very long, with robots carrying items to single machines.
- **Tern** is not in the shared copy of the toolkit. If its folder turns up, read it. Its columns and mall are laid out clearly,
  and its stock limits are simple.

Take facts and ideas, and say in your notes where they came from. Then design to your own conventions: pieces from three
different bases will not join up. Check any number that you lean on.

## How to build

- **The design is the product.** Your files are the run; a save is only a shortcut while testing. You must always be able to change
  an early decision and replay.
- **A bus with an open end.** Load it at one end and let it grow at the other, with small factories lined up along it. More of a
  material goes in at the head and reaches everyone. Leave more room than you think you need.
- **Modules with ports, joined by nets.** Then moving something means compiling again, not drawing belts again.
- **Every factory module is a finished piece** (added during the run, relayed by the session that started this one; reworded here). The end of
  the plan should be putting known pieces together, not designing again. So a module:
  - can be placed anywhere, by someone who has not read its inside, and leans on nothing about the bench where it was drawn;
  - says with the design what enters and leaves, on which side and at what rate;
  - takes size, rate or recipe as parameters where that helps, in place of near copies;
  - has a bench test of its own, with the measurements, at every size the plan uses;
  - has its line in the one list of modules, `keystone/MODULES.md`, saying what it is for.

  One that works in a single spot, or needs mending by hand around it, is not finished.
- **Let the factory decide what repeats.** Stock limits, reactor fuel and oil cracking belong in circuits, not in the plan.
- **Keep the plan short.** Paste a district, wait for something meaningful, paste the next. Many small orders looking after one
  machine mean a belt or a circuit is missing.
- **Mixed belts for small amounts of many things**, with a limit on each item. Bulk goes on belts of its own.
- **Rework is cheap.** If a layer is awkward to add to, fix the layer. If the base would be hard to draw neatly, it needs tidying.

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

What the far end costs, worked out from the game's own data: 86 technologies lie on the way to the edge, using eleven kinds of
science pack, from about 3,300 military to about 21,800 red. That is 1.13 million lab-seconds before any speed bonus, or
almost 16 hours for twenty plain labs. Check it, then let it size your science.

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

At each finished layer, a few plain sentences: the layers done on each side, the stand-ins left, what the gap in the middle is
now, and what comes next. Add a picture when there is something to see. Say plainly what failed and what has not been tested.
Then carry on without waiting for an answer. If Rory writes, that comes first.

## Change of direction, 24 December (relayed by the session that started this one; reworded here)

The forward half got nearly all the work and the ship was still undrawn. So: finish and record F6 (blue science and the maker of roboports), then leave the
forward half there for now. The next stretch is the backward half and the middle.

1. **A far bigger ship.** Not Albatross with more launchers. Start from the best the game offers by then: railguns as a main weapon, and a hull with the room for them,
   their ammunition and their power. The ship decides which research, planets and factories are needed, also beyond the 86. `notes/ship.md` is written again,
   without keeping the research as small as possible. It is drawn and flown on a bench with named stand-ins.
2. **The whole middle in outline** before more of either end is drawn: the stages from blue science to that ship, their order, what each gives and needs, rough rates and
   places, as cards of estimates marked as such. The point is the shape of the game and the size of the gap.
3. **One or two mid-game factories as examples**, such as one for low density structures and circuits at the size the ship and its launches ask for: to the module
   standard, benched with stand-ins.

Where a measurement speaks against a point, write down what and why, and go on with what seems right. Reference: `workbench/ways/` on the branch `claude/mating-and-keystone`.

### Additions the same night (relayed again; reworded here)

- **F6 is left as it is**, passing or not: its card says what was measured and what is missing, the rest is a stand-in with a size. Work on the forward half resumes
  only when the ship, the research or the middle needs an answer from it.
- **The end game is the ship and all the research before it, and a factory big enough for both in a reasonable time.** So: the full research bill of the ship really chosen
  (prerequisites and every weapon level it leans on), in packs of each kind and lab time; the late factory sized from it, planet by planet, in packs a minute, labs, ore, power
  and launches, with several sizes compared, the time to build each counted in, and one chosen with a reason; and those rates set the sizes of the middle's factories.
- The time the research should take is mine to choose, and to write down with the reason.
