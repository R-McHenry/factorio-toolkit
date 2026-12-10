# bay-pubay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_pubay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_pubay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: processing-unit, 4.5/s. MEGABASE-PLAN.md section 1's table: PU 4.5/s a bay (to the hub); measured 4.8/s (section 1).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('processing-unit', 4.5/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: sulfuric-acid, petroleum-gas. Raw inputs:

- coal: 4.9604/s
- copper-ore: 81.8454/s
- iron-ore: 60.6907/s
- petroleum-gas: 99.2081/s
- sulfuric-acid: 18.1452/s

- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_pubay/out | consumer | processing-unit | 4.5 | 4.5 |
| bay_pubay/s0n | driver | coal | 2.4802 | the plan's 4.9604/s x 0.5 |
| bay_pubay/s0s | driver | coal | 2.4802 | the plan's 4.9604/s x 0.5 |
| bay_pubay/s3n | driver | iron-ore | 30.3453 | the plan's 60.6907/s x 0.5 |
| bay_pubay/s3s | driver | iron-ore | 30.3453 | the plan's 60.6907/s x 0.5 |
| bay_pubay/s1n | driver | copper-ore | 28.5591 | the plan's 81.8454/s x 1/2 (one chain) x 33.233 / 47.620 (the nominal copper need of the furnaces cu_in feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_pubay/s1s | driver | copper-ore | 28.5591 | the plan's 81.8454/s x 1/2 (one chain) x 33.233 / 47.620 (the nominal copper need of the furnaces cu_in feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_pubay/s2n | driver | copper-ore | 12.3636 | the plan's 81.8454/s x 1/2 (one chain) x 14.387 / 47.620 (the nominal copper need of the furnaces cu_in2 feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_pubay/s2s | driver | copper-ore | 12.3636 | the plan's 81.8454/s x 1/2 (one chain) x 14.387 / 47.620 (the nominal copper need of the furnaces cu_in2 feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_pubay/f_acid_in | driver | sulfuric-acid | 18.1452 | the plan's 18.1452/s |
| bay_pubay/f_gas_in | driver | petroleum-gas | 99.2081 | the plan's 99.2081/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `Bay_pubay` in this entry's copy of `bay_pubay.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port out : out processing-unit @(149, 40, e) rate=4.5/s
port s0n : in coal @(0, 4, w) rate=2.4802/s
port s0s : in coal @(0, 68, w) rate=2.4802/s
port s3n : in iron-ore @(0, 10, w) rate=30.3453/s
port s3s : in iron-ore @(0, 74, w) rate=30.3453/s
port s1n : in copper-ore @(0, 6, w) rate=28.5591/s
port s1s : in copper-ore @(0, 70, w) rate=28.5591/s
port s2n : in copper-ore @(0, 8, w) rate=12.3636/s
port s2s : in copper-ore @(0, 72, w) rate=12.3636/s
port f_acid_in : in sulfuric-acid @(149, 102, e) rate=18.1452/s
port f_gas_in : in petroleum-gas @(149, 96, e) rate=99.2081/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.
