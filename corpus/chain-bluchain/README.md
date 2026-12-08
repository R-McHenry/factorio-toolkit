# chain-bluchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bluchain/`. `design.fk` is that folder's `lab_feed.fk` (`bluchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: chemical-science-pack, 4.1666/s. half of bay-blubay's 8.3333/s: MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = 16.6667/s (the plan writes 16.7), over 2 BLUE bay(s): 8.3333/s a bay, 4.1666/s on each of its two chain belts (out_a, out_b); section 3 writes the chain's target as 4.2 (4.1667 rounded).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('chemical-science-pack', 4.1666/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: sulfur, petroleum-gas. Raw inputs:

- coal: 3.4447/s
- copper-ore: 12.9345/s
- iron-ore: 25.3961/s
- petroleum-gas: 68.8934/s
- sulfur: 1.6801/s

- plan note: pipe: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bluchain/blu | consumer | chemical-science-pack | 4.1666 | 4.1666 |
| bluchain/fe_in | driver | iron-ore | 25.3961 | the plan's 25.3961/s |
| bluchain/cu_in | driver | copper-ore | 12.9345 | the plan's 12.9345/s |
| bluchain/coal_in | driver | coal | 3.4447 | the plan's 3.4447/s |
| bluchain/gas_in | driver | petroleum-gas | 68.8934 | the plan's 68.8934/s |
| bluchain/sulfur_in | driver | sulfur | 1.6801 | the plan's 1.6801/s |

Ports take no `rate=` in `.fk` today (SPEC A5, widened 12-07 by Rory to any end), so `asks.json` is the record. Written the way the source will carry them:

```
port blu       : out chemical-science-pack rate=4.1666/s @s78
port fe_in     : in  iron-ore | iron-ore rate=25.3961/s @s13
port cu_in     : in  copper-ore | copper-ore rate=12.9345/s @s3
port coal_in   : in  coal rate=3.4447/s @s35
port gas_in    : in  petroleum-gas rate=68.8934/s @s29
port sulfur_in : in  sulfur | sulfur rate=1.6801/s @s100
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 12 last machines making chemical-science-pack at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 3.199/s, against the 4.1666/s the plan asks of it (76.8%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 3.199/s over its consumer ends, split as the asks are split. Oracle so far:
0.00 (sulfur port unfed). Whether to lower the ask, add machines or leave the entry out is
Rory's call.
