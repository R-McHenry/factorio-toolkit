# The lane router, as built (router 5.0)

Rewritten 2026-12-07 on `claude/router50-finish` at `87a2e2b` (`compiled.ROUTER` 5.0-w16.25,
kernel 0.5.10), for a developer who has to change the router. It says what the code did then;
section 4's ladder and climb are no longer in the code (see the note there).
Where a statement rests on a note and not on code I read, it says so. The earlier text of this
page (the PLAN-4.0 part N spec of 2026-11-08, with the October decisions A1 to A7 and the 4.0
waves) is in git history; much of it still holds and is summarised in section 1.

Plan and history: `..\assessment-20261206\PLAN-ROUTER.md`; the builders' handovers
`docs\notes-50-finish.md` (W3 to W16, the targets, the review jobs) and
`docs\notes-50-fix-{judge,kernel,tests}.md`; the release draft `docs\RELEASE-5.0.md`.

## 1. The model

- **Lanes are the resource.** A belt tile has one heading and two lane slots, L and R looking
  along the flow. A search state is `(x, y, h, ex, L, R)`: the tile, the heading it arrived with,
  whether it just left an underground, and what each lane holds as a small id: `EMPTY` (0), one of
  the job's nets (1..k), or `FOREIGN` (255, a standing carrier's passenger from outside the job).
  Goals use two more values: `ANY` (-1) and `PENDING` (-2, "the net itself or nothing yet", while
  a net still has drivers to attach). `lanesearch.lanes_ok(need, L, R, me)` is the one test.
- **One physics table.** Everything that happens to lanes is a row of `fkcore.lanephys`
  (`table()`, `fed`, `drop_lane`, `turn_drop_lane`, `mine_lane`, the side-load and underground
  rows). The Python search, the kernel (it takes the table as data, `physics`) and the judge read
  the same rows; no lane rule is written in `lanesearch.py` or in Rust.
