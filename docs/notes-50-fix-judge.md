# 5.0 review fixes: the unit judge

## Review job: ports in the unit judge

Findings ladder-judge[0..2], empirical[4] and tests-weakened[1] of
`assessment-20261206\review_findings.json` (found at 617c0c7). Branch `claude/router50-fix-judge`,
cut at 4a23ccf. The worktree held an uncommitted `routed.port_flows` change from an engineer who
was cut off; it was checked against the findings, kept, and is commit 62cef12.

### Which findings still reproduced at 4a23ccf

| finding | at 4a23ccf | now |
|---|---|---|
| ladder-judge[1] blue6, a pair port read INF, 22 cell nets at 0.00/s, 28 short lines | yes (28 lines, 22 nets the two judges read differently) | closed, 62cef12 |
| empirical[4] the same on stacks (blue6, `tests\data\stacks\blue.fk` 47-48 lines) | yes (blue.fk 48 lines, 37 nets differ) | closed except one line (below) |
| ladder-judge[2] a net whose only consumer is a port: every climb "0.00 -> 0.00" | yes (module out-port and top-level net into an in-port) | closed, b5c273a |
| tests-weakened[1] a Balancer piece's belts "stand nowhere in the layout", 0.00/24.00 | yes (and the four output nets "its drivers ... stand nowhere") | closed, b48b1bb |
| ladder-judge[0] gleba-flux `tier auto` keeps turbo belts on a 1e6/s phantom | **no**: at 4a23ccf the tier-auto build makes no climb at all on gleba-flux (belts of sk/s the same as effort 0, whole-layout judge unchanged) | not reproducing; no change made |

### What was done (one mechanism: how the unit judge reads its boundary ports and pieces)

1. **`routed.port_flows` counts sides, not nets** (62cef12). A pair port (`t_in : sulfur |
   chemical-science-pack`) sits in two nets of the same cell (`ts`, `tp`); the old count saw 2
   nets and took that for "both sides", so the pack item nothing outside brings was settled as
   INF, poured 7.5/s of packs onto the cell's shared lane and stopped all 11 nets of each cell.
   Now the nets on one side of a port are merged into one balance and a port is two-sided only
   when nets inside and outside its unit hold it. A requester also puts on its nominal (V1's
   utilization), as every other driver does, not its full rate: with the full rate the root unit
   asked 2.00 of plastic and 4.00 of cable through ports whose drivers give 0.75 and 1.50, two
   false design-bound lines on blue6 and stacks/blue.fk that the whole-layout judge does not have.
   No condition added; the `held < 2` count was replaced by the side set.
2. **A boundary port that takes a net's items is one of the net's consumers in
   `UnitJudge.asks/got`** (b5c273a, `flowcut.judge_unit`). The rows `ladder.better` reads now
   exist for a module's output net and a feed into a nested unit, so rung 1 is kept on them
   (2.50 -> 5.00/s) instead of spending the unit's three climbs on "0.00 -> 0.00". A port asked
   INF stays out (an unbounded ask is no rate to judge, as before). New special case: none; the
   ports were already in `j.ports`, they are now also summed into the net's row.
3. **A literal piece's belts are placed when the layout holds them** (b48b1bb).
   `flowcut._unplaced` asked the lane graph for a `(key, "")` machine node; a piece's belt is a
   machine of the net held as lanes, so it read "not placed". It now asks the layout's graph
   (`ctx.g`). `routed._took` reads a consumer the graph holds only as lanes on its lanes, as it
   already did for a bus port (one condition widened, no new path).
4. `tests\test_ladder.py` KeptTest's sizing mock takes the spine's new `of_mall` keyword (both
   KeptTest tests errored with a TypeError at 4a23ccf; they pass again).

### Numbers, before (4a23ccf) and after (b48b1bb)

Route report `short` lines at the default ladder, and nets that a sealed unit's (or the top
level's) judge reads short where the whole-layout judge does not, or the other way round:

| layout | short lines before -> after | nets the judges disagree on before -> after |
|---|---|---|
| agent\docs\examples\blue6.fk | 28 -> 0 | 22 -> 0 |
| tests\data\stacks\blue.fk | 48 -> 1 | 37 -> 0 |
| tests\data\stacks\blue6.fk | 28 -> 0 | 22 -> 0 |
| agent\docs\examples\beacon-cells.fk | 2 -> 0 | 4 -> 4 |
| every other example (25) | unchanged | unchanged |

- blue6 `port_flows`: 4 of 32 port items INF -> 0; stacks/blue.fk 8 of 64 -> 0.
- Module out-port / in-port nets under KeptTest's 40% sizing: "the judge's rate did not rise
  (0.00 -> 0.00/s)", 1 hand, short 2.50/5.00 -> "kept (2.50 -> 5.00/s)", no short.
