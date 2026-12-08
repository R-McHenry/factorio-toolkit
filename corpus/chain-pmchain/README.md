# chain-pmchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/pmchain/`. `design.fk` is that folder's `lab_feed.fk` (`pmchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: productivity-module, 1.1/s. half of bay-pmbay's 2.2/s: MEGABASE-PLAN.md section 1's table: PM 2.2/s a bay (to the hub).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('productivity-module', 1.1/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: petroleum-gas. Raw inputs:

- coal: 3.7589/s
- copper-ore: 18.9050/s
- iron-ore: 10.3478/s
- petroleum-gas: 75.1777/s

- plan note: productivity-module: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| pmchain/pm | consumer | productivity-module | 1.1 | 1.1 |
| pmchain/cu_in | driver | copper-ore | 18.905 | the plan's 18.9050/s |
| pmchain/fe_in | driver | iron-ore | 10.3478 | the plan's 10.3478/s |
| pmchain/gas_in | driver | petroleum-gas | 75.1777 | the plan's 75.1777/s |
| pmchain/coal_in | driver | coal | 3.7589 | the plan's 3.7589/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port pm      : out productivity-module rate=1.1/s @n83
port cu_in   : in  copper-ore | copper-ore rate=18.905/s @s3
port fe_in   : in  iron-ore | iron-ore rate=10.3478/s @s13
port gas_in  : in  petroleum-gas rate=75.1777/s @s53
port coal_in : in  coal rate=3.7589/s @s59
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 5 last machines making productivity-module at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 1.019/s, against the 1.1/s the plan asks of it (92.6%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 1.019/s over its consumer ends, split as the asks are split. Oracle so far:
0.74. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
