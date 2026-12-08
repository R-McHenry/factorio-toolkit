# chain-rfchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/rfchain/`. `design.fk` is that folder's `lab_feed.fk` (`rfchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: flying-robot-frame, 2.25/s. half of bay-rfbay's 4.5/s: MEGABASE-PLAN.md section 1's table: RF 4.5/s a bay (to the hub); a belt bay since 11-07 (section 2): out_a and out_b, a chain each, 2.25/s.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('flying-robot-frame', 2.25/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: sulfuric-acid, lubricant. Raw inputs:

- copper-ore: 10.0366/s
- iron-ore: 24.5161/s
- lubricant: 21.9498/s
- sulfuric-acid: 61.5090/s

- plan note: pipe: takes no productivity, so its assembling-machine-3s get no productivity-module-2

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| rfchain/frames | consumer | flying-robot-frame | 2.25 | 2.25 |
| rfchain/cu_in | driver | copper-ore | 10.0366 | the plan's 10.0366/s |
| rfchain/fe_in | driver | iron-ore | 24.5161 | the plan's 24.5161/s |
| rfchain/lube_in | driver | lubricant | 21.9498 | the plan's 21.9498/s |
| rfchain/acid_in | driver | sulfuric-acid | 61.509 | the plan's 61.5090/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port frames  : out flying-robot-frame rate=2.25/s @s149
port cu_in   : in  copper-ore | copper-ore rate=10.0366/s @s3
port fe_in   : in  iron-ore | iron-ore rate=24.5161/s @s13
port lube_in : in  lubricant rate=21.9498/s @s114
port acid_in : in  sulfuric-acid rate=61.509/s @s125
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 6 last machines making flying-robot-frame at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 0.96/s, against the 2.25/s the plan asks of it (42.7%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 0.96/s over its consumer ends, split as the asks are split. Oracle so far:
0.87. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
