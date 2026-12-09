# 5.0.17: the circuits step's poles are not carried across builds (2026-12-09)

**The problem.** exp10 still rebuilt differently on 5.0.16. The cause was the same class of bug as
5.0.15's: a pole the toolkit laid last build was carried into the next as if hand-placed.
- This time it was 5.0.13's wire-port pole, `circuit-poles/port-fe_start-gear_ctl`.
- The routes stood round last build's pole, so the circuits step laid the new one elsewhere:
  1033.5,1084.5, then 1033.5,1093.5, then back.
- Every stage file followed, because stage poles grow from the grid that pole joins.

**The fix.** `steps._pinned_covers` never carries the `circuit-poles` cover: the long-wire hop poles
and wire-port poles are laid again from the source every build, as the circuits step always meant.

**Measured.** `tools/rebuild_check.py` on a copy of exp10 (pipeline, db9cca1), 3 builds:
- build 1: 8d9d6af9;
- build 2: 9ac324d4;
- build 3: 9ac324d4.

The first build after upgrading moves the pole once, from 5.0.16's carried spot to where the source
puts it. From then on every build is identical.

**Tests.** test_rebuild_same checks that the `circuit-poles` cover isn't carried. test_wire_ports,
test_circuits, test_power_tool and test_stage_cut pass.
