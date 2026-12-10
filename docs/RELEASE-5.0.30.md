# 5.0.30: inserters are moves of the lane search, on by default (kernel 0.5.14) (2026-12-10)

Branch `claude/inserter-moves`. An inserter is now a carrier like a belt in the search every
build uses (the lane search, Python and kernel). Before, the `carry` move was off unless
`route --cost carry=N` was passed, and it had no long hand.

**The moves.**
- **Branch (`carry`).** A hand picks from a belt of the tree that runs on and drops onto a new
  belt two tiles out, in a splitter's place. This was 4.0.27's move. It is now on by default, at
  the inserter's own price (`carry` 2.0, the same as `tap`).
- **Long branch (`long_carry`).** A long-handed inserter does the same four tiles out, at 3.0,
  where something lies between (a gap tile taken), as the hop below.
  - **Why 3.0 and not `long_tap`'s 2.5:** a long hand and the belt it drops on stand in place of
    the 4 belts it spans. At 2.5 the pair costs 3.5, under 4 belts, so long hands replaced plain
    belt runs on open ground. At 3.0 it costs exactly 4 belts, so on open ground the belts stay.
  - **Why only over something:** a long branch off every belt of the tree to anywhere made
    compact-mall's route 25 times as slow (2 s to 52 s). On open ground a short hand and belts
    do the same job.
