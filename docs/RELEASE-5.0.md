# 5.0: one lane search for every belt net (draft, not merged)

**Draft, not merged.** This note describes branch `claude/router50-finish` at `87a2e2b`
(`compiled.ROUTER` 5.0-w16.25, kernel `fkroute` 0.5.10). The release number is assigned on main
at merge time; until then "5.0" is the plan's name for this generation (PLAN-ROUTER D6: one
release when it is finished). The comparison numbers are the lead's run of 2026-12-07
(`assessment-20261206\COMPARE.md`), branch at `87a2e2b` against main at `971f768` (kernel 0.5.5),
one process, one design at a time, main first.

The plan is `assessment-20261206\PLAN-ROUTER.md` with its two "Added 12-07" sections. The
builders' handovers, with every number, are `docs\notes-50-finish.md` and
`docs\notes-50-fix-{judge,kernel,tests}.md`. The design as built is `docs\DESIGN-LANE-ROUTER.md`.

## What 5.0 is

**One search.** Every belt net is one job of the lane-state search (`fkcore.lanesearch`), built
by one builder (`fkcore.lanejob.build`) and run by `lanejob.run`, called from `route._lane_job`.
A state is a belt tile, its heading and what each of its two lanes holds. One driver or many, one
consumer or many, a belt end, a machine, a drill, a lane pair, a wide net, a lane pin: the same
job, differing only in what its ends ask of the lanes (`lanejob.kind`: plain, pair, paired, wide,
pin). The tile-state tree, the hub, 4.3.0's straight belt, the patcher and m2m's own search are
gone, with their switches (`FK_LANE_HUB`, `FK_GROW`, `FK_NEGOTIATE`, `--m2m`). A net the lane
search cannot lay fails with the search's own reason; there is no fallback engine.

**Many-to-many trees.** The first driver's tree goes to every consumer, branching by splitters;
every other driver joins it by a move of the lane table (a side-load, straight into an unfed
root's back, a drop onto a tree belt). Where several machine drivers could start the trunk, each
leads once (`lanesearch._leads`, `LEAD_TRIES` 3) and the cheapest tree that leaves no machine
with less is kept. Consumer ends are met in rising "over" (what a machine can take above its ask:
`route._over_asks`, `lanesearch._first_ends`), so an open chest no longer drains a belt ahead of
the machine that needs the item.

**Hands are moves.** An inserter is a move between two holds (`lanesearch.hand_moves`): machine to
belt, belt to machine, machine to machine. Each machine end goes into the search with its hand
options (`fkcore.handopts.options`: the minimal sets of hands, by type, that carry its flow and fit
its perimeter, `room_of`); which option, which tiles, near or far row and which type are the
search's, priced. Nothing counts a machine's hands beforehand and there is no cap of 6.

**Negotiation per unit, with rides** (`fkcore.unitroute`). A unit's nets are negotiated
(PathFinder rounds, `NEG_ROUNDS` 8) for the ground, on by default. A machine's ring tiles and a
hand's tile are ground like any other, with a static pre-price for the nets not laid yet
(`ring_price`). Other nets' standing carriers are hosts: a plain net's search may enter, ride and
pick off another net's belt where the lane trace of the ground says the lane is free or holds
its own item (`HostView`, `HostView.mixes` judging a ride again before it is kept). After the
rounds: `settle`, `tighten`, `give_way`, `ordered`, `swap`. Every shared belt and hand gets one
`shared` line, and a net file records `rides:`.

**The ladder** (`fkcore.ladder`, words in `fkcore.rungs`). After a unit is laid, the unit judge
(`fkcore.flowcut.judge_unit`) names each short net's binding element (a hand, a lane, a splitter,
a belt). Six rungs could widen it: 1 hands, 2 lanes, 3 branch, 4 ground, 5 width, 6 tier. A try is
kept only where the judge's rate for the net rises and no other net of the unit falls below its
ask; a unit gets `effort` (3) tries that lay something. Under the 12-07 concession, **rung 1 is
the only automatic rung**; rungs 2 to 6 are the designer's to turn on (`route --ladder`, a `.fk`
`ladder` line, a net line's `width N | lane L | accept RUNG`, a net file's `# ladder:` line).
`ground` defaults to `negotiate` (the nets negotiate as they are laid; `ground auto` lets the
climb negotiate them again, `ground off` lays each net once in order).

