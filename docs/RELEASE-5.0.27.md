# 5.0.27: the ladder, climbed by a build script (2026-12-09)

5.0.26 made the rate feedback true: the judge names the `--allow` list that binds a net, the
`short:` lines name the hand that would meet an end, and the routed report_rates gives asked and
got per net. This release shows a player's script climbing on that feedback. Nothing in the
toolkit climbs by itself.

**`agent/docs/examples/build-ladder.py`.** A build script that routes once, then runs rounds of
`hands`, `tier` and `judge`. It starts from `hands --allow inserter` and `tier --allow yellow`,
the rungs it chooses, and passes both lists on every call. After each round it reads every net's
`JudgeNet.cls` and `.why`. For each `--allow` list a `limited-by-setting` net names, it adds one
rung. It stops when no net is limited by setting, or when every list that binds is at its top.
Each round lays with `--downgrade`, so it puts down the lowest rung of the list that meets the
need. On belt-switch.fk built fresh:

```
round 1: hands --allow inserter; tier --allow yellow; 30 limited by setting
round 2: hands --allow inserter,fast-inserter; tier --allow yellow,red; 30 -> 11 limited by setting
round 3: hands --allow inserter,fast-inserter,bulk-inserter; tier --allow yellow,red,blue; 11 -> 0 limited by setting
ladder: stopped, nothing limited by setting
ladder: verdict: short (116 nets: 0 not routed, 0 design-bound, 0 limited by setting, 1 unresolved)
```

Round 1 also had 25 design-bound nets and 10 unresolved. The design-bound ones are all
`port P carries 15/s as laid (2 lanes)`, and red belts lifted them in round 2.

**TOOLKIT.md, "The ladder: throughput options and the feedback that names each".** A table of
the options in order (hand kind, long hands, hands per end, belt tier, lanes and width, splitters
and undergrounds). For each it gives the setting that raises it and the output line that shows it
binds. Under the table are notes on the scope of each option, and on the hands kept without
`out/avail.json`.

**What the script cannot do: climb per net.** The `hands --allow` and `tier --allow` lists apply
to the whole build. `minimize` gives a higher rung only to the connectors that need it, so in
practice the climb is per connector. Still, the script cannot offer red to one net and keep it
from another. A per-net hand kind, count or long hand is a route setting
(`settings NET: fast-inserter only`, `count 2`, `far auto`) that routes the net again, so the
script leaves it to the source. Climbing per net would need either an `--allow` list per net on
the hands and tier steps, or a net setting that those steps read. Before 12-08 a `tier` net
setting existed; it was removed with the router's climb.

**Found while writing it (not changed here).**
- *Port lines read the laid tier.* The judge's port bound,
  `port P carries X/s as laid (N lanes)`, reads the port's edge belt at the tier it was laid
  with. A port that is short at yellow reads `design-bound`, though `tier --allow` lifts it. On
  belt-switch round 1, 25 nets are design-bound this way, and none are after red is allowed.
  A script that climbs only on `limited-by-setting` would leave such a net short whenever no
  other net needs the next tier.
- *Committed hands are held without `out/avail.json`.* The hands step keeps the kind of every
  hand in the committed layout, even with `--allow inserter --downgrade`, and says so on its
  `research:` line. The same folder built a second time starts from the first build's hands:
  round 1 reads 10 limited by setting, not 30, and the climb takes 4 rounds.

**Tests.** test_ladder_script: the script on belt-switch, built fresh, ends with fewer nets
limited by setting than it started with (~5 s).
