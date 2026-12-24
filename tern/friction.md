# Friction (tern)

Where the toolkit got in the way: the command, what it said, what I expected, what I did instead.

1. **`write_layout` rewires every pole in a file into one grid.** I wanted two separate grids for the
   first three minutes (the roboport takes everything it is given and starves the makers).
   `write_layout(layout, path)` recomputes copper and joined them. Expected: the wires I computed, or a
   finding. Now I write the file with `text.dumps` (`write_exact` in `C:\fk\tern\tern.py`).
2. **A pasted pole joins any standing or ghost pole its blueprint leaves out.** Nothing says so when a
   part is compiled on what stands. Expected: `place_poles` or the paste page to mention it. Every file
   of mine now carries all standing poles with their exact wires.
3. **Pasting never drops a wire.** A file with fewer wires leaves the old ones. Known after a play;
   `cut` in the plan does it.
4. **`set` cannot reach an entity of a nested module's Literal** (`set h.hand: ...` is refused; only
   `set hand:` in the module that owns the Literal). Expected a path as in nets.
5. **Item orders in a layout are undocumented.** An entity's `items` attribute in an `.fkp` becomes the
   game's own item requests when pasted, also over machines that stand. That makes a one-line refuel.
   Found by reading the writer; `fk help plan` only names `carry`.
