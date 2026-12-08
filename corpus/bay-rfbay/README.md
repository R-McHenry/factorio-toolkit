# bay-rfbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_rfbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_rfbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: flying-robot-frame, 4.5/s. MEGABASE-PLAN.md section 1's table: RF 4.5/s a bay (to the hub); a belt bay since 11-07 (section 2): out_a and out_b, a chain each, 2.25/s.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('flying-robot-frame', 4.5/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: sulfuric-acid, lubricant. Raw inputs:

- copper-ore: 20.0731/s
- iron-ore: 49.0321/s
- lubricant: 43.8996/s
- sulfuric-acid: 123.0180/s

- plan note: pipe: takes no productivity, so its assembling-machine-3s get no productivity-module-2

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_rfbay/out_a | consumer | flying-robot-frame | 2.25 | 4.5 x 0.5 |
| bay_rfbay/out_b | consumer | flying-robot-frame | 2.25 | 4.5 x 0.5 |
| bay_rfbay/s0n | driver | copper-ore | 10.0366 | the plan's 20.0731/s x 0.5 |
| bay_rfbay/s0s | driver | copper-ore | 10.0366 | the plan's 20.0731/s x 0.5 |
| bay_rfbay/s1n | driver | iron-ore | 24.5161 | the plan's 49.0321/s x 0.5 |
| bay_rfbay/s1s | driver | iron-ore | 24.5161 | the plan's 49.0321/s x 0.5 |
| bay_rfbay/f_acid_in | driver | sulfuric-acid | 123.018 | the plan's 123.0180/s |
| bay_rfbay/f_lube_in | driver | lubricant | 43.8996 | the plan's 43.8996/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port out_a : out flying-robot-frame rate=2.25/s @s157
port out_b : out flying-robot-frame rate=2.25/s @s153
port s0n : in copper-ore rate=10.0366/s @w4
port s0s : in copper-ore rate=10.0366/s @w68
port s1n : in iron-ore rate=24.5161/s @w6
port s1s : in iron-ore rate=24.5161/s @w70
port f_acid_in : in sulfuric-acid rate=123.018/s @e102
port f_lube_in : in lubricant rate=43.8996/s @e96
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 12 last machines making flying-robot-frame at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 1.919/s, against the 4.5/s the plan asks of it (42.6%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 1.919/s over its consumer ends, split as the asks are split. Oracle so far:
not measured. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
