# chain-bluchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bluchain/`. `design.fk` is that folder's `lab_feed.fk` (`bluchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: chemical-science-pack, 2.99/s. **Lowered from the plan's 4.1666/s (Rory 12-08).** The plan's figure: half of bay-blubay's 8.3333/s: MEGABASE-PLAN.md: 1000 SPM of each colour, 1000/60 = 16.6667/s (the plan writes 16.7), over 2 BLUE bay(s): 8.3333/s a bay, 4.1666/s on each of its two chain belts (out_a, out_b); section 3 writes the chain's target as 4.2 (4.1667 rounded). This design's 12 last machines make 3.199/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 2..3 (mean 2.67) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 10.25 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it. **Lowered again (Rory 12-08, the lab tests too strict) to what the oracle measured** on round 3 of `corpus/ROUNDS.json`: blu 2.99/s of 3.199 on round 3; the ask is 2.99/s.

**Layout:** the toolkit's own build of round 3 (`corpus.py route --round N --write`, `layout.meta.json`), the round the oracle measured best; the lab's layout is no longer the entry's.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('chemical-science-pack', 2.99/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: sulfur, petroleum-gas. Raw inputs:

- coal: 2.4719/s
- copper-ore: 9.2819/s
- iron-ore: 18.2245/s
- petroleum-gas: 49.4387/s
- sulfur: 1.2056/s

- plan note: pipe: takes no productivity, so its assembling-machine-3s get no productivity-module-2
- plan note: oil: petroleum-gas is a raw input here, its refineries and crude oil not planned

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bluchain/blu | consumer | chemical-science-pack | 2.99 | 2.99 |
| bluchain/fe_in | driver | iron-ore | 18.2245 | the plan's 18.2245/s |
| bluchain/cu_in | driver | copper-ore | 9.2819 | the plan's 9.2819/s |
| bluchain/coal_in | driver | coal | 2.4719 | the plan's 2.4719/s |
| bluchain/gas_in | driver | petroleum-gas | 49.4387 | the plan's 49.4387/s |
| bluchain/sulfur_in | driver | sulfur | 1.2056 | the plan's 1.2056/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `BluChain` in this entry's copy of `bluchain.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port blu       : out chemical-science-pack   @(78, 59, s) rate=2.99/s
port fe_in     : in  iron-ore | iron-ore     @(13, 59, s) rate=18.2245/s
port cu_in     : in  copper-ore | copper-ore @(3, 59, s) rate=9.2819/s
port coal_in   : in  coal                    @(35, 59, s) rate=2.4719/s
port gas_in    : in  petroleum-gas           @(29, 59, s) rate=49.4387/s
port sulfur_in : in  sulfur | sulfur         @(100, 59, s) rate=1.2056/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 12 last machines making chemical-science-pack at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 3.199/s, against the 4.1666/s the plan asks of it (76.8%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 3.199/s over its consumer ends, split as the asks are split. Oracle so far:
0.00 (sulfur port unfed). Whether to lower the ask, add machines or leave the entry out is
Rory's call.
