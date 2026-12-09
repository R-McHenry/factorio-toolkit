# 5.0.20: wire-port poles on a fixed tile; failed seeds said every build (2026-12-09)

These are exp10's findings on 5.0.19: a circuit pole on a hand's old tile, the port pole alternating,
and a seed that "changes nothing".

**The circuit poles never moved a belt.** `circuits.lay` runs after the route, hands and power
steps, and it places poles only on free tiles. The plate|gear trunk's jog in IronStart comes from the
router, once `ug`'s two hands pick from the trunk; it is the same with the wire removed. That work is
separate, on claude/ug-jog.

**The port pole alternated.** `port_point` read the module's achieved hull, which the route sets
only when no net of the unit failed.
- When fe_start routed whole, the port was at 1033.5,1089.5.
- When a net failed (here the player's seed), it was at 1033.5,1084.5, with an extra hop pole.

It now reads the declared frame (or territory), so the tile doesn't depend on how the route went. If
a pole already stands on that tile (the power step's, for example) and carries no other net of that
colour, it becomes the port's pole. Anything else on the tile gives a `wire-port` check line, and the
wire hops over the edge; nothing is moved.

**Failed seeds went quiet.** A seed on fe_start's lane pair failed in the lane search, and
`--failed keep` put back the old route. The next build then pinned that route from the committed
.fkp, with the seed counted as laid ("its seed stands"). Now a seeded net whose last route failed
isn't pinned. It is tried again every build, and the report says "its seed (N pieces) did not route
on the last build ... <why>".

**Measured** on a copy of exp10 at pipeline 3842141, with `rebuild_check --times 3`: 3/3 builds
give world.fkp identical to the committed file (c5aa5c7d). Before, every build gave 452236a8, with
the port moved and p1 gone.

**Tests.** test_circuit_poles_order is new (8 tests; 4 fail on 5.0.19). test_circuits,
test_wire_ports, test_rebuild_same, test_steps_golden, test_stage, test_examples_docs and
test_contract pass. router_tests: 861 of 861 on the branch.
