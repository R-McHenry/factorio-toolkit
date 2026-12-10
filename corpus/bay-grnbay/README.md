# bay-grnbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_grnbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_grnbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: logistic-science-pack, 15.025/s. **Lowered from the plan's 16.6667/s (Rory 12-08).** The plan's figure: MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = 16.6667/s (the plan writes 16.7), over 1 GREEN bay(s): 16.6667/s a bay, 8.3333/s on each of its two chain belts (out_a, out_b); section 3 measured 4.4 then 5.4/s a chain before its fixes, no target written: the table's rule. This design's 28 last machines make 15.025/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 2..3 (mean 2.71) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 20.51 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('logistic-science-pack', 15.025/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: ores only. Raw inputs:

- copper-ore: 10.5541/s
- iron-ore: 51.1270/s

- plan note: transport-belt: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: inserter: takes no productivity, so its assembling-machine-3s get no productivity-module-2

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_grnbay/out_a | consumer | logistic-science-pack | 7.5125 | 15.025 x 0.5 |
| bay_grnbay/out_b | consumer | logistic-science-pack | 7.5125 | 15.025 x 0.5 |
| bay_grnbay/s0n | driver | copper-ore | 5.2771 | the plan's 10.5541/s x 0.5 |
| bay_grnbay/s0s | driver | copper-ore | 5.2771 | the plan's 10.5541/s x 0.5 |
| bay_grnbay/s1n | driver | iron-ore | 25.5635 | the plan's 51.1270/s x 0.5 |
| bay_grnbay/s1s | driver | iron-ore | 25.5635 | the plan's 51.1270/s x 0.5 |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `Bay_grnbay` in this entry's copy of `bay_grnbay.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port out_a : out logistic-science-pack @(101, 127, s) rate=7.5125/s
port out_b : out logistic-science-pack @(96, 127, s) rate=7.5125/s
port s0n : in copper-ore @(0, 4, w) rate=5.2771/s
port s0s : in copper-ore @(0, 68, w) rate=5.2771/s
port s1n : in iron-ore @(0, 6, w) rate=25.5635/s
port s1s : in iron-ore @(0, 70, w) rate=25.5635/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 28 last machines making logistic-science-pack at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 15.025/s, against the 16.6666/s the plan asks of it (90.2%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 15.025/s over its consumer ends, split as the asks are split. Oracle so far:
7.37 + 7.35. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
