# chain-purchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/purchain/`. `design.fk` is that folder's `lab_feed.fk` (`purchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: production-science-pack, 1.785/s. **Lowered from the plan's 2.0833/s (Rory 12-08).** The plan's figure: half of bay-purbay's 4.1667/s: MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = 16.6667/s (the plan writes 16.7), over 4 PURPLE bay(s): 4.1667/s a bay, 2.0833/s on each of its two chain belts (out_a, out_b); section 3 has no pack target for a purple chain. This design's 4 last machines make 1.785/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 2..3 (mean 2.50) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 2.99 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it.

**Layout:** the toolkit's own build of round 4 (`corpus.py route --round N --write`, `layout.meta.json`), the round the oracle measured best; the lab's layout is no longer the entry's.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('production-science-pack', 1.785/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: electric-furnace, productivity-module. Raw inputs:

- electric-furnace: 0.4798/s
- iron-ore: 31.2806/s
- productivity-module: 0.4798/s
- stone: 7.1976/s

- plan note: rail: takes no productivity, so its assembling-machine-3s get no productivity-module-2

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| purchain/pur | consumer | production-science-pack | 1.785 | 1.785 |
| purchain/fe_in | driver | iron-ore | 31.2806 | the plan's 31.2806/s |
| purchain/stone_in | driver | stone | 7.1976 | the plan's 7.1976/s |
| purchain/electric_furnace_in | driver | electric-furnace | 0.4798 | the plan's 0.4798/s |
| purchain/productivity_module_in | driver | productivity-module | 0.4798 | the plan's 0.4798/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `PurChain` in this entry's copy of `purchain.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port pur      : out production-science-pack @(95, 51, s) rate=1.785/s
port fe_in    : in  iron-ore | iron-ore     @(3, 51, s) rate=31.2806/s
port stone_in : in  stone | stone           @(40, 51, s) rate=7.1976/s
port electric_furnace_in    : in electric-furnace    @(88, 51, s) rate=0.4798/s
port productivity_module_in : in productivity-module @(90, 51, s) rate=0.4798/s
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