**The judge's reasons.** Every short row gets one: `design` (a source, sink or corridor bound
under the ask, an element the design laid, a net kept as laid, or the next rung is off:
"design: rung 2 (lanes) is off: lane ~plates/b9.L @(11,0)"), `accepted` (the rung says
`accept`), or `router` (gave up at rung N, with what each rung tried). Router-bound roots are
counted as router faults by the bench, the tally and the gate.

**The gate** (`tools/route_done.py`). Four distances and a bridge count, each 0 when met: every
tally net routes and passes the judge; router-bound roots at zero or each named; carriers per
example at or below 4.3.0 (belts, underground ends and splitters; inserters printed apart);
the bench inside its budgets; no name of the old engines left in `fkcore`.

**Kernel 0.5.10, every leg on it.** `lane_astar` now meets a belt end on its alias tiles (the
net's own standing belts ahead of it), which was the last leg kind run in Python: spm10 went from
600 of 1,081 legs on the kernel to 1,081 of 1,081, and its `route_layout` from 36.96 s to 9.60 s.
`lanesearch.KERNEL` names the one version whose `lane_astar` mirrors `_leg_py`; any other
`fkroute` found raises `lanesearch.KernelMismatch` naming `python tools/native_build.py`. Before
this an older kernel ran every leg in Python and only the bench header said so.
`FK_NATIVE=0` (every leg in Python) and `FK_NATIVE=check` (both, raise on a difference) stand.

**Store and keys.** A unit's compile key holds what the climb reads: the rate model's asks of
the unit's machines (`route._asks_part`), the ladders that reach the unit, "takes more" (the
over of its ends), and the force's hand sizes and pinned hand where they are not the defaults.
A store entry keeps the climb's rows, so a unit from the store or a twin reports the same
shortfalls and `accepted` text. The failure memo's key holds the ladder (`MEMO_VERSION` 2).

## What was removed

- **The old engines.** `_tree_job`, `_hub_job`, `_hub_search` (Python and native),
  `_lanes_first`, `_straight_belt`, `_old_with_links`, `_tap_counts`, `TAPS_MAX`, `LANE_HUB`;
  `steiner`'s `FixedSink`, `TapSink`, `DropSink`, `Tree`, `grow`, `_astar`; `native/fkroute`'s
  `grow.rs`, `hub.rs`, `search.rs` (1,775 lines of Rust and README). `steiner.py` is 539 lines
  (2,073 on main) and keeps what the searches share (`Grid`, `COSTS`, the kernel's
  door, `ribbon`).
- **The patcher.** `_patch_net`, `_Patch` and the branch rules. A build that adds an end grows
  the net by its own lane job over what stands (`route._grow_net`, `lanesearch.Standing`).
- **The pre-passes and retries around the search.** `_direct_claims`, `_leave`,
  `_later_on`, `_lane_later`, `_grow_attempts`, the group retry (`GROUP_BUDGET`, `GROUP_MAX`,
  `in_way`, `liftable`); its clock went with it, so no belt routing inside a unit reads a clock.
- **m2m's search.** `m2m.route`, `LeftTap`, `_EndTap`, `_improve`; `m2m.py` is the measure and
  the augment loop (430 lines; 838 on main). Width is the ladder's rung 5.
- **The mall rule.** `route._mall_makers` (3.9.5) and the skip in `_sizing` that gave a guessed
  mall's links one hand each are gone, with `Tap(ask=)` and `Put(ask=)`. Every machine end is
  sized from the design's rates. The examples write what they want instead: compact-mall's
  product chest `rate=0.5/s`, early-mall's 13 chests 0.05/s each, mall.fk and layout.fk 0.1/s.
  Carriers (base 4.3.0 -> after): compact-mall 151 -> 156, early-mall 104 -> 91, mall 120 -> 85
  (now at full rate), layout 40 -> 20, busbase 522 -> 485, belt-switch 398 -> 400.

## Numbers against main (COMPARE.md)

