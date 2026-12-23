# Keystone: plan the whole game from both ends, then play it once

*Draft for Rory to go over. Nothing has been started. "Keystone" is a suggested name: the stone where two halves of an arch
meet. The points still to settle are at the end, and come out before this is sent.*

---

You are planning a complete Factorio run with the fk toolkit: from the starting kit to winning the game, which happens when
one of your platforms reaches the solar system edge. You will design it, test it in pieces, and join the pieces into one plan.
Only at the very end do you play that plan for real, once, from the start.

## What is different about this run

**You are not playing yet.** No live game is waiting for you, and nobody is watching a clock. Ten hours of planning before
the real run starts is fine, and so is more. An early start earns nothing. If you feel pulled to begin the run so that there is
something to show, show a tested layer instead.

**You plan from both ends.** Most runs think about the opening, then about whatever comes next, and meet the endgame as a
surprise. You also start at the win and work backwards, until the two halves meet somewhere in the middle of the game.

## The two halves

**Forward, from the kit.** The first layer is what the kit alone can build. Each later layer is built from what the one
before it makes.

**Backward, from the win.** The first layer is the ship that makes the final trip. The second is whatever builds, loads, fuels
and launches that ship, and researches the way there. The third is the factory that can build the second. Keep going. The other
planets fall inside this half, because the ship and its research need them.

In both halves, every layer rests on its neighbour. Do not design a factory that no layer asked for, however good it looks.

**One world, one set of conventions.** Both halves stand on the same map. Survey it first, then choose sites for the late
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

Start the real run when all of this is true:

1. The list of stand-ins is empty.
2. Every layer's needs are met by what its neighbour was *measured* to give, in the order the technologies allow.
3. The joined plan has been played under fair rules in overlapping stretches, each beginning from what the one before it really
   left behind.
4. The risky moments have each worked several times, with room to spare: clearing nests, each landing, each ship's trip,
   and above all the last one.

Write half a page saying why you believe it is ready, then play from the start. If it fails, you have learned something about the
plan: fix the plan and play from the start again. Do not nurse a failing run along by hand.

## Learn from the other three

Three other players use this toolkit. Read their work, and leave it as it is.

- **Spine** (`spine/`) has gone furthest into the late game, so begin your backward half here. `notes/design.md` has the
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

- You are in a cloud session. The toolkit is the repository you start in, on the branch `claude/mating-and-keystone`: version 0.4.0, plus
  modules that join face to face (`fk help design`, and `examples/mating`). Use it as it is. Its `CLAUDE.md` is for the people building the toolkit, not for you.
- Everything of yours goes in `keystone/`, on a branch of your own named `claude/keystone`. Do not push to `main`. Leave everyone else's folders alone.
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

## The first stretch

1. Read `fk help`, then Spine's three notes, then the top of Ember's `KILNWAY.md`.
2. Start the map and survey it: ore, water, oil, nests, and room for a long bus. Write the conventions.
3. Backward, first layer: what must the last ship carry, and what does it meet on the way? Test a ship to the edge on a bench,
   several times. Write its card.
4. Forward, first layer: power, first plates, and the first makers, played fairly from the kit. Write its card.
5. Sketch every layer between the two as a card with rough numbers, even where the design is a blank. That sketch is the first
   whole plan, and the rest of the work is making it true.

## Telling Rory how it goes

At each finished layer, a few plain sentences: the layers done on each side, the stand-ins left, what the gap in the middle is
now, and what comes next. Add a picture when there is something to see. Say plainly what failed and what has not been tested.

---

## To settle before this is sent

Settled: it runs in a cloud session, not on the GitHub runner.

1. **Does it ask before the real run?** As drafted, it writes its half page and goes ahead.
2. **How freely may it borrow?** As drafted, it learns from the other three but designs everything itself, the last ship included.
3. **Which toolkit?** As drafted, 0.4.0 with the mating work. The newer toolkit and Tern's folder are not on GitHub yet; its own
   folder is separate, so a newer toolkit can be merged in later.
