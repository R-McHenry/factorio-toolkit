# Notes: review fixes, the tests job (branch claude/router50-fix-tests)

## Review job: balancers and the suite

The findings are tests-weakened[0] (balancer nets regressed; `test_balance` outside
`ROUTER_GLOBS`) and tests-weakened[2] (`test_circuits` fill= and the two balancer tests went red
with the branch). I checked both at 4a23ccf, the head this job started from, and both still
reproduced:

- `python -m unittest tests.test_balance`: 14 tests, 2 failures. `PieceTest.test_a_chain_through_a_balancer_balances`
  said "unbalanced: 1/8 to k0, 3/8 to k4 (from ~plates@bal.o2/u3)". `PieceTest.test_lanes_need_the_mixer`
  said "ribbon plates: belt 1, from the tail: cannot reach ['g0']". Main (971f768) is OK.
- `python -m unittest tests.test_circuits`: 47 tests, 2 failures (the review saw one at 617c0c7).
  `SetPropsTest.test_fill_...` now misses `~gears` (at 617c0c7 it was `~fe`).
  `GuardTest.test_a_plain_inserter_takes_the_guards_filter` is new since 617c0c7. Main is OK.

The engineer who was cut off had left uncommitted work: a `NetJob.even` flag (a `balance` net)
that sets `LaneJob.branch` to False, so the net lays no splitter. That alone still failed: o2
lost its splitter, but the judge then counted "4003/8 to k4". The lane graph had a ring.

### What was wrong, and the fixes

1. **The splitter on a balance net's output** (`NetJob.even`, route.py and lanejob.py; this is
   the cut-off work, kept). Output net `plates@bal.o2` (one balancer belt to k4 and k5) was laid
   with a hand for k4 on the underground exit ahead of a splitter that branched to k5. One
   consumer drew from the whole flow and the other from half of what was left. The search has
   no flow model to keep a hand after a split even (the reason wide nets lay no splitter,
   `LaneJob.rates`), so a `balance` net lays none. **This is a new special case**: the router
   reads `balance` as its goal (PLAN-ROUTER: "the reach words are read by the router as the
   goal"). I found no path to remove instead.
2. **A tail cut that turned a leaf back into its own tree** (`route._cut_feeds_own`, used by
   `_no_tails`). Without the splitter, o2's last leg ran (70,19) E, (72,19) N, (72,17), then E
   to (73,17), where k5's tap was met. The hand picks at (72,17), so `_no_tails` cut (73,17).
   The leaf (72,17) then ran on its arrival heading, N, into the trunk belt at (72,16). That
   closed a ring through both chests, and the judge's spread went round it until its 4000-visit
   limit. The search's own guard (`_feeds_own` at the tap) had judged the uncut leg's front,
   (74,17), which was free. Now a leaf is cut only where the belt left behind does not point
   into a carrier of the net's own tree. This adds a condition to an existing cut.
3. **A refused leg with one start** (`lanesearch._leg_clear`). Behind the mix balancer, the
   ribbon's loose belt from the tail, belt 1 from (21,7) to the balancer input (23,7), found no
   leg once the other loose belts were down. The cheapest way to the goal state went back over
   its own start tile (21,7), and `_tiles_apart` refused it. By then the A* had closed the goal
   state, so the clean way (round by (19,6), then under its own first belt to (23,7)) never
   popped. Main had the same refusal, but its old router lay behind the lane search ("(the lane
   search: cannot reach ['g0'])", 5 belts by the fallback). 5.0 has no fallback. The search
   from each start alone already existed for two or more starts. It now runs for one start too,
   with that start's own tile shut to steps and tunnel exits (a tunnel still passes under it).
   Such a leg was invalid anyway, so this takes out a `len(starts) < 2` condition and adds no
   special case. The tiles go in `sp.extra`, which the kernel already takes on every call, so
   the kernel is unchanged (still 0.5.9) and `FK_NATIVE=check` agrees (PieceTest, 5 tests, OK).
4. **`ROUTER` 5.0-w16.15** (compiled.py), because the routes change.

Tests: `PieceTest.test_an_output_net_is_one_belt_past_its_consumers` (new) checks that every
`@bal.oK` route has 0 splitters and that the lane graph has no strong component bigger than one
node. It fails without fix 1 and fails without fix 2 (2 failures each, with
`test_a_chain_...`). `test_lanes_need_the_mixer` fails without fix 3.

### test_circuits (tests only, no router change)

- **fill=**: with 5.0, gears rides fe's hand into the inserter assembler (`~fe/i3`, net
  `fe+gears`), so no hand is keyed `~gears`. The property still holds: every hand feeding
  `ins/m0` carries `if=inserter<50`. The test now reads the feeding hands from `connect.graph`
  (the way test_direct_share was rewritten). It still fails if a feeding hand loses its `if=`,
  and checks that the feeding hands carry fe, circs and gears between them. Green on main too.
