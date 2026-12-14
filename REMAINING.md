# The remaining work

This is Rory's remarks and decisions of 2026-12-12 and 12-13, put into one consistent statement
of where fk is going. Where a later remark changed an earlier one, only the later one is here.
His words, in order, with the commits, stay in `NOTES.md` under "For Rory, unread"; this file is
the reading of them, and `SPEC.md` is still the design. A line marked **open** waits for an
answer of his (the docket card number is given where one is filed).

## 1. What the toolkit is held to

**The oracle in Lua mode is ground truth.** With the design's entities standing and no routes,
each output taken at exactly its ask, the factory backs up and settles at that rate. What each
connection carries then is the design's own figure. Three things are held to it:

- the **rate planner** (and any other sizing tool) computes the same figures;
- every **corpus net's ask** equals them;
- the **router** is expected at or very near 100% of them on every design.

A design whose output is short in Lua mode has no ground truth at its ask. That is a loose end
of the corpus to tidy (lower the ask or fix the design); it blocks nothing.

**The corpus is a set of scores.** There is no threshold. Each entry stores, per consumer end,
the routed layout's figure as a share of Lua mode; the least is its score, and every score is
one to make good. Only two things refuse a score: an end where Lua mode makes nothing, and a
measurement that did not settle. Its purpose is to be neither zero nor too easy.

**The judge states physics plainly.** No fitted or statistical estimates. End rates may come
from measurement; interior ones are avoided. A shortfall is not carried downstream. A driver
that offers more than its consumers draw is never short, and over-building a stage raises no
finding; that rule is to be an option that can be switched off (**open**: its default).

**Throttling is `duty=` per connection.** There is no single dial and none is wanted. Players
and agents learn the duties from the rate planner.

**A plan's game is not a live game.** A live game is a real-time game that moves forward. A
plan's game is tick-accelerated and can be undone and tried again: reading and recording during
a plan's play is wanted (the record carries production and capital reads).

**What computes at run time is computed in the game.** Decisions made while a factory runs
(stock against a bill, gating makers) go into the design as combinators and wires. On a live
game the toolkit offers plan commands and nothing that chains them: no script polls or drives a
live game.

**What a build script can do stays in the build script.** A feature goes into the core only
when a script, a library file or a plan line cannot carry it.

**The router does not ascend on its own.** The script names the one tier a net is laid at, for a
build, a module or a net; width follows from that tier and the ask. It lays at the tier and widths it was told, and
never changes the tier of a standing piece. The player, or the build script, chooses the belt
type and the number of belts for each stage; a route short at its tier is reported so.

**The toolkit does not bend to make one design work.** A thing the story or a corpus entry
needs goes in only if a second, different design would want it in the same form.

## 2. Nets, lanes and sharing a belt

**Sharing a belt is about where nets are placed, never about their contracts.** Two nets on one
belt each keep their own asks, reach, leaks and verdict. Two nets never become one because they
carry the same item.

**A lane pair is two ports.** `port ore, fuel: in a | b` declares two ports on one edge cell, a
lane each, in written order. The single-name form stays as a two-in-one port whose lanes are
`name.l` and `name.r`. Every net at a pair port names one lane; a net naming a pair port with no
lane is an error. Nothing spans both lanes, so nets join lane by lane. A pair port `a | a` that
one net is written over is just a belt and becomes `in a`; where its lanes belong to two nets it
stays two ports.

**A machine's port is a cells port:** the filled rectangle of the machine's cells, with no
lanes. Nets that end at it do not join there.

**Sushi is a net with more than one item.** It has nothing to do with belts or lanes. The
router lays unfiltered hands from it; filtering is the player's, by circuit. The end of a sushi
net's belt is read on the flat design (where hands pull from a belt end into a machine or
chest); a consumer at a module's edge port is not an end.

**Leaks are judged by net,** not by item.

**One inserter taking from two nets is physics.** It cannot know which net it pulls from and
takes the nearer lane first. No warning of its own: the leak finding covers it.

**A drop behind traffic.** Measured: a turn under the drop changes nothing; traffic alone can
hold a hand below the lane's room. A hand is sure of its rate only on a lane empty upstream of
it. Held: a marginal result, so nothing changes in the spec, the judge or the router; the
measurement stays as data.

**The merge module.** A library module with no area and no box: input ports and an output port
on the same edges ("kissing"), each input net ending there with its own contract, the output a
new net whose supply is what came in. It is the one explicit place nets become one. n inputs
give a bus n belts wide, unbalanced; a balancer is the player's to place. It needs no new kind
of end. As built, nets that meet at a module port are one joined net, the merge included: the
judge names which input is short, and the verdict is the joined net's. Cutting nets at every
module port is a possible pass of its own, with no date.

