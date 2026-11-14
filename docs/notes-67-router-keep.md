# 67-router-keep: the router track of PLAN-PASTE (B8, R1-R5), 2026-11-12

Source: `assessment-20261112\PLAN-PASTE.md` section 5 ("The router track") and B8; the cases are
the bootstrap's (`lab-session\fk-boot-w3\FRICTION.md`, 11-11/12). Rory 11-12: "the router gaps
definately need a fix." Each fix has a test in `tests/test_router_keep.py` built from the
FRICTION case, cut down to a few machines. 8 of its 12 tests fail on main 3.4.3 (2e45435) and
pass here; the other 4 are guards that pass on both (a plain rename, a moved belt port, the
build without `--keep standing`, a no-op build on its own history).

## What changed

| Item | Bootstrap case | Cause found | Fix | Tests (fail on main) |
|---|---|---|---|---|
| R1 rename | "A renamed instance is a new unit" (TOOLKIT); every net under a renamed sealed module laid again | A new path is a new instance: its nets (`gm/a` -> `gm2/a`), port records and committed routes are for nobody | `fkcore/rekey.py`: the place step pairs an instance only the committed layout has with one only the new layout has, when both stand on the same spot under the same parent, are the same kind and hold the same instances (kind, relative path); exactly one candidate each. The committed layout (instances, keys, carriers and their `net=`, port records, wires, wire nets) and the design database's net files are read under the new names, and place lays the factory out again with the carried port records. `place.txt`: `renamed  gm -> gm2` | `test_a_renamed_sealed_instance_keeps_every_route` (main: 3 inner nets laid again from the store; here 0 routed, every carrier the same) |
| R1 swap | S8 Test 6: MOil -> MOil2 (one more maker, the same 28x18 frame and ports) made w_cu stale | `_pinned_routes` routed again every net with an end on a re-kinded instance (the 11-11 rekind fix, for the Seed -> Literal crash) | A sealed instance at the same spot whose port records are identical keeps its outside nets: they go to the router pinned and are judged as any other. Its own nets are still laid again. Its ports' attach points are read on the old layout (with a fallback to the old rule if that raises) | `test_a_module_swapped_for_one_with_the_same_frame_and_ports_keeps_its_outside_nets` (main: fe and g "routed again: mo changed kind"; here kept, carriers equal) |
| R2 moved port | fk-s3 seed v2: `ann.crude` @w8 -> @w13, `crude_d` "kept: its carriers are already laid (pinned)", 0 of 1 connected | Both job sets in `_pinned_routes` read a sealed module's port tiles from the **new** source (`flat.port_records`), so the old job looked where the new one did. For a fluid net the signature compare then matched, and `_standing`'s connect judge passed the pipe that ended at the old tile | `flow._moved_ports`: the committed and new `port` records compared (own frame, tile and direction); a fluid net with an end at a moved port is routed again: `stale crude_d: routed again: its end ann/crude moved since the committed .fkp (port 0,3 -> 0,9)`. A belt net with a moved port end was already patched (the judge sees the gap) | `test_a_moved_fluid_port_routes_its_outside_net_again` (reproduces fk-s3 exactly: the annex's insides from the store, `kept crude_d` on main) |
| R3 nudged poles | fk-s3 seed v2: `coal2_` up the corridor beside v1's chain moved rp9 and five poles a tile | Two causes. rp9 and the poles were lines `chain.py` regenerates: it snaps each target to a free 4x4 spot of `s3.fkp`'s rows, which held the new belt (the FRICTION's "lines unchanged" was not so; `chain.py` now pins v1's 17). In the toolkit: with sealed modules, `cover power` lays poles by unit and its last pass, the one that joins the units over the top level, was laid **fresh every build**, so any new top-level net could move any top-level pole. And a pinned bridge pole was pruned whenever a new bridge made it redundant | `cover_power_units(pinned=)`: the last pass keeps the committed poles outside every unit's frame where they still fit (a unit's own poles are still laid fresh: they depend only on what is in the unit). `cover_power`'s prune: a pinned bridge goes only when its loss splits nothing even without the new poles that power nothing | `test_a_new_net_moves_no_standing_pole` (main: 3 of 10 standing poles moved by one new top-level net; here 0, 5 kept, 3 new) |
| R4 `--keep standing` | S8: a reroute moved seven running lines (844 entities, Fe and Cu at 0 for tens of thousands of ticks), brk and fe_mo not even in `--reroute` | Nothing base-wide: `fk hold` is per net; a standing net went to `again` (ends moved, rekind, tiles taken, patch failed under `--retry-failed always`) and was then laid whole and liftable by the group pass | `route --keep standing`: each net with a committed route that the build would lay again goes to the router pinned instead (carriers on tiles still free); `_standing` keeps it, patches it, or, when the patch can't (or it is a pipe), keeps what stands and fails the net: `FAILED crude_d: held (route --keep standing): ...; to lay it again: fk build --reroute crude_d`. The flow passes the known stale reason (a moved port) so the router doesn't trust the lax fluid judge. Held routes stand in the base layout, never in `added`, so the group pass (`in_way`) can't lift them. `--again` lays a net anew. Nets inside an instance that is new or stale (a new kind, a changed module) are laid with it | `test_a_stale_fluid_net_is_held_and_fails`, `test_a_module_that_moved_its_ports_gets_its_outside_nets_patched_not_laid_again`, `test_a_bad_word_is_refused` |
| R5 history | "Same masters, different route outcome"; "A module's route depends on the routes before it" | By design (pin what stands), plus the failure memo and the last route step's net files; the summary counted pinned routes but said nothing of the rest | One `reused` line per factory in route.txt: routes as earlier builds laid them (and how many came from the last route step's net files, newer than the committed .fkp), patches, nets from the compiled store, failures not searched again (named), held, seeded, `--area`, failed nets whose last route stands. `--fresh`: "reused nothing". A no-op build on a clean build's history lays the same layout (guard test) | `test_a_build_on_history_names_what_it_reused` |

