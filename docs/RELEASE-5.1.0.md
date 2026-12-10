# 5.1.0: placement through frames (2026-12-09)

Step 2 of the isotropy migration (`assessment-20261208/ISOTROPY-AUDIT.md`, section 7). Nothing
moves: every design lays what it laid on 5.0.26.

## What changed

- **`flat.frames`.** Elaboration keeps the instance tree as `fkcore.frames` frames: each
  instance's frame placed in its parent's by its hint as written. `flat.frames.find("a/b/c")` is an
  instance's frame, and `value.in_(frame)` converts a point, tile, box or footprint between any two
  of them in one call. The beacon count reads it.
- **Corner and origin hints through frames.** `expand.corner_hint`, `origin_hint` and `_turn_box`
  are `frames.Placement` and `frames.Rigid` now. They were checked against the old formulas on
  20,000 random frames, hints and boxes, offsets behind the origin included, with no difference.
  `compose.turn`, `_unturn` and the footprint turn already went through frames in 5.0.7.
- **Rule 7: a turned module's port records are checked.** `fkp.invariants` added a port record's
  tile to the module's corner without turning it. At rot 2 it checked the wrong tile, and at rot 1
  and 3 it checked nothing. The record now turns with its module (`fkp.port_tile`), given the
  modules' sizes (`expand.module_sizes`), which the route and report_checks steps pass.

## Measured

- **Unit tests:** 3418 run, on 5.0.23 with this step. 3 fail and 1 errs, and all four fail on
  main too: test_design's routing library, test_flow's redgreen check list, test_stats_graphs'
  working folder and test_build_speed_2126's `_ladder`. 5.1.1 and 5.1.2 were run on 5.0.26
  with the same four.
- **New tests** (`tests/test_placement_frames.py`):
  - corner hints against `Placement` for frames in every quadrant at every rot;
  - a machine three modules deep, turned at every level (64 combinations), converted in one
    call and laid where `expand_factory` lays it;
  - a 5x2 module's port record at each rot.
- **Isotropy suite:** as on 5.0.23 (the table is in 5.1.1's note).
