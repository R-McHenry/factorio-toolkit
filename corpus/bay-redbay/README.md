# bay-redbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_redbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_redbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: automation-science-pack, 16.7/s. MEGABASE-PLAN.md: 1000 SPM of each colour, 16.7/s, over 1 RED bay(s): 16.7/s a bay, 8.35/s on each of its two chain belts (out_a, out_b); section 3 writes the chain's target as 8.3 (8.35 rounded).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('automation-science-pack', 16.7/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: ores only. Raw inputs:

- copper-ore: 12.0248/s
- iron-ore: 19.3948/s

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_redbay/out_a | consumer | automation-science-pack | 8.35 | 16.7 x 0.5 |
| bay_redbay/out_b | consumer | automation-science-pack | 8.35 | 16.7 x 0.5 |
| bay_redbay/s0n | driver | copper-ore | 6.0124 | the plan's 12.0248/s x 0.5 |
| bay_redbay/s0s | driver | copper-ore | 6.0124 | the plan's 12.0248/s x 0.5 |
| bay_redbay/s1n | driver | iron-ore | 9.6974 | the plan's 19.3948/s x 0.5 |
| bay_redbay/s1s | driver | iron-ore | 9.6974 | the plan's 19.3948/s x 0.5 |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port out_a : out automation-science-pack rate=8.35/s @s61
port out_b : out automation-science-pack rate=8.35/s @s56
port s0n : in copper-ore rate=6.0124/s @w4
port s0s : in copper-ore rate=6.0124/s @w68
port s1n : in iron-ore rate=9.6974/s @w6
port s1s : in iron-ore rate=9.6974/s @w70
```

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.
