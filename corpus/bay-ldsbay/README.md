# bay-ldsbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_ldsbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_ldsbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: low-density-structure, 3.4/s. MEGABASE-PLAN.md section 1's table: LDS 3.4/s a bay (to the hub); the built bay measured 3.7/s against the 6.7/s the plan first wanted, and the plan was changed to four bays at 3.4/s (section 1).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('low-density-structure', 3.4/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: petroleum-gas. Raw inputs:

- coal: 5.8092/s
- copper-ore: 48.9631/s
- iron-ore: 21.8585/s
- petroleum-gas: 116.1837/s

- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_ldsbay/out | consumer | low-density-structure | 3.4 | 3.4 |
| bay_ldsbay/s0n | driver | coal | 2.9046 | the plan's 5.8092/s x 0.5 |
| bay_ldsbay/s0s | driver | coal | 2.9046 | the plan's 5.8092/s x 0.5 |
| bay_ldsbay/s3n | driver | iron-ore | 10.9293 | the plan's 21.8585/s x 0.5 |
| bay_ldsbay/s3s | driver | iron-ore | 10.9293 | the plan's 21.8585/s x 0.5 |
| bay_ldsbay/s1n | driver | copper-ore | 16.4746 | the plan's 48.9631/s x 1/2 (one chain) x 32.680 / 48.564 (the nominal copper need of the furnaces cu_in feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_ldsbay/s1s | driver | copper-ore | 16.4746 | the plan's 48.9631/s x 1/2 (one chain) x 32.680 / 48.564 (the nominal copper need of the furnaces cu_in feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_ldsbay/s2n | driver | copper-ore | 8.007 | the plan's 48.9631/s x 1/2 (one chain) x 15.883 / 48.564 (the nominal copper need of the furnaces cu_in2 feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_ldsbay/s2s | driver | copper-ore | 8.007 | the plan's 48.9631/s x 1/2 (one chain) x 15.883 / 48.564 (the nominal copper need of the furnaces cu_in2 feeds, of both copper ports': P1, a sole driver supplies its net's need) |
| bay_ldsbay/f_gas_in | driver | petroleum-gas | 116.184 | the plan's 116.1837/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `Bay_ldsbay` in this entry's copy of `bay_ldsbay.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port out : out low-density-structure @(131, 40, e) rate=3.4/s
port s0n : in coal @(0, 4, w) rate=2.9046/s
port s0s : in coal @(0, 68, w) rate=2.9046/s
port s3n : in iron-ore @(0, 10, w) rate=10.9293/s
port s3s : in iron-ore @(0, 74, w) rate=10.9293/s
port s1n : in copper-ore @(0, 6, w) rate=16.4746/s
port s1s : in copper-ore @(0, 70, w) rate=16.4746/s
port s2n : in copper-ore @(0, 8, w) rate=8.007/s
port s2s : in copper-ore @(0, 72, w) rate=8.007/s
port f_gas_in : in petroleum-gas @(131, 96, e) rate=116.184/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## The stored layout (2026-12-11)

`layout.fkp` is the router's own, round 5 of `corpus/ROUNDS.json` (`tools/corpus.py route bay-ldsbay --write`), judged complete and admitted by the oracle at Factorio 2.1.27. It replaces the layout stored before: its one-lane plate nets ask 22.8/s, more than an express lane's 22.5/s.
