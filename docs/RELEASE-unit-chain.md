# unit-chain (unnumbered; ships in the next release): a build routed unit by unit keys and settles as a whole build (2026-12-12)

SPEC B9: the router can be called for one unit, and a whole build is those calls in turn. Until
now a chain of `route_unit` calls laid the same routes as one whole route but kept two things of
each call to itself: a sealed unit with sealed children keyed apart (its children's keys are part
of its key, and they lived only in the call that keyed them), and every call began with no hulls,
so a parent kept out of its children's claims where a whole build keeps out of their hulls.

**New**

- **`route_layout(..., units=)`** (and `steps.route`, `steps.route_unit`): {sealed unit path: a
  `Routed.compiled` row} of the units an earlier call laid. A unit routed in the call keys over
  its children's keys and keeps out of their hulls. The router cannot tell a route an earlier
  call laid from a held route by the layout alone, so the caller says. Without `units` a call
  behaves as before.
- **`Routed.compiled[unit]["hull"]`**: the hull a unit settled, row runs `[y, x0, x1]` in its own
  unturned frame (absent where it kept its claim).
- SPEC B9 now says what the chain gives: the same routes, failures, unit keys and hulls.

**Measured** (laptop, no store; chain of `route_unit` with `units=`, against one whole route):
keys now equal on power-shed, red-chain, belt-switch and ribbon-bus, where the parents' keys
differed before (`field/0`, `chain/pl`, `bay/c1`, `cols/0..3`). Layouts were already equal and stay
so. The chain is still slower than one whole route (red-chain 10.7 s against 6.0 s, belt-switch
5.1 s against 0.9 s): each call solves the rates, makes the jobs and plans the ribbons again, and
a twin is not taken across calls.

No layout changes: `tools\steps_golden.py check` is identical; a whole build passes no `units`.

Tests: `test_route_calls` (the unit chain now compares every unit's key and hull with the whole
route's, power-shed's sealed units inside sealed units included); the contract surface takes
`steps.route`'s `units`.
