# chain-grnchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/grnchain/`. `design.fk` is that folder's `lab_feed.fk` (`grnchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: logistic-science-pack, 8.3333/s. half of bay-grnbay's 16.6667/s: MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = 16.6667/s (the plan writes 16.7), over 1 GREEN bay(s): 16.6667/s a bay, 8.3333/s on each of its two chain belts (out_a, out_b); section 3 measured 4.4 then 5.4/s a chain before its fixes, no target written: the table's rule.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('logistic-science-pack', 8.3333/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: ores only. Raw inputs:

- copper-ore: 5.8536/s
- iron-ore: 28.3565/s

- plan note: transport-belt: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: inserter: takes no productivity, so its assembling-machine-3s get no productivity-module-2

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| grnchain/grn | consumer | logistic-science-pack | 8.3333 | 8.3333 |
| grnchain/fe_in | driver | iron-ore | 28.3565 | the plan's 28.3565/s |
| grnchain/cu_in | driver | copper-ore | 5.8536 | the plan's 5.8536/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port grn   : out logistic-science-pack rate=8.3333/s @s92
port fe_in : in  iron-ore | iron-ore rate=28.3565/s @s3
port cu_in : in  copper-ore | copper-ore rate=5.8536/s @s33
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 14 last machines making logistic-science-pack at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 7.513/s, against the 8.3333/s the plan asks of it (90.2%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 7.513/s over its consumer ends, split as the asks are split. Oracle so far:
7.25. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
