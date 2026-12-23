# Friction (spine)

Where the toolkit got in the way: the command, what it said, what I expected, what I did.

## A checkpoint can stand for a layout it never pasted
`fk sim play spine.plan` after I recompiled `out/copper1a.fkp` *while a play was running*: the running play's next
checkpoint keyed itself on the file as it was then (new), though the game held what the old file had pasted. The
rerun resumed from it, at the end, with the old belts. Expected: the key from the content at the paste. What I do:
stop the play before a recompile of anything it has already pasted, else delete the checkpoints newer than the file.

## `part(... nets=[...])` drops a net that was merged with another
Two nets that meet on one belt are routed as `a|a`, so a selection that names only `b` leaves out the joint belts
without a word (copper1a, five belts missing). Expected: a finding that a selected net's belts went with another's name.

## An `out` port with no rate on a net that also feeds something inside is "nothing stands at the edge"
`net acid: ac1.out1 -> acid.fill, acid_out` came out `partly-connected acid not connected: * -> .acid_out: nothing
stands at the e edge of 202,146`, with free ground all round. A `rate=25/s` on the port made it route at once.
Expected: the finding to say that the port asks for nothing (no rate), or the port to be joined anyway.

## A net can share a belt upstream of a module that wants only one of its two items
robots.fk: circuits go to the electric engines and the frames, electric engines to the frames only, as a lane pair
`c | d`. The router put both on one belt above the electric-engine makers: `leak ee reaches ele/1/l/18, where gc is
owed`. The finding was right and clear; pairing the lanes the other way round (`steel | ee`, `circuit | battery`)
routed at once. Expected: the router to give up the share itself.

## A Literal that breaks its own belt line is "complete"
make_spine.py writes the spine as one Literal. A line's underground exit was overwritten by a splitter of another
lane; the layout still read complete, since a Literal without nets promises nothing. Now make_spine.py refuses it.

## `part()`/`select` of a wire net keeps the wires between the parts it has, and says nothing of the break
`wire counts red: read.count -> 17 gates` is laid as a tree. The mall's first stage (`mall1`, 12 of the 17) lost the
branch that passed through a later part, so half the hands had `circuit_enabled` and no network, which the game reads
as "0 < limit": they never stopped and flooded the loop. Expected: a finding when a selected wire net is no longer
one piece. What I do: the later parts hang on a wire of the other colour.

## An asteroid collector's `chunk-filter` in the game's own form is refused by the import, and the play says nothing
`set c: chunk-filter = [{index: 1, name: oxide-asteroid-chunk}]` is what a blueprint made in the game holds, and what
`fk` writes; but fk writes blueprints at version 2.0.10, where the game reads that field as a plain list of names, and
the whole import fails (`import failed -1`, 0 ghosts). `[oxide-asteroid-chunk]` is read. The finding `paste-failed` is
in the play's record only: the log's line for the paste looks like any other. Expected: the play stops, or says it.

## A paste on a platform with a hole in it stops short, and nothing says why
`paste swallow.fkp @0,0 ghosts on platform-6` (a ship with belts round it) left 38 tile ghosts and the 26 pieces on them
for good, with floor in the hub to spare. Each of those tiles would have closed a ring of floor round empty space: the
hub builds none that does (measured, 2.1; the same 38 every time, and all built within 40 s once the holes had tile
ghosts too). Expected: the paste pastes floor in the holes as well, or a finding names them (`check_ground` was clean).
What I do: the make script prints the holes as rectangles and `lua/floor.lua` puts floor ghosts there.

## A collector that stands while floor is laid round it can jam for good; an underground on a platform needs floor over its span
Two more of the same paste: collectors built among floor that was still going down stayed `no_path` with nothing caught
in 40 min (one taken out and built again in its place worked at once), and pipes-to-ground whose span crossed empty
space did not join (`layers = {empty_space}` in the prototype). `judge` and `check_ground` were clean on both. What I
do: the make script writes `out/NAME_floor.lua` (cells, spans, holes; less the mouths), played before the paste.

- `paste out/labs.fkp @0,0 ghosts` inside a play: "not pasted, 3 chunks under it not generated". The play went on and the refusal
  stands only in the play's jsonl; `when built labs` then waited for good. I expected the play to say it in its log, or stop.
  What works: a radar pasted before what goes on unseen ground (radar.fk).
