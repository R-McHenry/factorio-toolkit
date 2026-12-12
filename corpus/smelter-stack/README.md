# smelter-stack

The smelter stack: a hand-laid unit of stone furnaces in `games/v2-bench/smelter-stack-ghosts.json`
(two units of 2 x 2 furnaces, 105 ghosts; `tools/measure_lanes.py` `t_stack` benchmarks it by
stacking bands), as the toolkit lays it: the `SmelterArray` template (`fkcore/fragments.py`,
`smelter_array`), which is that unit with columns as tall as asked. The design is
`agent/docs/examples/smelter-array.fk` (24 furnaces, one unit, two columns of 12 around a plate
belt) with two changes:

- the ore and coal miner rows are replaced by requester chests (the oracle is a bare world with
  no ore; SPEC O2: free supply at the design's inputs);
- every chest has a rate (the example's provider chests had `limit=8` and none). Three
  consumers share the plates net, so an unrated one would be a finding (12-07: every end has
  a rate, written or derived, unless marked intermittent); none is intermittent here: the three
  boxes are the stack's only takers and are owed its whole output, an even third each.

## Rates

From the toolkit's own rate model (`fkcore.rates.solve` on `design.fk`), not hand arithmetic:

- each stone furnace at full speed: 0.3125 iron-ore/s in, 0.3125 iron-plate/s out (3.2 s a
  plate, speed 1), 0.0225 coal/s (90 kW on 4 MJ coal);
- 24 furnaces: 7.5 ore/s, 0.54 coal/s, 7.5 plates/s (the example's "450 a minute").

| End | Role | Item | Ask | Why |
|---|---|---|---|---|
| ore1, ore2, ore3 | driver | iron-ore | 2.5/s each | 7.5/s over three chests: one chest's inserter takes about 2.5/s (the example's own reason for three) |
| coal1 | driver | coal | 0.54/s | all 24 furnaces' fuel |
| box1, box2, box3 | consumer | iron-plate | 2.5/s each | the stack's 7.5/s over three chests |

Net totals: ore_ 7.5, fuel 0.54, plates 7.5. Every figure is written as `rate=` in `design.fk`.

The 24 furnaces are ends too (consumers of ore_ and fuel, drivers of plates); `asks.json` lists
them under `internal`. They are not open ends: the boxes reach 7.5/s only when every furnace is
fed at full speed, so the three box ends carry the whole ask. See the notes for this reading of
"every consumer end" (C2).

## Layout

`layout.fkp`, laid by `tools/corpus.py route smelter-stack --write` on main (`971f768` plus this
branch's corpus only); medium poles from the toolkit's power cover (`cover.cover_power`, 11 poles
over 55 electric entities, one network): the furnaces burn coal, the plain inserters need power.
Offline judge: 2.5/s at every box, 7.5/s put on by the ore chests, 0.54/s coal.
