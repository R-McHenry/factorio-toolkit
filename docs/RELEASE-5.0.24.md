# 5.0.24: modules whose sealing changes, and lane pairs asked by name (2026-12-09)

These come from exp10's coal trunk work on 5.0.23 (its TOOLKIT-ISSUES, the last four entries).

**A module unsealed again crashed the route step.** CoalField was given `size 13x17` and a port, built,
then had both taken off and was built again. The committed layout (and the last route step's
`base.fkp`) still recorded `coal0` as sealed. `_pinned_routes` read that record on the unsized
module: `route.jobs` -> `expand._module_fragment`, `w, h = inst.size` on None. The `except` fallback
read the same record and crashed again.
- **Now:** a module whose sealing changed (sealed -> unsized, or unsized -> sealed) is read as
  swapped, like a module whose kind changed. Its old routes are read without it, and its nets and
  the nets that end on it are laid again: `stale coal0/c: routed again: coal0 is unsized now,
  sealed in the committed .fkp`. `route.jobs` also skips an old record of a module that is unsized
  now. If the fallback still can't read the old layout, nothing is kept from it and nothing crashes.
- **Sealed over a route:** a module sealed now claims its frame. The carriers of other nets laid across
  it while it was unsized (`c2c|c2o` through CoalField) are taken off, and those nets are patched or
  laid round it. Before, they stood inside the frame (`crosses-frame`) and the module's own belt had
  no way through.
- **exp10:** on a copy, CoalField sealed (13x17, port `c_out`) then unsized again builds, and
  `coal0/c` routes (37 belts, 1 splitter). 5.0.23 crashes on the same copy.

**`fk unroute` inside the unsized module (item 2) and the world net into it (item 3) had the same
cause.** Neither is a separate bug. `cannot reach ['g1']` was first a real failure of the sealed
CoalField (see the last point below). Once the source was unsized again, every build crashed in the
route step (two tracebacks in each of the run's logs), so `out/route.txt` still held that sealed
build's `FAILED coal0/c: cannot reach ['g1']`.
The unroute and the seed never reached a route step. `fk unhold` and `fk seed` rewrite the net file,
and that makes the build read the last route step's `base.fkp` (the stale sealed record) as well.
On a copy of exp10 left in that state (sealed records, unsized source), `fk unroute game coal0/c`
followed by a build now routes the net again. Unsized and clean, `fk unroute` plus a build routes it
too, and so does the same with the coal trunk patch (`plan/notes/coal-trunk-wip.patch`) applied.
- **A world net naming a drill inside the unsized module** (`net coal_tr items coal: coal0.e.d ...`)
  doesn't crash. The drill drops onto one tile, so it can drive one net: elaborate says
  `two-nets world coal0/e/electric-mining-drill0: coal (out) is on 2 nets: coal0/c, coal_tr`, and the
  route fails with a check line.
- **The sealed CoalField's own belt** still fails (`cannot reach ['g0']`). That comes from its
  layout, not a toolkit fault: the MinerRow at (0, 0) puts its fuel belt's way in and its output
  belt's way out on the frame's west edge, and unsized the route uses the tiles west and north of
  it. Sealed, it needs a column and a row of room inside the frame.

**`again=` on a lane pair named no net (item 4, still failing on 5.0.23).** A pair is laid as one job
under `A|B`. `again="fe_c2"` matched `fe_c2` and then popped nothing, because the pinned route is
filed under `fe_c2|fe_o2`. `again="fe_c2|fe_o2"` matched no net. Now either half, or the pair's
name in either order, asks for the pair: `stale ore_|fuel: routed again: asked`. TOOLKIT.md says so.

**Tests.** tests/test_unsized_modules.py, 3 tests: unsealed again, sealed over a route, and
`again=` on a pair. All three fail on 5.0.23 and pass here. test_stage, test_apply, test_sim,
test_cut_pairs, test_rebuild_same and test_circuit_poles_order pass. test_flow has one failure,
`test_the_default_script_builds_redgreen` (an extra `research-unknown` line). It fails the same way
on main (ff4b98c). router_tests: 865 of 865 with `--full`. With `--changed`, 326 of 327 pass; the
one failure is the stale table's `test_route_ground`, a module deleted in 8a8bff2.