- **guard on plain hands**: red since f652a77 (target 3, a long hand priced against a short
  one). The gear machine's one input hand is now `long-handed-inserter`. The test now allows the
  pinned short hand or a long one, and still fails on a fast or bulk hand.

### The suite

`ROUTER_GLOBS` now takes `test_balance` (15 tests, about 8 s) and `test_circuits` (47, about
5 s). `tests.test_router_tests_tool` is OK.

### Modules outside the globs, run one at a time

All 173 modules outside the globs ran at the job's head, each alone with a 240 s cap, 4 at a
time. The 17 red ones were then run on a main archive (971f768) and at 4a23ccf (an archive,
Python legs). None went red because of this job: all 7 compared at 4a23ccf were red there too.

- **Red on main and here alike (pre-existing, not touched):** `test_cut_wires` 1, `test_design` 1, `test_hull` 1,
  `test_learn` 4, `test_link` 1, `test_nauvis_terrain` 2, `test_plan` 1,
  `test_port_unpinned` 1 error, `test_ports` 11, `test_turned` 1.
- **Red here, green on main, fixed in tests (since f652a77, a long hand priced against a short
  one; the hands' types are the search's):** `test_own` (the record's hand looked up as
  `fast-inserter`), `test_avail` (it rehands 1 fast hand now, not 2), and `test_boot_friction`
  (the one fast hand is in stock; the long ones are short). Checked across f652a77~1 (OK) and
  f652a77 (red).
- **Red here, not fixed:**
  - `test_examples_docs`: 24 failures here against 17 on main. The quoted summary lines in
    `agent/docs/EXAMPLES.md` have drifted (the review counted 18 at 617c0c7). Fixing that means
    rewriting the players' doc, which is a job of its own.
  - `test_compact`: `ExampleBuildTest` has [97, 9] here where main has [97, 12]. The squeezed
    build now takes 9 carriers, and the test pins EXAMPLES.md's number. It was already red at
    f652a77~1, so it is the same doc drift.
  - `test_link_legs` (1) and `test_through_belt` (3) are the branch's own tests, added in target
    2 groups 3 and 6. Both are outside the globs and red since **c1b2ba5** (target 3, driver
    hands: a set of long hands priced and laid whole). Bisect: 050225c is OK and c1b2ba5 is red.
    `SealedCellTest`: green/0/cu reads router-bound on "hand ~cup|fep/li0 carries 1.20/s of
    1.60". `ThroughBeltTest`: coal, plastic and p_out are short, lane `~line/0/p/b2` L is asked
    8.0 of 7.5, and the last cell's drops are on both lanes. This is a target-3 hand-set
    mechanism, not the balancers', so I left it. I also did not add these two modules to the
    globs: they would turn the suite red on a known regression. Add them once c1b2ba5's
    regression is fixed.

### Numbers

| | before (4a23ccf) | after |
|---|---|---|
| test_balance alone | 14 tests, 2 failures | 15 tests, OK |
| test_circuits alone | 47 tests, 2 failures | 47 tests, OK |
| test_avail, test_own, test_boot_friction alone | 1, 1 (error), 1 failure | OK |
| balance chain, net plates@bal.o2 | 36 belts, 1 splitter, uneven 1/8 against 3/8 | no splitter, no ring, checks [] |
| balance lane through Balancer<mix> | no route (64 of 64 pairs unreached) | routed, checks [] |
| route_bench --short | 20/20 routed, 14/20 at full rate | the same; every job's carrier count unchanged (21, 37, 37, 27, 18, 14, 49, 4, 15, 42, 33, 43, 159, 191, 145, 187, 185, 23, 128, 76) |
| modules outside the globs, red | 19 (test_balance and test_circuits among them) | 14 outside the new globs (10 also red on main, plus test_examples_docs, test_compact, test_link_legs, test_through_belt) |
