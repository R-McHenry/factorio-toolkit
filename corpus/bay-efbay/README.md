# bay-efbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_efbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_efbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: electric-furnace, 0.95/s. **Lowered from the plan's 2.2/s (Rory 12-08).** The plan's figure: MEGABASE-PLAN.md section 1's table: EF 2.2/s a bay (to the hub). This design's 2 last machines make 0.95/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 1..1 (mean 1.00) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 2.48 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('electric-furnace', 0.95/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: petroleum-gas. Raw inputs:

- coal: 3.2463/s
- copper-ore: 12.1896/s
- iron-ore: 43.3832/s
- petroleum-gas: 64.9262/s
- stone: 16.9643/s

- plan note: electric-furnace: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_efbay/out | consumer | electric-furnace | 0.95 | 0.95 |
| bay_efbay/s0n | driver | coal | 1.6232 | the plan's 3.2463/s x 0.5 |
| bay_efbay/s0s | driver | coal | 1.6232 | the plan's 3.2463/s x 0.5 |
| bay_efbay/s1n | driver | copper-ore | 6.0948 | the plan's 12.1896/s x 0.5 |
| bay_efbay/s1s | driver | copper-ore | 6.0948 | the plan's 12.1896/s x 0.5 |
| bay_efbay/s2n | driver | iron-ore | 21.6916 | the plan's 43.3832/s x 0.5 |
| bay_efbay/s2s | driver | iron-ore | 21.6916 | the plan's 43.3832/s x 0.5 |
| bay_efbay/s3n | driver | stone | 8.4821 | the plan's 16.9643/s x 0.5 |
| bay_efbay/s3s | driver | stone | 8.4821 | the plan's 16.9643/s x 0.5 |
| bay_efbay/f_gas_in | driver | petroleum-gas | 64.9262 | the plan's 64.9262/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `Bay_efbay` in this entry's copy of `bay_efbay.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port out : out electric-furnace @e40 rate=0.95/s
port s0n : in coal @w4 rate=1.6232/s
port s0s : in coal @w68 rate=1.6232/s
port s1n : in copper-ore @w6 rate=6.0948/s
port s1s : in copper-ore @w70 rate=6.0948/s
port s2n : in iron-ore @w8 rate=21.6916/s
port s2s : in iron-ore @w72 rate=21.6916/s
port s3n : in stone @w10 rate=8.4821/s
port s3s : in stone @w74 rate=8.4821/s
port f_gas_in : in petroleum-gas @e96 rate=64.9262/s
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