The review's 190 fuzz designs (`f1` to `f4`), routed and judged by `fuzz_worker.py` on both trees:

| Measure | main | branch |
|---|---|---|
| Designs routed whole | 186 of 190 | 189 of 190 |
| Nets failed | 5 | 2 |
| Share of asked rate delivered | 81.4% | 89.0% |
| Designs at full rate | 70 | 80 |
| Nets at zero (of 1,008) | 174 | 104 |
| Belts, underground ends, splitters | 28,238 | 25,000 |
| Inserters | 3,492 | 3,483 |
| WRONG-LANE checks | 1 | 0 |
| LANE-MIX, leaks | 0 | 0 |
| too-thin checks | 32 | 40 |
| Seconds, all 190 | 16.8 | 159.7 |

Per design, by share of asked rate delivered: 66 better on the branch, 32 better on main, 92 the
same. The one design the branch fails, `z3_43`, main fails too: the design boxes a machine in.

The branch's own measures at `87a2e2b`:

- Router suite: 884 tests, 884 passed (2 expected failures), 104 s.
- Bench (`route_bench.py --short`): 20 of 20 routed and connected, 14 at full rate, 6
  design-bound roots, 0 router-bound, 4.0 s of a 105 s budget.
- Gate (`route_done.py -v`): nets 0 (985 of 988; 3 made to fail by their tests); router-bound 5;
  carriers 2 examples above 4.3.0; bench 0; bridges 0.

## Known limits

**Speed.** The branch is slower than main on every set: 159.7 s against 16.8 s for the 190
designs. Per design, branch over main: median 7.6 times, 90th percentile 20 times, worst 106 times
(`z4_11`). By set, seconds main -> branch: f1 4.3 -> 19.6, f2 4.1 -> 20.8, f3 2.2 -> 15.9, f4 6.2
-> 103.4. The negotiation is 76 to 84% of routing time. Most of the gap is the number of
searches: `z4_34` makes 97 where main makes 8 (rounds, settle, tighten, give_way, ordered, swap,
and the lead and order retries inside `_route_net`), and each costs 3 to 4 times main's (joins
with trial propagations, more legs). The speed job (`notes-50-finish.md`, "Review job: speed")
cut what could be cut without changing a route (a search memo, cached grounds, cheaper
`propagate`, two rate solves a build in place of six) and left the search count as the next
lever. Other measured costs: the host views' lane traces (about 40% of redgreen), the climb's
judge (`throughput._solve_item`), and `FK_NATIVE=0` (z4_34 82 s). PLAN-ROUTER's answer to
routing time is smaller jobs (hierarchy and hand-designed parts), not search tuning.