- The router and `check_ground` let an underground belt or pipe pass under lava; the game does not join them there (nor over empty
  space). trail.py keeps its own rule.
- `fk compare` and `fk look` have no word for the surface, so a paste on a planet or platform cannot be compared.
- `pump_places` finds the shores of lava as well as water, but nothing in the compile says so when an offshore pump stands inland.
- `decon` of a belt followed at once by a paste that puts the same belt back: the robots leave a standing belt there, and
  `when built` waits for good ("9 ordered out still standing: transport-belt at 82,41"). It says so only once the play is stopped;
  `sim status` and the log of the running play show nothing of what a wait is waiting for. I expected the belt to count as
  built (it stands, facing the right way), and the wait's reason to be readable while it waits. What works: ordering out
  only the pieces that really change.
- `when built X` where X's file carries poles that stand but were left out of the paste: the wait hangs on a pole nobody can
  reach. `joins=` in base.py keeps the carried poles to those near.
- The reader of Gleba's ground (`read_terrain`) does not count wetland as ground nothing stands on.

- `filters = [rocket-fuel]` on an inserter compiles and writes; the game then takes nothing of the whole blueprint, and
  `fk paste` says only "0 ghosts built over 885 entities". Expected: the compiler naming the shape a filter has
  (`{index, name, quality, comparator}`), or the paste saying the blueprint did not import.

- A cargo landing pad stands on even cells only: `cargo-landing-pad 19,11` is pasted at (20,12) by the game, one cell off
  in x and y, and the pieces drawn beside it are refused. Neither compile nor paste says so. (Build grid of two, like rails.)
- `sim play`: a paste the game refuses in part (three pumpjacks one cell off their wells) says so only in the play's `.jsonl`, and
  only once the rest is built; the log shows a clean `paste` line and `when built` fires. Expected: the refusal in the log at the
  paste. Also expected of the compiler: a pumpjack that stands on no well is a finding.
- `priority-list='[{"index":1,"name":...}]'` on a turret, the form the game's documentation gives, compiles and is then refused with
  the whole blueprint ("0 ghosts built over N entities"): at the version fk writes (2.0.10) the game wants plain names. Expected: the
  paste to name the field the game refused, or fk to write the current version.
- A free paste (no `ghosts`) on a platform lays floor under every piece's box, the open mouth of an asteroid collector included, and the
  game then refuses the collector ("3 pieces the game refuses a player"). Ghosts do not. Expected: no floor in cells that must be empty.
- A belt that runs into the side of a splitter compiles clean and blocks its lane for good (128,103). Expected: a finding, as for a net
  with no way out.
- `compare out/X.fkp @0,0 | head` ends in an OSError traceback on Windows when head closes the pipe.
- `game --file X.lua` inside a play: a Lua error stands only in the `.jsonl`; the log's line looks like any other.
- A word with `=` in it always becomes a key: `route.lua "nauvis:ice>60"` works, `ice>=60` does not. The comment of `game` does not say so.
- `spider.lua trash unrequested=yes` stays on after the launch; on the next planet the robots carry the landed goods to trash. Expected:
  the comment to say it is a state, or `board` to warn of it.
- `fk look` takes no surface, so a planet can only be read by Lua. Expected: `look ... on vulcanus`, as `paste` and `decon` have it.
- `fk request` has no way to say where from (`import_from`), so a platform hub's requests need a script.
- `sim play` keeps no checkpoint a shorter plan can resume at: with the `end` line set earlier than the game's clock it stops with "the end
  line's tick is past" before it looks for one.
- `game: every piece ... short: foundation 22` on Vulcanus: a paste over lava says how many tiles are short, not where.
- In a plan's `game --file X.lua WORD` line quotes are part of the word; on the command line the shell drops them. The same line works by hand
  and fails in the plan (and the Lua error stands only in the `.jsonl`). Expected: one reading of words, and the error in the log.

