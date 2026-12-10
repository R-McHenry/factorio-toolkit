# chain-puchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/puchain/`. `design.fk` is that folder's `lab_feed.fk` (`puchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: processing-unit, 2.25/s. half of bay-pubay's 4.5/s: MEGABASE-PLAN.md section 1's table: PU 4.5/s a bay (to the hub); measured 4.8/s (section 1).

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('processing-unit', 2.25/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: sulfuric-acid, petroleum-gas. Raw inputs:

- coal: 2.4802/s
- copper-ore: 40.9227/s
- iron-ore: 30.3453/s
- petroleum-gas: 49.6040/s
- sulfuric-acid: 9.0726/s

- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| puchain/chips | consumer | processing-unit | 2.25 | 2.25 |
| puchain/fe_in | driver | iron-ore | 30.3453 | the plan's 30.3453/s |
| puchain/cu_in | driver | copper-ore | 40.9227 | the plan's 40.9227/s |
| puchain/coal_in | driver | coal | 2.4802 | the plan's 2.4802/s |
| puchain/gas_in | driver | petroleum-gas | 49.604 | the plan's 49.6040/s |
| puchain/acid_in | driver | sulfuric-acid | 9.0726 | the plan's 9.0726/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `PUChain` in this entry's copy of `puchain.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port chips   : out processing-unit         @(136, 0, n) rate=2.25/s
port fe_in   : in  iron-ore | iron-ore     @(6, 51, s) rate=30.3453/s
port cu_in   : in  copper-ore | copper-ore @(2, 51, s) rate=40.9227/s
port coal_in : in  coal                    @(109, 51, s) rate=2.4802/s
port gas_in  : in  petroleum-gas           @(103, 51, s) rate=49.604/s
port acid_in : in  sulfuric-acid           @(125, 51, s) rate=9.0726/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.
