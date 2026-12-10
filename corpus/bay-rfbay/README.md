# bay-rfbay

A megabase bay from lab-session, copied as the lab built it: `lab-session/fk-run/lab/bay_rfbay/`. `design.fk` is that folder's `lab_feed.fk` (`bay_rfbay` alone at (4, 4)); the other `.fk` and Literal files are the ones it imports, as they were in the lab folder (the lab's copy, not `fk-run/game`'s, which may have moved on). `layout.fkp` is the lab's `lab_feed.fkp`: the design's own entities and poles; the lab's stand-ins (infinity chests, loaders, pipes, the energy interface) were written into the world by `standin.feed` and are not in it, so the oracle's own feed stands on free tiles.

## Rates

Product: flying-robot-frame, 1.74/s. **Lowered from the plan's 4.5/s (Rory 12-08).** The plan's figure: MEGABASE-PLAN.md section 1's table: RF 4.5/s a bay (to the hub); a belt bay since 11-07 (section 2): out_a and out_b, a chain each, 2.25/s. This design's 12 last machines make 1.919/s at full speed: each holds every module the source writes (productivity module 2 in every slot that takes it) and has 2..3 (mean 2.67) beacons of two speed module 2 in reach, where the plan's setup (mega_calc prod2b) counts 8 beacons a machine; at prod2b the plan's rate would take 18.46 of these machines. The oracle shows every module and beacon in place. So the ask is what the design makes at full speed, and the inputs follow from it. **Lowered again (Rory 12-08, the lab tests too strict) to what the oracle measured** on round 1 of `corpus/ROUNDS.json`: out_a and out_b 0.87/s each of 0.9595 on round 1 (every round the same); the ask is 1.74/s.

**Layout:** the toolkit's own build of round 1 (`corpus.py route --round N --write`, `layout.meta.json`), the round the oracle measured best; the lab's layout is no longer the entry's.

Inputs from the toolkit's ratio calculator, not by hand: `fkcore.plan.plan('flying-robot-frame', 1.74/s)` with assembling machine 3, electric furnaces and productivity module 2 in every crafter that takes it (the kinds in `pucells.fk`), raw: sulfuric-acid, lubricant. Raw inputs:

- copper-ore: 7.7616/s
- iron-ore: 18.9591/s
- lubricant: 16.9745/s
- sulfuric-acid: 47.5670/s

- plan note: pipe: takes no productivity, so its assembling-machine-3s get no productivity-module-2

| End | Role | Item | Ask /s | From |
|---|---|---|---|---|
| bay_rfbay/out_a | consumer | flying-robot-frame | 0.87 | 1.74 x 0.5 |
| bay_rfbay/out_b | consumer | flying-robot-frame | 0.87 | 1.74 x 0.5 |
| bay_rfbay/s0n | driver | copper-ore | 3.8808 | the plan's 7.7616/s x 0.5 |
| bay_rfbay/s0s | driver | copper-ore | 3.8808 | the plan's 7.7616/s x 0.5 |
| bay_rfbay/s1n | driver | iron-ore | 9.4795 | the plan's 18.9591/s x 0.5 |
| bay_rfbay/s1s | driver | iron-ore | 9.4795 | the plan's 18.9591/s x 0.5 |
| bay_rfbay/f_acid_in | driver | sulfuric-acid | 47.567 | the plan's 47.5670/s |
| bay_rfbay/f_lube_in | driver | lubricant | 16.9745 | the plan's 16.9745/s |

Every figure is written in the source (SPEC A5, since main `9828793`): `rate=` on the port lines of `Bay_rfbay` in this entry's copy of `bay_rfbay.fk`, so `steps.asks` gives asks.json's figures (`tests/test_corpus.py` checks it):

```
port out_a : out flying-robot-frame @(157, 127, s) rate=0.87/s
port out_b : out flying-robot-frame @(153, 127, s) rate=0.87/s
port s0n : in copper-ore @(0, 4, w) rate=3.8808/s
port s0s : in copper-ore @(0, 68, w) rate=3.8808/s
port s1n : in iron-ore @(0, 6, w) rate=9.4795/s
port s1s : in iron-ore @(0, 70, w) rate=9.4795/s
port f_acid_in : in sulfuric-acid @(159, 102, e) rate=47.567/s
port f_lube_in : in lubricant @(159, 96, e) rate=16.9745/s
```

The lab's force had hand size 4 and bulk hand size 12 (`out/force.json`, inserter capacity research); `build.json` records it, the offline judge uses it, and the oracle's force needs it too.

Driver ends are free supply in the oracle (O2); their figures are what the routes inside must carry, and only the consumer ends are admitted on (C2).

## Status

See `docs/notes-corpus.md` (the bay triage): elaboration on main, the offline judge's figure on this layout, and the route step's figure.

## What the design can make

Design-bound (12-08): its 12 last machines making flying-robot-frame at full speed (the rate model,
`rates.solve` on `rates.open_ports(flat)`, with the modules and beacons the source writes and
unlimited inputs) make 1.919/s, against the 4.5/s the plan asks of it (42.6%).
No routing meets the ask. The ask stays as the plan states it (C4); the figure this design could
carry is 1.919/s over its consumer ends, split as the asks are split. Oracle so far:
not measured. Whether to lower the ask, add machines or leave the entry out is
Rory's call.