- `read_terrain(...).cliffs` gives a cliff's cells one short to the south and east: a cliff whose box is 131.3,71.6..142.3,75.1 comes back as x 130..141,
  y 70..74, and a belt compiled along y 75 is pasted, marks the cliff and waits for ever for explosives. Nothing says so: the paste line is clean and
  `alerts` calls the ghosts "no robots". Expected: every cell the box touches, and the paste to name a cliff it cannot clear.

- A `.lua` beside a plan is found before the library's, and nothing says so: a reading script of mine called `spider.lua` in the plan's folder
  took every `game --file spider.lua go ...` line, which then counted as done, and the play ran on for two game hours with the spider standing at
  the start. Expected: a word that a file of the library's name is being used from elsewhere (the record does not name the file that ran).

- `when arrived kit-spider` right after `game --file spider.lua go ...` is sometimes true at once, sometimes after the walk: at once when another line was
  already watching that spider, because the look it reads is from before the order. One bench run won a fight on the first and lost it on the
  second. Expected: a condition after an action reads a look taken after it. `at +5s` between the two settles it.

- `fk sim play` slows down with the base: at 10,000 pieces the run went at 0.9 of real time while an empty bench goes at 30. Every look (10 s of the
  game) reads, two or three times over, all that stands in the box round every paste not yet built, 3 to 7 s a read. One mine round whose ghosts are
  never all built (a nest stood in the way, the spider walked off) keeps the box as wide as the map for good. `lab/run.py` asks the game only for the
  pieces that are waited for: 0.3 s, the same answers (checked against the whole read over 30 looks). Expected: a look that costs what is pending, and
  a look interval that a play can name (`play(look=)` has one, the command does not).
- `game --file X.lua` without a word after it runs with `ARGS` nil, so a script's `ARGS.words[1] or "default"` fails; a word that means nothing cures it.
- A spidertron cannot ride armed: `board` refuses while its launchers hold anything. (True to its item, only not said in `help`.)
- A checkpoint's key takes a pasted file's text as it is when the checkpoint is saved, not as it was when it was pasted. Change a `.fkp` while the play still
  runs, stop, play again: it resumes after the old paste as if it had been the new one (`iron2_lines.fkp`, an hour of game before it showed). Expected: the text it pasted.
- A roboport or pole that no standing port reaches with power is not told by `--check` nor by the paste ("631 ghosts out of reach" in `alerts` is the first word of
  it): the pole that was to feed the second far port stood six cells beyond the first one's robots. `lab/reach.py` works it out from the plan.
- A silo loads what a ship asks only when a whole rocket load of the item is in stock (one foundry of five never comes, and the ship waits for ever); the request slot's custom minimum payload (minimum_delivery_count) sends what there is. fk's platform words and docs say nothing of it.
- Two layouts compiled one round the other can cut each other's underground pipes: a pipe that goes down in the column under which a standing pair runs takes its partner, and both lines are dead. Neither compile, judge nor paste says so (Fulgora's boilers had no water for six hours). `lab/cut.py` looks for it in all the plan pastes.
- One net's search stops at 60,000 cells and says so as "cannot reach ['g0']; it is shut out of the area of ...", which sent me looking for a wall for two hours: a
  field 440 cells away simply needs `Options(work=3_000_000)`. SPEC U5 has it reported as *limited by setting*. Expected: that, with the setting's name.
- The router measures every dive at the plain belt's reach, whatever tier the net is given (`problem.py`, `ug="yellow"`): with `tier="fast-transport-belt"`
  four rows are crossed and five are not, though the fast pair spans six. Expected: the reach of the tier.
- An output port on the bare half of a splitter is "nowhere to start from": a tap needs a row of belt behind it before the router can take it on.
- A module's box is shut to nets written outside it unless `cross` names it: right, but a staircase of splitters among lanes needs `cross=("*",)` for every net.
- The whole bus as one design takes the router over seven minutes, a section of 24 rows ten seconds. Expected: a word on it in `help compile`.
- A loop that is counted by a tile has no end, and N9 asks every sushi net for one: the finding stands on every ring. (N11 has loops only by way of a buffer.)
- The judge's `unchecked` found a reader's tile that faced against its belt, which had been in the design for a week. More of that.
- A roboport's own `request` for construction robots brings none; a hand beside it does.
- `made`, `have`, `used`, `stands`, `ghosts`, `finished` and the alerts see Nauvis only, and nothing says so when a plan asks them of another planet.
- A resume with 780 checkpoints in the folder took three minutes before the first line ran. Expected: the newest valid one found by its name, or old ones pruned.
- A sushi loop's net with one more driver on it (the belt that takes rubbish off the loop, a hand between) never came back from the router; as one placed module with
  a consuming port it takes seconds. Expected: a finding after some time, with the pair it is working on.
