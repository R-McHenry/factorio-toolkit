# 5.0.0: one lane search, one ask table, one judge (2026-12-08)

> The ladder, its rungs and `climb` described below were taken out in 5.0.2
> (`RELEASE-5.0.2.md`). Routing settings are set by hand; `agent/docs/TOOLKIT.md` has the words.

5.0 is the generation built against `SPEC.md`. Since 4.4.0 three pieces have come together on main:
- a router that lays every searched belt net with one lane search;
- a build in which every route is sized to one ask table and graded by one judge, ending in a
  verdict;
- a corpus of 32 designs, each measured in a real game by an oracle, that the judge is held to.

The plans are `assessment-20261206\PLAN-ROUTER.md` and `assessment-20261207\PLAN-SPEC-RELEASE.md`.
The builders' records are `docs\notes-router.md`, `docs\notes-spec-steps.md`, `docs\notes-corpus.md`
and `docs\notes-50-*.md`. The router's design as built is `docs\DESIGN-LANE-ROUTER.md`.

## What a designer gets

- **The ask table** (`asks` step, `out\asks.txt`; SPEC part 5). It gives a figure for each end of
  each net and a total for each net, worked once before the route. `rate=` can go on any end
  (consumer, driver or port), and `intermittent` marks an end owed connection only. An end with
  no figure of its own takes one from the net (P1).
- **What uses the table.** The route sizes every end to it. `hands minimize` and
  `tier minimize` raise a hand or a lane only as far as its end's figure needs.
- **The judge and the verdict** (`judge` step, `out\judge.txt`; SPEC part 6). Every route is
  graded on connection, leaks and asks met. The build gets one verdict line: `complete`, or
  `short` with counts of nets not routed, design-bound, limited by setting and unresolved. A
  short net has a reason, and the judge never stops a build; `stop_on` can.
- **The designer's words** (SPEC part 7):
  - `seed NET "PIECE", ...` and `unroute NET` in the source, and `fk seed`, `fk unroute` and
    `fk hold` on the command line.
  - A seeded net, a wide net too, is grown through its pieces.
  - A held route that no longer connects is completed around its pieces.
  - A patched piece (`patch=`) seeds its net.
- **A toolkit route is judged on every build** against today's ask (S2). One that carries less
  than it is asked now is laid again.
- **A build as a script** (SPEC part 10, from 4.4).
  - `fkcore.script`, `fkcore/default_build.py`, and patches after a step (`b.after`).
  - A script's changes are the designer's (`b.take` marks them).
  - `steps.search`, `route_unit` and `route_net` for one unit or one net.
  - Saved steps (`resume=True`).
  - `fkcore.climb`: the ladder past rung 1 for one unit, as a library function. It tries faster
    belts, then the short nets laid again under a raised ladder, and keeps a try only where
    fewer nets are short.
- **Background builds** (`fk build` in the background, `fk build --stop`). A stop is taken
  between steps and between nets. The build after a stop keeps what was laid and lays what an
  unbroken build lays.
- **The player docs** (`agent\docs`: LANGUAGE, TOOLKIT, START, BUILDING) describe the ask
  table, the judge, the verdict and the words.
  - A Python build script, `fk apply`, `patch=` and `climb` are not in them: the player's `fk`
    does not reach them yet (`docs\notes-spec-steps.md`).
  - The ladder's rungs 2 to 6 are not in them either.

## The router

**One search.** Every searched solid net is one job of the lane-state search (`fkcore.lanesearch`),
built by `lanejob.build`. A state is a belt tile, its heading and what each lane holds. One driver
or many, one consumer or many, a belt end, a machine, a lane pair, a wide net, a lane pin: the same
job, differing in what its ends ask of the lanes. The tile-state tree, the hub, 4.3.0's straight
belt, the patcher and m2m's own search are gone, with their switches. A net the search cannot lay
fails with the search's reason; there is no fallback engine. Ribbons (wide nets laid whole) and
fluids keep their own searches and take the same ends, asks, seeds and judge.

