# 5.5.2: an upgrade names the commit and leaves the floorplan as it is (2026-12-12)

Two upgrade faults, seen in a dry run of `kickoff\upgrade_run.py` on a planned run.

- **`--sha vX.Y.Z` records the commit the tag names.** `git rev-parse --short` of an annotated
  tag gives the tag object's own id, so `run.json`'s `toolkit_sha` named no commit.
  `kickoff\new_run.py` (and `new_plan_run.py` through it) read a tag the same way now.
- **An upgrade adds no bridge to a floorplan.** `floorplan` with no `--bridge-power` (the
  template's line) stays as it is. Before this the upgrade wrote `floorplan --bridge-power any`
  into the build script, which turns on a bridge between plots the build never laid. A line
  that already names a bridge pole still becomes `any`.
- The upgrade's plan line names a `host_toolkit` only for a run that has one.

Tests: `test_upgrade_run` (`test_a_tag_names_its_commit`,
`test_a_floorplan_with_no_bridge_keeps_none`).
