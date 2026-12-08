# Notes: the corpus (branch `claude/corpus`, 2026-12-07)

The corpus of SPEC part 12 (C1-C5): `corpus/<name>/` entries and `tools/corpus.py`. Built on
`main` at `971f768` (toolkit 4.3.0, `ROUTER = "5.0-integ"`, native kernel 0.5.5) with
`claude/oracle` merged (last at `85e5361`). Nothing in `fkcore/` was edited on this branch.

## What an entry is

`design.fk` (with its imports), `asks.json`, `layout.fkp` (+ `layout.meta.json`: which toolkit
laid it, with what settings, and the force it was laid for), `build.json` (the route call's
settings, the force, a warm found for the entry), `README.md`; `admitted.json` (written by
`corpus.py admit` on a pass only); `oracle-last.json` (the last measurement, pass or fail, kept for
C5); `candidates/` (other layouts of the design, with their oracle rows).

`asks.json`: `{"design", "source", "nets": {NET: {item, reach, total}}, "ends": {END: {role,
net, item, rate, stated}}}`. END is a chest's instance name (`p3`) or a sealed module port's
`flat.ports` key (`b/o0`, `bay_redbay/out_a`). Every end has a rate; `"rate": null,
"intermittent": true` is the only exception (none in the corpus). `stated`: true where the
source writes the driver's rate (hourglass and smelter chests: the oracle meters them), false
where it was derived (balancer and bay input ports: supplied freely). Machine ends inside an open
design (the smelter's furnaces) are listed under `internal`. Two-item ports will be one row per
port with `"items": {item: {"rate": ...}}` (the lead's ruling; no entry has one yet).

## Entries and status

| Family | Entries | Complete | Admitted |
|---|---|---|---|
| hourglass | 8to8, 16to16, 16to4, 4to16, uneven, wall, 24to24, 32to16, 32to32 | 9 | 5: 8to8, 16to4, 4to16, uneven, wall |
| balancer | balancer-4x4 (the toolkit's `Balancer<belts=4>`), balancer-4x4-rory (Rory's ghosts) | 2 | 2 |
| smelter stack | smelter-stack (SmelterArray of 24, chest ends) | 1 | 1 (warm 2400 s) |
| bays | redbay, grnbay, blubay, purbay, yelbay, pubay, ldsbay, rfbay, pmbay, efbay | 10 | 3: redbay, pubay, ldsbay |
| chains | redchain, grnchain, bluchain, purchain, yelchain, puchain, rfchain, pmchain | 8 | 2: redchain, puchain |
| sealed mods | engmod, redmod (the blue chain's two modules) | 2 | 0 (both design-bound) |

All admissions: Factorio 2.1.26, force with no research (hands 1/1, belt stack 1), stated drivers
metered at their rates, consumer sinks capped at their asks, window by the smallest ask (180 s
here), warm 120 s (smelter 2400 s).

## The tool

`python tools/corpus.py list | route NAME|all [--write] [--ladder JSON] | judge NAME|all |
admit NAME|all [--ticks N] [--warm N] | check [NAME|all] | make hourglass`, and
`--toolkit DIR` to import another checkout's `fkcore` (the router branch's worktree): nothing in
the tool is branch-specific. `build.json`'s `route` keys go to `route.route_layout` only where its
signature takes them (main takes `m2m`, the branch drops it); `ladder` becomes `ladders=` only
where `route_layout` takes it; `force` becomes `hand_size=`. `--write` saves the routed layout
after the toolkit's own power cover (`cover.cover_power`) and grows the frame to hold every tile
the call's bounds let the router use. `corpus/_make/bays.py` writes the bay, chain and mod entries.

The offline judge: `fkcore.routed.solve` for chest ends; for designs whose ends are sealed ports,
the same flow solver (`fkcore.throughput`) on the lane graph, the rate model seeing the open
ports as `fk lab` does (`rates.open_ports`), the machines set up as `routed` does
(`routed._ends`, the one private helper the tool uses), free supply on the belt inside every `in`
port, an unlimited sink inside every `out` port. Pipes are not judged. Hands from the entry's
force.

`admit`: `Oracle(name, research="none", hands=, belt_stack=)`, `place(layout, flat=)` (the Flat
only for port ends), `feed(p, asks=, supply="asks")`, `measure(p, ticks, asks=, warm=)`. Passes
a consumer at got >= 0.95 x ask, an intermittent one on `connected`; prints every driver row
(rate, put on, stated or derived). `tests/test_corpus.py`: 14 tests, ~4 s, with a fake oracle.


**12-08 additions.** `admit --jobs N` and `baseline --jobs N` run N oracles at once through
`oracle.pool` (main `ed49d04`); each oracle's printing is collected per thread and printed in
entry order. The 12 non-bay entries admit in 73 s at 4 at once. `admit` now always gives the
oracle the Flat: besides naming port ends, it is how the oracle knows a sink's item when the
sink's drivers are machines that have not run yet.

**The smelter-stack 0/0 in `tools/oracle_pool_bench.py` (the lead's loose end):** neither the
bench's naming nor the entry. The bench copies `corpus.py`'s earlier rule of passing the Flat
only for designs with port ends. Without the Flat, the oracle (since `7c1a410`) leaves the three
box sinks unfed: `End.why` "no item known for its sink ... supply its drivers first, or sink it by
name with item=". A provider chest has no item of its own, and its drivers are the 24 furnaces,
whose recipe is unset until ore reaches them. With the Flat, `feed` caps all three at 2.5/s and
the entry is admitted. The fix is on the caller's side, as `corpus.py` now does: always pass the
Flat (or the oracle could take the sink's item from the asks row).

**Which oracle each admission comes from:** every `admitted.json` records the toolkit sha of the
checkout that measured it (`toolkit.sha`). The 8 non-bay admissions read `4bfb508`: this branch's merge of main
`ed49d04` (its oracle: settle over three-window means), measured 4 at once; the 5 bay-family
admissions read `10ea3d4` (main, the same settle rule), one at a time. 32to32's c0 is met on that settle (the plateau is gone); c31 1.18
stays.

## Route table, main's router (C1, offline judge, A7 at 99%)

`corpus.py route all` on main, native kernel 0.5.5. The hourglass and smelter at the bench's or
the defaults; asked/judged are net totals; "short ends" are consumer ends under 99%.

| Entry | Asked | Judged | Short ends (judged of asked) | s |
|---|---|---|---|---|
| hourglass-8to8 | 6.4 | 6.4 | - | 0.1 |
| hourglass-16to16 | 22.4 | 21.5 | c0 0.50 of 1.4 | 1.4 |
| hourglass-16to4 | 8.8 | 8.8 | - | 0.0 |
| hourglass-4to16 | 8.8 | 8.8 | - | 0.2 |
| hourglass-uneven | 9.2 | 9.2 | - | 0.1 |
| hourglass-wall | 12.0 | 12.0 | - | 0.1 |
| hourglass-24to24 | 48.0 | 44.5 | c15 1.5, c22 1.0, c23 0.0 of 2 | 8.0 |
| hourglass-32to16 | 64.0 | 61.5 | c9 2.5, c14 3.0 of 4 | 14 to 30 |
| hourglass-32to32 | 64.0 | 61.25 | c3 0.5, c12 0.75 of 2 | 6.5 to 14 |
| balancer-4x4 | 60 | 60 | - | 0.1 |
| balancer-4x4-rory | 60 | 60 | - | 0.1 |
| smelter-stack | 7.5 | 7.5 | - | 0.1 |

5 of 9 hourglass cases at their asks on main; 8 of 12 non-bay entries. The two times given for
32to16 and 32to32 are two runs of the same call (the laptop was shared with other work).

The same nine on the router branch (`claude/router50-finish` at `e71bf7c`, `--toolkit
..\router50-finish`, width rung on, effort 8, kernel 0.5.10):

| Case | Asked | Judged | Short ends | s |
|---|---|---|---|---|
| 8to8 | 6.4 | 6.4 | - | 0.0 |
| 16to16 | 22.4 | 22.4 | - | 0.5 |
| 16to4 | 8.8 | 8.8 | - | 0.1 |
| 4to16 | 8.8 | 8.8 | - | 0.0 |
| uneven | 9.2 | 9.2 | - | 0.0 |
| wall | 12.0 | 12.0 | - | 0.1 |
| 24to24 | 48.0 | 48.0 | - | 2.3 |
| 32to16 | 64.0 | 63.0 | c15 3.00 of 4 | 5.4 |
| 32to32 | 64.0 | 64.0 | - | 3.8 |

32to16 with every rung on (lanes, branch, width, tier, share auto, effort 8): 63.75 of 64, c15
3.75 of 4 (0.938). COMPARE.md's "inside 99%" holds for the net's total only; per end (A4) c15 is
6% short. Where it binds (the offline judge): c15's two fast inserters, `~plates/i30` at its
2.5/s and `~plates/i31` fed only 1.25/s by the right lane of `~plates/b79` (x 28.5).

## Rounds (SPEC C6) and the router baseline

`corpus/ROUNDS.json` holds the four rounds (1 defaults; 2 lanes, branch, ground auto, effort 5,
`m2m` on main; 3 + width, effort 8; 4 + tier and share, effort 8). `corpus.py route` stops at the
first round the judge meets (`--round N`, `--all-rounds`, `--oracle`); an entry's `build.json`
keeps only bounds, keep-outs, force and warm. Main takes only `m2m`, so its rounds 3 and 4 are its
round 2 (`=r2` in the table). `corpus/BASELINE.md` (`corpus.py baseline --branch
..
outer50-finish --out corpus/BASELINE.md`, 6 min 21 s) has every non-bay entry by both
routers. Main's row reads toolkit `b7ab586`: this branch's checkout, whose `fkcore` is main's
`971f768` plus `oracle.py` only.

| | main: judge passes | of those, oracle met | branch: judge passes | of those, oracle met |
|---|---|---|---|---|
| 12 non-bay entries | 7 (balancers, 8to8, 16to4 at r2, 4to16, uneven, wall, smelter) | 7 | 11 (all but 32to16; 16to16, 24to24, 32to32 at r3) | 7 |

Re-run 12-08 on the oracle's three-window settle, 4 oracles at once (`--jobs 4`); the branch
worktree is now at `c371555` (it was `e71bf7c`). On the branch the oracle refutes the judge's
pass on four: 16to16 (c14 1.30, c15 0.00), 24to24 (c23 1.17), 32to32 (c31 1.18; c0 is met once
settled) and uneven at round 1 (c6, c7 1.05 of 1.15, a layout the admitted main one does not
have). The smelter stack, short on the first settle rule, is met on both routers now.
32to16 passes at no round on either router.

## Rounds are whole builds (12-08, main `b9f39dd`)

The router agent found that `corpus.py route` graded the route step's raw output (yellow belts,
the route's own hands) where the committed layouts are lab builds after `hands maximize` and
`tier maximize --all`. Now each round is a build as `fkcore/default_build.py` runs it: route,
the hands step, the tier step (both `fkcore.steps`, with the round's settings from ROUNDS.json),
power; the judge and the oracle grade that. Round 1 is the default build's own policy (hands
and tier minimize, yellow); round 2 allows bulk hands and red, round 3 blue, round 4 the lab's
policy (hands and tier maximize, every belt). A toolkit without `steps.hands`/`tier` runs the route
step alone and says so. `corpus/BASELINE.md` now covers all 32 entries (`--jobs 4`).

Oracle met on a whole build (the passing round's, else round 4's): **main 17 of 32, the branch
(`912b6a3`) 19 of 32.** New against the earlier route-only tables: hourglass-32to16 is met in the
game on both routers at round 4 (red and blue belts and bulk hands carry it), 32to32 on the
branch; purchain and purbay are met on the branch's own build (1.65/1.79 offline, met in the
game), where the lab layouts reach 1.12. Still short on both: 16to16, 24to24 (the far
consumers), blubay/bluchain (about 2.95 to 3.00 of 3.20), efbay 0.73 of 0.95, pmbay/pmchain
0.75 of 1.02, engmod's `eng_a` 1.22 of 1.57; 0 where a net fails to route: pubay, puchain
(main: `green3|plastic`; branch: `acid`) and rfbay, rfchain (`lube`) on both.

One finding in the default policy: at rounds 1 to 3 the hands step (minimize) lowers every
short hand to the plain inserter wherever the rate model's flow lets it (pmchain: 72 of 72),
and the judge then reads pmchain at 0.28 of 1.02. The hands step sizes to the rate model's flows
and the judge asks at nominal speed (A2), so the default build's hands can fall short of its own
ask table. Round 4 (maximize) gives 0.76.

## Admission and C5: the four short hourglass cases

Admitting layouts: 8to8, 16to4, 4to16, uneven, wall laid by main; 16to16, 24to24, 32to32 laid by
the branch with width on, 32to16 by the branch with every rung on (all judged at asks offline but
32to16). Main's m2m layouts of the four are kept in `candidates/main-m2m.*` with their oracle rows.

| Case | Layout | Oracle, short ends (got of ask) | Offline judge there |
|---|---|---|---|
| 16to16 | branch | c14 1.29, c15 0.00 of 1.4; drivers p1 0.31, p2 1.02 of 1.4 | 1.4 each: C5 gap |
| 24to24 | branch | c0 1.00, c23 1.18 of 2; p9, p10 1.54 of 2 | 2.0 each: C5 gap |
| 32to16 | branch, every rung | c0 1.92 of 4 (c15 4.00) | c0 4.0, c15 3.75: C5 gaps both ways |
| 32to32 | branch | c0 1.00, c12 1.84, c31 1.18 of 2 | 2.0 each: C5 gap |
| 16to16 | main m2m | c0 0.49 of 1.4 | c0 0.50: agrees |
| 24to24 | main m2m | c15 1.44, c23 0.42 of 2 | c15 1.5, c23 0.0 |
| 32to16 | main m2m | c9 2.66, c13 3.42, c14 2.62 of 4 | c9 2.5, c14 3.0 |
| 32to32 | main m2m | c3 0.00, c12 1.24, c24 1.09 of 2 | c3 0.5, c12 0.75 |

On main's layouts the judge and the oracle mostly agree on which ends are short; on the branch's
layouts the judge calls them met and the oracle does not.

What each test showed (the lead's order):

1. **Measurement.** Warm 4x longer (480 s): 16to16 identical (c15 0.00, c14 1.30), 24to24 c23
   1.17, 32to32 c0 1.39 and c31 1.17, 32to16 c0 2.91. Not a start-up deficit for 16to16, 24to24
   or c31; 32to32's c0 and 32to16's c0 still rise with warm, not settled. With `supply="free"`
   (capped sinks) all four branch layouts pass. So the branch layouts carry the total but cannot
   carry specific drivers' figures to specific consumers. The smelter stack was the one warm-up
   case: short after 600 s (box2 0.82, box3 0.92), at its asks after 2400 s (now `warm_s` in its
   `build.json`).
2. **The layout as written.** The written layouts are the branch's routes plus poles and a grown
   frame; `place` revived everything and `measure` ran (it refuses a placement with dark
   entities). Not compared entity by entity against an unwritten branch run: not done.
3. **The judge, 16to16 c15 (confirmed with `inspect`).** p0, p1, p2 drop on the right lane of a
   short trunk (x 10 up to row 8, east to x 26, down to c2: belts `~plates/b6..b27`). The main
   collector's items run on its left lane. That right lane's only exits are c0, c1, c2's
   inserters (`~plates/i0..i2`); it ends at splitter `~plates/s2` into c2's hand. The judge splits
   each of those inserters 0.7 from each lane, so the right lane drains at 4.2/s and p0..p2 put on
   their 1.4 each. In the game the inserters take whatever passes, mostly from the full left lane:
   `inspect` shows p1's hand `~plates/li1` "waiting_for_space_in_destination" on `~plates/b6`
   (lanes 4 and 3 items), and c0..c2's hands "waiting_for_source_items". The right lane backs up,
   p1 and p2 put on 0.31 and 1.02, and the 1.47/s they cannot place is missing at the far end of
   the collector: c15 0.00, c14 1.29 (`~plates/b54` empty). Judge fault (C5): it assumes a
   consumer's inserter drains the lanes in whatever split the solver needs. Also a reach finding:
   p1's items reach only c0..c2 (the branch relaxes N3's reach for wide nets).
   **24to24 and 32to32 c0 at exactly 1.00 (unverified, by the judge's flows):** c0 has one
   inserter `~plates/i0` on `~plates/b16`; the judge feeds its right lane 1.0 from p0's hand
   `~plates/li0` and 1.0 through splitter `~plates/s0`. The oracle's 1.00 matches p0's hand alone,
   so the splitter half most likely sends nothing there in the game. Next check: `inspect`
   `~plates/s0` and `~plates/b16`'s lanes.
4. **32to16: which is right.** The oracle: c15 4.00 (both its hands deliver), c0 1.92 rising to
   2.91 with a longer warm. The judge's c15 figure (i31 fed 1.25 by `b79`'s right lane) is wrong
   in the game; its c0 (`i0` 2.5 + `i1` 1.5 via splitters `s3`, `s5`) is too high. The oracle is
   the record; c0's figure needs a settled window (the oracle's `warm="settle"` when it lands).

None of the four is admitted at any layout either toolkit lays. They stay as candidates; their
asks are unchanged.

**Later, with `warm="settle"` (oracle `85e5361`..`7dd5607`) and `inspect`/`flow`:**

- 24to24 and 32to32 c0, now confirmed: `~plates/s0` (x 11, y 10.5, facing north) has
  `output_priority: right`. Its left output `~plates/b64` (24to24; `~plates/b80` in 32to32) feeds
  the trunk `~plates/b0..b16` to c0. `flow` over 30 s after a 120 s warm: b64 0.0, b0 1.0, b16 1.0
  items/s (24to24); b80 0.0, b0 1.0, b16 1.0 (32to32): c0 gets p0's hand `~plates/li0` alone. The
  judge sends 1.0/s out of s0's left half. In the game that half carries nothing until the right
  output backs up, which takes 10 to 15 game minutes: settled with 180 s windows, 24to24 c0 reads
  1.889 (start tick 54,600) and 32to32 c0 is met (start tick 65,400). So the judge's steady state
  is right in the end; the slow fill is the finding. **Oracle finding:** with 60 s windows `settle`
  stopped 32to32 after 3 windows with c0 at 1.00 (two windows agreed on the plateau before the
  spill), so "settled" can mean "flat for two windows" on a layout that is still filling.
- 32to16 c0 at 8x warm (960 s): 2.911; `settle` (180 s windows): 2.911 after 6 windows. It is
  settled, not rising: c0 is really short, with p6 and p7 putting on 1.46 of 2.
- The persistent shortfalls after settling: 16to16 c15 0.00 (p1 0.30, p2 1.00), 24to24 c23 1.17
  (p9 1.55, p10 1.53), 32to32 c31 1.18 (p9, p10 1.54), 32to16 c0 2.91 (p6, p7 1.46). Each is a
  pair of producers that cannot put on their rate and a consumer at the far end that misses it.
  For 24to24: the judge loads the right lane of `~plates/b69`/`b70` (x 10.5, y 24.5, 23.5) to
  exactly its 7.5/s (p9 and p10 through `~plates/s11`, plus 0.5 from p8's hand `~plates/li22`); the
  game moves 11.3 items/s over those tiles (both lanes; `flow` has no lanes), the judge 9.5. Which
  lane holds the surplus needs a per-lane reading: **wanted from the oracle: `flow` per lane**
  (items entering lane 1 and lane 2 of a tile over a window).

## Judge against oracle (C5)

One row per fault: where the main judge (`fkcore.routed.solve` on `fkcore.throughput`) and the
oracle part, on the corpus layouts.

| # | Case | Element (.fkp key) | The judge assumes | The game does (call) | Judge code |
|---|---|---|---|---|---|
| 1 | hourglass-16to16 (branch layout) | `~plates/i0`, `i1`, `i2` (c0..c2's hands) picking from `~plates/b24..b27`, whose right lane (from p0..p2 via `~plates/b6`) dead-ends at `~plates/s2` | each hand takes 0.7/s from each lane, so the right lane drains 4.2/s and p1, p2 put on 1.4 each | the hands take mostly the full left lane; the right lane backs up: `inspect` `~plates/li1` "waiting_for_space_in_destination", `~plates/b6` lanes 4/3; `measure` p1 0.30, p2 1.00, c15 0.00 | an inserter's pick split across the two lanes of its pickup belt: `throughput._solve_item` (the even/needed split at a node's inputs), the pickup edges from `lanes.build` (`via == "pickup"`) |
| 2 | hourglass-24to24, 32to32 (branch) | splitter `~plates/s0`, `output_priority: right`, left half to `~plates/b64` / `~plates/b80` | 1.0/s out of the non-preferred half from the start: the solver's steady state | 0.0/s for 10 to 15 game minutes, then the spill (`flow` b64 0.0 at 120 s warm; c0 met when settled) | a splitter half's share under an output priority: `throughput` (splitters, "fills its preferred output first"; the backward pass's acceptances). Right in steady state; the gap is time to steady state, which no judge figure carries |
| 3 | hourglass-24to24 (branch) | right lane of `~plates/b68..b70` (x 10.5, y 25.5..23.5) after `~plates/s11` and `~plates/li22` | that lane at exactly 7.5/s (full yellow lane) with p9, p10 at 2.0 and p8's hand adding 0.5 | p9, p10 put on 1.55, 1.53; the tiles carry 11.3/s against the judge's 9.5 (`flow`, per tile) | a lane fed partly by an inserter reaching its full 7.5/s: lane capacity in `lanes.build` / `lanephys`; not proven per lane (needs per-lane `flow`) |
| 4 | hourglass-32to16 (branch, every rung) | c15's hands `~plates/i30` (2.5), `~plates/i31` fed 1.25 by `~plates/b79`'s right lane | c15 3.75 of 4 | c15 4.00 (`measure`, settled) | as 1 (pick split); the judge's own short end is not short in the game |
| 5 | hourglass-32to16 (branch, every rung) | c0's hands `~plates/i0` (2.5), `~plates/i1` (1.5 via `~plates/s3`, `s5`) | c0 4.0 | c0 2.91 (settled); `flow`: `~plates/b16` 3.70, `~plates/b20` 0.70 against the judge's 3.75 and 1.5, so i0 takes about 2.2 and `~plates/s3` sends b20 about half | a fast hand at hand 1 picking from a moving belt rated at its chest-to-chest 2.5/s (`lanes.inserter_rate`), and the split at `s3` (`throughput`) |
| 6 | chain-puchain, bay-pubay | Buffer `puchain/pick` (`pick = Buffer @(136, 2)`, the chain's last stop before port `chips`) | a sink that asks INF and a source that offers INF of processing-unit at once; the solver feeds its demand from its own supply (1,000,002/s "delivered") and nothing reaches `chips`: PU reads 0.00 | the lab measured 4.8 PU/s a bay through the same buffer | `routed._ends` (a sink with `drain=None` asks INF; `m.source` adds INF supply on the same node) |

On main's own layouts of the four cases the judge and the oracle agree on which ends are short
(16to16 c0 0.50 and 0.49), so faults 1 to 5 are on what the router branch lays: wide nets
with several trunks, lanes fed by different producers, priority splitters.

**PU at 0.00 offline (the lead's question 5):** the processing units pass through the Buffer
`puchain/pick` on their way to the out port, and `routed._ends` models a Buffer as an unbounded
sink and an unbounded source of the same item on one node, so the flow solver satisfies the
buffer's demand from its own supply and none of the 2.2/s reaches `chips` (fault 6). Only
`bay-pubay` and `chain-puchain` hold a Buffer.

## Bays, chains, mods: triage

Lab builds 11-06..11-08 (toolkit 3.x, `lab.build.fkb`: hands maximize, tier maximize, express
belts, bulk inserters) on a force with hands 4 and bulk 12 (`out/force.json`). Every one of the
34 lab builds below elaborates on main with its own `lab_feed.fkp` (0.0 to 1.0 s). The admitting
layout is the lab's `lab_feed.fkp`: the design's own entities and poles, no stand-ins (those were
written into the world by `standin.feed`). Rates: the plan's product rate, the inputs by
`fkcore.plan.plan` (asm 3, electric furnace, prod 2), science at 1000/60 a colour.

The Oracle column below is the first pass (12-07, oracle `7dd5607`, 2 h unsettled windows); the
current figures, all settled, are in the bay-family table further down.

| Lab build | Entry | Judged on the lab layout (of asked) | Route on main (of asked) | Oracle |
|---|---|---|---|---|
| bay_redbay | bay-redbay | 8.80 each of 8.33: met | 5.77 (0.69) | waits (as chain-redchain) |
| bay_grnbay | bay-grnbay | 7.51 (0.90) | 3.56 (0.43) | waits |
| bay_blubay | bay-blubay | 2.21 (0.53) | 2.21 (0.53) | waits: fluid gas, sulfur hub port |
| bay_purbay | bay-purbay | 0.71 (0.34) | 0.71 (0.34) | waits |
| bay_yelbay | bay-yelbay | 6.44 (0.77) | 6.44 (0.77) | waits |
| bay_pubay | bay-pubay | 0.00 | 0.00; nets green3/plastic fail | waits: fluids |
| bay_ldsbay | bay-ldsbay | 5.66 of 3.4: met | 2.08 (0.61) | waits: fluid |
| bay_rfbay | bay-rfbay | 0.87 (0.39) | 0.87; lube fails | waits: fluids |
| bay_pmbay | bay-pmbay | 1.51 (0.69) | 1.18 (0.54) | waits: fluid |
| bay_efbay | bay-efbay | 0.73 (0.33) | 0.34 (0.15) | waits: fluid |
| redchain | chain-redchain | 8.80 of 8.33: met | 5.77 (0.69) | **8.333: met, but did not settle in 2 h** |
| grnchain | chain-grnchain | 7.51 (0.90) | 3.56 (0.43) | 7.25 (0.87), not settled |
| bluchain | chain-bluchain | 2.21 (0.53) | 2.21 | 0.00: port `sulfur_in` not fed (oracle: "no belt end of the layout at the port's edge (104, 64)"); census: 12 assemblers short of an ingredient, 34 full output |
| purchain | chain-purchain | 0.71 (0.34) | 0.71 | 1.15 (0.55), not settled; hub items EF and PM taken at 0.20/s each |
| yelchain | chain-yelchain | 6.44 (0.77) | 6.44 | 6.53 (0.78), not settled: judge and game agree |
| puchain | chain-puchain | 0.00 (C5 fault 6) | 0.00; green3/plastic fail | **2.25: met, but did not settle in 2 h** (fluid ports fed) |
| rfchain | chain-rfchain | 0.87 (0.39) | 0.87; lube fails | 0.87 (0.39), not settled: agree |
| pmchain | chain-pmchain | 0.76 (0.69) | 0.59 | 0.74 (0.67), not settled: agree |
| engmod | mod-engmod | 0.89 each of 1.68 (0.53) | 0.89 | eng_a 1.47, eng_b 1.22 (0.87, 0.72), not settled |
| redmod | mod-redmod | r_a 3.20, r_b 2.08 of 2.52 | r_a 2.57, r_b 2.08 | r_a met, r_b 2.07 (0.82), not settled |
| bay_acidbay, bay_grncbay, bay_oilbay, bay_plasbay, bay_redcbay, bay_steelbay, bay_sulfbay | none | - | - | rates not derivable: not in MEGABASE-PLAN's table; `bays/*.json` notes give only measured or "~" figures (acid 3.1 barrels/s measured, sulfur 14.4 measured, oil 5.1 + 0.47 measured, plastic "~12/s per chain", red circuits "~6.9/s each", steel "~5/s each", green circuits none) |
| acidmod, grncmod, oilmod, plasmod, steelmod, sulfmod | none | - | - | the same: components of the key-material bays; oilmod also has no `lab_feed.fkp` |
| efchain | none | - | - | no lab build alone (only inside bay_efbay) |

The judged figures are of the lab's own layouts by today's judge; several are far under the
plan (purple 0.34, EF 0.33, RF 0.39) and the lab measured some of these chains short too
(MEGABASE-PLAN section 3: purple 0.9/s ramping, blue 3.0/s before fixes). PU at 0.00 offline
(the lab measured 4.8/s) is a judge fault: the Buffer `puchain/pick` (C5 fault 6); the oracle measures
the PU chain at its 2.25/s.

Rates worth the lead's eye: LDS takes the plan's current 3.4/s (section 1: the built bay measured
3.7/s against the 6.7/s first wanted, then the plan went to four bays at 3.4). The PU and LDS
chains each take copper on two ports; the plan gives the chain's total, split here by the nominal
copper need of the furnaces each port feeds (P1: a sole driver supplies its net's need): PU
33.2 : 14.4, LDS 32.7 : 15.9. EF needs 100 iron ore/s a bay by the plan: more than its two
express ore belts carry (90/s).

**The bay family in the oracle (12-08, oracle on main `10ea3d4`: `settle` over three-window
means, side-entered ports fed, the fluid-box fix).** Research all (hands 4/12, belt stack 4),
derived drivers free, consumers capped, `warm="settle"`, 60 s windows. All 20 settled (7 to 46
windows), 6 min 30 s of wall time together. Every `admitted.json` of this family comes from that
run; the earlier ones (fixed warm, and a `7c1a410` run) were cleared first.

| Entry | Ask (each out) | Oracle (each out) | Full speed of the last machines | Reading |
|---|---|---|---|---|
| bay-redbay | 8.333 | met | 17.607 for two | **admitted** |
| bay-pubay | 4.5 | met | 5.177 | **admitted** (the judge reads 0: fault 6) |
| bay-ldsbay | 3.4 | met | 6.01 | **admitted** |
| chain-redchain | 8.333 | met | 8.804 | **admitted** |
| chain-puchain | 2.25 | met | 2.588 | **admitted** (the judge reads 0: fault 6) |
| bay-grnbay | 8.333 | 7.33, 7.35 | 15.025 for two | design-bound |
| chain-grnchain | 8.333 | 7.34 | 7.513 | design-bound |
| bay-yelbay | 8.333 | 6.45, 6.47 | 12.879 for two | design-bound |
| chain-yelchain | 8.333 | 6.43 | 6.439 | design-bound |
| bay-rfbay | 2.25 | 0.87, 0.87 | 1.919 for two | design-bound, 9% lost |
| chain-rfchain | 2.25 | 0.86 | 0.960 | design-bound, 10% lost |
| bay-pmbay | 2.2 | 1.51 | 2.037 | design-bound, 26% lost (route, as pmchain) |
| chain-pmchain | 1.10 | 0.75 | 1.019 | design-bound, 26% lost (route: the starving nets below) |
| bay-purbay | 2.083 | 1.12, 1.12 | 3.571 for two | design-bound, 37% lost (route, as purchain) |
| chain-purchain | 2.083 | 1.12 | 1.785 | design-bound, 37% lost (route) |
| bay-blubay | 4.167 | 2.98, 3.00 | 6.397 for two | design-bound, 7% lost |
| chain-bluchain | 4.167 | 3.00 | 3.199 | design-bound (fed now), 6% lost |
| bay-efbay | 2.2 | 0.73 | 0.95 | design-bound (fed now), 23% lost |
| mod-engmod | 1.68 | 1.21, 1.21 | 2.834 for two | design-bound, 15% lost |
| mod-redmod | 2.52 | r_a met, r_b 2.08 | 5.282, split 3:2 | `r_b` design-bound per end |

"Lost" is the oracle against the last machines' full speed: what the design could make and the
layout does not deliver; over 5% it is route work (pm and pur traced below). **bluchain and efbay,
now fed:** both design-bound (3.20 of 4.17, 0.95 of 2.2), with 6% and 23% lost on the way.

**History:** redchain and puchain were first admitted at a fixed warm read from per-window data
(600 s and 900 s; the asked end stopped moving after 120 s and 180 s). Since `10ea3d4` both are
admitted on `settle`, and `warm_s` is gone from their `build.json`.

**Short chains: design or route (the lead's question).** The rate model's full-speed output of
each chain's last machines (`rates.solve` on `rates.open_ports(flat)`: modules and beacons as the
source writes them, unlimited inputs) against the ask:

| Entry | Ask | Last machines at full speed | Oracle | Reading |
|---|---|---|---|---|
| chain-yelchain | 8.333 | 14 assemblers, 6.439 | 6.53 | design-bound: the machines cannot make the ask |
| chain-rfchain | 2.25 | 6, 0.960 | 0.87 | design-bound |
| chain-pmchain | 1.10 | 5, 1.019 | 0.74 | design-bound at the last stage (7% short); a further 0.28 lost below it, not classified |
| chain-purchain | 2.083 | 4, 1.785 | 1.15 | design-bound at the last stage; a further 0.64 lost below it, not classified |
| chain-grnchain | 8.333 | 14, 7.513 | 7.25 | design-bound |
| chain-bluchain | 4.167 | 12, 3.199 | 0.00 (port unfed) | design-bound, and waits on the sulfur port |
| mod-engmod | 1.68 + 1.68 | 9, 2.834 for both ports | 1.47 + 1.22 | design-bound (2.83 of 3.36) |
| mod-redmod | 2.52 + 2.52 | 10, 5.282 | r_a met, r_b 2.07 | design-bound per end (corrected 12-08, below): RedPair puts 3 RedB cells on `r_a` and 2 on `r_b` |
| chain-redchain, chain-puchain | 8.333, 2.25 | 8.804, 2.588 | met | admitted |

The plan's rates come from the 1000 SPM target; these chains were built smaller (the lab measured
several of them short, MEGABASE-PLAN section 3). A design-bound entry fails C2 at any routing. The
asks are left as the plan states them (C4); whether such an entry stays a candidate with more
machines, or leaves the corpus, is the lead's and Rory's call. The same reading applies to their
bays (two chains each).

**Oracle findings for the oracle agent (not patched here):**
- Fixed on main (`7c1a410`, `10ea3d4`): `settle` on the asked rows over three-window means (it
  had compared machine rows, which jitter, and 8 of 10 chains never settled); ports entered from a
  belt's side or at a turn (efbay's iron, bluchain's sulfur); a fluid-box read that crashed pubay
  and rfbay.
- **`settle` can stop on a plateau** (32to32 c0, above).
- **A port with no belt end at its edge is not fed**: bluchain's `sulfur_in`, `sulfur | sulfur`
  at (104, 64). The lab fed it; the oracle lists it as "no belt end of the layout at the port's
  edge". Needs a look at where the lab's layout puts that belt.
- Fixed since: internal open belt ends (`7dd5607`); fluid ports (`42d4d2c`).
- Two-item ports are not fed yet (none in the corpus's entries).
- The force: layouts sized for hands 4/12 run at `research="all"` (hands 4/12, belt stack 4).
  No corpus layout has a stack inserter, so belt stacking does not change any of them.

## Open cases traced (12-08)

**hourglass-32to16 c0 (judge 4.0, game 2.91).** c0 has two hands. `~plates/i0` picks from
`~plates/b16` (x 26.5, y 8.5); `~plates/i1` picks from `~plates/b20` (x 28.5, y 6.5), which is fed
from the rest of b16's flow through `~plates/b17`, `b18` and splitter `~plates/s3`. `flow` after
960 s warm: b16 3.70/s (judge 3.75), b20 0.70/s (judge 1.5). So i0 takes about 2.2/s (2.91 less
i1's 0.70), where the judge rates it 2.5/s; and `s3` sends b20 about half of what reaches it,
where the judge sends it all of it. Two judge faults on one end: a fast hand at hand size 1
picking from a moving belt is rated at its chest-to-chest 2.5/s, and the splitter's split. (Fault
5 in the C5 list; 2.2 is by difference, not a direct reading of i0.)

**bay-efbay 0.00.** `census` after 1800 s: 46 of 58 furnaces "no_ingredients", 16 assemblers
short. The oracle did not feed the iron ports: `s2n` and `s2s` are "no belt end of the layout at
the port's edge (3, 12)" and "(3, 76)". The lab layout's belt inside those ports
(`~bay_efbay/s2n_/b0` at 4.5,12.5 and `s2s_/b0` at 4.5,76.5) runs south along the edge, so the
port enters it from the side: a side-entered port belt. bluchain's `sulfur_in` is a different
case of the same message: today's elaboration puts the port at (104, 64), and the lab's belt
`~bluchain/sul/b0` is at (104.5, 63.5), one row off (the port moved between the 3.x lab build and
today's toolkit). Both are for the oracle agent; neither is a design shortfall.

**chain-pmchain's upstream loss (0.28).** Per recipe, one 60 s window after 1800 s (`inspect`
per machine): plastic 4 of 4 "full_output", copper cable 3 of 8 full; red circuits 2 of 10 and
productivity modules 1 of 5 "item_ingredient_shortage"; 0.72 modules/s. The intermediates are made
in surplus and a consumer machine still starves: a route (distribution) cause, work for the
rounds, on top of the 7% the last stage is short by design.

**chain-purchain's upstream loss (0.64).** Iron plates: 8 of 18 furnaces "full_output"; the one
iron-stick assembler "item_ingredient_shortage" (2.23 crafts/s); rails 1 of 2 short; steel 7 of 20
full. Iron is there and does not reach the stick assembler: a route cause, on top of the
last stage's 14% design shortfall.

**The starving nets, for the router agent (12-08, oracle `7c1a410`, `inspect` at three samples
600 ticks apart after `settle`; a machine listed was short in 2 or 3 of them):**

- chain-pmchain. Net `pmchain/cu1` (copper plates from the furnace stack `cua` to the
  green-circuit stacks `ga` and `gb`, on one belt with `pmchain/fe1`, iron): the copper-cable
  assemblers of `ga`'s cells 0 and 1 (`pmchain/ga/0/c/m0`, `pmchain/ga/1/c/m0`) starve on their
  cells' copper (`pmchain/ga/0/cu`, `ga/1/cu`), and so do the circuit assemblers beside them
  (`ga/0/g/m0`, `ga/1/g/m0`), while 5 cable assemblers elsewhere stand full. Downstream, net
  `pmchain/green1` (`ga` to RedPair) runs short: red-circuit assemblers `rp/red/1/r1`, `rp/red/2/r1`,
  `rp/red/2/r2` starve, and through net `pmchain/redc` the module assemblers at the far end of the
  `prod` stack (`prod/3/u/m0`, `prod/4/u/m0`). Plastic (2 of 4) stands full.
- chain-purchain. Net `purchain/sticks` (one stick assembler `stick/0` to the RailLines `r1`, `r2`)
  and net `purchain/rails` (the RailLines to the pack stack): rail assembler
  `r1/rail/0/u/m0` (stone, steel, sticks) and the last pack assembler `p/3/u/m0` starve, while 8
  iron furnaces and 7 steel furnaces of the RailLines stand full. The stick assembler takes its
  plates on net `purchain/fs` from the stack `fes`, the third consumer of the ore net
  `purchain/fe_` after `r1` and `r2`; that `fes` is short of ore is likely and not read.

**mod-redmod's uneven split (corrected).** The element is the design, not a route: `RedPair`
(`redpair.fk`) is `red = Stack<cell=RedB, n=3>` on `r_a` and `red2 = Stack<cell=RedB, n=2>` on
`r_b`. The 5.28/s of its 10 assemblers splits 3:2, about 3.17 and 2.11, and the judge (3.20, 2.08)
and the game (r_a met, r_b 2.07) agree. My asks give each port half (2.52), from bluchain's "each
module output feeds one stack"; RedPair's stacks are not equal, so `r_b` is design-bound at
2.11 and `r_a` has room. The README says so; the asks are unchanged.

## Design-bound entries: modules, beacons, and the lowered asks (Rory 12-08)

Rory: "is it missing upgrades or modules maybe?" and "otherwise lower the ask is the solution I
think". The plan's setup (`lab-session\mega_calc.py`, prod2b) is productivity module 2 in every
machine that takes it and 8 speed-2 beacons each. Per entry: (a) the source writes `Asm3` /
`EFurn` / `Chem` with `modules=productivity-module-2` and `Beacon` with `modules=speed-module-2`
(`pucells.fk`), one to three Beacons a cell; (b) the layout holds exactly that (counted from the
`.fkp` configs: 4 prod2 in every last machine that takes them, every beacon 2 speed2; beacons in
reach counted by each beacon's 3-tile supply area over the machine's tiles); (c) the oracle at
`research="all"` (`inspect` on a sample last machine and a beacon): the modules present and the
game's own speed and productivity bonus. Inspected at placement, before any tick, so the status
reads "no_power" there (the measurements run them).

| Entry | Last machines | Source and layout: modules a machine | Beacons in reach (layout) | Oracle, a sample last machine | Plan prod2b: machines for the plan rate | Full speed = new ask | Oracle at the new ask |
|---|---|---|---|---|---|---|---|
| chain-yelchain | 14 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.71), 2 speed2 each | 4 prod2, speed +87%, prod +24% | 11.96 for 8.333/s | 6.439/s | **admitted** |
| chain-rfchain | 6 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.67), 2 speed2 each | 4 prod2, speed +87%, prod +24% | 9.23 for 2.25/s | 0.96/s | 0.86 (0.90) |
| chain-grnchain | 14 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.71), 2 speed2 each | 4 prod2, speed +87%, prod +24% | 10.25 for 8.333/s | 7.513/s | **admitted** |
| chain-pmchain | 5 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.60), 2 speed2 each | none (the recipe takes none), speed +127% | 3.72 for 1.1/s | 1.019/s | 0.75 (0.74) |
| chain-purchain | 4 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.50), 2 speed2 each | 4 prod2, speed +87%, prod +24% | 2.99 for 2.083/s | 1.785/s | 1.13 (0.64) |
| chain-bluchain | 12 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.67), 2 speed2 each | 4 prod2, speed +87%, prod +24% | 10.25 for 4.167/s | 3.199/s | 3.00 (0.94) |
| mod-engmod | 9 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.56), 2 speed2 each | 4 prod2, speed +87%, prod +24% | 6.89 for 3.36/s | 2.834/s | eng_a 1.22 (0.78), eng_b met |
| mod-redmod | 10 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.60), 2 speed2 each | 4 prod2, speed +116%, prod +24% | 6.2 for 5.04/s | 4.633/s | **admitted** |
| bay-yelbay | 28 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.71), 2 speed2 each | 4 prod2, speed +87%, prod +24% | 23.93 for 16.667/s | 12.88/s | **admitted** |
| bay-rfbay | 12 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.67), 2 speed2 each | 4 prod2, speed +87%, prod +24% | 18.46 for 4.5/s | 1.919/s | 0.86, 0.86 (0.90) |
| bay-grnbay | 28 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.71), 2 speed2 each | 4 prod2, speed +87%, prod +24% | 20.51 for 16.667/s | 15.03/s | **admitted** |
| bay-pmbay | 10 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.60), 2 speed2 each | none (the recipe takes none), speed +127% | 7.45 for 2.2/s | 2.037/s | 1.51 (0.74) |
| bay-purbay | 8 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.50), 2 speed2 each | 4 prod2, speed +87%, prod +24% | 5.98 for 4.167/s | 3.571/s | 1.12, 1.12 (0.63) |
| bay-blubay | 24 assembling-machine-3 | 4 prod2 | 2..3 (mean 2.67), 2 speed2 each | 4 prod2, speed +87%, prod +24% | 20.51 for 8.333/s | 6.397/s | 2.98, 3.01 (0.93, 0.94) |
| bay-efbay | 2 assembling-machine-3 | 4 prod2 | 1..1 (mean 1.00), 2 speed2 each | none (the recipe takes none), speed +90% | 2.48 for 2.2/s | 0.95/s | 0.73 (0.77) |

