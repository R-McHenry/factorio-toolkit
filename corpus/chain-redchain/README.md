# chain-redchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/redchain/`. `design.fk` is that folder's `lab_feed.fk` (`redchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: automation-science-pack, 8.3333/s. half of bay-redbay's 16.6667/s: MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = 16.6667/s (the plan writes 16.7), over 1 RED bay(s): 16.6667/s a bay, 8.3333/s on each of its two chain belts (out_a, out_b); section 3 writes the chain's target as 8.3 (8.3333 rounded).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('automation-science-pack', 8.3333/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: ores only. Raw inputs:

- copper-ore: 6.0004/s
- iron-ore: 9.6780/s

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| redchain/red | consumer | automation-science-pack | 8.3333 | 8.3333 |
| redchain/fe_in | driver | iron-ore | 9.678 | the plan's 9.6780/s |
| redchain/cu_in | driver | copper-ore | 6.0004 | the plan's 6.0004/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `RedChain` in this entry's copy of `redchain.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port red   : out automation-science-pack @(52, 43, s) rate=8.3333/s
port fe_in : in  iron-ore | iron-ore     @(3, 43, s) rate=9.678/s
port cu_in : in  copper-ore | copper-ore @(23, 43, s) rate=6.0004/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.
