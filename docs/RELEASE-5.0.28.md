# 5.0.28: a port short only by its belt tier is limited by setting (2026-12-09)

Before this release, the judge read a module port at the tier its belt was laid with. A port
laid yellow that red would carry read `design-bound: ... port P carries 15/s as laid (2 lanes)
and is asked 18.8/s`. That is the build's `tier --allow` list, not the design. A build script
that climbs on `limited-by-setting` (5.0.27's `build-ladder.py`) would leave such a net short
whenever no other net named the tier list.

**`design-bound` at a port now means its lanes.** The port's lanes (their count, its pinned lane
or pair) are read at the top tier the catalog has. A port they cannot carry even there is
design-bound, and its line gives both figures: `port P carries 15/s as laid (2 lanes, 60/s at
turbo) and is asked 70/s`.

**A port a faster tier would carry is the tier list's.** When the lowest tier that carries the
port's figure is one the `tier --allow` list leaves out, the net is `limited-by-setting` and its
line names that tier and the list, as lane caps have since 5.0.26:
`port P carries 15/s as laid (2 lanes) and is asked 18.8/s, which its lanes carry at red; the
settings cap it: tier --allow yellow`. When no tier step capped the build (no `tier --allow`
word), or the list already allows that tier, the port is not a bound, and the net reads as the
other settings and lanes say (limited by a setting that binds, else unresolved).

**Hands at a port.** A port's row is always on the belt at the edge (`steps._end_nodes`), so no
port is graded on a hand and no hand at a port was ever read design-bound. The `hands --allow`
list keeps the 5.0.26 rule: it caps a net where one of its hands is full.

On belt-switch.fk built fresh with `build-ladder.py`:

```
round 1: hands --allow inserter; tier --allow yellow; 55 limited by setting
round 2: hands --allow inserter,fast-inserter; tier --allow yellow,red; 55 -> 11 limited by setting
round 3: hands --allow inserter,fast-inserter,bulk-inserter; tier --allow yellow,red,blue; 11 -> 0 limited by setting
ladder: stopped, nothing limited by setting
ladder: verdict: short (116 nets: 0 not routed, 0 design-bound, 0 limited by setting, 1 unresolved)
```

Round 1 now reads 0 design-bound (5.0.27: 25, all of them ports laid yellow). Those 25 nets are
among the 55 limited by setting, and the climb ends where it did.

`tests/golden/steps.json` was taken again (55 cases). Only verdict lines moved, no layout or
other report, in all three builds (first, second, fresh) of two examples:

- belt-switch: 25 design-bound, 10 limited by setting -> 0 design-bound, 35 limited by setting
  (10 unresolved either way);
- red-chain: 5 design-bound, 13 limited by setting -> 0 design-bound, 18 limited by setting
  (8 unresolved either way).

Both build with `tier --allow yellow`, so every port they read design-bound was a yellow port
that red would carry.

Changed: `fkcore/steps.py` (`_shortfall_class`, `_port_cap_at`, `_tier_allowed`; the judge
passes its lane graph, catalog and every `capped` word), TOOLKIT.md (the judge's classes and the
ladder's table and rounds), `tests/test_judge.py` (one test: a yellow port of chain-pmchain under
`tier --allow yellow`).
