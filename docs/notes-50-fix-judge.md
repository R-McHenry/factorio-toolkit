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
