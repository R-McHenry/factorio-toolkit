# 5.0.22: pieces that hold half a lane pair, out ports facing a machine, again= documented (2026-12-09)

These are exp10's findings from its layout-a work on 5.0.21.

**A cut piece failed a check its whole passed.** Drill rows feed a coal/ore lane-pair trunk. The
feeders are keyed `~fe_c2|fe_o2/rbN` and carry `fe_o2`, while the trunk is in another piece. The
layout check (`fkp.invariants`, without `nets=`) accepts as nets only the ones a carrier in the file
carries. So `fe_c2` was "not a net of this factory", and exp10 carried a trunk row along as a mate.
- **The fix:** `.fkp` has a `net NAME` record. The check accepts the nets the file carries plus these
  records; the strict `nets=` check is unchanged.
- **Writing the records:** `stage.settings_of` writes them itself, and a script that cuts its own
  pieces gets them from `stage.piece_nets(whole, rows)`:
  `lay.copy(entities=ents, wires=wires, nets=stage.piece_nets(lay, ents))`.
- **Which nets get a record:** only a net that the piece's `~` owners name, that no kept row carries,
  and that the whole does carry.
- **Broken pieces still fail:** an owner naming a net the whole lacks, two rows on one tile, a belt
  with three lanes.

**`cu_burn/2/c` was unrouted** ("growth leaves c_in -> c_out apart"). The last cell's `c_out` joins
nothing, and a drill stands on the tile outside it. An out port counted as fed only if the belt moves
its items onto what is outside, and a belt never moves items into a drill. So even a fresh route
(`again=`) was judged partly connected.
- **The fix:** when the outside tile holds no carrier, the belt pointing across the edge reaches the
  port, as it does when the tile is empty. A carrier outside must still take the items.
- **Rotations:** it holds in all 4.

**Re-routing one net from a build script** was already possible: `b.route(..., again="NET")`, which
also takes `NET,NET`, an instance, or `all`. It is the same as `fk build --reroute`. TOOLKIT.md now
documents it. Take it out once the net is laid, because every build lays it anew while it stands.

**Measured** on a copy of exp10 layout-a at 78ee98c, without the mate block and with the `only_rows`
line: rc 0, 322 of 322 nets connected, run check ok. On 5.0.21 it failed with `InvariantError`, and
with the mate block it gave 321 of 322.

**Tests.** test_cut_pairs is new (11 tests; 6 fail on 5.0.21). test_stage_cut, test_settings_only,
test_keep_settings, test_steps_golden, test_examples_docs and test_contract pass.
router_tests: 861 of 861 on the branch. steps_golden: 55 cases built three times, identical.
