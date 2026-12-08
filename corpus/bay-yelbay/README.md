# bay-yelbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_yelbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_yelbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: utility-science-pack, 16.7/s. MEGABASE-PLAN.md: 1000 SPM of each colour, 16.7/s, over 1 YELLOW bay(s): 16.7/s a bay, 8.35/s on each of its two chain belts (out_a, out_b); section 3 writes the chain's target as 8.3 (8.35 rounded).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('utility-science-pack', 16.7/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: low-density-structure, processing-unit, flying-robot-frame. Raw inputs:

- flying-robot-frame: 4.4892/s
- low-density-structure: 13.4677/s
- processing-unit: 8.9785/s

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_yelbay/out_a | consumer | utility-science-pack | 8.35 | 16.7 x 0.5 |
| bay_yelbay/out_b | consumer | utility-science-pack | 8.35 | 16.7 x 0.5 |
| bay_yelbay/h_low_density_structure | driver | low-density-structure | 13.4677 | the plan's 13.4677/s |
| bay_yelbay/h_processing_unit | driver | processing-unit | 8.9785 | the plan's 8.9785/s |
| bay_yelbay/b_rf_in | driver | flying-robot-frame | 4.4892 | the plan's 4.4892/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port out_a : out utility-science-pack rate=8.35/s @s31
port out_b : out utility-science-pack rate=8.35/s @s26
port h_low_density_structure : in low-density-structure rate=13.4677/s @e84
port h_processing_unit : in processing-unit rate=8.9785/s @e88
port b_rf_in : in flying-robot-frame rate=4.4892/s @s1
```

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.
