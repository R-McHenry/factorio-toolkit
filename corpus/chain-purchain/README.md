# chain-purchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/purchain/`. `design.fk` is that folder's `lab_feed.fk` (`purchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: production-science-pack, 2.0833/s. half of bay-purbay's 4.1667/s: MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = 16.6667/s (the plan writes 16.7), over 4 PURPLE bay(s): 4.1667/s a bay, 2.0833/s on each of its two chain belts (out_a, out_b); section 3 has no pack target for a purple chain.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('production-science-pack', 2.0833/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: electric-furnace, productivity-module. Raw inputs:

- electric-furnace: 0.5600/s
- iron-ore: 36.5081/s
- productivity-module: 0.5600/s
- stone: 8.4004/s

- plan note: rail: takes no productivity, so its assembling-machine-3s get no productivity-module-2

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| purchain/pur | consumer | production-science-pack | 2.0833 | 2.0833 |
| purchain/fe_in | driver | iron-ore | 36.5081 | the plan's 36.5081/s |
| purchain/stone_in | driver | stone | 8.4004 | the plan's 8.4004/s |
| purchain/electric_furnace_in | driver | electric-furnace | 0.56 | the plan's 0.5600/s |
| purchain/productivity_module_in | driver | productivity-module | 0.56 | the plan's 0.5600/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port pur      : out production-science-pack rate=2.0833/s @s95
port fe_in    : in  iron-ore | iron-ore rate=36.5081/s @s3
port stone_in : in  stone | stone rate=8.4004/s @s40
port electric_furnace_in    : in electric-furnace rate=0.56/s @s88
port productivity_module_in : in productivity-module rate=0.56/s @s90
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 4 last machines making production-science-pack at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 1.785/s, against the 2.0833/s the plan asks of it (85.7%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 1.785/s over its consumer ends, split as the asks are split. Oracle so far:
1.15. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
