# mod-engmod

A megabase mod from lab-session, copied as the lab built it: `lab-session/fk-run/lab/engmod/`. `design.fk` is that folder's `lab_feed.fk` (`engmod` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: engine-unit, 2.4696/s. **Lowered from the plan's 3.3602/s (Rory 12-08).** The plan's figure: one blue chain's engine-unit at its 4.1666 packs/s (chain-bluchain): fkcore.plan's row for engine-unit, 3.3602/s; bluchain.fk: 'Each module output feeds one stack', two identical pack stacks, so each output port half. This design's 9 last machines make 2.834/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 2..3 (mean 2.56) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 6.89 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it. **Lowered again (Rory 12-08, the lab tests too strict) to what the oracle measured** on round 2 of `corpus/ROUNDS.json`: eng_a 1.21/s of 1.5744 on round 2; eng_b met there and keeps 1.2596; the ask is 2.4696/s.

**Layout:** the toolkit's own build of round 2 (`corpus.py route --round N --write`, `layout.meta.json`), the round the oracle measured best; the lab's layout is no longer the entry's.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('engine-unit', 2.4696/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: ores only. Raw inputs:

- iron-ore: 14.3631/s

- plan note: pipe: takes no productivity, so its assembling-machine-3s get no productivity-module-2

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| engmod/eng_a | consumer | engine-unit | 1.21 | 2.4696 x 0.489958 |
| engmod/eng_b | consumer | engine-unit | 1.2596 | 2.4696 x 0.510042 |
| engmod/fe_in | driver | iron-ore | 14.3631 | the plan's 14.3631/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `EngMod` in this entry's copy of `engmod.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port eng_a : out engine-unit         @(21, 39, s) rate=1.21/s
port eng_b : out engine-unit         @(10, 39, s) rate=1.2596/s
port fe_in : in  iron-ore | iron-ore @(57, 39, s) rate=14.3631/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 9 last machines making engine-unit at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 2.834/s, against the 3.3602/s the plan asks of it (84.3%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 2.834/s over its consumer ends, split as the asks are split. Oracle so far:
1.47 + 1.22. Whether to lower the ask, add machines or leave the entry out is
Rory's call.

## The stored layout (2026-12-11)

`layout.fkp` is the router's own, round 3 of `corpus/ROUNDS.json` (`tools/corpus.py route mod-engmod --write`), judged complete and admitted by the oracle at Factorio 2.1.27. It replaces the layout stored before: the judge read interior nets of the layout stored before as short, with the outer consumers met.
