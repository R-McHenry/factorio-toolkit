# chain-pmchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/pmchain/`. `design.fk` is that folder's `lab_feed.fk` (`pmchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: productivity-module, 0.75/s. **Lowered from the plan's 1.1/s (Rory 12-08).** The plan's figure: half of bay-pmbay's 2.2/s: MEGABASE-PLAN.md section 1's table: PM 2.2/s a bay (to the hub). This design's 5 last machines make 1.019/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 2..3 (mean 2.60) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 3.72 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it. **Lowered again (Rory 12-08, the lab tests too strict) to what the oracle measured** on round 2 of `corpus/ROUNDS.json`: pm 0.75/s of 1.019 on round 2 (rounds 2 to 4 the same); the ask is 0.75/s.

**Layout:** the toolkit's own build of round 2 (`corpus.py route --round N --write`, `layout.meta.json`), the round the oracle measured best; the lab's layout is no longer the entry's.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('productivity-module', 0.75/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: petroleum-gas. Raw inputs:

- coal: 2.5629/s
- copper-ore: 12.8897/s
- iron-ore: 7.0553/s
- petroleum-gas: 51.2575/s

- plan note: productivity-module: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| pmchain/pm | consumer | productivity-module | 0.75 | 0.75 |
| pmchain/cu_in | driver | copper-ore | 12.8897 | the plan's 12.8897/s |
| pmchain/fe_in | driver | iron-ore | 7.0553 | the plan's 7.0553/s |
| pmchain/gas_in | driver | petroleum-gas | 51.2575 | the plan's 51.2575/s |
| pmchain/coal_in | driver | coal | 2.5629 | the plan's 2.5629/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `PMChain` in this entry's copy of `pmchain.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port pm      : out productivity-module     @(83, 0, n) rate=0.75/s
port cu_in   : in  copper-ore | copper-ore @(3, 55, s) rate=12.8897/s
port fe_in   : in  iron-ore | iron-ore     @(13, 55, s) rate=7.0553/s
port gas_in  : in  petroleum-gas           @(53, 55, s) rate=51.2575/s
port coal_in : in  coal                    @(59, 55, s) rate=2.5629/s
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

## The stored layout (2026-12-11)

`layout.fkp` is the router's own, round 2 of `corpus/ROUNDS.json` (`tools/corpus.py route chain-pmchain --write`), judged complete and admitted by the oracle at Factorio 2.1.27. It replaces the layout stored before: a maker in the layout stored before put less on its belt than its figure, by an inserter's measured rate onto a belt.