- Balancer chain (`chests(8, 8, "balance", "Balancer<belts=4>")`): `plates 0.00/24.00 not placed
  ... stand nowhere` -> `plates 23.40/24.00`, and the four output nets' "its drivers ... stand
  nowhere" -> their hand at capacity (5.85/6.00, hand `~plates/i6` 1.20 of 1.50). Those are the
  build's own readings now; whether they are real shortfalls is for the balancer work.
- `tools\route_bench.py --short`: identical before and after (14/20 jobs at full rate; 6
  design-bound roots, 0 router-bound), timings within 0.03 s.
- Tests: `tests\test_unit_ports.py`, 6 tests, 3.6 s; all 6 fail without the three fkcore commits.
  `test_flowcut`, `test_balance`, `test_ladder`, `test_shortfall_rows`: same results as at
  4a23ccf apart from KeptTest (3 failures there before and after: CutTest's
  `test_a_router_hand_at_capacity_is_the_cut`, PieceTest's `test_a_chain_through_a_balancer_balances`
  and `test_lanes_need_the_mixer`; not this job's).

### Left, and why

- **stacks/blue.fk `su:sulfur 0.00/1.00 router-bound: nothing at capacity`.** The top-level net
  `su` lays sulfur on the R lane of the belt into `blue/0/t_in`, whose pair declares sulfur on L
  and packs on R. The whole-layout judge reads 1.00/s (the cell's hand takes both lanes) and has no
  row for `su` at all (its only consumer is a port); the root unit judge reads the port's L node
  and gets 0. Inside the stack the sulfur then rides R with the packs through all four cells. So
  the unit judge is the one that sees a real lane fault (the router did not land a nested pair
  port's item on its lane), but words it badly ("nothing at capacity"). That is the lane search's
  goal for a nested pair port, not the judge's reading; left for the lane-search owner.
- **ladder-judge[0] (INF on loop ports).** Not reproducing at 4a23ccf. The cause stays: a port
  of a loop cell (gleba-flux `sk/s_in`/`s_out`) is unpinned by conservation and still INF (gleba-flux
  218 of 218, gleba-iron 140 of 140), and `ladder.better` would still keep a rise in a
  BIG-saturated rate if a climb were tried there. Not changed, since no build reaches it now and a
  guard would be a new condition with nothing to test it against.
- **Disagreements that are the unit judge's design, not a misreading.** beacon-cells (4),
  bus4ribs (2), busbase (3), plastic-cell (2), gleba-* (11, 16): in each the whole layout is
  short because what reaches the unit's port is short upstream, while the unit judge feeds its
  ports at the design's nominal and finds its own entities fine (e.g. beacon-cells `green/1/cu`
  2.48 of 2.95 whole, 2.95 unit). The unit judge's asks now also include what its out-ports pass,
  so a unit net's ask can be larger than the whole judge's (beacon-cells `cu/0/o` 4.92 against
  1.15); short or met agrees.
- The "None" label on a second cell's port rows (empirical[4]) could not be checked: blue6 has no
  port rows any more.

## Review job: reasons

Findings ladder-judge[3] and ladder-judge[4] of `assessment-20261206\review_findings.json`,
checked again at 90332af with the reviewer's scripts (pointed at this worktree).

**ladder-judge[3] (an off rung's "design" whatever the dry run found): reproduced, fixed in
e2ba1f7.** At 90332af the climb still stopped every row whose next rung is off as `design`.
`ladder.climb` now notes whether any dry-run rung raised the row's rate (`would_do` answers a
third value). Where every rung left on the element's path is off, every one of them was dry-run,
and none raised the rate, the row stops as `router` at that rung, with the dry run's words in its
why ("no rung left would raise it (width is off ...: it lays nothing ...; tier is off: ...)").
A rung that would raise the rate (meet it or carry more) keeps the row `design`, and so does a dry
budget used up before every off rung was asked (untried). No path was removed; it is one condition
on the existing stop, not a new special case.

- Reviewer's 7 x 2/s one-lane net (14/s on one yellow belt, 13.50 got): still `design` at rung
  5. The tier dry run says red would meet it, so the plan's reading holds; the headline is
  unchanged (1 design-bound).
- gleba-iron `st/sp` spoilage 0.00/0.60 (both off rungs lay nothing): `design` at rung 5 ->
  `router` at rung 5. At this head the whole-layout headline reads 15 design-bound, 0 router-bound
  before and after: the whole judge already reads the row design-bound, so the finding's 8/8 split
  (at 617c0c7) no longer reproduces, and only the unit row's reason changes.
- The 35 doc examples (28 route; 7 fail to load, before and after): ladder rows (design 5: 1,
  router 4: 1, router: 1) -> (router 5: 1, router 4: 1, router: 1). The one that moved is gleba-iron's.
- One existing mock test (`test_a_try_that_does_not_raise_the_rate_is_undone`) asserted the old
  reading (width and tier with no move, read `design`); it now asserts `router`.

**ladder-judge[4] (`count N` laid one hand an end when no minimal set had exactly N): reproduced,
fixed in 7d62afe.** `handopts.options` with a fixed count now lists the sets of exactly N hands
(`_fixed`): those that meet the flow first, cheapest first, then the rest, most carried first.
Where N hands do not fit the machine's room, it lists the largest count that fits. The
fallback in `route._end_options` that laid one hand of any kind on an empty fixed list is
removed, because nothing reaches it now.

Chest to chest, 2.50/s a hand (reviewer's `fixed_count.py`), hands an end and rate, before ->
after:

| ask | count | before | after |
|---|---|---|---|
| 5/s | 3 | 1+1, 2.50, design rung 1 | 3+3, 5.00, met |
| 5/s | 4 | 3+4, 4.90, design rung 1 | 4+4, 5.00, met |
| 5/s | 6 | 1+1, 2.50, design rung 1 | 4+4 (a chest holds 4), 5.00, met |
| 9/s | 2 | 1+1, 2.50, design rung 1 | 2+2, 5.00, design rung 1 |
| 9/s | 3 | 1+1, 2.50, design rung 1 | 3+3, 7.50, design rung 1 |
| 9/s | 6 | 1+1, 2.50, design rung 1 | 4+4, 9.00, met |
| auto, 1, 2 (5/s), 4 (9/s) | | unchanged | unchanged |

What is left: the review's second idea, that the ladder's "fixed" stop should check how many
hands stand before calling a short the designer's, was not built. The climb sees no layout, and
since N hands are now laid wherever the room holds them, the stop's words match what stands in
every case measured here. A fixed count with no known flow (a mall machine) still gets one hand of
each type, as before.

Checks: import ok; `tests.test_ladder`, `tests.test_handopts`, `tests.test_ladder_words`,
`tests.test_lane_overlap` 69 tests OK in 7.8 s (the three new tests fail with the fkcore changes
stashed); `route_bench --short` 20/20 routed, 14/20 at full rate, 6 design-bound / 0 router-bound
before and after (5.1 s -> 4.8 s).

## Review job: ladder defaults

PLAN-ROUTER "Added 12-07 (Rory): concessions to finish sooner". Commits 73d69c6, dcd9799,
699faa8. No review finding is this job's own. The two that touch it were reproduced closed
already: ladder-judge[3] (an off rung that buys nothing reads design) was closed in e2ba1f7, and
under this job it applies only when `would` is asked. ladder-judge[4] was closed in 7d62afe.

**What changed:**

- **Defaults (`ladder.Ladder`).** Rung 1 (the hands) is the only rung the climb takes by default.
  `lanes`, `branch`, `width` and `tier` default to `off`. `ground` defaults to a new mode,
  `negotiate`: the unit's nets still negotiate as they are laid (D5, "negotiation goes on by
  default"), and the climb does not renegotiate them. `ground auto` turns rung 4 on, and
  `ground off` lays each net once, in order, as before. The designer turns a rung on with
  `auto` or a fixed value, in any of the three places `fkcore.rungs` reads.
  - **A new special case:** `ground` is the one rung whose mode also governs something besides
    the climb, so it needs a third word. `next_rung` treats `negotiate` as off.
- **The line (`ladder.climb`, `flowcut.Short.stop`).** A row stopped by an off rung reads
  "design: rung N (name) is off: <element that binds>". For example: `design: rung 2 (lanes) is
  off: lane ~plates/b9.L @(11,0)`. A fixed count reads `design: rung 1 (hands): the hand count
  is fixed at N (...)`. `Short.stop` puts the ladder's `would` words straight after the reason,
  where it used to print "design at rung N; ...".
- **The "would" text on request only.** The new ladder word `would` (`route --ladder would`, a
  `.fk` `ladder: would`, a net file's `# ladder: would`) has an off rung's row lay, judge and
  undo the off rungs left, as before: "rung 5 (width) is off: width 4 fits and would meet it".
  It is set for the unit, or for the row's own net. `rungs.routing` leaves `would` out, so
  turning it on lays no pinned net again. An ordinary build makes no dry run.
- **Riders and ridden nets are not climbed.** A climb would lay again the net of the element
  that binds. When that net rides another net's belt, or is ridden, the row stops before any
  rung, with reason router: "other nets ride fe_'s belt: a net that is ridden is not climbed",
  or "X rides Y's belt: a net that rides another net's belt is not climbed". A net that is
  kept as laid (pinned, held, laid as a twin) stops with reason design: "X is kept as laid: not
  re-sized in place (fk build --reroute X lays it again)". This is `climb(frozen=)`, built in
  `route.climb_unit`.
- **Kept nets whose ask rose.** A net file records `# asked:`: the items/s into its consumers
  that the design asked when its route was laid (`flow.net_ask` over the sizing's `need`). A
  kept net keeps the ask it was laid for, and a file with no `asked` line gets today's. Where
  today's ask is higher, the kept line reads `kept a: kept as laid; its ask rose from 2.50 to
  5.00/s (fk build --reroute a lays it again)` (`flow.ask_rose`). Nothing re-sizes a kept net:
  `_standing` never did, and the climb now stops at it.
- **Removed:** rung 2's "laid again riding nothing" try for a rider, `lanejob.Delta.alone` and
  `again(alone=)`. They served only the automatic climb, since a rider is no longer climbed.
  The dry-run code itself stays behind `would`.

**Numbers before -> after:**

`route_bench --short`, run twice on each tree:

| | before (ad99922) | after (699faa8) |
|---|---|---|
| whole bench | 3.9 s, 3.8 s (4.1 s earlier) | 3.7 s, 3.7 s |
| hourglass | 0.21 s, 0.21 s (0.24 s) | 0.07 s, 0.07 s |
| hourglass line | `design at rung 5; width is off (...): width 4 fits and would meet it (13.50 -> 20.00/s): lane ~plates/b9.L @(11,0): rung 2: ...; rung 3: ...` | `design: rung 2 (lanes) is off: lane ~plates/b9.L @(11,0)` |

Routed, connected and full-rate counts are the same (20/20, 14/20). Root shortfalls are the same
(6 design-bound, 0 router-bound).

Docs examples, `route_layout` at the defaults (route seconds, climb seconds, root reasons):

| example | before | after |
|---|---|---|
| compact-mall | 1.67 s, climbs 0.50 s, 1 router (gave up at rung 4) | 1.34 s, climbs 0.18 s, 1 design (rung 3 (branch) is off) |
| gleba-iron | 0.23 s, climbs 0.10 s, 14 design + 1 router (st/sp: no rung left would raise it) | 0.20 s, climbs 0.09 s, 15 design (st/sp: rung 2 (lanes) is off) |
| gleba-flux, blue6, smelter-array, mall | unchanged | unchanged |

**What this costs:** an off rung is now always the designer's line. Two router-bound roots read
design in these examples. compact-mall's fe was tried at rungs 3 and 4 before, and neither
helped. For gleba-iron's st/sp, the dry run had shown that no rung would help. The ladder word
`would` brings that reading back.

**Tests:**

- `tests/test_ladder.py`: the default ladder climbs only rung 1. The off-rung line for a lane, a
  belt, a splitter and a hand. A frozen row. The "would" text on request. The hourglass at the
  defaults reads rung 2 off, with nothing dry-run, and with `would` it reads what width would
  buy.
- `tests/test_ladder_words.py`: the defaults, the words `would` and `ground negotiate`, and their
  errors.
- `tests/test_ladder_defaults.py`, new: a ridden net's line on a routed layout, the `asked`
  line, `net_ask`, the kept line, and that a kept file keeps its ask.
- `tests/test_m2m.py`: DefaultTest's text.

**Checks:**

- Import check ok.
- `test_ladder`, `test_ladder_words`, `test_ladder_defaults`, `test_m2m.DefaultTest`,
  `test_unitroute`, `test_route_policy`: 95 tests OK in 3.4 s.
- Red here and also red at ad99922, unchanged by this job: `test_m2m.HourglassTest`
  (8to8), `test_flowcut.CutTest`, `test_unit_hosts` (chest refuses ride),
  `test_net_contract.RepairFrameTest`, `test_hand_options` (6), `test_hand_sizing` (1),
  `test_link_legs` (1, same message).

**Left:**

- The player docs (agent/docs) say nothing of the ladder yet. The caveats are in the `ladder`
  and `rungs` docstrings, which leaves the plan's "each with its caveat in the docs" for the
  docs pass.
- The kept-net line is written from flow's net files. A kept net inside a unit that comes from
  the compiled store gets no unit judge row (dispatch-store finding), so only the kept line
  speaks for it.
- The frozen stop for a kept net is tested at the climb level only. No routed test pins a
  held net under a short.