**Answer to Rory's question:** no module is missing. Every last machine holds every productivity
module its recipe takes (modules and electric furnaces take none, which the game confirms), every
beacon holds its two speed modules, and the game's bonuses match. What differs from the plan is
the beacons: these cells put 2 to 3 beacons in reach of a machine (efbay's 1), where prod2b counts
8; at prod2b the plan's rates would take the machine counts in the table. That is how the designs
were drawn, not a layout or oracle fault, and research adds nothing on these recipes (the game's
productivity bonus is the modules' 24% exactly). So each ask is lowered to what its design makes
at full speed; the inputs are scaled by `fkcore.plan.plan` at the new rate; each README states
the plan's figure and why the entry's differs (`corpus/_make/bays.py` `LOWERED`). mod-redmod:
only `r_b` is lowered (RedPair's 2 of 5 stacks, 2.1128/s); `r_a` keeps the plan's 2.52. mod-engmod
splits 5:4 by its stacks (`e1` 5 cells on `eng_a`, `e2` 4 on `eng_b`).

**Re-admitted at the lowered asks** (`--jobs 4`, 88 s, oracle on main `ed49d04` via this branch):
5 more admitted (chain-yelchain, chain-grnchain, bay-yelbay, bay-grnbay, mod-redmod), **18 of 32
in all**. The other ten lose more than 5% on the way and stay as router cases: pmchain/pmbay 26%,
purchain/purbay 37% (the starving nets above), efbay 23%, engmod's `eng_a` 22%, rfchain/rfbay 10%,
bluchain/blubay 6 to 7%. C4 says asks are never lowered to make a release pass; these were lowered
by Rory's decision because the designs cannot make the plan's figure at full speed, which is a
different reason, and the READMEs keep the plan's figure.

## The source carries every figure; the new judge against the oracle (12-08, main `9828793`)

**A5 in the entries.** Every bay, chain and mod now writes `rate=` on its top module's port lines
(the language takes it after the side: `port out_a : out automation-science-pack @s61
rate=8.3333/s`), in the entry's copy of that module's file (`corpus/_make/bays.py`
`write_port_rates`); the balancers write `rate=15/s` on their eight ports. `steps.asks` on each
design now gives asks.json's figure at every end of all 32 entries, drivers included
(`corpus.table_against_asks`; `tests/test_corpus.py` `test_the_source_carries_every_figure`,
SPEC A3, A5). asks.json's `stated` keeps its meaning for the oracle (false: supplied freely),
though the source now states the in-ports' figures too.

**C3 and a source change that moves no tile.** No `layout.fkp` changed (the generator copies the
lab's file byte for byte; `git diff` shows no layout), so every `admitted.json`'s
`layout_sha256` still matches and the admissions stand: C3 re-measures on a game version change,
and C2 admits a layout, so a source edit that leaves the layout identical leaves the record as it
is. `asks_sha256` differs only where asks.json changed, which it did not here.

**`tools/judge_corpus.py` over the 32 (19.6 s), the verdict against admission:**

| | admitted | not admitted |
|---|---|---|
| judge: complete | 12: balancer-4x4, balancer-4x4-rory, bay-redbay, bay-yelbay, chain-redchain, chain-yelchain, hourglass 8to8, 16to4, 4to16, uneven, wall, smelter-stack | 3: hourglass 16to16, 24to24, 32to32 |
| judge: short | 6: bay-grnbay, bay-ldsbay, bay-pubay, chain-grnchain, chain-puchain, mod-redmod | 11: bay-blubay, bay-efbay, bay-pmbay, bay-purbay, bay-rfbay, chain-bluchain, chain-pmchain, chain-purchain, chain-rfchain, mod-engmod, hourglass-32to16 |

The verdict agrees with the oracle on 23 of 32.

- **Complete but not admitted (3):** the judge faults already listed (C5 faults 1 to 3, the
  branch's layouts of 16to16, 24to24, 32to32).
- **Short but admitted (6):** the verdict grades every net at nominal speed (A2), the internal ones
  too, while the corpus asks only at the product ends. grnchain: net `grnchain/fe` "its consumers
  carry 19.9/s of 25.6/s together" (the iron its machines would take at full speed, more than the
  pack rate needs); ldsbay and redmod: plastic nets `.../p/` at 2.88 of 4.66/s; pubay and puchain:
  the Buffer (fault 6) and an `unrated-end` finding. These are not wrong figures for those nets,
  but the verdict is not C2's question: a design whose product ends meet their asks reads short
  because an inner net cannot carry what its machines would draw flat out. One more:
  mod-redmod's `r_b` is "design-bound: the net's drivers supply 2.08/s and redmod/r_b asks
  2.11/s". The judge's supply is 1.5% under the rate model's 2.1128 that I lowered the ask to;
  the oracle measured 2.08, inside C2's 5% but under A7's 99%.
- **Short and not admitted (11):** agree.

## The 13 bay-family designs with no stated rate

What each would need written, and where the plan has a figure. None is derived here (the lead,
12-08): they become entries once a rate can sit on any end (A5) and someone states it.

| Design | End(s) that need a rate | Where the plan has a figure |
|---|---|---|
| bay_sulfbay, sulfmod | `out` (sulfur) | `mega_calc.py 1000 --plan`, hub traffic: sulfur 6.7/s (MEGABASE-PLAN section 1 rounds it to "sulfur 7"); `bays/sulfbay.json` note: 14.4/s measured alone |
| bay_acidbay, acidmod | `out` (sulfuric-acid-barrel) | `mega_calc.py`, hub traffic: sulfuric-acid barrels 3.2/s; note: 3.1/s measured alone |
| bay_oilbay, oilmod | `out`, a two-item port (petroleum-gas-barrel, lubricant-barrel) | `mega_calc.py`, hub traffic: petroleum-gas barrels 30.9/s, lubricant barrels 0.9/s (the plan's barrels "31 full"); note: 5.1 and 0.47/s measured for two OilMods. Needs the two-item end form; oilmod also has no lab layout |
| bay_plasbay, plasmod | `plastic` (plastic-bar) | none: "kept in the hub's storage" for switching; note "~12 plastic/s per chain" |
| bay_redcbay, (redmod is an entry) | `r_a`, `r_b` (advanced-circuit) | none: key material kept in storage; note "~6.9/s each" |
| bay_steelbay, steelmod | `st_out`, a two-item port (steel-plate, iron-plate tap) | none; note "~5/s each" |
| bay_grncbay, grncmod | `g_a`, `g_b` in the mod; the bay's `out` is a two-item port (electronic-circuit, copper-plate tap) | none; no figure in the note |

The input ports of each follow from the output figure through `fkcore.plan.plan`, as for the other
bays. Three outputs have a plan figure (sulfur, acid barrels, the two oil barrels); four have only
a note's estimate or measurement, which C4 does not let the corpus use as an intent.

## SPEC ambiguities met

1. **What an end is, by kind.** A chest is one end named by its instance; its netlist key is
   `p3/c0`, so the tool maps instance and key (`end_names`). A sealed port is one end per port,
   both lanes together; a two-item port needs per-item rows (ruled: `"items"`). A Balancer piece's
   `bal.i0..o3` are not design ends (inside the module). Machines are ends too (SPEC part 1), but
   C2's "every consumer end" can only be measured on open ends; the smelter's 24 furnaces are
   listed under `internal` and covered by the boxes' figures. Which ends C2 means should be
   written. An open belt end inside a layout is an end to the oracle and not to the design.
2. **In and out ports' roles.** An `in` port is a driver of the module's nets (the oracle supplies
   it), an `out` port a consumer (the oracle sinks it): the inside view. Seen from outside they
   are the opposite. N1 should say which.
3. **A4 against a net total.** COMPARE.md and PLAN-SPEC-RELEASE section 5 read 32to16 as "inside
   99%" on the total; A4 asks each end alone too (c15 0.938). The release gate needs one reading.
   `tools/shortfall.short_rows` also only looks at single ends when the total is short, so it
   names nothing on 32to16.
4. **"Within 5%" (C2).** Read as got >= 0.95 x ask with the sink capped at the ask, so above the
   ask cannot happen. Drivers are not judged; stated drivers are metered.
5. **Metered or free drivers change the verdict.** Free supply with capped sinks admits all four
   short hourglass cases (32to16 included); metered supply admits none of them. C2 does not say
   which; the corpus meters what the source states.
6. **Balance in C2.** A balanced net's consumer asks are rates; the balance itself is a property
   of the carriers the judge checks (`balance.split_matrix`) but a run with every input full does
   not show it. Measuring it means feeding one input at a time: not asked of the oracle yet.
7. **N3 chain form with ports.** `net plates width 8 balance: i0..i3 -> bal -> o0..o3` with port
   ends fails on main ("has 1 driver", ribbon `UNREACHED consumer0`; on the branch "cannot reach
   ['g0']"), where the same chain with chest ends routes (`tests/test_balance.py`). The balancer
   entries join the ports to the piece by eight plain nets, so neither writes `balance`.
8. **A5 on ports.** Every bay, chain, mod and balancer figure lives only in asks.json; each bay
   README writes the port lines as they would read with `rate=` (list below).
9. **C4 and rounding.** Ruled: 1000/60 exactly (8.3333, 4.1667, 2.0833 a chain).
10. **Bounds and keep-out are not design.** The hourglass bench routes inside a box and the wall
   case blocks tiles: the wall is a `keep-out` (language), the box a route setting in
   `build.json`. The bench's positions are moved by its margin so the frame has no negative tiles.
11. **Power is not in "layout".** A routed layout has no poles; the tool adds the toolkit's power
   cover before writing. The oracle also adds its own interfaces. C2 does not say whose power is
   tested.
12. **The force is part of the test.** The bays were sized for hands 4/12; the same layout at 1/1
   is a different result. C2/C3 name the Factorio version but not the force; the corpus records
   it per entry and in `admitted.json`.
13. **Warm.** A fixed warm admits or fails the smelter stack (600 s fails, 2400 s passes). C2 needs
   a settling rule; the oracle's `warm="settle"` is coming.

## A5 cases (figures the language cannot carry today)

Every port end of: balancer-4x4 (8), balancer-4x4-rory (8), bay-redbay (6), bay-grnbay (6),
bay-blubay (10), bay-purbay (8), bay-yelbay (5), bay-pubay (11), bay-ldsbay (10), bay-rfbay (8),
bay-pmbay (8), bay-efbay (10), chain-redchain (3), chain-grnchain (3), chain-bluchain (6),
chain-purchain (5), chain-yelchain (4), chain-puchain (6), chain-rfchain (5), chain-pmchain (5),
mod-engmod (3), mod-redmod (6): 150 port ends. Each bay, chain and mod README has its
`port NAME : DIR ITEM rate=R/s @EDGE` lines for when the language takes them, e.g.
`port out_a : out automation-science-pack rate=8.3333/s @s61`. The hourglass and smelter
figures are all on chests and in `design.fk`.

## Merge readiness (12-08)

`main` (4.4.0 and the oracle, `0373725`) is merged in. The whole suite on this branch
(`assessment-20261206\compareullsuite.py`, 6 jobs): 228 modules, 2842 tests, 14 red, the 14
`docs/RELEASE-4.4.md` lists (test_examples_docs 3, test_hull 1, test_design 1,
test_nauvis_terrain 2, test_flow 4, test_drill_cells 1, test_lanes_pairs 1, test_layout 1).
`test_corpus` is green.

## What is not done

- Bays, chains and mods are not admitted: the oracle raises on internal open belt ends, has no
  two-item ports, and fluids landed only at `42d4d2c` (not merged here yet).
- 24to24, 32to32 and 32to16's c0 are diagnosed from the judge's flows only; `inspect` of
  `~plates/s0` and `~plates/b16` is the next step.
- The written branch layouts were not compared entity by entity with a fresh branch run.
- Seven key-material bays and six mods have no entry: no plan rate.

## C5 on the corpus: the admitted layouts, and the other rounds (12-08)

**On the admitted (stored) layouts both judges are within 5% of the oracle on every consumer end**:
`steps.judge` with the `steps.asks` table (`tools/judge_corpus.py`, 0 of every entry's ends over
5%) and `tools/corpus.py`'s `judge_rows` (the figures `corpus.py judge` flags over the ask, for
example ldsbay 5.66 against a sink capped at 3.40, are within 5% once capped at the ask as the
oracle's sink is). That is C5 on the corpus. `tests.test_corpus.JudgeTest` checks it on the
hourglass entries.

**The other rounds: known differences, not defects.** Rory 12-08: perfect judging accuracy is
not a requirement, because the judging procedure was set knowing it won't match the game for every
combination of supplies and active consumers. All four rounds of all 32 entries were built (main
ce9d341) and measured in the oracle once: 128 layouts. The layouts and oracle rows are kept in the
session scratchpad `jc5\L` with `build.py`, `measure.py` and `compare.py`. Gaps over 5%:
`steps.judge` 52 ends on 37 entry-rounds; `judge_rows`, capped at the ask, 33 ends on 23
entry-rounds.

- **G1, 29 entry-rounds (`steps.judge` only): the shortfall is upstream of the end's net.**
  `steps.judge` grades each net alone with its drivers at their figures (A1, A4), so an out port
  reads its full figure while the game is short because an upstream net is short. The verdict
  names that upstream net short. Example: bay-grnbay r1, judge 7.51, oracle 3.55. The rounds:
  - blubay r1, r2, r4; efbay r1-3; grnbay r1-3; ldsbay r1; pmbay r1; pubay r1-2; purbay r1-3;
    redbay r1;
  - bluchain r1; grnchain r1-3; pmchain r1; puchain r1-2; purchain r1-3; redchain r1;
  - engmod r1.
- **G1b, within G1: two rounds with the same net verdicts, one met in the game and one not.**
  The coupled `judge_rows` misses these too:
  - blubay: r3 met, r4 2.97 of 3.2, judge 3.15;
  - efbay: r3 0.667 against judge 0.728, r4 met;
  - grnbay and grnchain r2-r3: 6.8-6.9 against 7.1-7.35;
  - pubay r3: 4.27 against 4.50;
  - purbay and purchain r4: judge 1.652 against 1.78, the judge low.
- **G2, 8 entry-rounds (both judges give the same figure): lane and hand physics on the
  hourglasses.** These are faults 1, 2, 4 and 5 of "Judge against oracle (C5)" above:
  - 16to16 r2-r3: c14 and c15, the pick split across lanes;
  - 24to24 and 32to32 r2: c14 1.5 against 2.0 and c15 0.37 / 0.0 against 0.87 / 0.5 (the
    priority splitter);
  - 32to16 r3: c0 4.0 against 2.91 (a fast hand's rate and the split at s3), c15 3.75 against
    4.0;
  - uneven r1-3: c7 1.15 against 0.98.

The baseline picks a round by the offline judge, so blubay, efbay, 16to16 and uneven are picked
on a round the game finds short (G1b, G2). Each one's admitted layout is another round.
