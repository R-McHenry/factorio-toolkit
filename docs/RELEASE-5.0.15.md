# 5.0.15: the same source builds the same layout (2026-12-09)

exp10's finding 20: rebuilding one commit alternated between two layouts, A, B, A. The two pole sets
moved its early game by about 3 minutes.

## The cause

It was a seed, not the poles. Two pieces of a seeded net (`dh_cd`) stood behind the point where its
hand drops onto the belt, so they carried nothing.
- Build A routed the net through all 26 seed pieces.
- Build B kept that route, but `_standing` and `_grow_net` took up the two idle pieces.
- Build C saw 24 pieces against the source's 26, read it as a new seed, and began again.

The stage files' poles followed whichever route stood.

`--fresh` had a second 2-cycle: it skipped re-writing a seed the last build had already written, so
it dropped the seed every other build.

## The fix

- A kept seed's pieces are never counted idle (`kept_seeds` through `route`, into
  `_grow_net(must=)`), so a seed stands as written.
- `--fresh` always writes the source's seed again.
- Rows laid by `power.poles` and `robots.ports` (`power/pole<k>`, `robots/port<k>`) are not carried
  across builds as if hand-placed; each build lays them from its own layout. A designer's pole under
  any other key is kept as before.
- Unchanged: `cover power` still pins its committed poles (Rory's 1.7 decision). On exp10 that is a
  stable cache.
- A kept route is a cache keyed on the committed `.fkp`, so `--fresh` may still give a different but
  repeatable layout. That is by design (SPEC U1, S2).

## Measured

- **exp10's copy (5c89fcf):** b0a / b5 / world.fkp md5s.

| Toolkit | Build 1 | Build 2 | Build 3 |
|---|---|---|---|
| 5.0.14 | ac86a5f0 / 7b6d0475 / 49ed90a5 | b7e2e32d / a0fb001b / 17b0672b | ac86a5f0 / ... |
| 5.0.15 | ac86a5f0 / 7b6d0475 / 49ed90a5 | the same | the same |

  The same files came again on a fourth build, with `out/` deleted, and with poles stripped.
- **`tools/rebuild_check.py ROOT SCRIPT [--times N] [--fresh]`**, or `--template EXAMPLE`, builds a
  design N times on a scratch copy and fails when the builds differ. The template, build-power.py,
  build-stages.py and exp10's copy are each identical across 3 builds.
- **Tests:** test_rebuild_same (4).
- **Passing:** test_power_tool, test_cover, test_stage_cut, test_script, test_pair_join,
  test_lane_growth_kinds, test_examples_docs, test_steps_golden.
- **router_tests:** 861 of 861 on the branch.

Known: on the template, `--fresh` picks different inserter tiers than a normal build, probably
because it doesn't read `out/avail.json`. It is not fixed here.
