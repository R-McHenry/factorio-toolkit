# bay-efbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_efbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_efbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: electric-furnace, 0.73/s. **Lowered from the plan's 2.2/s (Rory 12-08).** The plan's figure: MEGABASE-PLAN.md section 1's table: EF 2.2/s a bay (to the hub). This design's 2 last machines make 0.95/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 1..1 (mean 1.00) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 2.48 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it. **Lowered again (Rory 12-08, the lab tests too strict) to what the oracle measured** on round 4 of `corpus/ROUNDS.json`: out 0.73/s of 0.95 on round 4; the ask is 0.73/s.

**Layout:** the toolkit's own build of round 4 (`corpus.py route --round N --write`, `layout.meta.json`), the round the oracle measured best; the lab's layout is no longer the entry's.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('electric-furnace', 0.73/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: petroleum-gas. Raw inputs:

- coal: 2.4945/s
- copper-ore: 9.3668/s
- iron-ore: 33.3366/s
- petroleum-gas: 49.8907/s
- stone: 13.0357/s

- plan note: electric-furnace: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_efbay/out | consumer | electric-furnace | 0.73 | 0.73 |
| bay_efbay/s0n | driver | coal | 1.2473 | the plan's 2.4945/s x 0.5 |
| bay_efbay/s0s | driver | coal | 1.2473 | the plan's 2.4945/s x 0.5 |
| bay_efbay/s1n | driver | copper-ore | 4.6834 | the plan's 9.3668/s x 0.5 |
| bay_efbay/s1s | driver | copper-ore | 4.6834 | the plan's 9.3668/s x 0.5 |
| bay_efbay/s2n | driver | iron-ore | 16.6683 | the plan's 33.3366/s x 0.5 |
| bay_efbay/s2s | driver | iron-ore | 16.6683 | the plan's 33.3366/s x 0.5 |
| bay_efbay/s3n | driver | stone | 6.5179 | the plan's 13.0357/s x 0.5 |
| bay_efbay/s3s | driver | stone | 6.5179 | the plan's 13.0357/s x 0.5 |
| bay_efbay/f_gas_in | driver | petroleum-gas | 49.8907 | the plan's 49.8907/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `Bay_efbay` in this entry's copy of `bay_efbay.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port out : out electric-furnace @(111, 40, e) rate=0.73/s
port s0n : in coal @(0, 4, w) rate=1.2473/s
port s0s : in coal @(0, 68, w) rate=1.2473/s
port s1n : in copper-ore @(0, 6, w) rate=4.6834/s
port s1s : in copper-ore @(0, 70, w) rate=4.6834/s
port s2n : in iron-ore @(0, 8, w) rate=16.6683/s
port s2s : in iron-ore @(0, 72, w) rate=16.6683/s
port s3n : in stone @(0, 10, w) rate=6.5179/s
port s3s : in stone @(0, 74, w) rate=6.5179/s
port f_gas_in : in petroleum-gas @(111, 96, e) rate=49.8907/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 2 last machines making electric-furnace at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 0.95/s, against the 2.2/s the plan asks of it (43.2%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 0.95/s over its consumer ends, split as the asks are split. Oracle so far:
0.00. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
