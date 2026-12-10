# bay-redbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_redbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_redbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: automation-science-pack, 16.6667/s. MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = 16.6667/s (the plan writes 16.7), over 1 RED bay(s): 16.6667/s a bay, 8.3333/s on each of its two chain belts (out_a, out_b); section 3 writes the chain's target as 8.3 (8.3333 rounded).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('automation-science-pack', 16.6667/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: ores only. Raw inputs:

- copper-ore: 12.0008/s
- iron-ore: 19.3561/s

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_redbay/out_a | consumer | automation-science-pack | 8.3333 | 16.6667 x 0.5 |
| bay_redbay/out_b | consumer | automation-science-pack | 8.3333 | 16.6667 x 0.5 |
| bay_redbay/s0n | driver | copper-ore | 6.0004 | the plan's 12.0008/s x 0.5 |
| bay_redbay/s0s | driver | copper-ore | 6.0004 | the plan's 12.0008/s x 0.5 |
| bay_redbay/s1n | driver | iron-ore | 9.6781 | the plan's 19.3561/s x 0.5 |
| bay_redbay/s1s | driver | iron-ore | 9.6781 | the plan's 19.3561/s x 0.5 |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `Bay_redbay` in this entry's copy of `bay_redbay.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port out_a : out automation-science-pack @(61, 127, s) rate=8.3333/s
port out_b : out automation-science-pack @(56, 127, s) rate=8.3333/s
port s0n : in copper-ore @(0, 4, w) rate=6.0004/s
port s0s : in copper-ore @(0, 68, w) rate=6.0004/s
port s1n : in iron-ore @(0, 6, w) rate=9.6781/s
port s1s : in iron-ore @(0, 70, w) rate=9.6781/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.