**Many-to-many trees.** The first driver's tree goes to every consumer, branching by splitters.
Every other driver joins it by a move of the lane table: a side-load, the back of an unfed root,
or a drop onto a tree belt. Consumers are met in rising "over", so an open chest no longer drains a
belt ahead of the machine that needs the item.

**Hands are moves.** An inserter is a move between two holds: machine to belt, belt to machine, or
machine to machine. Each machine end comes with its hand options (the minimal sets of hands that
carry its figure and fit its perimeter). The option, the tiles, the row and the type are the
search's, priced. There is no count of hands beforehand and no cap of 6.

**Negotiation per unit, with rides.** A unit's nets negotiate for the ground (`NEG_ROUNDS` 8). A
plain net may ride another net's belt where the lane trace says the lane is free or holds its own
item. Every shared belt and hand gets a `shared` line, and the net file records `rides:`. Sharing
can be turned off for a net, a module or a build (H3).

**The ladder** (`fkcore.ladder`, words in `fkcore.rungs`). After a unit is laid, the unit judge
names each short net's binding element. Rung 1 (the hands) is the only rung climbed by default
(P2). The designer turns on rungs 2 to 6 (lanes, branch, ground, width, tier) with
`route --ladder`, a `.fk` `ladder` line, or a net's own words.

**The kernel.** `fkroute` 0.5.13 runs every leg (`lane_astar`) in Rust.
- `lanesearch.KERNEL` names the one version it mirrors. Any other `fkroute` raises
  `KernelMismatch` naming `python tools/native_build.py`.
- 0.5.13 also holds `fkroute.NativeTree`, M1 of the port of the lane tree to Rust. Nothing calls
  it yet.
- `FK_NATIVE=0` and `FK_NATIVE=check` stand.
- `compiled.ROUTER` is `5.0`: every stored unit is routed again once.

## The corpus and the oracle

- **The oracle** (`fkcore.oracle`, SPEC part O). It places a layout on a lab surface, feeds its
  sources, sinks its outputs, runs the game and measures what each end carried.