- **Holds and moves.** Items are on a belt lane, in a machine or chest, or on a drill's drop tile.
  A move takes them from one hold to the next: step, turn, underground jump, splitter, side-load,
  stub, ride along a host, leave a host, drop, tap, mine, carry, drop under (the moves are listed
  in `lanesearch.py`'s module docstring). **A hand is a move**: `lanesearch.hand_moves(src, dst,
  free, hands, arms)` lists the inserters that can stand between two holds (machine to belt, belt
  to machine, machine to machine); a machine end is met when one of its hand options is laid
  whole. There is no `Hold` class: a consumer machine is a `Tap`, a driver machine is a `Put`
  (with its options) or a `(key, rect)` source, a drill is an entry of `LaneJob.mines`.
- **Nets never mix.** A route is correct when every driver reaches every consumer at the rate
  asked and no item of one net reaches another net's sink. Every entry onto a belt checks what it
  would feed downstream (`_down_ok`, `_down_bad`: no lane two ids would share, no other net's met
  goal broken, no foreign belt end, no "poison" pick into a machine that is no consumer of the
  item). A join the search chose is a priced move (an entry, a ride, a drop onto a host) and is
  reported `shared`. `connect` judges the laid layout afterwards (SPILL, open nets), and a hand
  that picks from a belt of two nets is no SPILL where the machine takes none of the other net's
  items (`connect._hand_leaves`).
- **Sharing costs.** A tile ridden on a host costs `ride` (0.15) against `belt` (1) for a belt of
  one's own (`lanesearch.COSTS`, `steiner.COSTS` plus `ride` and `hand`).

## 2. One net: from `NetJob` to the lane search and back

`route.jobs(flat, lay, cat, ctx=)` makes one `route.NetJob` per net: `starts` and `goals` (belt
ends as `(tile, heading)`), `taps` and `sources` (machines as `(key, rect)`), `drops` (drills),
`parts` (a lane pair), `wide`, `pin`, `straight`, `rates`, `alone`, `direct`, `shared`, `even` (a
`balance` net), `fluid`.

The path of a plain net, fresh in a unit:

1. `route._route_one` tries the net's neighbourhood box (`_near_box`), then wider boxes up to
   `WALK_BUDGET` (3,000,000 ends x area), calling `_route_in` for each.
2. `route._route_in` clips the ground to the box, builds the blocked set (`_ground`) and the
   underground spans (`_ug_spans`), and dispatches on `lanejob.kind(job)`: anything but "plain"
   goes to `_lanes_asked`; a plain net goes to `_lane_job` (a `straight` net first straight, and
   `STRAIGHT_NET` fails with "no straight route" where none exists). The result passes
   `_settle_leaves` (a tapped belt's last tile is turned off another net's belt).
3. `route._lane_job` builds `_Bounded(blocked, box, spans, ctx=)` (a `steiner.Grid` with the soft
   ground of the round), takes `ctx.hosts(net)` for a fresh plain net only, and calls
   `lanejob.build` then `lanejob.run`. Where the hands' far row is "last" and a machine with long
   hands among its options is left short, it searches again with both rows priced
   (`Delta(far_last=False)`), and once more with that machine's cheapest option forced
   (`Delta.forced`, `options_all[0]`); each retry is kept where the ends lack less
   (`lanejob.lacks`). It then cuts tails (`_no_tails`), records `job.short`, `job.notes`,
   `job.ride` (`unitroute.Ride`), `job.grown`, and writes the report line.
4. `lanejob.build(cat, job, ctx, standing, hosts, delta, straight, grid, relax, member)` returns
   `Variants` in tiers. Every machine end goes in with its options (`_tap`, `_put` ->
   `route._end_options` -> `handopts.options`). A plain net gives one variant, plus one with
   `LaneJob.under` (the tunnel under a source) where a source's cheapest option has two or more
   hands. A pair gives both flips, the orders, and meet points (`pairs.joins`, `MEETS` 4), after a
   tier of the machine-to-machine links (`lanejob.links`). A wide net or a pin gets, in the widest
   box only (`relax`), a last tier on any lane with a note. `build` sets `LaneJob.spread`,
   `branch` (False for a `balance` net) and `legs` from the delta.
5. `lanejob.run(grid, variants, ctx, limit, hosts, accept)` searches a tier at a time with
   `lanesearch.route`, keeps variants that route whole (`whole`), and returns the cheapest one the
   caller's `accept` takes (for a pair, wide net or pin: `pairs.write`, the lane judge and writer).
6. `lanesearch.route(grid, job, hosts, costs, limit, orders)` tries up to 6 orders of the job's ids
   (`itertools.permutations`). Per id it builds the hosts (`build_hosts`, filtered by `_usable`
   when they come from a `Hosts` view), routes the net's tree with `_route_net`, then makes that
   tree a host for the ids after it. A net whose stub squeezed it onto one lane is tried once
   more with `no_stub`. The result with the fewest problems, then the lowest cost, is kept.
7. `_route_net` runs `_route_tree`; where the ends were ranked (`_first_ends`) and the tree has
   problems, again in the ground's order; where it has none, each other machine driver may lead
   (`_leads`, `LEAD_TRIES` 3), kept where cheaper and no machine gets less. A driver left apart
   from a stem of one belt (`LaneTree.apart`) also gets the lead tries.
8. `_route_tree` builds the `LaneTree`: a standing tree first (`_seed`, for growth and seeds);
   the machine-to-machine links (`_direct_links`, `hand_link`, the cheapest leg there is); the
   consumer legs from the first driver (`_leg_on`, one leg = one A* by `_leg`, to the nearest
   target, the targets ranked by `_first_ends`), each `_attach`ed and followed by `_fill` (more
   hands at a machine until an option is whole; a splitter's branch judged by `_thin`); `_unstick`
   where goals are left; `_reroute` (each consumer branch searched again); every other driver by
   `_join` (`_tree_entries`: side-load, back of an unfed root, drop onto a tree belt, mine, carry);
   `_reroute_drivers`; a driver's other drops until its option is whole. After every leg
   `propagate` gives the tree's lanes again from its roots by the table, and every goal met must
   still hold.
9. Back in `route`, the tree's `entities(net)` are the carriers (`~net/b<k>`, `u<k>`, `s<k>`,
   `i<k>`).

Machine ends: `lanesearch.Tap` (a consumer: `options`, `flow`, `far_now`, `over`, `lent`,
`no_pick`, `pick`, `hands_at`) and `lanesearch.Put` (a driver's options). The count of hands comes
from the end's flow and the option, not from a pre-pass. A link's count is `route._link_k`.

## 3. The unit and its negotiation

`route._route_layout` routes a build unit by unit (sealed modules inside out, then the top level).
Per unit, in order (`fkcore/route.py`, the loop after `stuck`):

1. The order: nets that cannot move (`stuck`: machine-to-machine hands only) first, then
   `_feed_order`; ribbons and seeded nets lead and are laid first on hard ground (`lay_lead`).
2. `negotiate_unit(plain, hard)` over the other nets, unless the unit's or the net's
   `ground.mode` is "off". It wraps `_route_one` as the search callback (with `ctx.hosted(view)`
   when sharing is on, the ring pre-price `ring_prior` as `prior`, `stuck`, and a search memo
   keyed on `(net, ground, prices)`) and calls `unitroute.negotiate`.
3. `unitroute.negotiate`: round 1 searches every net alone on hard ground. Rounds 2 to
   `NEG_ROUNDS` (8): a clashing, failed or stale net searches over the soft ground (others' tiles
   priced, `Soft` with per-axis tunnel spans) and, where that pays or it has something to ride,
   on the others' routes as hosts; it takes the cheapest known route at the round's prices whose
   hosts still stand (`UnitState.best`, `KNOWN_MAX` 6). `pres` doubles (`NEG_GROW` 2.0) and
   `hist` grows on contested tiles. Then `settle` (only the clashing nets, most-ridden first, then
   stuck ones), and where more than one round ran `tighten` (`TIGHTEN_PASSES` 4), `give_way`
   (`YIELD_PASSES` 3, `YIELD_GROUP` 4), `ordered` (the unit once in order, kept where cheaper);
   with sharing on, `swap` (a host and its riders laid again with a rider first, `SWAP_PASSES` 3,
   `SWAP_GROUP` 5). No clock is read: a unit's result is a function of its jobs, ground and order.
4. A net the negotiation found no route for moves to the end of the order; a host is laid
   before its riders. `route_once` lays the proposed routes in order (a proposal is checked
   against what was laid after the negotiation, `unitroute.fits`) and searches the rest.
   `_Dressing` writes riders into host carriers' `net=` (`A|B`).
5. `climb_unit(u, ...)` (section 4), skipped where a promotion swapped another net's belts in
   the unit.
6. The unit's fluid nets (`fluid_unit`, `fkcore.fluid_route`), then the store and twins.

Resources (`unitroute.holds`): a belt lane is `(x, y, lane)`, anything else `(x, y)`. A hand's
tile is a resource, so two nets on one machine settle by price; `LaneTree.soft_at` makes a hand,
a link's gap tile and a splitter half pay the soft price.

Hosts (`unitroute.World`, `HostView`): one lane trace of the unit's ground (`connect.graph`,
`lanes.build`, `lanes.contents`), never a carrier's `net=` label. `view(net)` gives a
`lanesearch.Hosts` (rows plus `ends`, `poison`, `lent`, `no_pick`, `owner`, `spare`, `alias`);
`mixes(net, laid)` judges a ride again on the trace with the route on it. No hosts for a frame
over `HOST_MAX` (1500) entities. Only a fresh plain net gets hosts (`_lane_job`: not a pair, wide
net, pin, growth or seed). A ride ends only at a hand or an alias tile (`_usable`).

## 4. The ladder and the judge

> **Out of date.** 5.0.2 took the ladder out (`docs/RELEASE-5.0.2.md`): nothing in the router
> raises a setting by itself. Routing settings are what the designer writes (`settings` lines,
> `route --settings`, `fkcore.routesettings` and `fkcore.settingwords`), the `hands` and `tier`
> steps raise hands and belts under what `--allow` names, and the judge reads a shortfall behind
> a setting as `limited by setting`. The text below describes 5.0.0 and 5.0.1.

**The unit judge** (`fkcore.flowcut.judge_unit`): the flow judge (`fkcore.routed`:
`lanes.build` and `throughput.solve`) over one unit's own entities, its ports as the boundary (an
in-port a source at the design's ask, an out-port a sink; `routed.port_flows` counts a port's
sides, not its nets). Behind a boundary machines run at V1's nominal utilisation. Each short row
is classified: three bounds (source, sink, corridor) give `design` where one is under the ask;
an element the design laid, a sealed port asked past its width, an "upstream share" or a
`limited` net give `design` too; otherwise `router`, with the binding element (`cut`: the
connector at capacity, where the items stop, or the max-flow cut).

**The climb** (`ladder.climb`, called from `route.climb_unit`): for each router-bound root, the
first router-owned element of `flowcut.cut`; its kind picks the rungs (`ladder.PATH`: hand 1, 3,
4; lane 2, 3, 5, 6; splitter 3, 5, 6; belt 5, 6) and `next_rung` the next one under the net's
ladder. A try comes from `acts(J, short, el, rung)` in `climb_unit`:

| rung | choice | the try (`climb_unit.acts`) |
|---|---|---|
| 1 | `hands.count` | the hold asked what the judge requires (`RouteCtx.asking`): the net laid again with both rows priced (`Delta(far_last=False)`); for a hand between two machines, laid again with a belt leg beside it (`Delta.legs`); grown over what stands; then, for one hold, laid with each of its first `CLIMB_FORCED` (2) options forced (`Delta.forced`) |
| 2 | `lanes` | laid again with drops kept off a full lane (`Delta.spread`) |
| 3 | `branch` | a splitter's thin branch (`Delta.branch` True), an output priority, or no splitter (False) |
| 4 | `ground` | the hold's ring tiles priced (`CLIMB_RING_PRICE` 4.0) and its nets negotiated again |
| 5 | `width` | `widen`: `m2m.Measure` and `m2m.augment` add runs by `lanesearch._augment` legs |
| 6 | `tier` | `faster`: `tiers.ask`, the carriers renamed in place |

A try is kept only where `ladder.better` holds (the net's rate rises, no net that met its ask
falls below it); else it is undone. `Ladder.effort` (3) tries that lay something per unit.
Rungs 1 to 3 above are read from `acts`; rungs 4 to 6 from `ladder.py`'s docstring, the names
`widen` and `faster` in `climb_unit`, and the W13 and W14 notes.

**Defaults** (`ladder.Ladder`): `hands` far row "last", `lanes`, `branch`, `width`, `tier` "off",
`ground` "negotiate", `share` "auto", `effort` 3, `would` False. So only rung 1 climbs by default. A
row whose next rung is off stops `design: rung N (name) is off` with the element. With `would`
(a ladder word), rungs 5 and 6 (`ladder.WOULD`) are laid, judged and undone to say what they
would buy, at most `effort` such dry runs a unit; where every rung left on the path was dry-run
and none raised the rate, the row reads `router`. A net that rides or is ridden, or is kept as
laid, is `frozen`: stopped before any rung, with its sentence. `s.by == "taken upstream"` stops
as `router` with nothing tried. A unit over `CLIMB_MAX` (1500) entities is not judged.

**Settings** (`fkcore.rungs`): one grammar in three places (`route --ladder`, a `.fk` `ladder`
line and net-line words, a net file's `# ladder:` line), laid over each other build < module <
net < file by `rungs.resolve` into `RouteCtx.ladders`; `RouteCtx.ladder_of(net)` walks up the
module path.

