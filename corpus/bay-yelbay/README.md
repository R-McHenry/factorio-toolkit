# bay-yelbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_yelbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_yelbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: utility-science-pack, 12.879/s. **Lowered from the plan's 16.6667/s (Rory 12-08).** The plan's figure: MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = 16.6667/s (the plan writes 16.7), over 1 YELLOW bay(s): 16.6667/s a bay, 8.3333/s on each of its two chain belts (out_a, out_b); section 3 writes the chain's target as 8.3 (8.3333 rounded). This design's 28 last machines make 12.879/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 2..3 (mean 2.71) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 23.93 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('utility-science-pack', 12.879/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: low-density-structure, processing-unit, flying-robot-frame. Raw inputs:

- flying-robot-frame: 3.4621/s
- low-density-structure: 10.3863/s
- processing-unit: 6.9242/s

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_yelbay/out_a | consumer | utility-science-pack | 6.4395 | 12.879 x 0.5 |
| bay_yelbay/out_b | consumer | utility-science-pack | 6.4395 | 12.879 x 0.5 |
| bay_yelbay/h_low_density_structure | driver | low-density-structure | 10.3863 | the plan's 10.3863/s |
| bay_yelbay/h_processing_unit | driver | processing-unit | 6.9242 | the plan's 6.9242/s |
| bay_yelbay/b_rf_in | driver | flying-robot-frame | 3.4621 | the plan's 3.4621/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `Bay_yelbay` in this entry's copy of `bay_yelbay.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port out_a : out utility-science-pack @(31, 127, s) rate=6.4395/s
port out_b : out utility-science-pack @(26, 127, s) rate=6.4395/s
port h_low_density_structure : in low-density-structure @(33, 84, e) rate=10.3863/s
port h_processing_unit : in processing-unit @(33, 88, e) rate=6.9242/s
port b_rf_in : in flying-robot-frame @(1, 127, s) rate=3.4621/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 28 last machines making utility-science-pack at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 12.879/s, against the 16.6666/s the plan asks of it (77.3%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 12.879/s over its consumer ends, split as the asks are split. Oracle so far:
not measured. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
