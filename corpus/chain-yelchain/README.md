# chain-yelchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/yelchain/`. `design.fk` is that folder's `lab_feed.fk` (`yelchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: utility-science-pack, 8.3333/s. half of bay-yelbay's 16.6667/s: MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = 16.6667/s (the plan writes 16.7), over 1 YELLOW bay(s): 16.6667/s a bay, 8.3333/s on each of its two chain belts (out_a, out_b); section 3 writes the chain's target as 8.3 (8.3333 rounded).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('utility-science-pack', 8.3333/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: low-density-structure, processing-unit, flying-robot-frame. Raw inputs:

- flying-robot-frame: 2.2401/s
- low-density-structure: 6.7204/s
- processing-unit: 4.4803/s

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| yelchain/yel | consumer | utility-science-pack | 8.3333 | 8.3333 |
| yelchain/low_density_structure_in | driver | low-density-structure | 6.7204 | the plan's 6.7204/s |
| yelchain/processing_unit_in | driver | processing-unit | 4.4803 | the plan's 4.4803/s |
| yelchain/rf_in | driver | flying-robot-frame | 2.2401 | the plan's 2.2401/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port yel   : out utility-science-pack rate=8.3333/s @s22
port low_density_structure_in : in low-density-structure rate=6.7204/s @s3
port processing_unit_in       : in processing-unit rate=4.4803/s @s5
port rf_in : in  flying-robot-frame | flying-robot-frame rate=2.2401/s @s9
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 14 last machines making utility-science-pack at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 6.439/s, against the 8.3333/s the plan asks of it (77.3%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 6.439/s over its consumer ends, split as the asks are split. Oracle so far:
6.53. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
