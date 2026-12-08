# 5.0.3: nets go where they belong (2026-12-08)

A route never brings a net's items to an end that doesn't ask for them. 5.0.2 could lay a paired
belt mixed when nothing better fitted, said so in a route line and a warning, and pasted it anyway.
The verdict then read such a layout as complete.

## The router

- **No mixed paired belt.** The one-id paired fallback ("LANES MIXED") is gone. When no layout keeps
  each net's makers on its own lane, the net fails with a reason that names the makers.
- **Every route is checked at its ends** by the physics item trace, before it is accepted: ports,
  consumers' pickups, makers' drops. It reads no `net=` labels. Where an item would reach an end that
  doesn't ask for it, the later-routed net at the crossing is laid another way or fails with the
  reason.
- **Harmless spills are allowed.** Items may still back up somewhere that reaches no end: a
  splitter's dead-end stub, a belt tail, a full lane.
- **A paired pair's tree belongs to the net that puts items on.** There are two trees only when both
  nets have makers.
- **A plain net feeding a paired port** arrives on the lane the port declares for its items, by a
  side-load.
- **A plain net leaving a paired port** takes its own lane alone. The search lays a new connector: a
  side-load into an underground entrance, whose closed side stops the other lane. The connector is
  not in the Rust kernel yet, so a job that needs it runs its legs in Python.
- **Kept routes:** a route kept from an earlier build whose ends would receive a foreign item is laid
  again.
- **Stored units:** `compiled.ROUTER` is "5.0.1", so each stored unit is laid again once.
- **Labels:** the `owner_net` relabelling is gone. The spill check is quiet without it once nothing
  mixes.

## The judge

- A paired net is graded per lane, by the item trace: a lane that brings an end an item it doesn't
  ask for is short there, naming the item.
- Routes not laid by the router (held, manual, seeded, patched) are graded the same way.
- `test_judge.MixedLanes` judges `f5656f8`'s two mixed layouts, stored in `tests\data`. Both read
  short; the old judge called them complete.

## Removed

- `report_checks`' LANE-MIX warning, `steps._lane_mix_checks` and `"lane-mix"` in `DEFAULT_CHECKS`.
- The fuzz bench's LANE-MIX row.
- The tests that asserted a mixed layout is laid.

## Measured

- **router_tests:** 848 of 848.
- **spec_status:** 75 of 80 tested, 0 red.
- **Steps golden:** identical.
- **Corpus** (`tools\corpus.py`): 25 of 32 pass, as 5.0.0. chain-puchain (round 3) and bay-pubay
  (round 4) route with nothing foreign at any end.
- **Fuzz set**, 190 designs:
  - 2 failed nets (z3_43, design-bound);
  - 0 WRONG-LANE;
  - 0 leaks;
  - 87.2% of the asked rate delivered;
  - 134 nets at zero;
  - 102.9 s.
- **Designs that routed before and fail now:** none in the router suite, the fuzz set, the examples
  or the corpus.
- **exp10's cells:**
  - `dbus`: 22 of 22.
  - `dbus2`: 4 unrouted as before, and its failure names the 11 machines it can't reach.

## Known

- `assessment-20261208\AUDIT-JUDGE-ROUTER.md` describes what is still shared between the router and
  the judge: the connect check in the repair loop, the hands and tier sizing from the judge's runs,
  `_port_lanes`, fluid ends, and the corpus asks.
- A tight frame still reads as a route fault, not design-bound.