## What was measured

- The tests' own cases (numbers above). On main 3.4.3 the fluid move keeps `crude_d` as in fk-s3,
  the sealed rename lays 3 inner nets again, the same-port swap lays 5 nets again (fe, g and
  mo's 3), one new top-level net moves 3 of 10 standing poles. On the branch: 1 net laid again
  (crude_d, for the right reason), 0, 3 (mo's own) and 0.
- The merge set: see the merge commit and `..\STATE.md`.

## Not done, and why

- **R5's "the same result".** A clean build and a build on history agree when nothing changed
  (guard test). After a sequence of edits they can differ, and that is the design (pin what
  stands, patch). Making them always agree would mean routing everything fresh every build. The
  route step now says what it reused, which is the other half of R5's ask.
- **A route that takes a pole's tile.** R3 fixes the poles a new route only stood *beside*
  (the fk-s3 case, and the last pass laid fresh). A new route laid *on* a committed pole's tile
  still moves that pole: the router doesn't see cover poles (they come after it). Blocking them
  for nets laid this run, with a fallback that lifts them and says so, is the next step; it
  changes routes in multi-build cases, so it wants its own measurement.
- **The lax fluid judge.** `_standing`'s connect judge passed a pipe that ended at the old port
  tile (fk-s3's `crude_d`). R2 catches the port move before it, but the judge itself was not
  looked at: a fluid route whose last pipe doesn't touch the port's connection tile should fail
  it.
- **Rename limits.** A rename and a move in one build is a new instance, as before. Two renamed
  twins at once pair only when each has one candidate (same spot); otherwise they are new. A
  pinned Literal (no file) that is renamed is not paired (its first expansion fails before the
  pairing). `n=auto` counts read by elaborate from the committed .fkp are keyed by path and are
  not carried over a rename.
- **A swapped module's frame size.** The swap rule compares port records; a frame that grows to
  the north or west with its ports unchanged is not seen, and an outside carrier inside the new
  frame is not flagged by it.
- **`--keep standing` and a moved driver.** When a net's only driver moved (g in the test), the
  patch finds nothing that joins a driver and the net is held and fails. Patching a moved driver
  into the standing trunk (keep what serves the consumers, add the driver) is a `_patch_net`
  change for later.