- **Hop (`lanesearch.HOP`, new).** In the middle of a leg, the belt ends and a long hand two
  tiles on carries the net over what lies between, onto a new belt two tiles beyond. This puts a
  crossing in an underground pair's place. It runs in `_leg_py` and in the kernel's `lane_astar`
  (0.5.14, `hop=`), held together by `test_lane_parity` (new family `hop`, 30 jobs, and two
  plants).
  - Like a tunnel, a hop is offered only over something: a gap tile taken by another net's belt,
    a pipe, a machine.
  - The belt it picks from must have an empty front, so its items stay for the hand.
  - From a belt end, a hand follows the same rule. Without it, a hand is laid where the belt
    should just run on.
  - On open ground, a hand off a belt end (or a hop) is offered only where it is cheaper than
    the belts it replaces (`lanesearch.carry_open`, `ug_open`'s rule). That is never the case
    at the default prices; at `belts=30` it gives the bucket brigade.

**Fixed on the way.** These bugs only showed once the move was on by default:
- An unknown take (a provider chest) counted as 0/s, so one hand was laid in front of a sink
  that takes a share of a full belt (smelter_array: 13.2 of 15/s).
- A standing route with a carry hand could not be held, kept or grown:
  - `_seed` didn't read the hand back;
  - `route._fragments` split the route at it;
  - `LaneTree.trunk` took its drop for a new source ("nowhere to start from").

**No net lost to the move** (route failures; for nets at zero see Open):
- **A net:** where the lane search leaves a net with goals unreached with the hands on, on
  hard ground, it searches that net again with `carry=off` and keeps the one with fewer
  problems (`lanesearch.route`).
- **A build:** a build that ends with a failed net, with the hands on and its nets
  negotiating, is laid again with `carry=off`. The one with fewer failed nets stays, and the
  route report says so in one line (`route.route_layout`).
  - The hands on offer change how a unit's nets settle the ground even where none is laid.
    On mall-shared, `fe` took the belt `gear`'s hands rode, and the judge after the units
    failed `gear`. Only a whole new laying finds what `carry=off` finds.
- **The time:**
  - the legs that mend a stuck tree (`_unstick`) lay no hand;
  - a leg is searched over every start at once before its room groups;
  - a refused leg's hand starts are asked together, not one by one.

**The kinds a carry hand is.** These are the build's choice; no kind is named in
`steiner.COSTS` any more.
- **A short hand** is the cheapest kind the build allows (the lower rung) that passes the flow
  below it. The kinds come from:
  - `route --hands A,B` where given;
  - else the build's own `hands --allow` line (a `.fkb`);
  - else the route's rungs, as before.

  A build script's `hands` call comes after its route, so a script names them in its route
  call: `b.route(hands="inserter,fast-inserter")`. The kinds and their rates are part of the
  route's keys (`price_part`), so a route laid under other kinds is laid again.
- **A long hand** is used only where the route allows the long hand at a machine: the route's
  hands name it, the far row is not off (`NetSettings.hands`), and robots can build it where the
  stock was read. `hands --allow` takes short hands only (it refuses `long-handed-inserter`: a
  long hand's reach is the router's choice, not a speed), so the long hand's permission is the
  route's.
- **No chest kind.** No move of the lane search lays a chest (4.0.27's chest hold went with
  the tile-state tree), so the default `wooden-chest` is gone. `route --cost chest=` is still
  parsed, as a price nothing reads. A move that lays a chest would take the build's chest kind
  and, with none named, stop with the error listing the chest kinds. None is built.

**What stays true.**
- **Rates.** A hand is offered only where one hand passes what the goals below it take
  (`_carry_room`, now per hand: `carry_rate` for the short one, `long_carry_rate` for the long
  one, both read from the catalog at the force's hand size).
- **Nets never mix.** A hand moves every item it picks, so it is offered only off a belt that
  holds its own net alone, in both the branch and the hop. Before, a branch could be laid off a
  belt with another net of the job aboard.
- **Isotropy.** The hop is tested in all four rotations.
- **The judge** grades the hands as rated connectors, as before (`connect`, `routed`).

**Settings.**
- `route --cost carry=off` turns the hands as carriers off (the default before 5.0.30), and
  `long_carry=off` turns off the long hand alone.
- `route --cost long_carry=N` prices the long hand's moves.
- `long-handed-inserter=N` prices `long_tap` and `long_carry` together.
- `compiled.ROUTER` is 5.0.30, so every stored unit is laid again once.
- `lanesearch.KERNEL` is 0.5.14: rebuild the kernel with `python tools/native_build.py`.

**Measured.**
- **Small designs** (scratch `exp.py`, the price is the router's):

  | Design | Main | Branch |
  |---|---|---|
  | `agent/docs/examples/steam.fk`, coal | 10 belts, 3 hands | 3 belts, 4 hands; one long hand hops the coal over the water pipe |
  | test_burner_row, coal | 7 belts, 2 undergrounds, 1 splitter, 1 hand (price 42.0) | 6 belts, 2 undergrounds, no splitter, 1 hand, 1 carry hand (40.0) |
  | test_carry's fan, plates | 1 splitter | a carry hand |

  Every consumer gets its ask in both, and 3.0/s is delivered on the fan either way.
- **Fuzz bench**, 190 designs (`tools/fuzz_bench.py`; `FK_FUZZ_COST=carry=off` for the first
  column, the branch both times, run side by side on the laptop). The `carry=off` column is
  main's to the figure.

  | Measure | `carry=off` | Branch |
  |---|---|---|
  | Nets failed | 2 | 2 (the same) |
  | Delivered share | 87.2% | 88.0% |
  | Designs at full rate (within 1%) | 77 (79) | 75 (82) |
  | Nets at zero | 134 | 162 |
  | Belts, undergrounds, splitters | 25,109 | 25,080 |
  | Inserters | 3,612 | 4,577 |
  | too-thin | 44 | 38 |
  | Leaks, WRONG-LANE | 0, 0 | 0, 0 |
  | Seconds | 194 | 270 |

  Per design: median 1.07x the time. Measured on main 5.0.29 (`72b8571`) with this branch on
  top, the same figures as on 5.0.24.
- **Dense units:**

  | Design | Main | Branch |
  |---|---|---|
  | `tests/data/mall-shared.fk` | 45 to 68 s, all routed | 123 s, all routed (laid again with `carry=off` after `gear` failed) |
  | `agent/docs/examples/compact-mall.fk` | 2 s, 1 link belted | 4.6 s, every link one hand |

- **Suites.**
  - `router_tests --full`: 868 of 870 pass, every module inside its timeout (108 s in all).
    The one red test is `test_route_orders`' spread (both its tests): see Open.
  - `spec_status`: 80 promises, 75 tested, 0 red.
  - `rebuild_check --template build-power.py`: 3 builds byte for byte the same.

**Tests.** New: `tests/test_inserter_moves.py`, one test per promise:
- a crossing over a belt in every rotation;
- a flow past one long hand tunnels instead;
- a long branch off a belt that runs on;
- no hand off a belt another net is on;
- a coal line feeding a row of burners by hand, graded (SPEC J1).

`test_lane_parity`: family `hop` and its plants; two plants re-quoted. `test_carry`: the
"off by default" tests deleted (they pinned what this release replaces).

These tests' subject is something else, and with the hands on their premise no longer holds,
so they route with `carry=off`:
- splitter shapes in `test_route`;
- the dear-belt tunnels in `test_route_cost`;
- a rider's growth and a seed no route gets round in `test_lane_growth_kinds`;
- line11's ride and mall-shared's rides in `test_unit_hosts`, and mall-shared's landing check
  in `test_unitroute` (with the hands on, mall-shared is laid again with `carry=off`: the same
  layout at twice the time);
- the promoting pass's count in `test_route_promote`.

`test_driver_side`'s room test expects the search over every start first.

**Open.**
- **Nets at zero: structural, and not the rate judge.** Every net at zero is routed and
  connected, and the judge credits a carry hand and a hop (the coal tests meet their asks
  through them). The bench grades each consumer against its ask: in z3_30 the cable reaches
  its chest (2.0/s), but the circuit machine is starved of iron and takes none. All 27 designs that lose a net (134 → 162 nets at zero) are
  designs where the supply is short of, or just equal to, what the machines can take.
  - A hand branch feeds its machine at up to full speed before the belt passes on, as any tap
    does. A splitter halves the belt.
  - Where supply is short, which machines starve moves, and a chain behind a starved one goes
    to 0. In z2_9 the iron is exactly the asks (1/s): the gear and belt machines run at 0.333
    against 0.143 asked, and the inserter chain gets none.
  - Total delivered rises (87.2% → 88.0%), and 9 designs reach full rate that didn't.
  - A hand can't take less than its machine consumes. Keeping a splitter's halving would mean
    not offering the hand on short nets, a design decision.
- **The order spread (test_route_orders): structural.** early-mall lays 148 to 164 carriers
  over four net orders (bar 2%, main 144 to 145).
  - With the hands on offer, a net's tree is built leg by leg on the ground the nets before it
    left, and `fem` and `cio` lay 3 or 4 hands and 18 or 26 belts depending on the order.
  - Narrowing that is the negotiation's work, not the move's.
- **A shared hand undersized** (z2_51, z4_39): one long hand into a machine also picks a
  rider's items (2/s through a 1.2/s hand). The hand options count only the net's own flow.
  Seen with the hands on, but the sizing is the ride's, not the carry's.
- **Machine-to-machine fuel** (an inserter passing coal from boiler to boiler) is not modelled
  by the judge as a net path, so the router doesn't lay it.
- **The hop's heuristic.** A hop covers 4 tiles for 4 belts' price, so the leg's heuristic is
  no longer a strict lower bound where hops are offered. The legs stay deterministic and the
  kernel mirrors them.
- **Not built.** A carry round a corner, and chest-to-chest relays.