**Growth lays some nets again whole.** Adding a consumer to a standing net on the review's 30
designs (builders' numbers, not re-run by the lead): main patches 30 and moves 27 carriers; the
branch patches 26, lays 4 again whole and moves 211. A net is laid again whole where every branch
point of what stands carries a rider, where its route rides another net's belt, or where a new
hand would pick off a ridden belt into a machine that takes the rider's items; the line says
which. A many-to-many (widened) net is not grown; it is laid again.

**Left on the gate.** 5 router-bound roots: library-lines 1, plastic-cell 2, shape 2 (red-chain's
2 are named in the gate's file). 2 examples above 4.3.0's carriers: belt-switch and compact-mall,
7 carriers more in all.

**The concessions** (PLAN-ROUTER, "Added 12-07: concessions to finish sooner"):

- Rungs 2 to 6 are off by default. A net short where one of them is next reads "design: rung N
  (name) is off" with the element that binds. Two roots that were router-bound read design-bound
  because of this: compact-mall's `fe` (rungs 3 and 4 had been tried and neither helped) and
  gleba-iron's `st/sp` (a dry run had shown no rung would help).
- A net that rides another net's belt, or is ridden, is not climbed; its row stops before any
  rung, with reason router and that sentence.
- A kept net (pinned, held, laid as a twin) is not re-sized in place. Its file records `# asked:`,
  and where today's ask is higher its line reads "kept as laid; its ask rose from X to Y/s (fk
  build --reroute X lays it again)".
- The "would" text (an off rung laid, judged and undone to say what it would buy) runs only on
  request: the ladder word `would`. Only rungs 5 and 6 are dry-run (`ladder.WOULD`), and a dry run
  costs what a real try costs.
- A widened net is laid again when it changes, and runs it no longer needs are not taken up
  (m2m's `_improve` is gone with nothing in its place).
- The player docs (`agent\docs`) say nothing of the ladder yet; the caveats are in the `ladder`
  and `rungs` docstrings. They wait for the owner's word.

**Still Python, or separate.**

- **The kernel boundary.** One leg (`lane_astar`) runs in Rust. A tap goal's test calls back into
  Python (`_tap_goal`), the start rows and host entries are computed in Python and handed in as
  data, and the tree's bookkeeping (`propagate`, `_attach`, the joins), the width augment's
  set-up, the negotiation, the climb and the judge are Python. With no `fkroute` importable at
  all, every leg runs in Python and nothing reports it.
- **Direct links.** Machine-to-machine hands are laid first in a net's tree, before its belt
  legs, in Python
  (`lanesearch._direct_links`, `hand_link`; a pair's by `lanejob.links`). Their gap tiles are
  pre-priced for the negotiation, and the negotiation keeps the cheaper unit: in compact-mall
  `fe` takes the one-tile gap `kbo`'s link needs and `kbo` is laid as 4 belts and 2 long hands
  (not short; `test_the_compact_mall_packs_its_rows` was re-based to that). A designer who wants
  such a gap kept has no word for it short of a seed.
- **Fluids** go to `fkcore.fluid_route` after the belt nets, as before, with their own seconds
  budget (`route.FLUID_BUDGET`, 3.0).
- **Balancers** are template pieces the router does not lay. A `balance` net lays no splitter
  (`NetJob.even`), a special case: the search has no flow model to keep two hands after a split
  even.
- **Five entry paths in `route.py`.** Every one ends in the lane job, but each has its own
  handling around it: a fresh net (`_route_in` -> `_lane_job`), a net with lanes asked
  (`_lanes_asked`), a seeded net (`_route_seeded`: grown from the seed, else laid piece by piece
  for a net on one belt), a promoted net (`_route_promoted`: other nets' straight belts turned
  into underground pairs), and a grown net (`_grow_net`, from `_standing`). Only a fresh plain net
  is offered hosts; pairs, wide nets, pins, seeded and grown nets are not.

**Tests left red outside the suite** (the lead's run of every module at `87a2e2b` beside main
`971f768`, 2026-12-07; `assessment-20261206\COMPARE.md`): 28 tests red here of 3,071, 24 red on
main of 2,763. Eleven are red here and not on main, none in `tools\router_tests.py`'s globs:
`test_through_belt` (3: the plastic-cell stack, one lane asked 8.0/s of 7.5, the gate's two
plastic-cell roots), `test_shortfall_rows` (2), `test_link_legs` (1), `test_tap_filters` (2: a
chest hand's filter is missing), `test_flow` (1: a row added is not patched into the routes that
stand), `test_compact` (1: pins EXAMPLES.md's count, [97, 9] here, [97, 12] on main) and
`test_layout` (1: a docs quote). Seventeen are red on main and here alike (`test_cut_wires`,
`test_design`, `test_examples_docs`, `test_hull`, `test_learn`, `test_link`,
`test_nauvis_terrain`, `test_plan`, `test_port_unpinned`, `test_ports`, `test_turned`); the
summary lines quoted in `agent\docs\EXAMPLES.md` have drifted, and that file is the players'.
Seven are red on main only (`test_drill_cells`, `test_lanes_pairs`, `test_flow` 4, `test_layout`).

**Merging needs a kernel build.** Main's `fkroute.pyd` is 0.5.5. A merge needs
`python tools\native_build.py` on main and the same build of the `.so` on the host; without it the
first route raises `KernelMismatch` (FK_NATIVE=0 runs, at Python speed). `kickoff/join.py` copies
whatever kernel the clone has into a run and does not check the version itself. Every unit key
changes with `ROUTER` 5.0-w16.25, so every stored unit is routed again once.