**The router recognises what is already routed.** Before laying anything for a net it checks,
by the loosest reach (each input lane connected to an output lane), whether the net is carried
as it stands, and then lays nothing. A net carried by the player's own pieces must not fail the
route step or be refused on width.

**Priors are the player's.** The router need not follow a solution it found on a different
job. When a net changes, the player looks at what was laid and gives seeds, holds and kept
pieces so the new layout has few alterations. Those priors have to work.

## 3. The router

**A new form in whole cells, with no shim.** The search holds integer cells throughout, reads
the project's own layout and problem forms directly, and `crossing.py` is gone. The rework is
structure only: all 33 corpus layouts and the story's are byte-identical at every step. Router
behaviour changes wait until it has landed.

**The balancer stays** for wide nets.

**The router lays inserters.**

## 4. The game, the ground and the wires

- **Cliffs and pumps come from the game.** A cliff is the cells it covers; an underground's
  span may cross one; an offshore pump stands where the game allows. Nothing the toolkit places
  may land where a player could not place it. Ground is generated only on a forced paste.
- **Circuit wires may ride the power poles,** giving a signal across every pole, one power
  domain or one module with no wire-only poles, and may be kept off named poles (built).
- **Covers** take buildings in and give pole locations out.
- **Game-derived data and generic buildings move toward one central library,** shaped so a
  modpack can branch it.

## 5. The story

A seed that ramps smoothly toward the exponential, built by robots, with little ever taken
down, and built to expand and upgrade in place.

- **Belts carry the pure iron chain.** Iron, gears, and the yellow belts that are upgraded to
  red do not go into the logistic network.
- **Red or yellow belts only.** No express.
- **The ore spine widens in stages:** first upgraded in place from yellow to red, then a stage
  that takes up a handful of belts to gain a second belt beside it.
- **A second stack of smelters or miners merges into the first with no rebuilding,** through a
  pass-through module with an extra input port.
- **Terrain is real:** ore and cliffs placed, read back as exact cells.
- **Recipe triggers are replaced by circuit-controlled ones.**

## 6. Order of work

1. **The router rework**: done (`e27ff3b`). `crossing.py` is gone, the search is `fk\router\search\`
   in whole cells, byte-identical throughout.
2. **Pair ports and joining lane by lane,** with the spec wording: language and design, then
   the judge (per-item machinery goes, leaks by net), then the
   router's groups on the new form. The corpus, library and story sources are rewritten to it.
3. **The merge module and the bus test design:** a 4-belt bus with 8 one-lane inputs, a
   zero-area merge, a 4x4 balancer and taps along it, built twice (by hand and routed), both
   judged, both measured. It is also the test that the player's priors work.
4. **Router behaviour on the new form:** already-routed nets, priors, the tier floor, hosts
   and riders.
5. **The rate planner against Lua mode** (in progress): per-connection figures for a design as
   built, compared with Lua mode on every corpus design, differences listed.
6. **The corpus re-measured:** asks written from Lua mode (from the planner once the two
   match), every entry re-scored on the new router, loose ends listed.
7. **The story's next pass:** section 5, on the finished router.
8. **The central library** of buildings and game data.
9. **A stopping commit is named** for the overseer's independent read of the whole state.

Out of this session's hands: the review docket, which the overseer runs.


## 7. Next direction

After the items above: bringing fk to a releasable point, by adding hierarchical routing and
other features of the prototype that Rory will list. Not started; his list is to come.

Hierarchical routing, as decided (card 0021): the build script drives it. It routes a module
alone, pastes that layout at each copy and routes the top level; where a module's inside already
stands, the outside part of a joined net ends at the module's port and meets the inside there.
The net stays one joined net for the judge. Needed: a call that routes a module alone; pasted
routes named by the outer nets; the router ending the outer leg at the port of a standing
inside. Built (pass 44): `route_module`, `paste_routes`, kept insides, outer legs ending at ports.
Owed: the hierarchy respected in the reading too. Each part's routing and checking takes only
what that part touches; the rest of the layout is blocked cells; a pasted copy carries its
module's verdict and only its ports are checked (pass 46, running). At 8 copies today 342 s flat
and 259 s by script, 87-95% of it the judge reading the whole layout for every question.

Release features, in the order Rory set: core, then library, then build script, one first pass
over them all before testing and tuning. Core: tech-cost facts, space-platform facts and
placement, catalog tools for another mod set (pass 48, running). Library: combinator modules
for stock against a bill and for makers and sinks gated on stock. Build script: a module built
and tested alone, net edits on paper, turn and golden checks, bills and raw cost (one module), a quality calculator. The table: `C:\Users\Admin\zybo\factorio-design\assessment-20261213\V5-FEATURES-WHERE-THEY-LIVE.md`.