6. **`decon AREA` ignores trees and rocks**, though the deconstruction planner takes them. I use
   `game --file clear.lua` (order_deconstruction on trees, the planner's own button).
7. **`fk sim play` has no option for how often it looks at the game.** At the default a trigger fires up
   to several seconds late; `fk.api.play` takes `look=`, so I play through `play.py`.
8. **Killing a play (Ctrl-C or a timeout) can take the planner down with it.** `ConnectionResetError`,
   then "the planner is not running (start it)". Saves survive. Expected the planner to outlive a client.
9. **A Literal-only module compiles with "verdict complete 0 findings" whatever it does.** A belt road
   written by hand has no nets, so a wrong lane or a gap is only seen in a play.
10. **The router's `Stack` needs mating ports on cells that only share belts.** Declaring
    `port w: in all` on a Literal's belt cell works, but it took a compile to learn which way
    `along=` grows once the cell is turned: it follows the port's written side, not the map's.

## 11. A splitter's origin moves with its direction, and nothing said the belts missed
- **Command:** `splitter -9,62 W` in a `.ent`, compiled, 0 findings; later `fk inspect` over the spot.
- **What it said:** compile was clean. Inspect prints `-9,62 splitter W working`, the origin cell only.
- **What happened:** facing E or N the origin is the higher cell, facing W or S the lower one, so this one
  covered y 62 and 63 rather than 61 and 62. The coal branch beside it (y 61) was never fed and a whole
  furnace column stood without fuel. A Lua reading of `belt_neighbours` showed it.
- **Expected:** a warning for a belt that starts from nothing, or inspect printing both cells of a splitter.

## 12. `decon @X,Y NAME` ends the play in a traceback
- **Command:** `decon @-2,34 fast-inserter` in a `.plan`.
- **What it said:** a Python ValueError, at the game minute the line was reached, and the play was gone.
- **Expected:** the plan refused before the play starts, naming the form it wants (`decon X0,Y0,X1,Y1`).

13. **A pasted recipe that is not researched yet passes without a word.** `paste out/p_split.fkp @12,-1 ghosts`
    at 8m, logistics researched at 10m. The paste reported its ghosts as usual; the maker then stood on
    `recipe_not_researched` for two minutes and held up the furnaces that came after it. Expected: a
    `warn` line from the paste (or from the plan's check, which knows the research order) naming the
    recipe and the technology that opens it.
14. **`decon AREA` takes parts of other layouts silently.** `decon -9,59,-6,66`, meant for the burner
    line, also held the coal trunk's splitter and an underground end of `b_coal`. The play said how many
    things it ordered out, not whose. The trunk's far half went dry and 85 furnaces stopped ten minutes
    later. Expected: the order's echo to count by paste name (`8 of line, 3 of coal`), which the play
    already knows for `built NAME`.
15. **Taking out or adding a block anywhere but the end throws away every checkpoint.** Removed one
    top-level `[ when built fe1w ... ]` that had not fired by 17m; the next play said `play: from tick 25`
    and nothing else. A checkpoint's key holds the place of every started statement, and a block whose
    first `when` is still waiting counts as started, so each later block's place changes. Expected: the
    key to leave out blocks that have only waited, or the play to say why the newest checkpoint does not
    match (`checkpoint 17m30s dropped: line 243 moved`). What works: new blocks at the end of the plan,
    and a block's first `when` left alone.
16. **A paste that is refused whole counts as built, and the play's own lines do not say so.** `paste
    b_ncu.fkp @0,0 ghosts` (900 pieces) touched two chunks not generated yet, through standing poles its
    wires name far away. Nothing was pasted; the line printed was the same as for a paste that worked,
    `when built ncu` held at once, and `find ghosts` showed none, which looked like a finished site. The
    finding (`paste-ungenerated`) is only in the play's jsonl. Expected: the refusal on the play's
    printed line, `built NAME` false after it, and only the pieces to be pasted (not `stands`) to count
    for the chunk check.
17. **Looking at the planner while a play runs on it spoils the play's next checkpoint.** `fk game --sim`
    for a read during `play.py`; the checkpoint after it was saved unpaused, and the next play from it
    ended at once with `tick N is past: the game is at 144000`. Expected: the read to refuse while a play
    holds the planner, or the play to pause before it saves.
18. **A splitter pasted over a standing belt takes the belt out before the splitter is there.** The column
    behind it stops for as long as the splitter takes to be made and flown. Nothing in the paste's report
    says that a running line is about to be cut. Expected: a `warn` with the cells replaced (`replaces 2
    running belts at -4,33`), so that the plan can wait for the splitter to be in stock.
19. **`carry ... in @X,Y` for a silo's rocket is refused only in the jsonl.** Without `--name rocket-silo` the
    items never move, and the play's printed line is the same as for one that worked.
20. **Robots at work are not on any view.** `robots construction idle` gives a number; whether they fly
    coal, take up furnaces or wait for inserters is what decides the plan. I wrote `robs.lua` for it (orders
    and cargo, counted). Expected: a word of `fk look` that says the same.
21. **`carry construction-robot N out @PORT --inventory roboport_robot` says it did it, and nothing moves, while
    the spider stands within its robots' reach of the port.** The record reads `carry out: 10 construction-robot
    out of roboport at 8,8`; a second later the order is gone and the port still holds forty. With the spider
    sixty tiles off the same line moves all ten. Expected: the `carry` line to come back unfilled, or a finding
    that another network's robots serve that cell.
22. **A `decon` box cancels ghosts that a paste has just put there.** Two blocks of my plan opened on the same
    condition; one took up a kiln, the other had pasted drills over the same cells, and five of eight drills were
    never built. The game does that too, but no line of the play said `5 ghosts cancelled`, and `built cu2m`
    stayed silent for the rest of the run. Expected: the decon's record to count the ghosts it cancels.

23. **`built` never comes true where a new belt was pasted over one that had been ordered out.** `decon -9,64,-7,64`
    took up three belts of the burner line; twenty seconds later `fe3` was pasted, with new belts on the same cells.
    Forty minutes on, the game has nothing marked for deconstruction and three belts of the right direction stand
    there, but the play still says `fe3 not built: 3 ordered out still standing: transport-belt at -9,64`. Everything
    that waited on `built fe3` waited for the whole run, and only the undone list at the end says so.
    Expected: `built` asks the game whether the thing is still marked. Got round by waiting on a neighbour instead.

24. **On a platform a paste can be impossible to finish and nothing says why.** Foundation may not close a ring round
    empty space: the hub skips the cell that would, for ever, and its ghosts stay. `fk paste` counts cells that touch no
    foundation (`platform-island`) but not cells that would enclose a hole; `when built ship` waited, the bill was
    covered, and only trying `set_tiles` by hand showed that the ground itself was the trouble. Expected: a finding
    `platform-hole` with the cells to fill. Mine are filled with belts by `ship_gen.py`.

25. **An underground belt over open space on a platform is accepted and never joins.** Entrance at -6,0, exit at -11,0,
    two of the four cells between them empty space: the design compiles clean, the paste builds, both halves stand, and
    nothing goes through (their under-lines have no output). The guns stood empty. Expected: the check that judges
    ground on a platform also names undergrounds whose tiles between are not all foundation.

26. **No condition is relative to the moment a gate opened.** `when built efe3` wants "or two minutes after I got here", and
    the plan has `at +90s` (a wait, not an alternative) and `time >= 43m` (the clock of the run). I got round it with an empty
    layout: a parallel track waits `at +90s` and pastes `out/nil.fkp` under a label, and the gate reads `when built efe3 or
    built efe3t`. Forty such lines in my plan. Expected: `when built efe3 or +90s`.

27. **A parenthesis in a condition must stand alone.** `when (built a or built b) and time >= 3m` answers `(built: a test is
    one of made, used, have, ...`; `when ( built a or built b ) and time >= 3m` is read. I took the answer to mean that there
    were none, and wrote forty conditions out as ors of ands. Expected: `(built` split like `made:iron-plate>=100` is, or an
    answer that says "put spaces round the parenthesis".

28. **A paste of one splitter over belts that are ordered out does nothing, and the play goes on.** `decon 4,32,4,33` and, in the
    same tick, `paste splitter @4,33 E ghosts`: "the game built nothing there". The belts were lifted ten seconds later, the
    splitter was never asked for again, and the mall's iron road had a hole in it from 31 minutes on. In the game a splitter put
    over a standing belt replaces it, ordered out or not. Expected: the ghost stands as a fast replace of the belts, or the
    line in `undone:` that says a paste brought nothing.

29. **A paste over a belt that stands the other way turns nothing, and says nothing.** `paste out/b_tail.fkp @0,0 ghosts` over
    five belts that ran east where the layout has them west: "0 ghosts built over 14 entities", block built, no finding. The five
    ran on against the new iron, the underground maker behind them got none, and oil, blue science and the yard were each two
    undergrounds short for twenty minutes. Expected: a finding "5 stand in another direction" (or the paste turning them, as a
    blueprint does in a player's hand). Carried on with `turn @x,y transport-belt W` for each.
30. **`research` on a full queue is a finding in the record, not a stop.** `research land-mine` at 59m: "the game refused it: the
    queue is full". The plan went on, and the labs stood six minutes over blue packs that were not there. Expected: a word for
    the research screen's "to the front". Carried on with a five-line `front.lua` that sets the queue as that button does.

31. **A long play spends most of its time looking, not playing.** From 38m on, with a base of nine thousand entities, a play went
    at one game minute a real minute, while `fk sim run 120s` on the same save took six and a half seconds. A stack sampler on
    the player: 75% in `fk.game.read.read`, called by `_look_of` at every look and again after every action. It asks which of
    the pasted cells still hold a ghost, and reads for that a blueprint of everything in the box round all pending cells (one
    site in the west and one in the east make that the whole base), with belts' contents, wires and recipes. What I expected:
    the cost of a look to follow what is pending. By fair means: `fastlook.py` in my folder replaces that one read, in my own
    `play.py`, by name, place, direction and state in the chunks that hold a pending cell; checked against fk's own at 132
    looks, the same sets each time. The play goes five times as fast (8 game minutes in 80 s).
32. **`carry` to forty laboratories behind five hundred ghosts arrives six minutes later, and the line says nothing.** The request
    is the game's and robots take orders in about the order given, so this is the game; but the record says `built` of a paste
    and has no word for "a carry has arrived". I read it now as `have military-science-pack <= 2`, which is the chest going empty.
33. **`turn` on a hand that a program has since exchanged for a faster one** logs only that it is gone. The hand stood turned
    away from its chest for twenty minutes, and there was no ammunition. A finding at the play's end would have told me.
34. **`paste` of a layout whose provider chest stands outside every port's area gives no finding.** The mine maker's chest (storage
    chest at 112,48) was three tiles past the logistic square of the port at (125,20). The part compiled complete, the paste built,
    `made land-mine` passed 80 and the gate opened; `have land-mine` stayed empty for twenty minutes. The compiler is given the
    standing ports, so I expected a warning like the one for a machine without power: "provider in no network". (A ghost out of the
    ports' reach has the same silence, from entry 27 on.)
35. **Which chest a construction robot takes from is nowhere in `fk help`.** I tried it on the bench: the nearest to the ghost. It
    decides where a mall's stores should stand, which is worth a line in the guide.

## 36. A `carry` whose `--name` is not what stands there does nothing, and says nothing
`carry steel-plate 50 in @112,45 --name assembling-machine-2` over an assembling-machine-1. The play's log has no line for any
`carry` at all, no finding, no "undone" at the end. Expected: the line named as not done, with what does stand on the cell. It
cost a play: the mine maker stood without steel from 53 to 66 minutes and the swarm of 67 met no mines.

## 37. A rock ordered out of reach holds two ghosts for ever, and no alert names them
Two underground belts at (135,74) and (137,74), inside a port's construction area, forty free robots, forty in store: never
built. A big rock over both cells was marked for deconstruction (by the paste itself), and its centre, (136.3,75.7), lies 0.7
past the area's edge. `alert out-of-reach`, `no-material` and `no-robots` are all empty for it; `ghosts` still counts two.
Expected: `out-of-reach` to count what is marked and cannot be fetched, or the paste's own table to say the rock is not in reach.

## 38. A net inside a one-hand module breaks a net two modules further on
`module Only` holds one filtered hand with `port take`, `port put` and, at first, `net t: take -> put`. Its coal goes by
`net fuel: ctap.put -> head.r_in` to a head, and from the head by `net feedr: head.r_out -> col[0].fuel_in` into a stack that
touches it. Compiled: `unrouted feedr no route: search defect: its route would SPILL: ~feedr:p1/b0 feeds ~feedr/rb0 … it is held
to the area of ctap (M14)`. `ctap` is ninety cells away from `feedr`. Without the inner net everything is complete, with the same
drawing. Expected: `feedr`, two ports that touch, to need no route at all; or the message to name the inner net.

## 39. "shut out of the area of …" is printed for nets whose trouble is something else
A top-level net to a stack's own head failed with `the lanes break at g0; it is shut out of the area of cab, col/0 … col/11, head
(M14)`. The fix was a net from the head's exit to the first cell of the stack: the two touch, and I had taken that for joined.
Expected: "head.l_out neither mates nor is named by a net", which is what `unmated` says when it is a cell of a stack.

## 40. A `port … in coal @(x,y,sR)` on a belt that also carries ore compiles to a merge that puts the ore on the coal's lane
My mistake, and a quiet one: the port says what the design wants, not what the belt has. The router straightened the lane by a
side-load, both lanes of the belt went onto one, and twenty-four furnaces filled up with ore where the coal should be. The world
knows what the standing belt carries (an earlier part's net put it there): a finding "the belt at the port also carries
copper-ore (net feed of b_cu1w)" would have said it at compile time.

## 41. A maker's program and what its hand holds
`paste out/s_am2.fkp @59,39 ghosts` over a machine with another recipe changes the recipe and the requests, but the hand from the
request chest still holds the old recipe's part and never lets go of it: the machine stood from 48 to 52m with "item_ingredient_shortage".
Expected: a word that changes a maker's program and empties its hands (I turn the hand round for three seconds with `turn`).

## 42. The checker does not read a hand's filter
`net fuel: col[-1].fuel_out -> tap.take` where `tap` is a fast inserter with `use_filters = true` and one filter, coal, at the end
of a belt that carries ore on one lane and coal on the other. The verdict says `leak ore ore reaches the right lane of ~coal/p3.b0,
which carries coal`: it follows the ore through a hand that cannot pick ore up. I expected the filter to stop it there, as it does in
the game. What I did: a module with the belt's end and the hand in it, no net inside, which the checker takes at its ports.
(The first complaint in the same place was right and saved a dead column: the coal came in as a whole belt, on both lanes.)

43. **A net that is only too long says it is shut in.** `net ore: mines at (290,-43) -> smelters at (58,101)`, open ground all the
way, was refused with "cannot reach ['g0','g1']; it is held to the area of p1, p2 (M14), so it has only the room inside that box; it
is shut out of the area of ...". The same net to the same smelters a hundred tiles nearer was complete, and so was the long one
through a two-belt module of mine halfway (`Way`). Expected: "gave up after N cells, D tiles from the goal", or a longer search
under `Effort(ground=True)`. It cost six compiles looking for the wall that is not there.

44. **The library's assembler has no fluid port and its chemical plant's ports do not fit an assembler.** A processing unit is an
assembler with one fluid box: `Assembler` has no `in1`, `ChemPlant<entity=assembling-machine-2>` is refused for boxes 3 and 4. I
wrote `WetAsm` in my `nets.fk`.

45. **`Stack` of the library's steam cell leaves inner engines out of reach of any pole.** `place_poles` on ten engines in two columns:
"POLE unserved ... a source of power that is on no network". There is no free cell within reach between them. Expected: the message to
name the cells it tried, or a cell with a gap for the pole. I left a column free by hand.

46. **"unrouted water ... every connection tile of its box is taken by another net (M14)"** for a row of twenty boilers that hand the water
on to each other. In the game the water reaches all twenty. Expected: a box fed through its neighbour counts as fed.

47. **A free paste on a platform lays foundation under a collector's mouth, so the collector never stands.** `fk paste F --sim` with a layout
that holds asteroid collectors: "refused", no word about the row that must be empty space. With `ghosts` from the hub's stock it works.

48. **`fk paste` and `fk game` have no word for a surface.** Only a plan line may end with `on platform-1`; a look at a station needs a plan
of one line.

49. **A wire port may not pass on an inner module's wire port.** `port read: wire hand.read`: "a wire end is a connector of a named entity
of this module's Literal, or a wire port (Y4)", where `hand.read` is one. The same for `set`: a module may set what stands in its own
Literal and nothing deeper ("names no entity of this module's Literal"), so a collector in a `Bare` module could take no filter. Each such
module needs a file of its own that repeats the parts.

50. **A setting in the game's own form does not import.** `set c: chunk-filter = [{index: 1, name: oxide-asteroid-chunk}]` is what a 2.1
blueprint of a collector holds. The paste said "import failed -1" and set down nothing of 127 pieces, naming none. The strings carry the
2.0 version number, where the field is a plain list: `[oxide-asteroid-chunk]` works. Expected: the failing piece's name, or 2.1's number.

51. **Nothing in a plan can wait for the spider's robots.** `robots construction idle` is the network's. The spider outruns its robots, they
come after it with empty batteries, and what it was to build is never set down. Expected: `aboard kit-spider construction-robot >= 10`, or
`arrived` to mean robots and all. I wait fourteen seconds after the last piece.

52. **`place_wires` puts small-pole relays by default.** A design compiled for medium poles got wooden ones as wire relays until I passed
`pole=` there too. Expected: the kind of the design.

53. **`kind` cannot be a module's parameter name, and the message is about a colon.** Renaming it to `lump` cured it.

54. **The router lays a pipe beside another part's standing pipe, and in the game the two join.** Its world keeps the cells of the standing
pipe off, not the cells beside it. I keep both off by hand (`pipeguard`).

55. **`write_layout` fails on keys `+stands/…` when the layout has no such cover.** Cutting a compiled file into pieces needs `write_exact`.

56. **Nothing in a plan knows what a pod or a platform's hub holds.** `have` is the base's network. Before a flight I want
`on platform-1 have firearm-magazine >= 300`, `thruster-fuel >= 8000`; the plan waits by the clock instead, and one flight fell back to
Nauvis for want of fuel. "Pod empty" has no condition either.

57. **`request @X,Y roboport … on SURFACE` says it is done and nothing moves.** The port keeps its request and no robot brings the robots; a
hand and a chest in the design put them in.

58. **No way to say "this piece never stood, go back".** `when built a or built its_clock` goes on in both cases, and no block can tell which
it was. One stretch of three wooden poles kept seven wells dark for forty minutes that way. Expected: `not built a`, or
`on mend when built its_clock and not built a do …`.

59. **`place_poles` draws the shortest line, away from the road.** On a road that turns twice the poles cut the corner, and a spider that
follows the belts is out of reach of them. I cut the poles off into pieces for the way home.

60. **A tile alone in space is accepted.** A pole on ground that no tile joins to the platform: the paste says nothing, the ghost and its
tile stay for ever. Expected: a warning "island of ground".

61. **`prog`-like counts: `robots construction idle` has no place.** Fifty idle robots in the network can all be a hundred tiles from the work.

62. **No condition on what a spidertron or a chest holds.** `have` counts the stores, `robots logistic idle` guesses. The spider's load is the
thing every site waits for, and the plan cannot ask for it: it left by a clock with 12 furnaces of 50. Expected: `holds kit-spider
stone-furnace >= 50`, or `when loaded kit-spider` (all its requests met).

63. **One changed word in the first wait of a block that runs at 80m costs the replay from tick 0.** A block's first `when` counts as started
when the play starts, so no checkpoint fits. I put `when time >= Nm` in front of 120 blocks (`latch.py`) to be able to edit late ones.
Expected: a wait that has not come true yet is not a started statement.

64. **`sim play` says `resumed from checkpoint`, never why it did not.** When it starts at tick 25 instead, nothing names the statement that
differs. Expected: `no checkpoint after 0h00m fits: line 775 reads differently`.

65. **A refused paste counts as built.** `reachw: paste out/reachsa.fkp @0,0 ghosts` answered `paste-ungenerated` ("9 chunks under the paste are not generated ... nothing
    pasted") and in the same look `built reachw` was true, so everything waiting on it began: a steel works was ordered for home robots that could not reach it, and
    sixty-six of them idled from 98 to 104m. Expected: `built` false for a paste that put nothing down (or a plan that stops and says so), as nothing of it stands.
    Way round: far parts are cut where the seen ground ends and wait for the spider to have been there.
66. **A paste is refused for ground that only its context touches.** The layout named seven standing poles at the far end of the chain (`+stands`), its own entities were
    all on seen ground; the refusal counts both. Expected: only what would be pasted. Way round: a script cuts context by place.

67. **A literal piece that joins nothing passes every check.** A module's splitter stood one tile east of the belt it was to feed (`splitter 0,1 S` holds cells 0 and 1, not -1 and 0;
    facing east the cell named is the lower one). `elaborate`, `route` and `judge` said `complete 0 findings`, though the module's own `cu` port took its metal from that splitter
    and a net ran from it: the belt behind the port stood empty in the game and the filtered metal went into the wrong chest. Expected: an out port that nothing in the module can
    reach is a finding (the port's belt has no feed). Way round: every new module runs on the bench once.
68. **Nets fail against obstacles that are not named.** `no route: fe3: cannot reach ['g0']; it is held to the area of p6 (M14)` for a port with open ground in front of it: the keep-off
    cells I had handed in were an older cut of the same part. Expected: the cells or keep-offs that close the last gap (`closed by keep_off at 523..524,-57`). It took nine tries.
