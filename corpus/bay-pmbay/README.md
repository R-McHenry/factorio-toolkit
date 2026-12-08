# bay-pmbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_pmbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_pmbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: productivity-module, 2.037/s. **Lowered from the plan's 2.2/s (Rory 12-08).** The plan's figure: MEGABASE-PLAN.md section 1's table: PM 2.2/s a bay (to the hub). This design's 10 last machines make 2.037/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 2..3 (mean 2.60) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 7.45 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('productivity-module', 2.037/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: petroleum-gas. Raw inputs:

- coal: 6.9608/s
- copper-ore: 35.0085/s
- iron-ore: 19.1622/s
- petroleum-gas: 139.2154/s

- plan note: productivity-module: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_pmbay/out | consumer | productivity-module | 2.037 | 2.037 |
| bay_pmbay/s0n | driver | coal | 3.4804 | the plan's 6.9608/s x 0.5 |
| bay_pmbay/s0s | driver | coal | 3.4804 | the plan's 6.9608/s x 0.5 |
| bay_pmbay/s1n | driver | copper-ore | 17.5043 | the plan's 35.0085/s x 0.5 |
| bay_pmbay/s1s | driver | copper-ore | 17.5043 | the plan's 35.0085/s x 0.5 |
| bay_pmbay/s2n | driver | iron-ore | 9.5811 | the plan's 19.1622/s x 0.5 |
| bay_pmbay/s2s | driver | iron-ore | 9.5811 | the plan's 19.1622/s x 0.5 |
| bay_pmbay/f_gas_in | driver | petroleum-gas | 139.215 | the plan's 139.2154/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `Bay_pmbay` in this entry's copy of `bay_pmbay.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port out : out productivity-module @e40 rate=2.037/s
port s0n : in coal @w4 rate=3.4804/s
port s0s : in coal @w68 rate=3.4804/s
port s1n : in copper-ore @w6 rate=17.5043/s
port s1s : in copper-ore @w70 rate=17.5043/s
port s2n : in iron-ore @w8 rate=9.5811/s
port s2s : in iron-ore @w72 rate=9.5811/s
port f_gas_in : in petroleum-gas @e96 rate=139.215/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 10 last machines making productivity-module at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 2.037/s, against the 2.2/s the plan asks of it (92.6%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 2.037/s over its consumer ends, split as the asks are split. Oracle so far:
not measured. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