- A collector or a turret as `ents/single.ent` in a module with an `@cells` port joins a net by a hand of another module: the best news of the week. It is not in the help.
- "cannot reach ['g0']" for a consumer that stands *upstream* of the only driver of its item, on a belt that is already placed. Expected: "ice.feed lies upstream of c1".
- A port called `field` or `rounds` at a placed loop's tile works as its driver; that a loop may be driven at any tile is not in the help either.
- `fk alerts` lists ghosts out of reach, not trees: a belt's ghost stood on under a tree that was ordered out but stood a quarter cell outside the port's square. Expected:
  the tree under `out-of-reach`, or the ghost with what blocks it.
- `write_layout`, `complete` and `fk paste` take a copper wire longer than its poles allow (big to small, 7.9 of 7.5) without a word, and the game drops it. Expected: a finding at
  the compile, or a line in the paste's table.
- `when built NAME` that waits for long says nothing on the play's log or in `sim status`; what holds it (one ghost, its cell) is known to the play. Expected: a line after ten minutes.
- A paste over a chunk that is not generated yet is refused whole, for a corner of its box that nothing of it stands on, and then `built NAME` is true at once: the plan went on, cut the near
  copper's belts for a join to a line that was not there, and starved for an hour. Expected: a refused paste is not built (or stops the play), and the chunks asked for are those under its pieces.
- A checkpoint's key holds the condition of every top-level `on` line from tick 0, and its action from the first time it fired: a word added to one condition at the end of the plan threw a five-hour
  replay back to the start, a technology added to a list that had fired at 4h38 threw it back to there. Expected: a trigger counts from its first firing, or `sim play` says which line cost the checkpoint.
- Old checkpoints are never thrown away, and each start reads them all: 398 files, 2.2 GB, three minutes before the first look.

## A buffer made of belts is not cut like one made of a chest
`lab/loop/loop.fk`: a sushi ring as a `module Loop buffer`, with `put` and `take` over its box and `count` as its wire port, so that producers and consumers
join it as they join a chest. `python lab/loop/try.py NAME` compiles the three examples here.
- `split_chest`: a chest, one net on and a net off for each of two consumers, the router's hands. Complete.
- `split_ring`: the same with the ring for the chest. `leak o1 o1 reaches the right lane of ~o2/b0`: the first net off is followed along the ring's own
  belts to where the second leaves it. Expected: M32 and M34, the flow cut at a buffer's port whatever stands on it; the ring's belts judged as the buffer's inside.
- One net off that names every consumer compiles, with `sushi-end` for each hand that takes off the ring for a maker (three findings; a chest in a like use gives
  one). I take these to have the same cause; not traced in the code. What I do: any number of nets on, one net off.

## A net for each taker fails where the hands are placed in the design
`python lab/loop/try.py split_hands`: `split_chest` with its hands in a Literal. `leak o1 o1 is dropped into pipe/m/m, which is a connection of o2 only`, and the other
way round: each net takes both hands at the chest for its own. An assembler's product to two chests does the same. Expected: a hand that drops into a port of only one of the
nets is that net's, or a finding that says the hands are the matter. What I do: one net naming both takers.

## A cells port over a hole counts the hole
A cells port is a filled rectangle (M17), so the port of a ring covers its middle too. A machine in there counts as touching the ring: with its hand onto the ring left out the
compile is still complete. Expected: a port that may list its cells, or one that counts only cells where the module has something. What I do: makers outside the ring, or a look at the hands inside.

## A module's belt that runs on into another net's belt goes unsaid
`mall2.fk` at f644d65: `OntoFour` (four hands along a line that ends at the last hand), placed so that the line's end faces the ring of the loop two cells on. The compile is `complete`; in the game
the copper side-loads onto the ring past every limit. The net `cu` ends at `cu.feed` for the judge, and `loop` is another net, `limited`. Expected: `leak cu reaches ...`, as for a routed belt.
What I do: the same line running the other way (`OntoFourE`), its end facing nothing.

