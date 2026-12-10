# chain-rfchain

A megabase chain from lab-session, copied as the lab built it: `lab-session/fk-run/lab/rfchain/`. `design.fk` is that folder's `lab_feed.fk` (`rfchain` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: flying-robot-frame, 0.85/s. **Lowered from the plan's 2.25/s (Rory 12-08).** The plan's figure: half of bay-rfbay's 4.5/s: MEGABASE-PLAN.md section 1's table: RF 4.5/s a bay (to the hub); a belt bay since 11-07 (section 2): out_a and out_b, a chain each, 2.25/s. This design's 6 last machines make 0.96/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 2..3 (mean 2.67) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 9.23 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it. **Lowered again (Rory 12-08, the lab tests too strict) to what the oracle measured** on round 1 of `corpus/ROUNDS.json`: frames 0.85/s of 0.96 on round 1 (rounds 1 to 3 the same); the ask is 0.85/s.

**Layout:** the toolkit's own build of round 1 (`corpus.py route --round N --write`, `layout.meta.json`), the round the oracle measured best; the lab's layout is no longer the entry's.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('flying-robot-frame', 0.85/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: sulfuric-acid, lubricant. Raw inputs:

- copper-ore: 3.7916/s
- iron-ore: 9.2616/s
- lubricant: 8.2921/s
- sulfuric-acid: 23.2367/s

- plan note: pipe: takes no productivity, so its assembling-machine-3s get no productivity-module-2

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| rfchain/frames | consumer | flying-robot-frame | 0.85 | 0.85 |
| rfchain/cu_in | driver | copper-ore | 3.7916 | the plan's 3.7916/s |
| rfchain/fe_in | driver | iron-ore | 9.2616 | the plan's 9.2616/s |
| rfchain/lube_in | driver | lubricant | 8.2921 | the plan's 8.2921/s |
| rfchain/acid_in | driver | sulfuric-acid | 23.2367 | the plan's 23.2367/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `RFChain` in this entry's copy of `rfchain.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port frames  : out flying-robot-frame      @(149, 51, s) rate=0.85/s
port cu_in   : in  copper-ore | copper-ore @(3, 51, s) rate=3.7916/s
port fe_in   : in  iron-ore | iron-ore     @(13, 51, s) rate=9.2616/s
port lube_in : in  lubricant               @(114, 51, s) rate=8.2921/s
port acid_in : in  sulfuric-acid           @(125, 51, s) rate=23.2367/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 6 last machines making flying-robot-frame at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 0.96/s, against the 2.25/s the plan asks of it (42.7%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 0.96/s over its consumer ends, split as the asks are split. Oracle so far:
0.87. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
