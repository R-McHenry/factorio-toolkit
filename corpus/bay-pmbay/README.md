# bay-pmbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_pmbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_pmbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: productivity-module, 2.2/s. MEGABASE-PLAN.md section 1's table: PM 2.2/s a bay (to the hub).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('productivity-module', 2.2/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: petroleum-gas. Raw inputs:

- coal: 7.5178/s
- copper-ore: 37.8099/s
- iron-ore: 20.6955/s
- petroleum-gas: 150.3554/s

- plan note: productivity-module: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_pmbay/out | consumer | productivity-module | 2.2 | 2.2 |
| bay_pmbay/s0n | driver | coal | 3.7589 | the plan's 7.5178/s x 0.5 |
| bay_pmbay/s0s | driver | coal | 3.7589 | the plan's 7.5178/s x 0.5 |
| bay_pmbay/s1n | driver | copper-ore | 18.905 | the plan's 37.8099/s x 0.5 |
| bay_pmbay/s1s | driver | copper-ore | 18.905 | the plan's 37.8099/s x 0.5 |
| bay_pmbay/s2n | driver | iron-ore | 10.3478 | the plan's 20.6955/s x 0.5 |
| bay_pmbay/s2s | driver | iron-ore | 10.3478 | the plan's 20.6955/s x 0.5 |
| bay_pmbay/f_gas_in | driver | petroleum-gas | 150.355 | the plan's 150.3554/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port out : out productivity-module rate=2.2/s @e40
port s0n : in coal rate=3.7589/s @w4
port s0s : in coal rate=3.7589/s @w68
port s1n : in copper-ore rate=18.905/s @w6
port s1s : in copper-ore rate=18.905/s @w70
port s2n : in iron-ore rate=10.3478/s @w8
port s2s : in iron-ore rate=10.3478/s @w72
port f_gas_in : in petroleum-gas rate=150.355/s @e96
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 10 last machines making productivity-module at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 2.037/s, against the 2.2/s the plan asks of it (92.6%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 2.037/s over its consumer ends, split as the asks are split. Oracle so far:
not measured. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