## A wire whose far pole is not there is dropped without a word
A paste joins its poles to `+stands` poles. If one of those is not standing, nor a ghost, the wire is left out, and nothing says so when the other file brings the pole an hour later: `out/packs.fkp` before
`out/mall2.fkp`, three poles dark. Expected: the paste's line names the wires it could not make, and `compare` counts them as lacking. What I do: `lab/hang.py`, from the plan's branches.

## A net written twice is the last one
`silo.fk` had `net rf: ... -> silo.feed rate=0.2/s` and, two lines below, `net rf: ... -> kept.feed rate=0.1/s`. The compile is `complete` and the first is gone: a silo without a hand for its rocket fuel.
Expected: a finding, or the two read as one net. What I do: `district` counts the names.

## `--dropped` takes the neighbours too
`python -m fk remove --dropped copper2.fkp` (the old design's file, on a bench) took 3,682 pieces, the design's own 1,700 among them, with the steelworks, the far iron and the far coal: "a paste standing where the
layout stands" is any paste with one row on one of the layout's cells, and districts that hang on each other's poles share those. Expected: the rows of pastes of that name, or a line that says which other pastes it
is about to take from. What I do: always `--of NAME`.

## A free paste over a standing ship floors the space before its collectors
`paste out/swallow.fkp @0,0 on platform-2` (a bench, no `ghosts`) over the ship as it flew: "foundation under 9 cells pasted", the open cells an asteroid collector needs at its front. The three collectors said
"no path" from then on, the ship ran out of carbon a leg later and hung over Vulcanus; pasted again, they were refused. What worked: the nine tiles back to empty space by hand, collectors last. The same with `ghosts` ("foundation under 12 cells as ghosts, for the hub to build") over the standing lantern: "no path" at once, before a tile was laid. On a new platform, with the
floor laid first by its own script, it has not happened.

## A collector with no direction written stops the ground check
`asteroid-collector 0,0` in an entity file, no letter behind it: the compile is fine, and `check_ground` ends in `TypeError: int() argument must be ... not 'NoneType'` (`facts/platform.py`, `edge_rule`), for the one ship
of three and not the others. Expected: no direction is north, as for every other entity. What I do: write `N` (`ents/north.ent`).

## A recipe that takes what it makes is one thing to the judge
`coal-liquefaction` takes 25 heavy oil and gives 90. A module over the refinery with `port heavy: in @m.fluid1` and `port out1: out @m.fluid3`: the router ties each refinery's outlet to its own inlet and calls the net done but for "not connected:
r1.out1 -> r2.heavy", and with the two sides in nets of their own (`synth.fk`, through a tank) it lays the right pipes and the judge says `leak heavy r1/m/m joins ~starts/p7`, `short r1.out1 ... can carry 0/s`. In the game all four run.
Expected: the box a port names, not the fluid's name, tells an inlet from an outlet. What I do: two nets, and a look on the bench (`lab/makers.lua coal-liquefaction`).

## Floor has no form in a layout, so it is laid by hand and can be laid twice
Aquilo wants ice platform on the sea and concrete under whatever melts ice, Gleba wants landfill; a `.fk` has no tiles, so make scripts
write `out/*_floor.lua` that puts tile ghosts. Run twice before the robots came, it left two equal tile ghosts on a cell, and robots then
build neither: a hundred of them sat idle for an hour and a half over 700 ghosts with the concrete in store, and `alerts` had no kind for it
("ghosts whose item is held, within reach, with robots idle"). Expected: a layout may say what floor it stands on, `paste` puts it with the
rest, and a finding names ghosts that nobody comes for although nothing is missing.
What I do: the script skips a cell that has its ghost.

## A paste is refused for a corner of its box that nothing in it touches
`paste out/lasers.fkp`: "not pasted, 9 chunks under it not generated", nine chunks in the south-east corner of the box round 238 pieces; no
piece stood within three hundred tiles of them. Expected: only the chunks under pieces count.
What I do: the ring is two files, and the first one's box ends short of that corner.