- **The corpus** (`corpus\`, SPEC part C). It holds 32 designs, from hourglasses and bays to chains
  and modules, each with its asks written in the source. All 32 are admitted: each entry's asks
  were lowered to what the oracle measures. Steady-state reading is later work.
- **C5:** on every admitted layout the judge and the oracle agree within 5% at every end.
- The corpus judge gives 16 of 32 complete. Across all entries it counts 6022 nets complete,
  7 design-bound and 66 unresolved (`tools\judge_corpus.py`).
- Corpus judging takes 0.52 of the time it took at `ce9d341`, every figure identical.

## What changed in what a build lays or says, from 4.4.0

- Every build's script ends with `asks` and `judge` (the default build, the kickoff template and
  the paper recipe).
- `hands minimize` and `tier minimize` size to the ask table. In the 12-08 measurement, unresolved
  nets over the golden cases went from 81 to 38, and pmchain's minimize round from 0.28 to 0.59.
- **Bus ends graded on their lanes.** A bus's load or tap is a belt, and the judge now grades its
  ends on its lanes. Before, every bus end graded 0/s.
  - bus4 now reads complete, and its gear assembler's hand is a fast inserter (the hands step now
    sees the tap's 2/s).
  - bus4ribs went from 8 unresolved nets to 3, and busbase from 6 to 3.
- A seed on a net that would have been a ribbon now stands, and the net is grown through it.
  Before, the ribbon was laid over the seed and nothing was said.
- The coupling inside the throughput solve stops on a count of work, 45,000,000 node visits, not
  60 seconds of the clock (U5). No clock decides a route or a judgement.
- `inserter=` on a single machine names the hand at each of its ends (R4). A fluid net whose pipe
  run is too long without a pump is design-bound, "needs a pump" (N5).

## Measured at the release

- Full suite (every `tests\test_*.py` module in its own process): 260 modules, 3266 tests, 0 red,
  at `74e98f3`.
- `tools\router_tests.py --full`: 893 of 893.
- `tools\spec_status.py`: 80 promises, 75 tested, 0 red, 5 untested.
  - T1, T3, R5, D1 and D3 are design rules and document rules; they are checked by reading, not
    by code.
- **The 190 fuzz designs, re-measured on the release** (12-08, `tools\fuzz_bench.py`, one process,
  one design at a time, on the laptop). 5.0.0 is main at `f757ccc` with kernel 0.5.13. The
  before is `971f768`, COMPARE.md's main column (4.3.0 plus 93 commits, kernel 0.5.5), re-run on
  the same machine. It reproduced COMPARE.md's figures (16.6 s now, 16.8 s then).
  v4.3.0 itself has no `tools\shortfall.py`, which the grading reads. Raw lines are in
  `assessment-20261208\fuzz\`.

  | Measure | 971f768 | 5.0.0 | branch 87a2e2b (12-07) |
  |---|---|---|---|
  | Designs routed whole | 186 of 190 | 188 of 190 | 189 of 190 |
  | Nets failed | 5 | 3 | 2 |
  | Share of asked rate delivered | 81.4% | 86.7% | 89.0% |
  | Designs at full rate | 70 | 76 | 80 |
  | Nets at zero (of 1,008) | 174 | 136 | 104 |
  | Belts, underground ends, splitters | 28,238 | 25,084 | 25,000 |
  | Inserters | 3,492 | 3,613 | 3,483 |
  | too-thin checks | 32 | 44 | 40 |
  | Seconds, all 190 | 16.6 | 97.9 | 159.7 |

  - **Time.** 5.0.0 takes 39% less than the branch did. Per design, 5.0.0 over `971f768`: median
    6.8 times, 90th percentile 13.6, worst 41.7 (the branch's were 7.6, 20 and 106). f4 is most
    of it: 56.2 s against 6.1.
  - **The 5.0 judge** calls 145 of the 190 designs complete, with 47 nets unresolved and 3 not
    routed.
  - **The delivered share** uses the review's basis (`routed.solve` and
    `shortfall.design_asks`), not the ask table. On it 5.0.0 is below the branch: 35 designs
    lower, 22 higher, 133 the same.
    - Some of that is the graders disagreeing, not the routes. On `z1_23` the 5.0 judge finds every
      net connected and every ask met, while the old model gives its gear and belt nets 0/s.
    - Which grader is right there has not been checked in the game.

## Known gaps

- **Speed.** Routing is several times 4.3.0's on the fuzz set. Negotiation is most of it, in
  Python. The next levers are the Rust port's M2 to M4 (`claude/router-speed`'s plan) and smaller
  jobs: hierarchy and hand-designed parts.
- **N2.** There are still separate searches for ribbons and fluids. Their promises are tested
  through the same words and judge (the seeded ribbon, a held ribbon, fluid ends, needs a pump),
  but the paths are not one.
  - A seed on one net of a bundle (several nets in one ribbon) is untested.
- **The judge's accuracy past C5.**
  - Unresolved nets remain on several examples: busbase's `cbus`, `febus` and `sci/ci`; bus4ribs'
    `in1` and `rib0/fe`.
  - Single-lane yellow overloads read `unresolved`, not `limited by setting`, since the judge is
    not told the tier setting.
- **The route rung of `climb` moved no example.** Laying the short nets again under lanes, branch
  and width moved none of the 15 examples the default leaves short. Faster belts did: belt-switch
  went from 45 short nets to 1, red-chain from 26 to 6.
- **Growth.** A net grown with a new consumer is sometimes laid again whole, where its route rides
  or is ridden; the line says which.

## Upgrading

- A run takes the router kernel its toolkit names: the kickoff scripts at `f757ccc` or later
  (`kickoff\new_run.py`, `upgrade_run.py`, `join.py`) check the built `fkroute` against the
  toolkit's `KERNEL` and copy it into the run's `.toolkit`, so run them from main. Earlier ones
  left a run with pip's stale fkroute, and its first route raised `KernelMismatch`.

- Build the kernel on each host: `python tools/native_build.py` on the laptop, and the same `.so`
  on the game host.
- A deploy is `fk-v5-<sha>` on the host, as ever. Runs pin their toolkit; an upgrade goes in
  through `kickoff/upgrade_run.py`.
