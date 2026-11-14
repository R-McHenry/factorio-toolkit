# notes-40-lanes: the lane router (N0 to N4)

Wave 1 (N0, N1, `claude/40-lanes`) is the first part of this file; wave 2 (N3, N4,
`claude/40-lanes2`) is the second, "Wave 2" below.

# Wave 1 (N0, N1)

Branch `claude/40-lanes`, 2026-11-08/09, laptop. PLAN-4.0 part N; the spec is
docs/DESIGN-LANE-ROUTER.md, the Python reference `fkcore/lanesearch.py`, the kernel's leg
`native/fkroute/src/lane.rs` (`fkroute.lane_astar`), the tests `tests/test_lane_state.py`, the
measurement `tools/lane_measure.py`.

## What landed

- `lanephys.entry(carrier, d, src, feeds)`: the move kind of one feed (turn, side, ug_side,
  straight or none), which `fed` now uses; the kernel reads main's `lanephys.table()` (K1: the
  rules as data, taken once at import by `fkroute.physics`; `lanesearch._moves_of` codes the
  same rows for the Python leg).
- `lanesearch`: the state `(x, y, h, ex, L, R)`; the moves step/turn/jump/split (kept), stub,
  side-load into the tree or a host, ride, leave, drop (drop_lane, turn_drop_lane), tap; goals in
  lanes (`Fixed` with `need`, `Tap`); hosts as data with entries and hops precomputed from the
  table and checked downstream; a `LaneTree` per net with `propagate` (own belts by `fed`, rides
  by the move that entered them) after every leg; a job routed in every net order; each tree the
  next nets' host; shared taps; riders' items followed along the hosts past their goals.
- The leg in Rust, step for step (heap `(f, -g, state)`, the same move order and cost sums);
  `FK_NATIVE=check` runs both and raises on a difference. After the merge with main (fkroute
  0.3.0: grid.rs, search.rs, grow.rs, hub.rs, physics.rs, place.rs) `lane.rs` is one more
  module with one registration line, and its moves are `physics::table()`'s.
- `tests/data/line11.fk` and `mall-shared.fk` from the October branch, the future bar.

## What the synthetic fields showed (and fixed)

Every case in `test_lane_state` is confirmed by `lanes.reach` over the carriers laid. Found by
the judge on random fields, each a modelling gap, each now a rule of the search:

- a belt's heading is where its move goes: a Fixed end turns into its consumer, a driver
  attached straight into a tree belt feeds it from behind (not the way the belt arrived);
