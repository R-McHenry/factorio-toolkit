# bay-blubay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_blubay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_blubay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: chemical-science-pack, 6.397/s. **Lowered from the plan's 8.3333/s (Rory 12-08).** The plan's figure: MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = 16.6667/s (the plan writes 16.7), over 2 BLUE bay(s): 8.3333/s a bay, 4.1666/s on each of its two chain belts (out_a, out_b); section 3 writes the chain's target as 4.2 (4.1667 rounded). This design's 24 last machines make 6.397/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 2..3 (mean 2.67) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 20.51 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it.

**Layout:** the toolkit's own build of round 3 (`corpus.py route --round N --write`, `layout.meta.json`), the round the oracle measured best; the lab's layout is no longer the entry's.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('chemical-science-pack', 6.397/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: sulfur, petroleum-gas. Raw inputs:

- coal: 5.2886/s
- copper-ore: 19.8584/s
- iron-ore: 38.9907/s
- petroleum-gas: 105.7724/s
- sulfur: 2.5794/s

- plan note: pipe: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_blubay/out_a | consumer | chemical-science-pack | 3.1985 | 6.397 x 0.5 |
| bay_blubay/out_b | consumer | chemical-science-pack | 3.1985 | 6.397 x 0.5 |
| bay_blubay/s0n | driver | coal | 2.6443 | the plan's 5.2886/s x 0.5 |
| bay_blubay/s0s | driver | coal | 2.6443 | the plan's 5.2886/s x 0.5 |
| bay_blubay/s1n | driver | copper-ore | 9.9292 | the plan's 19.8584/s x 0.5 |
| bay_blubay/s1s | driver | copper-ore | 9.9292 | the plan's 19.8584/s x 0.5 |
| bay_blubay/s2n | driver | iron-ore | 19.4954 | the plan's 38.9907/s x 0.5 |
| bay_blubay/s2s | driver | iron-ore | 19.4954 | the plan's 38.9907/s x 0.5 |
| bay_blubay/f_gas_in | driver | petroleum-gas | 105.772 | the plan's 105.7724/s |
| bay_blubay/h_sulfur | driver | sulfur | 2.5794 | the plan's 2.5794/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `Bay_blubay` in this entry's copy of `bay_blubay.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port out_a : out chemical-science-pack @(177, 127, s) rate=3.1985/s
port out_b : out chemical-science-pack @(82, 127, s) rate=3.1985/s
port s0n : in coal @(0, 4, w) rate=2.6443/s
port s0s : in coal @(0, 68, w) rate=2.6443/s
port s1n : in copper-ore @(0, 6, w) rate=9.9292/s
port s1s : in copper-ore @(0, 70, w) rate=9.9292/s
port s2n : in iron-ore @(0, 8, w) rate=19.4954/s
port s2s : in iron-ore @(0, 72, w) rate=19.4954/s
port f_gas_in : in petroleum-gas @(179, 96, e) rate=105.772/s
port h_sulfur : in sulfur @(179, 84, e) rate=2.5794/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 24 last machines making chemical-science-pack at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 6.397/s, against the 8.3332/s the plan asks of it (76.8%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 6.397/s over its consumer ends, split as the asks are split. Oracle so far:
0.00. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
