# The lane router (PLAN-4.0 part N): lanes as the search's resource

Written 2026-11-08 on `claude/40-lanes`. DESIGN-LANES-2.1.md (the October branch, Rory's
decisions A1-A7 of 2026-10-24/25) restated for today's toolkit: units routed once with a store,
`NetJob`, the design database, patching by branch, one physics table (`fkcore/lanephys.py`) and
one judge (`lanes.reach`). This is the spec the kernel port follows; `fkcore/lanesearch.py` is the
Python reference, `native/fkroute/src/lane.rs` the same search step for step.

## 1. The model (what October decided, what stands)

- **The lane is the unit.** A belt tile has one heading and two lane slots, L and R looking
  along the flow. A net does not own a belt: a belt tile is two lane slots any nets may hold,
  one item per lane; a net alone on a belt holds one lane and the other is free for the search
  (A6d, "one net per belt is retired"). Two nets on one belt are two lane facts, not a pair job.
- **One physics table.** Everything that happens to lanes is a row of `lanephys` (CORE-V2's
  measured table): keep moves (straight, turn, tunnel, splitter), `side` (both incoming lanes
  onto the near lane), `ug_side` (only the open side's lane goes through, the other is blocked),
  `drop_lane`, `turn_drop_lane`, `mine_lane`, `entry` (how a feed enters: a belt fed from one
  side with nothing behind turns, with something behind or from both sides it side-loads). The
  search, the kernel (`lanephys.table()` as data; nothing in Rust states a rule) and the judge
  read the same rows. A rule anywhere else is a bug.
- **One judge.** What a laid layout's lanes hold is `lanes.reach` over the lane graph
  (`lanes.build` over `connect`), labels carried along every edge by the table. The search
  predicts lanes with the same rows, so it cannot disagree with the judge where the moves are
  the table's; `routed`'s WRONG-LANE stays the audit after the fact.
- **No join by accident** (A6b). A connector next to another net's joins it without anyone
  meaning to: a belt pointing into a belt side-loads or runs on into it; an inserter beside a
  belt picks from or drops onto it; an entrance pairs with the first end ahead. So every move
  checks what it would feed and what would feed it. A join the search chose is a move it priced
  (an entry, a ride, a drop onto a host) and is reported `shared`; anything else is prevented
  (the tile a host's chain ends into is entered only from that chain; a leaf's front is never a
  host; the tile ahead of a belt end is the consumer's own belt) or, where it still happens, a
  check line (`unchosen`: a pair of nets whose items meet on a belt no `shared` line reports).
- **Sharing costs.** A tile ridden on a host costs `ride` (0.15) against 1 for a belt of one's
  own, so nets share where the search finds that cheaper. Negotiation over lane slots (N4): a
  belt lane is a resource `(tile, lane)`, everything else `(tile)`; pres and hist as today.

## 2. The state

`(x, y, h, ex, L, R)`: steiner's belt state (the tile, the heading it arrived with, just exited
an underground) and what the belt's two lanes hold, as small ids: `EMPTY` 0, the job's nets
1..k, `FOREIGN` (a standing carrier's passenger from outside the job). A state on a host's tile
is a **ride**: the net's own belt is not there; its items are on the host's lane it entered on.
A belt's real heading is where its move goes (a step may turn it; a Fixed end turns into its
consumer); a state reached by a stub side-load, a drop root and an exit keep their heading.

## 3. The moves and their lane effects

| move | lanes (the table) | cost |
|---|---|---|
| step, turn | kept | belt (+ turn) |
| jump (an underground pair) | kept (tunnel) | ug |
| split (a splitter cut into a straight own belt, steiner's start) | kept (splitter) | split - belt |
| **side-load** into a belt of the own tree or a host | both lanes onto the near lane; onto an underground end only the lane on the open side, the other blocked (lost); a turn where nothing feeds the target | ride (a host), 0 (the tree: an attachment) |
| **stub**: a new belt across the way with an empty belt behind it | a side-load onto an empty belt, the near lane | 2 belt |
| **ride** a host's chain | the hop's move as the table says (straight, turn, tunnel, side, ug_side), merged with the host's content | ride a tile |
| **leave** a host's chain end (only the net itself aboard) | kept | belt |
| **drop** from a driver machine onto a new belt, a tree belt or a host | `drop_lane` (across: the far lane; in line: the right lane); onto a turn `turn_drop_lane` | hand (+ belt / ride) |
| **tap** into a consumer | picks both lanes: the net's item must be on one; nothing rejected on the other | tap / long_tap |

Every merge is generic: the table's edges move the feed's lanes onto the target's; a lane that
would hold two ids, or a move that leaves the net's own items nowhere, is no move. Hosts are
given as data (`Host`: tile, heading, kind, lanes, its chain `next`, its `feeds`, the free
`leave` tile); the entries into them and the hops along them are precomputed with the table
(`_host_entries`, `_hops`) and checked downstream (`_down_ok`: no lane two ids would share, no
met goal of another net broken), so the kernel only merges. A curve is never entered (a second
feed would turn it into a side-load and move the host's own items); an unfed empty belt is
(a turn). A side-loaded tile keeps the heading the stub gave it.

## 4. Goals, in lanes

A goal is a condition on the lanes at a tile, never a construct:

- a **pair's consumer** (`lanes A | B`, a Fixed belt end): `need = (A, B)`; a belt end of the
  pair that takes one net's item alone (a column's pass-through, `NetJob.alone`, 4.0.5): that
  net only, `(A, A)` where it comes in on a belt, else the lane its drops give it;
- a **wide net** (`width 2`, two driver groups): `(X, X)`; a **lane pin**: `(X, EMPTY)` or
  `(EMPTY, X)`;
- a **port**: what its declaration says (`ANY` where it does not care);
- a **tap** (a machine): the net's item on some lane of the tapped tile; `reject` ids whose items
  the machine would take but must not get.

`lanes_ok(need, L, R, me)`: an id must be there, EMPTY empty, ANY anything, another job net
there or not yet (its lane EMPTY until it is routed), and while the net still has drivers to
attach its own lanes are PENDING (itself or nothing yet); at the end the goal is checked as
declared. A Fixed end reached by a stub must already run the way it leaves.

## 5. A job

A job is k nets (a pair: 2; a wide net: 1 with two driver groups), routed in every order (the
cheapest kept, as October's `best_of` over net order). Per net, a `LaneTree`: consumers first
(forward legs from the first driver: a belt end with the lanes it carries, or a machine's drops
onto a new belt), then every other driver attached to the **stem** (the belts upstream of every
consumer met: a side-load, straight into an unfed root's back, a drop onto a tree belt) or to a
goal by riding a host. After every leg the tree's lanes are propagated again from its roots by
the table (`propagate`: own belts by `fed`, ride states by the move that entered them) and every
goal met so far must still hold, else the leg is refused. Each tree then becomes a host for the
nets after it (its lanes as labels, its riders' items carried on along its chain), the job's
inserters are blocked for them, and a tap another net laid is met by riding to the tile it
picks from (one inserter picks both lanes: a pair's `A+B` tap).

Today's join is one layout of this: A side-loads an empty stub, B side-loads the same tile from
the other side (or rides A's belt); both come out of the search, with no join tile, `reserved`
behind, stub belt or `no_bend` named anywhere.

**As built in N3 (wave 2).** Routing A's whole tree first and B against it is myopic where
B's drivers are far from A's natural path (the old join placed its root by the summed walking
distances of both nets and the consumers, a three-terminal shortcut). So a job may carry a
**waypoint** (`Way`: a tile, a heading, a need in lanes, non-terminal): the first net's stem
must pass it holding its lane alone, and the tree goes on from there; `pairs.route_lanes` tries
no waypoint and `joins()`' best four candidates, both net orders, and keeps the cheapest by the
search's own prices. Two more moves fell out of the physics: the **meet at the end** (a Fixed
end reached by a turn holding the net on both lanes is provisionally met when the goal names the
other net on the other lane and that flank is free; the other net's entry there, allowed at a
chain's end, makes the turn a two-sided side-load and the table puts each net on its lane), and
**stub pruning** (where both nets side-load one belt, `lanephys.fed` says the empty root behind
it changes nothing, so it is taken out and the belt roots the tree as a `joint`). A stub's target
stays a plain belt (an entrance side-loaded loses a lane, so it never starts a tunnel), a move
that blocks a lane carrying items is no move, drops use the short hands first (a long hand
only where no short one routes, or where the driver's flow fits one), a source gets as many
drops as `route._link_k` sizes, a tap of a wide net or a pair wants the lanes its belt ends want
(`Tap.need`), and a wide net's drivers fill one lane up to its capacity and then the other
(`LaneJob.rates`, `cap`), which replaces 2.0.54's two groups by rate.

**As built in 4.0 (wave 3).** A wide net's lane loads are counted where the items reach the
goals, not where a driver attaches: `LaneTree.tokens` traces each driver's items by the same rows
as `propagate` (each driver a label of its own), `end_loads` sums their rates per lane at the goals
met, and `lane_map` gives, for each lane of each tree belt, the goal lanes its items end on (edge
by edge, `lanephys.fed` with every feed of the child as it stands). A driver's entries and drops
are masked by the goal lanes they lead to (a branch that side-loads downstream moves its lanes),
first the full lane's, then the other's, then none; where its items still reach the full lane the
next mask is tried. A leg never lays two pieces on one tile, an attachment included (`_tiles_apart`
on the attach path, the kernel too: a drop root's leg looped back over its own first tile, two
belts on one tile, which the judge then saw as a broken route). **A plain net of several drivers**
(the old hub: every driver merged by splitters into one trunk) is one lane-state job
(`route._lane_hub`; 5.0 step 1: `route._lane_job`, for every plain belt net, one driver or many, see
`notes-50-bench.md`): its first driver's tree to every consumer, every other driver attached by the
table's moves, its belt ends' goals `Fixed(need=(ANY, ANY), nets={1})`; a machine the tree taps is
tapped once (an attaching driver's leg goes into the tree or a goal not met yet); the hub search is
the fallback where the lane search finds no route (and stays for drills and ports with lane
needs). A later build that adds a driver to a route that stands is the lane search over
the standing route as its seeded tree (`route._grow_net`, 5.0; the 2.0 patcher `_patch_net` is
gone), judged by `connect`; `tests/test_lane_growth.py` shows the
grown and the routed-once forms end alike.

## 6. Where it lives in 3.x

- A unit routes its nets once with a store; a job is one `NetJob` (a pair's `parts`, a wide
  net's halves) turned into a `LaneJob` (ids, starts with their lanes, sources, goals in lanes).
  N2: after each net lands in a unit, `lanes.reach` labels its carriers incrementally and the
  unit's carriers with a free lane are the next nets' hosts; the design database keeps the
  labels. N3: `pairs.route_lanes` stops enumerating (48 part routes) and runs one job; `_widen`
  is the same job with two driver groups. N4: `_negotiate`'s resource becomes `(tile, lane)`.
  N5: m2m's `LeftTap` is the drop rule's lane choice; ribbons keep their bundle search.
- Patching by branch: a net's route is the connectors its items flow through (the labels), so
  what still serves is lane reach, and a net whose items ride a belt goes stale when that belt
  moves (the dependency follows the flow).
- The record: a belt's `net=` is written by lane from the labels (`A|`, `|B`, `A|B`), never as a
  claim; ownership (`~A/b3`) still says who laid it. Every belt two nets share gets one `shared`
  line in the route report.

## 7. Step 2 of 5.0: holds, and the inserter as a move (PLAN-ROUTER step 2)

**Holds.** A hold is where a net's items can be. A belt lane is a hold already: the search state
`(x, y, h, ex, L, R)`. A machine or chest is a `Hold` (`lanesearch.Hold`, which replaces `Tap` and
the `("source", key, rect)` driver tuple). It has a rect, the nets it gives or takes, and `flow`,
the items/s that pass through it for this net (`route._NEED`, the same flows the rate model
uses). A drill is a hold too, with the tile it drops on and the lane `mine_lane` gives there. A
belt reaches it by standing on that tile, with no inserter.

**The inserter move.** One function (`lanesearch.hand_moves`) lists the inserters that can stand
between two holds. Each one is a tile, a hand name and a facing. The holds can be a machine's
rect or a 1x1 belt tile; the reach comes from the hand (1 short, 2 long) or from the force's arm
vectors. Every inserter link the search lays goes through this function:

| link | where the search offers it | was |
|---|---|---|
| machine -> belt | a driver's start: a drop onto a new belt, a tree belt or a host | `_driver_starts`' ring |
| belt -> machine | a tap goal met at the path's end | `TapSink.pick` |
| machine -> machine | a start that is already the goal: zero belts, the hand's price | `_direct_plan`, `_direct_pair` |
| chest -> belt, belt -> belt | the drop start and the carry hop (step 2.4) | steiner's 4.1 carry |

A move costs the price of its hand, per inserter, from one table: `inserter` (the short hands)
2.0 and `long-handed-inserter` 2.5. These were `tap`, `hand` and `long_tap`, and they are still
read under those names. `carry` is the price of a hop between belts. It stays off (None) by
default.

**Machine to machine.** A link between two machines with no belt costs exactly one hand per
inserter. Any belt leg costs a hand, at least one belt and a tap. So the direct link is the
cheapest leg wherever it fits, and the search takes it first: for every pair of a driver hold
and a consumer hold of the net, before any belt leg. A net is served when every driver reaches
every consumer. A driver with links into every consumer needs no belt. A consumer that every
driver links into needs none either. The belt tree is searched for the rest, from the drivers
and to the consumers that some pair still leaves apart. A link between two ends that the tree
joins anyway is not laid (that was `_direct_plan`'s `keep`). A pair whose hand another net laid
(`NetJob.shared`, `unitroute.hands_of`) counts as linked and lays nothing. It is step 3's host in
miniature (the finish's W11: the same record as a ridden belt, `unitroute.Ride.hands`).

**How many.** The count of a link comes from its flow: `ceil(flow / rate)`, where `rate` is what
one hand of that name carries at the force's hand sizes (`lanes.inserter_rate`, taking off a belt
or putting onto one). The search computes it when it lays the link, from the hold's `flow` less
what the hold's other links already carry. That covers a machine fed by a direct hand and a belt
tap, and a source with two drops. Nothing counts it beforehand, and there is no cap. Where k do not fit, the
leg is searched again for what fits round that hold, then one fewer at a time. That is a ladder
per goal, inside the search, not a whole-job retry. The rate check reports the shortfall.

**Lanes of several hands.** Each drop of a driver hold onto one belt fills the lane its tile
gives (`drop_lane`). When a hold's k drops would fill one lane past its capacity, each next drop
is first offered onto the other lane (`_full_lanes` with the job's lane cap and per-drop loads).
Wide nets already did this. Plain nets now do it too, without the wide net's other rules (no stub,
no splits).

**Shared inserter.** A hand into a machine takes every item the machine takes. So a hand of one
net that picks from a belt also carrying a second net's items, into a machine taking both,
serves both nets. The search offers this as a tap met where another net of the job already
picks (`Spec.tapped`, which exists today). It is the same move as the pair's `A+B` tap. Pricing
decides: the second net's tap costs nothing there. Across jobs it waits for step 3's hosts.

**Retired by this step.** `_direct_plan`, `_direct_pair` and `_direct_link` go into `hand_moves`
and the direct leg. `_direct_claims` stays: it is a cross-net order question (steps 3 and 4).
Without it, 14 nets of the mall tests lose their hands to belts that earlier nets laid first. `_lane_later` goes with the per-goal
ladder. `_tap_counts` as a pre-pass, `TAPS_MAX`, `_grow_attempts`' ladder and the mall special
case go into the count from flow (a mall chest's flow is one hand's worth by `_flow`, so the same
arithmetic gives one hand). `_lane_na`'s drill and carry refusals go into drill holds and the
carry hop. `TapSink`, `DropSink` and `LeftTap` go once nothing calls them. The tile-state tree
and hub stay only as the fallback that `_lanes_first` names, until step 3.

## 8. Open, and answered

- *May a net ride another net's belt that carries one lane?* Yes, priced, reported `shared`; a
  rebuild of the host re-lays the rider (Rory, 2026-10-24).
- *The state cap:* one job per search (a pair or a wide net); m2m and ribbons keep their lane
  handling until N5.
- *Templates' lane goals at their ports:* not in this release.
- *Not yet in the search (after wave 2):* a splitter branch off a host's belt and the splitter
  merge (October A6e), riding through a splitter as a chosen move, a drop onto a host whose
  chain the kernel then follows, FOREIGN passengers carried off a host (a ride leaves only when
  the net is alone aboard), rip-up and re-route (steiner's improve rounds), hosts from other
  nets' standing carriers (N2's labels per unit; today a job's hosts are its own trees), and
  with them the `(tile, lane)` holds of a ride in negotiation (N4 keyed the resources; nothing
  rides across nets yet, so no two nets hold one tile).