- a belt a stub side-loads keeps the heading the stub gave it (its next step is straight);
- a drop root never turns (its lane hangs on its heading);
- a ride's lanes are recomputed when the net's own lanes upstream change (a second driver
  raising A to both lanes into B's stub was refused once propagate saw it);
- a rider's items flow on along the host past its goal: through a splitter to the other output,
  to the chain's end; those are ride states of the tree (free goals included), later nets see
  them, and a forward leg never rides into its own ride tiles;
- a splitter half feeds its front once (not once per half), else a straight output looked like
  a two-sided side-load;
- the tile ahead of a belt end is the consumer's belt; the other nets' belt ends and the net's
  own later drivers' ends are blocked until they attach;
- an entry into a host that a hand or a drill feeds (a curve, or an unfed belt with items) is
  never made: it would move the host's own items;
- with a host to ride the Manhattan heuristic over-estimated (ride 0.15 a tile), so it is
  scaled by the ride price when hops exist;
- the kernel saw a chain's end as an own belt (only tiles with hops were hosts) and turned off it.

The one-tile-corridor underground case: given room, the search moved the items to the open
lane by a stub side-load first and went through, which is right; the test forbids the room.

## Tests

`python -m unittest tests.test_lane_state` (16 tests): pairs (two side-loads onto a stub, a
mid-way side-load with a ride, the cheaper of both orders), hosts (a ride on a free lane, both
lanes taken, the closed side of an underground), drops (onto a turn by turn_drop_lane, a machine
driver by a drop), a tap, the table as data, 80 random fields vs the judge, 120 random fields
Python vs Rust, check mode. Kept green: test_lanephys, test_lanes_check, test_lanes_pairs,
test_lane_goal, test_port_pairs, test_split_lanes, test_native (79 tests).

## The measurement (tools/lane_measure.py)

`python tools/lane_measure.py`: the pairs modules run with `pairs.route_lanes` wrapped; every
pair job it lays is also handed to `lanesearch.route` on the same ground, box and spans (the
near box first, then the whole box, as `_route_one`), both orders of the pair, and compared by
`pairs._cost` (belts, undergrounds by the pair, splitters: the search's own prices) and seconds
(laptop, the native leg). Nothing is wired into the build.

The three named modules (test_lanes_pairs, test_lane_goal, test_port_pairs; 40 tests, 7 distinct
jobs: the modules reroute the same layouts):

| job | kind | route_lanes | carriers | cost | s | lanesearch | carriers | cost | s | order | rides |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ore_\|fuel (SMELT) | pair | ok | 24 | 28.0 | 0.317 | ok | 24 | 28.0 | 0.017 | (1, 2) | 2 |
| ore_\|fuel (+smelt2) | pair | ok | 29 | 33.0 | 0.249 | ok | 36 | 40.0 | 0.022 | (1, 2) | 11 |
| ore_\|fuel (shared-belt.fk) | pair | ok | 41 | 47.0 | 0.342 | ok | 47 | 53.0 | 0.043 | (2, 1) | 22 |
| plates (furnace line) | wide | ok | 147 | 133.0 | 5.066 | ok | 129 | 105.0 | 0.159 | (1,) | 0 |
| ore_ (furnace line) | wide | ok | 177 | 167.0 | 2.474 | ok | 130 | 100.0 | 0.150 | (1,) | 0 |
| ore_\|fuel (port_pairs) | pair | ok | 31 | 38.0 | 0.450 | ok | 35 | 38.0 | 0.026 | (2, 1) | 28 |
| ore_\|fuel (port_pairs) | pair | ok | 34 | 42.0 | 0.469 | ok | 55 | 59.0 | 0.019 | (1, 2) | 2 |

7 of 7 routed both ways; carriers 483 -> 456, cost 488 -> 423 (cheaper 2, dearer 3, equal 2);
seconds 9.37 -> 0.44 (on the merged tree, fkroute 0.3.0 routing the old way natively too:
3.89 -> 0.22, the same layouts).

The wider set (test_width2, test_stacks, test_smelter_array, test_stack_auto, test_split_lanes,
test_lanes_check; 58 tests, 11 distinct jobs):

| job | kind | route_lanes | carriers | cost | s | lanesearch | carriers | cost | s | order | rides |
|---|---|---|---|---|---|---|---|---|---|---|---|
| plates | pin | ok | 16 | 16.0 | 0.156 | ok | 14 | 14.0 | 0.003 | (1,) | 0 |
| plates | pin | ok | 16 | 16.0 | 0.180 | ok | 16 | 16.0 | 0.003 | (1,) | 0 |
| plates | wide | ok | 147 | 133.0 | 4.851 | ok | 129 | 105.0 | 0.163 | (1,) | 0 |
| ore_ | wide | ok | 177 | 167.0 | 2.873 | ok | 130 | 100.0 | 0.114 | (1,) | 0 |
| plates | wide | ok | 114 | 98.0 | 1.935 | ok | 72 | 52.0 | 0.116 | (1,) | 0 |
| ore_ | wide | ok | 171 | 177.0 | 1.436 | FAIL | 137 | 134.0 | 0.121 | (1,) | 0 |
| ci\|pl | pair | ok | 22 | 28.0 | 0.465 | ok | 17 | 19.0 | 0.033 | (2, 1) | 15 |
| fe_a\|ge_a | pair | ok | 26 | 24.0 | 0.382 | ok | 25 | 23.0 | 0.014 | (2, 1) | 11 |
| eng\|sul | pair | ok | 18 | 15.0 | 0.076 | ok | 15 | 12.0 | 0.004 | (1, 2) | 6 |
| blue_engine_unit\|blue_advanced_circuit | pair | ok | 23 | 19.0 | 0.068 | ok | 20 | 18.0 | 0.005 | (1, 2) | 10 |
| ore_\|fuel | pair | ok | 15 | 13.0 | 0.121 | ok | 15 | 13.0 | 0.003 | (2, 1) | 3 |

10 of 11 routed (route_lanes 11); on the 10: carriers 574 -> 453, cost 529 -> 372 (cheaper 8,
dearer 0, equal 2); seconds 12.54 -> 0.58. The failure: the two-sided furnace line's `ore_`
(24 drivers): two drivers (`ore3/c0`, `ore4/c0`) end "breaks the lanes" (the attach's path was
found, propagation then refused it): open, below.

What the numbers say: the wide nets come out far cheaper (one tree with every driver attached
by a side-load where it fits, no join construct: 147 -> 129, 177 -> 130, 114 -> 72 carriers);
the pairs with machine consumers (the stack cells' and the lab's) a little cheaper; the three
smelter-row pairs dearer (29 -> 36, 41 -> 47, 34 -> 55): there the old join (both nets into one
root, found among 48 layouts) beats routing A's whole tree first and B against it, which
neither order nor the stub's price repairs. That is the case for N3 to close (a rip-up round
over the pair, or the second net's cost fed back into the first's search). The time is not in
question: 10 to 30x faster on every job, and the 30 s the wide net first took was
`_tree_entries`' trial propagations (6410 of them; now none for a one-id tree).

## Python vs Rust

`FK_NATIVE=check` on the 16 tests and the 120 parity fields: no difference. 40 random fields
(132 legs): Python leg 5.15 s in the leg, 5.54 s in all; native leg 0.55 s in the leg (the
argument marshalling and the tap callbacks included), 1.15 s in all: 9.4x on the leg, 4.8x end
to end; what is left is the Python bookkeeping (hosts, entries, propagate), N2's incremental
labels and the kernel's next step.

## Open for wave 2

- **Wiring pairs (N3):** `pairs.route_lanes` -> one `LaneJob` (ids, starts with their lanes,
  sources, goals in lanes); the carriers keyed under the pair as today (`~A|B/l*`, `/r*`, the
  trunk); `_lanes_hold` stays as the judge. `tools/lane_measure.lane_job` is the conversion.
- **`_widen`:** a wide net is one net with two driver groups and the goal (X, X); the groups
  come out of the attach legs, so `_halves` and `_one_net`'s relabelling go.
- **The grove case** (coordinator, 11-09): `fk layout grove.fk Grove` puts each Stack's foot one
  tile above its ports, and `pairs.route_lanes` then fails three pairs with "no side-load point
  on the stem of 4 belts". With side-load as a search move a pair needs no fixed stem length:
  that is the case to show when N3 wires the pairs.
- **Negotiation over lane slots (N4):** the resource `(tile, lane)` for belts; pres and hist on
  it; the kernel's `soft` is per tile today.
- **m2m (N5):** `LeftTap` as the drop rule's lane choice.
- **Not in the search yet:** a splitter branch off a host (October A6e), riding through a
  splitter with a goal on the other output as a chosen move (it is a free ride today), a drop
  onto a host the kernel then follows (a drop_host start is a ride root), FOREIGN passengers
  carried off a host (a ride leaves only when the net is alone aboard), rip-up and re-route
  (steiner's improve rounds), `k > 1` taps and arms on the lane goal (TapSink's geometry is
  reused with k, arms not).
- **The two-sided furnace line's `ore_`** (24 drivers, 171 carriers under route_lanes): two
  drivers "break the lanes" (the search's path passed its own merge checks, `propagate` then
  refused the attach). A search/propagate disagreement to find with the judge on that layout;
  the job still routes 22 of 24 drivers.
- **The kernel:** the leg is native, the tree bookkeeping (propagate, entries, attach, the
  orders) Python; with one-id trees skipping the trial propagations, a 130-belt wide net
  routes in 0.16 s. The next step is the tree bookkeeping in the kernel (K5's entities out).
- **The October bar:** `line11.fk` (12 nets; the October router: two belts of four materials,
  circuits on the iron belt, copper on the gear belt, 99-111 entities, `best_of` 36-47 s on 8
  processes) and `mall-shared.fk` (9 nets; iron|gears on one belt, green on its own; the old
  router failed 3 of 9). No test on them yet: they need N3's wiring (a job per shared belt) and
  N4's negotiation.

# Wave 2 (N3, N4)

Branch `claude/40-lanes2`, 2026-11-09, laptop, fkroute 0.3.0 with this branch's `lane.rs`.
PLAN-4.0 part N, wave 2: pairs and wide nets through the lane-state search (N3), negotiation's
resource (N4), the two defects wave 1 left (three smelter-row pairs dearer than the enumeration,
the two-sided furnace line's `ore_` refused), the grove case and the October bar.

## What landed

- **`pairs.route_lanes` is one lane-state job** (`pairs.lane_job`: ids 1 left, 2 right, belt
  ends carrying themselves on both lanes, machine drivers as drops sized by `route._link_k` (a
  source listed k times), the pair's consumers as `Fixed`/`Tap` goals in lanes), routed in both
  net orders by `lanesearch.route`; the 48-part enumeration (`_laid_lanes`, `_laid_sides_first`,
  `_side_part`, `_sides`, `_stem`, `_one_net`, `_TRIES`, `_BUDGET`) is gone. The record is
  written from the lanes: a belt holding one net on both lanes is that net's own (`~A|B/l*`,
  `/r*`, its drop inserters too), a belt holding a lane each, one lane only, or a stub's empty
  root (`/z*`) is the trunk (`/b*`, `net=A|B`; a wide net's or a pin's by lane: `X|X`, `X|`,
  `|X`); taps are the trunk's (`A+B`). `_lanes_hold` stays the judge after the fact, with the
  same seeds.
- **Meet points** (`lanesearch.Way`): the first net's stem may be asked to pass a tile with a
  heading, holding its lane alone, and the tree goes on from there (non-terminal; routed before
  the net's other goals; the kernel's goal kind 2). `route_lanes` tries no meet and `joins()`'
  best four candidates (the old join's three-terminal ranking) for each order and keeps the
  cheapest by the search's own prices. This closed the smelter-row gap: the search alone laid
  A's tree with no regard for B (smelt2 29 -> 36 in wave 1; now 29 at the old root, with the
  stub pruned below).
- **Stub pruning** (`_prune_stubs`): where the second net entered the very belt the first net's
  stub side-loads, `lanephys.fed` says two side feeds side-load without anything behind, so the
  empty root goes and the belt roots the tree (`joint`; the other net's feed is kept in
  `LaneTree.feeds_in` so the tree's own lanes stay right). SMELT: 30 -> 29 carriers, the old
  two-sided root.
- **The meet at the end** (`LaneTree.meet_end`, `_meet_hit`, the kernel's `meet_hit`): a Fixed
  end reached by a turn, the net on both lanes, is provisionally met when the goal names the
  other net on the other lane and that flank is free; `_host_entries` then lets the other net
  enter a chain's end that turns (the table gives the content: the host's items on its lane
  alone, `_down_ok(content=)`). This is the grove case: a pair's trunk is one tile between the
  module port and the Stack's foot; no stub fits, both nets side-load the end.
- **Physics the search did not know, found by the judge:** a stub's target is a plain belt (the
  leg jumped right after a STUB and the entrance lost the closed side's lane: `came == STUB` and
  `no_jump`, in the kernel too; wave 1's "ore3/c0 breaks the lanes" class); a move that blocks a
  lane carrying items is no move (`_merge`/`merge` read the table's `blocked`; red-chain's
  `cu1|fe1` side-loaded an underground end with both lanes full and the judge refused it); a
  stub on the way to the consumers squeezes a net onto one lane for good (nothing attaching
  upstream fills the other again), so a net whose drivers "do not fill the lanes" is routed once
  more with no stub (`no_stub`, a leg flag and a kernel parameter).
- **Hands and flow:** drops use `route._HANDS[-1]` (fast, then long: the plain inserter has no
  filter slot, which lost `split`'s filtered loaders), the short hands first and a long one only
  where no short one routes (`LaneJob.rungs`, as `route._passes`) or the driver's flow fits one
  (`hands_of`, from `_NEED`); a `Tap` carries a `need` (a wide net's taps want both lanes, a pin's
  the other lane empty, a pair's both nets: the judge asked that, the search never did); a wide
  net's drivers fill one lane to its capacity and then the other (`LaneJob.rates`, `cap` from
  `_widen`'s `_driver_rate`; `_full_lanes` masks the full lane's entries and drops for the next
  driver, the unmasked search the fallback; the leg checks an entry's `ok` bits on the lanes the
  move lands the items on, `_received`, in the kernel too), which replaces 2.0.54's `_halves`
  (gone, with `_one_net`): `_widen` puts every driver in one part (N3b). Two flow facts the
  search has no model for are rules on a rated net: its stem lays no stub (a stub squeezes
  everything attached upstream onto one lane, which the loads counted at the attachments do not
  see: the one-sided furnace line's plates all on L with the labels still saying both lanes),
  and no leg starts with a splitter (it halves the flow to each branch: 14 furnaces downstream
  of one output starved on 7.5/s). Both found by `routed.solve` on test_width2, not by the
  judge, which reads labels, not amounts.
- **N4:** `route._holds` keys a belt's resource as its lane slots `(x, y, lane)` (by its
  `net=`), everything else as the tile; `_negotiate` counts and clashes by resource (a
  forbidden tile covers both slots), prices and history stay per tile (the kernel's `soft` is
  per tile: the most of the tile's slots). Nothing rides across nets yet (a job's hosts are its
  own trees), so no two nets hold one tile today: the granularity is inert until N5/N2 record a
  ride's holds, and is there so a rider on a host's free lane does not clash with the host.
- `compiled.ROUTER` 3.1 -> 4.0 (every stored unit is laid again once). `tools/lane_measure.py`
  now records what `route_lanes` lays (the comparison with the enumeration is this file's wave-1
  table). Tests: `test_lane_state`'s stub test takes the pruned and the meet-at-the-end forms,
  `test_lane_goal`'s wide net needs no stub, `test_width2`'s line reads "every driver onto both
  lanes", `test_lanes_pairs`' example and patch regexes no longer pin carrier counts,
  `test_compiled` reads router 4.0. EXAMPLES.md quotes the new summaries (six examples changed
  entity counts) and shared-belt's route line.

## The measurement (tools/lane_measure.py, native leg)

The nine modules (test_lanes_pairs, test_lane_goal, test_port_pairs, test_width2, test_stacks,
test_smelter_array, test_stack_auto, test_split_lanes, test_lanes_check), every distinct pair job,
against this file's wave-1 `route_lanes` columns (the enumeration; same job order, the boxes
tell the jobs apart):

| job | kind | box | wave 1 route_lanes: carriers / cost | now: carriers / cost | s | first | meet | shared |
|---|---|---|---|---|---|---|---|---|
| ore_\|fuel | pair | 30x27 | 24 / 28.0 | 23 / 27.0 | 0.287 | ore_ | 8,8 E | 7 |
| ore_\|fuel | pair | 31x29 | 29 / 33.0 | 29 / 33.0 | 0.213 | ore_ | 12,2 W | 18 |
| ore_\|fuel | pair | 31x29 | 41 / 47.0 | 40 / 46.0 | 0.341 | ore_ | 12,4 S | 27 |
| plates | wide | 88x51 | 147 / 133.0 | 160 / 140.0 | 0.32 |  |  |  |
| ore_ | wide | 88x51 | 177 / 167.0 | 131 / 101.0 | 0.224 |  |  |  |
| ore_\|fuel | pair | 25x35 | 31 / 38.0 | 35 / 38.0 | 0.206 | fuel |  | 29 |
| ore_\|fuel | pair | 25x35 | 34 / 42.0 | 39 / 43.0 | 0.181 | fuel | 12,3 N | 31 |
| plates | pin | 23x35 | 16 / 16.0 | 14 / 14.0 | 0.008 |  |  |  |
| plates | pin | 23x35 | 16 / 16.0 | 16 / 16.0 | 0.005 |  |  |  |
| plates | wide | 68x51 | 114 / 98.0 | 127 / 111.0 | 0.238 |  |  |  |
| ore_ | wide | 71x50 | FAIL (171 / 177.0) | 156 / 142.0 | 0.153 |  |  |  |
| ci\|pl | pair | 29x35 | 22 / 28.0 | 19 / 21.0 | 0.142 | ci | 38,22 N | 11 |
| fe_a\|ge_a | pair | 30x36 | 26 / 24.0 | 26 / 24.0 | 0.097 | fe_a |  | 12 |
| eng\|sul | pair | 21x8 | 18 / 15.0 | 15 / 12.0 | 0.059 | eng | 4,2 E | 7 |
| blue_engine_unit\|blue_advanced_circuit | pair | 21x14 | 23 / 19.0 | 21 / 17.0 | 0.1 | blue_engine_unit | 4,2 E | 12 |
| ore_\|fuel | pair | 22x25 | 15 / 13.0 | 15 / 13.0 | 0.1 | ore_ | 2,5 E | 9 |

16 of 16 routed (wave 1's search: 15, the enumeration: 16); carriers 866, cost 798, against the
enumeration's 733 / 717 on its 15 plus the job it failed (171 / 177). Per job: the pairs cheaper or
equal but `two_ports` (34 -> 39 carriers, 42 -> 43), the wide `ore_` nets much cheaper (177 -> 131,
171 -> 156 and routed), the wide `plates` nets dearer (147 -> 160, 114 -> 127): their 24 furnaces all
stand on one side of the belt, so half of them must reach the other lane by a belt of their own
(the lanes filled by capacity; the enumeration's two groups paid the same kind of price with a join).
Every wide net carries its 15/s on both lanes (test_width2). Seconds 4.7 over 27 calls against the
enumeration's 22 s on the same modules (wave 1's table).

## The grove case (N3c)

`lab-session\fk-run2\lab\grove` copied, `out/` and `grove.fkp` deleted, the `@` hints inside
`module Grove` stripped, then `fk layout grove.fk Grove --write` (0.6 s, fkroute: the four
Stacks at y 17, their feet one tile above the ports) and `python tools/buildbench.py <copy>
--in-place --script lab.build.fkb --to write_layout`:

- wave 1's router: 57 routed, 3 pairs failed ("no side-load point on the stem of 4 belts" with
  the enumeration; "cannot reach g0" with the search before the meet at the end);
- now: `grove: 60 routed, 0 failed, 1 pass`; `76 nets: 76 connected, 0 open, 0 unrouted; 0
  SPILL`; 0 WRONG-LANE; the route step 0.5-1.1 s over five builds, the whole build to write_layout 0.9-1.9 s; each
  pair's trunk is one belt (`g/cu0_|g/fe0_: trunk 1 belts ... g/cu0_: 3 belts; g/fe0_: 3 belts;
  1 belt tiles shared`);
- carriers: **204 belt carriers** (252 route carriers with 48 inserters) against the hand
  layout's 256 belt carriers (304 with its 48 inserters).

## The October bar (line11.fk, mall-shared.fk)

Routed today's way (`route.route_layout` on the file, no negotiation, Python leg):

| file | nets | routed | failed | belt carriers | inserters | s |
|---|---|---|---|---|---|---|
| mall-shared | 9 | 8 | 1 (`fe`: none of 8 hubs routes) | 146 | 24 | 6.8 |
| line11 | 12 | 12 | 0 | 179 | 30 | 2.4 |

Neither is a pair job: their nets are plain nets that the October router let *share* belts
(iron|gears on one belt, two belts of four materials; 99-111 entities on line11, 9 of 9 on
mall-shared against the old router's 6). What the lane search needs to route them as the branch
did is not N3's pairing but **hosts from other nets' standing carriers** (N2: after each net
lands in a unit, its carriers with a free lane are the next nets' hosts, priced `ride`) and a
`shared` line per belt; with that, `fe` can ride `gear`'s belt instead of failing, and N4's
`(tile, lane)` holds become live. That is N2/N5 work, recorded as open.

## N4: negotiation measured

`FK_NEGOTIATE=1` against the default on the real workload and the units test (this branch,
native leg):

| workload | plain | negotiated |
|---|---|---|
| grove copy, `buildbench --to write_layout`: the route step (three builds each) | 0.8, 0.9, 1.1 s (60 routed, 0 failed) | 1.1, 0.6, 0.5 s (60 routed, 0 failed) |
| grove copy: belt carriers in grove.fkp | 204 | 204 |
| `tests.test_route_units` (3 tests, wall) | 2.1 s | 2.6 s |

Routes are the same (grove: the same 204 carriers, 76/76); the times are within the laptop's noise of each other (the units test 1.2x). Within the 1.5x rule,
but the resource change is inert until nets ride other nets' belts (above), so negotiation stays
**opt-in** (`FK_NEGOTIATE=1`): switching the default on a measurement that cannot show the
feature's effect would be a change without a reason. To decide it: the same two numbers once N5
lets a net ride another's lane, on the grove copy and a bay of the megabelt.

## Checks

`FK_NATIVE=check` (both legs, raising on a difference) on test_lane_state, test_lanes_pairs,
test_lane_goal, test_port_pairs, test_width2, test_stacks: no difference (every kernel change,
`Way`, `no_jump`, `meet_hit`, the blocked lane, the received lanes, `no_stub`, mirrored step for
step). Modules green at the end: the nine above plus test_compiled, test_native,
test_route_units, test_examples_docs (the summaries re-quoted). Not run: the merge set (the
integrating session's).

## Open after wave 2

- **N5, m2m:** `LeftTap` as the drop rule's lane choice; ribbons keep their bundle search.
- **Hosts from other nets (N2):** a job's hosts are its own trees; the unit's standing carriers
  with a free lane are not offered yet. Line11 and mall-shared wait on this; so does N4's
  granularity (a ride's `(tile, lane)` hold).
- **A splitter branch off a host** (October A6e), **riding through a splitter** as a chosen move
  (a free ride today), **FOREIGN passengers** carried off a host (a ride leaves only when the net
  is alone aboard), **rip-up rounds** (steiner's improve rounds; the meet points took their place
  for pairs: a rip-up of the first net cannot improve on a tree that was already optimal without
  the second, as the smelt2 case showed), `k > 1` taps on the lane goal reuse TapSink's
  geometry, arms not.
- **One job still a belt dearer than the enumeration:** test_port_pairs' `two_ports` (43 against
  42): the old root at 9,3 N is not among `joins()`' first four candidates and the search's
  prices (turns, rides) pick 12,3 N; six or eight candidates do not reach it either (eight gives
  36 carriers at search cost 44). Every other measured job is cheaper or equal.
- **Flow in the search:** a wide net's lanes are balanced by capacity (fill one lane, then the
  other), not by equal split; the rates report says where a lane is too thin.

# Wave 3 (4.0): N3 finished, several-driver nets, growth

2026-11-14, laptop, `claude/40-lanes2` with main 3.9.4, then 3.9.5, merged in (174 + 5 commits; conflicts in
`route.py`, `pairs.py`, `compiled.py`, EXAMPLES and test_compiled), fkroute 0.5.0.

## What wave 2 left broken, found after the merge

- **Two belts on one tile.** A drop root's leg could loop back over its own first tile (drop onto
  a belt heading S, round three turns, west across the same tile) and attach: the A* checked
  `_tiles_apart` at a goal but not at an attachment. The lanes it got that way were the point
  of the loop (the drop lane hangs on the root's heading). `test_width2`'s one-sided line had
  routed like that: 7 furnaces' drops on a belt the judge saw broken (`its route does not connect
  42 driver->consumer pairs`). Fixed in both legs; the line now routes without it.
- **The lane loads were counted at the attachment.** `_filled` took the lanes a driver's move
  landed on, but the first furnace's root was a belt the whole trunk side-loaded into, so every
  lane upstream ended on L: the search said 7.5 / 7.5, the trace said 13.75 / 1.25 (22 of 24
  furnaces on L), 8.75/s delivered. Now `end_loads` (the trace, `LaneTree.tokens`) and
  `lane_map` (masks by goal lanes); both furnace lines deliver 15.0/s on both lanes.
- **A pin balanced its flow.** `_widen` gave a `lane L|R` pin its drivers' rates, which turns
  stubs off, and a pin needs one: `LanePinTest` fell back to one lane. Rates are a wide net's
  only.
- **The record.** A belt holding one net of a pair on one lane only was written as the trunk
  (`fe_a|ge_a`): blue6's LANE-MIX (gears on fe_a's lane). Now a net's own; a stub is written as
  the belt it feeds (else busbase's `sci/insn|sci/beltn` and red-chain's `green1|plastic` SPILL).
  A wide net is written `X|X` / `X` as 2.0.54 wrote it (`|X` belts tripped `crosses-frame` and
  red-chain's second round).

## Several drivers (the hub) through the lane search

`route._lane_hub`, in front of `_hub_search` (FK_LANE_HUB=0 skips it). The same cases both ways
(scratch `hub_vs_lane.py`: route_layout, the net's carriers, connect):

| case | hub search | lane search |
|---|---|---|
| two smelter rows -> pipes, sticks | 27 belts, 2 ug, 2 splitters (1 merge); 8/8 | 29 belts, 1 splitter, 2 side-loads; 8/8 |
| three smelter rows -> 2 | 40 belts, 2 ug, 3 splitters (2 merges); 12/12 | 42 belts, 1 splitter, 4 side-loads; 12/12 |
| sushi, 3 assemblers -> 1 chest | 21 belts, 1 splitter (merge), 4 inserters; 3/3 | 24 belts, 2 ug, 4 inserters; 3/3 |
| a, x -> b, c (the staging design) | 44 belts, 2 splitters, 4 inserters; 4/4 | 43 belts, 1 splitter, 4 inserters, 1 side-load; 4/4 |
| lab-kxm `mix` (3 -> 2) | 34 belts, 2 ug, 2 splitters, 3 inserters; 6/6 | 38 belts, 1 splitter, 3 inserters, 2 side-loads; 6/6 |

193 carriers each way over the five; 10 splitters against 4 (every merge splitter gone, the forks
stay). Each under 0.1 s.

## The staging forms (tests/test_lane_growth.py, tools/lane_growth_demo.py)

`a -> b`, `a -> b, c`, `a, x -> b, c` (two requester chests, two gear assemblers, plot 44x26):

- grown, what stands pinned: 2 inserters + 29 belts; then `c.in1: a splitter in place of
  ~fe/b17, 4 belts, 1 inserter` (+6, -1: the splitter's tile); then `x.out: 8 belts, 1 inserter,
  side-loaded onto ~fe/b12; 36 of 36 carriers kept` (+9, -0). 45 carriers, 1 side-load.
- routed once, the later ends `dnp`: `fe: 2 -> 2, 43 belts, 0 underground ends, 1 splitters, 4
  inserters, lane search (2 drivers on one tree: 1 side-loads)`; the stages show 31, 39, 48 live
  carriers (+8, -0; +9, -0). 48 carriers, 1 side-load, 0 merges (with 3.9.5's hand sizing
  merged; before it 33, 36, 47).

## Checks

`FK_NATIVE=check`: test_lane_state, test_lanes_pairs, test_lane_goal, test_port_pairs,
test_width2, test_split_lanes, test_lane_growth, test_route, test_compiled, test_native: green.
Also green: test_route_units, test_design, test_stacks, test_smelter_array, test_examples_docs (6
summaries and the store hashes re-quoted: router 4.0 keys). test_dnp's
`test_a_scaling_row_grows_where_it_stands` fails on main 3.9.4 and 3.9.5 as well (`kept (` against `12
kept, 6 pass-through (`); not touched here. lab-kxm's golden regenerated (`mix` 6/6, no leak).

## Open

- **N2, hosts from other nets:** unchanged; a new driver into a standing route is the patch's.
- **The reversed tree** (one belt end consumer, several drivers: `mode == "reverse"`) still merges
  by splitters; only the hub mode goes through the lane search.
- Drills (`DropSink`) and ports with lane needs (`job.lanes`) stay on the hub search.