The route report gets one `short` line a root (`flowcut.line`); a kept try shows as `; ladder
rung N: ...` on the net's `routed` line; `Routed.shorts`, `Routed.climbs`, `Routed.accepted`.

## 5. Store keys and memo

- **Compile key** (`route.unit_parts`, hashed by `route.key_of_parts`): `router`
  (`compiled.ROUTER`), frame size, kind, rotation, children's keys, `settings` (hand, ribbon
  tiers, pipe; hand sizes and the pinned hand only where not the default), frame tiles for a
  polygon, `instances`, `standing`, `catalog`, `terrain`, one `net <name>` part per net (ends,
  items, lanes, seed), and where not empty: `sizing` (links above one hand), `hand options`,
  `through`, `ladders` (`RouteCtx.key_part`: () at the defaults), `asks` (`_asks_part`: the rate
  model's utilisation of each machine and share of each sink, 3 places; port flows left out so
  unevenly fed twins stay twins), `takes more` (the ends' over). Any change to what is laid bumps
  `compiled.ROUTER`, so every stored unit is laid again once.
- **Store entry**: the unit's routes, plus `climb` = {"shorts", "how"} with names relative to the
  unit (`_REL` "@"), read back by a store hit or a twin through `_shorts_moved` and
  `_ladder_tail`. A unit compiled "from standing" is stored with no climb.
- **Failure memo** (`route._ground_key`, `MEMO_VERSION` 2): a net that failed is not searched
  again while its ends and ground stand; the key holds `_search_part` (the ladder without its
  accepts, `rungs.routing`; hand sizes; pinned hand).
- **Net files** (`fkcore.design`, written by `flow._write_nets`): `rides:`, `# ladder:`, `used`,
  `accepted`, `# asked:` (`flow.net_ask`; `flow.ask_rose` writes the "its ask rose" line for a kept
  net).

## 6. The kernel boundary

- **In Rust** (`native\fkroute`, crate 0.5.10, built beside `fkcore` by
  `python tools\native_build.py`): `lane_astar` (`lane.rs`, one leg), `walk` (`grid.rs`), the
  physics table (`physics.rs`), `place` and `place_seeds` (`place.rs`), and territory
  (`territory.rs`). The grid is made by `steiner._native_grid`; the soft ground and per-axis
  tunnel spans go in with it (since 0.5.7).
- **Data handed in per leg** (`lanesearch._leg_native`): the starts with their `g0` (soft price
  included), the goals with their lane needs, the host entries and hops (computed in Python by
  `_host_entries`, `_hops`), `sp.extra` (tiles shut for this leg), and `alias` (goal index, host
  tiles; since 0.5.10).
- **Callback into Python**: a tap goal's test and price (`_tap_goal`, passed as `tap_goal`).
- **Python around the leg**: `LaneTree` and everything in it (`propagate`, `_attach`, `_join`,
  `_fill`, `_reroute`, `_seed`), the start rows, `_augment`'s set-up, the negotiation, the climb,
  the judge.
- **Version gate**: `lanesearch.KERNEL = "0.5.10"`. `native_on()` returns False for `FK_NATIVE=0`
  or when no fkroute is importable (legs in Python, silently in the second case), and raises
  `KernelMismatch` for any other version or a kernel without `lane_astar`. `_leg` falls back to
  `_leg_py` only on `_UNSUPPORTED` (a grid the kernel cannot take) or a TypeError/OverflowError.
  `FK_NATIVE=check` runs both and raises on any difference. `tests\test_lane_parity.py` holds the
  two legs together (families including `soft` and `alias`, and planted faults).
- Raising the kernel means raising `Cargo.toml`'s version and `KERNEL` together, and rebuilding.

## 7. Who owns what

| file | owns |
|---|---|
| `fkcore\route.py` (6,795 lines) | `NetJob`, `jobs`, `route_layout` / `_route_layout` (units, ribbons, negotiation call, laying, climb, fluids, store, twins), the five entry paths (`_route_in`, `_lanes_asked`, `_route_seeded`, `_route_promoted` with `_promotable` / `_promote`, `_grow_net` from `_standing`), `_lane_job`, sizing (`_sizing`, `_end_options`, `_link_k`, `_over_asks`, `_thru`), keys (`unit_parts`, `_asks_part`, `_ground_key`, `_search_part`), `_no_tails`, `_settle_leaves`, `_repair`, `_Dressing` |
| `fkcore\lanejob.py` | `kind`, `flat`, `Delta`, `Variant(s)`, `build`, `run`, `whole`, `lacks`, `links` (a pair's hands), `member_job` (a pair grown a net at a time), `thru_of` |
| `fkcore\lanesearch.py` | states and moves, `Fixed`, `Way`, `Tap`, `Put`, `Host`, `Hosts`, `Standing`, `LaneJob`, `LaneTree`, `Result`, `route`, `_route_net`, `_route_tree`, `hand_moves`, `hand_link`, `_direct_links`, `_leg` / `_leg_py` / `_leg_native`, `KERNEL`, `KernelMismatch`, `_augment` and `Cut` (width legs) |
| `fkcore\unitroute.py` | `UnitState`, `negotiate`, `settle`, `tighten`, `give_way`, `ordered`, `swap`, `fits`, `ring_price`, `Soft`, `Ground`, `World`, `HostView`, `Ride`, `hands_of`, `with_rider` |
| `fkcore\ladder.py` | `Ladder`, `RouteCtx`, `RUNGS`, `PATH`, `WOULD`, `next_rung`, `better`, `climb` |
| `fkcore\rungs.py` | the ladder's words: `parse`, `text`, `resolve`, `routing`, `accepted` |
| `fkcore\flowcut.py` | the unit judge: `judge_unit`, `UnitJudge`, `Short`, `cut`, `bounds`, the classifier, `analyse`, `line` |
| `fkcore\handopts.py` | hand options: `options`, `room_of`, `fits`, `Settings`, `Choice` |
| `fkcore\pairs.py` | a pair's meet points (`joins`), judge and writer (`write`), `merge` |
| `fkcore\m2m.py` | width: `spec_of`, `Net`, `Measure` (max-flow on lanes), `augment`, `report` |
| `fkcore\tiers.py` | `ask`: the slowest belt tier per carrier |
| `fkcore\steiner.py` | what the searches share: `Grid`, `COSTS`, `split_tiles`, the kernel's door (`_native`, `_found`, `_native_grid`), `ribbon` |
| `fkcore\lanephys.py`, `lanes.py`, `connect.py`, `routed.py`, `throughput.py`, `maxflow.py` | the table, the lane graph, the connection judge, the flow judge |
| `fkcore\ribbons.py`, `fluid_route.py` | ribbons (their own bundle search) and fluids: outside the lane search |
| `tools\route_bench.py`, `route_engines.py`, `route_done.py`, `route_orders.py`, `router_tests.py`, `hourglass.py` | the bench, the tally, the gate, the order spread, the suite runner (`ROUTER_GLOBS`), the width bench |

## 8. What is not built, or not confirmed

- **Not built.** Hosts for pairs, wide nets, pins, seeds and growth; a ride that leaves a host
  and walks on (it ends only at a hand or an alias); growth of a widened net (it is laid again);
  the augmenting run as a move inside `LaneTree` (it is a leg on a run-tree of its own); corner
  taps off a belt (`hand_moves` offers corners for machine-to-machine links only); group carry
  (two hands as one carrier); a carry round a corner; the tap goal as kernel data and the tree
  bookkeeping in Rust (W17's other parts). (5.0.30 built the carry hop inside a leg by a long
  hand, `lanesearch.HOP`, in both legs, kernel 0.5.14; and turned `carry` and `long_carry` on
  by default: `docs\RELEASE-5.0.30.md`.)
- **Kept, with reasons in the notes.** `_route_seeded`'s piece-by-piece body (a seed that is no
  tree), `_promotable` / `_promote` / `_route_promoted` (belts of nets not laid this run, which no
  round can price), `ordered` (still wins in some orders), `_Cells` / `_Near` (growth judged on a
  local window), two price dicts (`ctx.costs` for ribbons and the walk, `ctx.lane_costs` for the
  lane search).
- **Read from notes, not confirmed from code here.** Whether `ribbons._walk` runs on the
  kernel's `walk`; what rungs 4 to 6 lay in detail (section 4). The judge's drop onto an
  underground entrance in line from ahead is the table's rule, not a lab line (W6).
- **Stale text in the code.** `lanesearch.py`'s module docstring calls the Python leg "the
  fallback"; since 0.5.10 a wrong kernel raises instead. `route.py`'s header still describes a
  rebuild in the 2.0 patcher's words ("one branch per new end"); growth is `_grow_net` over
  `lanesearch.Standing`. `LaneJob.hands`'s comment names `route._passes`, which W16 deleted.
