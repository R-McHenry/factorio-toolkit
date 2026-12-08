# bay-ldsbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_ldsbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_ldsbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: low-density-structure, 3.4/s. MEGABASE-PLAN.md section 1's table: LDS 3.4/s a bay (to the hub); the built bay measured 3.7/s against the 6.7/s the plan first wanted, and the plan was changed to four bays at 3.4/s (section 1).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('low-density-structure', 3.4/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: petroleum-gas. Raw inputs:

- coal: 5.8092/s
- copper-ore: 48.9631/s
- iron-ore: 21.8585/s
- petroleum-gas: 116.1837/s

- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_ldsbay/out | consumer | low-density-structure | 3.4 | 3.4 |
| bay_ldsbay/s0n | driver | coal | 2.9046 | the plan's 5.8092/s x 0.5 |
| bay_ldsbay/s0s | driver | coal | 2.9046 | the plan's 5.8092/s x 0.5 |
| bay_ldsbay/s3n | driver | iron-ore | 10.9293 | the plan's 21.8585/s x 0.5 |
| bay_ldsbay/s3s | driver | iron-ore | 10.9293 | the plan's 21.8585/s x 0.5 |
| bay_ldsbay/s1n | driver | copper-ore | 16.4746 | the plan's 48.9631/s x 1/2 (one chain) x 32.680 / 48.564 (the nominal copper need of the furnaces cu_in feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_ldsbay/s1s | driver | copper-ore | 16.4746 | the plan's 48.9631/s x 1/2 (one chain) x 32.680 / 48.564 (the nominal copper need of the furnaces cu_in feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_ldsbay/s2n | driver | copper-ore | 8.007 | the plan's 48.9631/s x 1/2 (one chain) x 15.883 / 48.564 (the nominal copper need of the furnaces cu_in2 feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_ldsbay/s2s | driver | copper-ore | 8.007 | the plan's 48.9631/s x 1/2 (one chain) x 15.883 / 48.564 (the nominal copper need of the furnaces cu_in2 feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_ldsbay/f_gas_in | driver | petroleum-gas | 116.184 | the plan's 116.1837/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port out : out low-density-structure rate=3.4/s @e40
port s0n : in coal rate=2.9046/s @w4
port s0s : in coal rate=2.9046/s @w68
port s3n : in iron-ore rate=10.9293/s @w10
port s3s : in iron-ore rate=10.9293/s @w74
port s1n : in copper-ore rate=16.4746/s @w6
port s1s : in copper-ore rate=16.4746/s @w70
port s2n : in copper-ore rate=8.007/s @w8
port s2s : in copper-ore rate=8.007/s @w72
port f_gas_in : in petroleum-gas rate=116.184/s @e96
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.
